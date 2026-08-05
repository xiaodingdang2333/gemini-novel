from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from scripts.novel_quality_runtime.workflow_common import canonical_sha256, compute_metrics


class PromotionFinalizeError(RuntimeError):
    pass


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def rollback_project_on_error(project_root: Path) -> Iterator[None]:
    """Keep promotion atomic at repository-commit level.

    The dispatcher works in a disposable/cache worktree, but a failed post-promotion
    validator must not leave that worktree dirty because dirty caches intentionally
    fail closed. Snapshot the project before promotion and restore it on any failure.
    """
    backup_parent = Path(tempfile.mkdtemp(prefix="novel-promotion-backup-"))
    backup = backup_parent / project_root.name
    shutil.copytree(project_root, backup)
    try:
        yield
    except Exception:
        if project_root.exists():
            shutil.rmtree(project_root)
        shutil.copytree(backup, project_root)
        raise
    finally:
        shutil.rmtree(backup_parent, ignore_errors=True)


def _runtime_authority(repo_root: Path) -> tuple[str, str]:
    version = _read_json(repo_root / "VERSION.json")
    ruleset = _read_json(repo_root / version["effective_ruleset_manifest"])
    return str(version["canonical_workflow_version"]), str(ruleset["ruleset_id"])


def _story_stage_for_next(project_root: Path, state: dict[str, Any], next_number: int) -> tuple[str, str]:
    current_ref = str(state.get("current_volume_ref") or "")
    if not current_ref:
        raise PromotionFinalizeError("PROMOTION_CURRENT_VOLUME_REF_MISSING")
    pointer_path = project_root / current_ref
    if not pointer_path.is_file():
        raise PromotionFinalizeError(f"PROMOTION_CURRENT_VOLUME_POINTER_MISSING:{current_ref}")
    pointer = _read_json(pointer_path)
    refs = list(pointer.get("current_story_stage_refs") or [])
    if not refs:
        refs = [
            path.relative_to(project_root).as_posix()
            for path in sorted((project_root / "L2_故事阶段").glob(f"{state.get('current_volume_id')}_STAGE*.json"))
        ]
    matches: list[tuple[str, str]] = []
    for ref in refs:
        path = project_root / str(ref)
        if not path.is_file():
            continue
        stage = _read_json(path)
        rng = stage.get("chapter_range") or {}
        try:
            first = int(rng.get("from", 0))
            last = int(rng.get("to", 0))
        except (TypeError, ValueError):
            continue
        if first <= next_number <= last:
            matches.append((str(stage.get("stage_id") or ""), str(ref)))
    if len(matches) == 1 and matches[0][0]:
        return matches[0]

    current_volume = pointer.get("current_volume") or {}
    try:
        volume_to = int(current_volume.get("chapter_to", 0))
    except (TypeError, ValueError):
        volume_to = 0
    if volume_to and next_number > volume_to:
        raise PromotionFinalizeError(f"PROMOTION_NEXT_VOLUME_ROLLOVER_REQUIRED:CH{next_number:03d}")
    raise PromotionFinalizeError(f"PROMOTION_NEXT_STORY_STAGE_UNRESOLVED:CH{next_number:03d}:{len(matches)}")


def _state_after_chapter(project_root: Path, base: dict[str, Any], number: int) -> dict[str, Any]:
    state = json.loads(json.dumps(base, ensure_ascii=False))
    state["formal_until"] = number
    state["draft_until"] = max(int(state.get("draft_until", 0) or 0), number)
    state["last_fully_closed_chapter"] = f"CH{number:03d}"
    state["last_formal_chapter"] = f"CH{number:03d}"
    state["next_chapter"] = f"CH{number + 1:03d}"
    stage_id, stage_ref = _story_stage_for_next(project_root, state, number + 1)
    state["current_story_stage_id"] = stage_id
    state["current_story_stage_ref"] = stage_ref
    state["next_action"] = f"BUILD_CH{number + 1:03d}_TASK_FROM_CURRENT_STORY_STAGE"
    state["updated_at"] = _now()
    return state


def _review_passes(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        payload = _read_json(path)
    except Exception:
        return False
    result = str(payload.get("result") or payload.get("status") or "")
    return result == "PASS" or result.startswith("PASS_")


def _find_due_review(project_root: Path, *, number: int, review_type: str) -> str:
    audits = project_root / "audits"
    candidates: list[Path] = []
    if review_type == "SMALL_REVIEW":
        start = number - 4
        candidates.extend([
            audits / f"CH{start:03d}_CH{number:03d}_SMALL_REVIEW.json",
            audits / f"CH{start:03d}-CH{number:03d}_SMALL_REVIEW.json",
        ])
    else:
        candidates.extend(sorted(audits.glob(f"*{review_type}*.json")))
    for path in candidates:
        if _review_passes(path):
            return path.relative_to(project_root).as_posix()
    raise PromotionFinalizeError(f"PROMOTION_DUE_REVIEW_MISSING:{review_type}:CH{number:03d}")


def _stage_volume_end(project_root: Path, stage_ref: str) -> int:
    stage = _read_json(project_root / stage_ref)
    volume_id = str(stage.get("volume_id") or "")
    endings: list[int] = []
    for path in (project_root / "L2_故事阶段").glob(f"{volume_id}_STAGE*.json"):
        item = _read_json(path)
        endings.append(int((item.get("chapter_range") or {}).get("to", 0) or 0))
    return max(endings) if endings else 0


def _due_reviews(project_root: Path, *, number: int, stage_ref: str) -> dict[str, dict[str, str]]:
    expected: list[str] = []
    if number % 5 == 0:
        expected.append("SMALL_REVIEW")
    if number == _stage_volume_end(project_root, stage_ref):
        expected.append("VOLUME_DEEP_REVIEW")
    if number % 100 == 0:
        expected.append("GLOBAL_REVIEW")
    result: dict[str, dict[str, str]] = {}
    for name in expected:
        result[name] = {"result": "PASS", "ref": _find_due_review(project_root, number=number, review_type=name)}
    return result


def _upgrade_bundle(
    *,
    project_root: Path,
    chapter: str,
    runtime_ruleset_id: str,
) -> None:
    bundle_path = project_root / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
    bundle = _read_json(bundle_path)
    contract_path = project_root / "章节合同" / f"{chapter}_CONTRACT.json"
    contract = _read_json(contract_path)
    formal_path = project_root / str(bundle.get("formal_ref") or "")
    if not formal_path.is_file():
        raise PromotionFinalizeError(f"PROMOTION_FORMAL_MISSING_FOR_BUNDLE:{chapter}")
    formal_sha = _sha256(formal_path)
    if bundle.get("formal_utf8_sha256") != formal_sha:
        raise PromotionFinalizeError(f"PROMOTION_BUNDLE_FORMAL_SHA_MISMATCH:{chapter}")

    length = bundle.get("length") or {}
    bundle["numeric"] = {
        "metrics": compute_metrics(formal_path),
        "length_contract": {
            "min": int(length.get("minimum")),
            "max": int(length.get("maximum")),
        },
    }
    bundle["ruleset_id"] = runtime_ruleset_id
    bundle["story_stage_ref"] = str(contract.get("story_stage_ref") or "")
    bundle["formal_path"] = str(bundle.get("formal_ref") or "")
    bundle["contract_ref"] = f"章节合同/{chapter}_CONTRACT.json"
    bundle["contract_content_sha256"] = str(contract.get("contract_content_sha256") or "")
    bundle["fast_check"] = {
        "result": "PASS",
        "mode": "PROMOTION_VALIDATED",
        "formal_utf8_sha256": formal_sha,
    }
    semantic_review = bundle.get("semantic_review") or {}
    dimensions = semantic_review.get("dimensions") or {}
    if semantic_review.get("status") != "PASS":
        raise PromotionFinalizeError(f"PROMOTION_SEMANTIC_REVIEW_NOT_PASS:{chapter}")
    for dimension in ("continuity", "creative_craft", "source_contamination"):
        if (dimensions.get(dimension) or {}).get("result") != "PASS":
            raise PromotionFinalizeError(f"PROMOTION_SEMANTIC_DIMENSION_NOT_PASS:{chapter}:{dimension}")
    bundle["continuity"] = {"result": "PASS", "mode": "WEB_SEMANTIC_REVIEW_BINDING"}
    bundle["creative_craft"] = {"result": "PASS", "mode": "WEB_SEMANTIC_REVIEW_BINDING"}
    bundle["source_contamination"] = {"result": "PASS", "mode": "WEB_SEMANTIC_REVIEW_BINDING"}
    quality = bundle.get("quality_extension_evidence")
    if not isinstance(quality, dict):
        raise PromotionFinalizeError(f"PROMOTION_QUALITY_EXTENSION_EVIDENCE_MISSING:{chapter}")
    bundle["quality_extension"] = quality
    bundle["semantic"] = {
        "result": "PASS",
        "mode": "WEB_SEMANTIC_REVIEW_BINDING",
        "source_ref": str(bundle.get("review_receipt_ref") or ""),
    }
    _write_json(bundle_path, bundle)


def _write_ledger_and_transaction(
    *,
    project_root: Path,
    chapter: str,
    runtime_version: str,
    runtime_ruleset_id: str,
    after_state: dict[str, Any],
) -> None:
    number = int(chapter[2:])
    contract = _read_json(project_root / "章节合同" / f"{chapter}_CONTRACT.json")
    authorization_path = project_root / "章节授权" / f"{chapter}_PREWRITE_AUTHORIZATION.json"
    authorization = _read_json(authorization_path)
    bundle_path = project_root / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
    bundle = _read_json(bundle_path)
    formal_ref = str(bundle.get("formal_ref") or bundle.get("formal_path") or "")
    formal_path = project_root / formal_ref
    formal_sha = _sha256(formal_path)

    before_ref = str(authorization.get("authorized_state_ref") or "")
    before_path = project_root / before_ref
    if not before_path.is_file():
        raise PromotionFinalizeError(f"PROMOTION_AUTHORIZED_STATE_MISSING:{chapter}:{before_ref}")

    after_ref = f"状态快照/{chapter}_AFTER.json"
    after_path = project_root / after_ref
    _write_json(after_path, after_state)

    ledger_ref = f"章节事实账本/{chapter}.json"
    ledger = {
        "schema_version": "1.1",
        "ledger_id": f"CHLEDGER-{chapter}",
        "chapter": chapter,
        "formal_path": formal_ref,
        "formal_utf8_sha256": formal_sha,
        "facts": [],
        "open_debts": list(contract.get("inherited_open_debts") or []),
        "semantic_fact_delta_mode": "NO_MACHINE_SEMANTIC_INFERENCE",
        "semantic_review_ref": str(bundle.get("review_receipt_ref") or ""),
        "status": "COMMITTED",
        "note": "Promotion automation records structural commit truth only and does not fabricate semantic facts.",
    }
    _write_json(project_root / ledger_ref, ledger)

    stage_ref = str(contract.get("story_stage_ref") or "")
    transaction = {
        "schema_version": "3.1",
        "commit_id": f"COMMIT_{chapter}_R1",
        "chapter": chapter,
        "formal_version": f"{chapter}-R1",
        "ledger_id": f"CHLEDGER-{chapter}",
        "status": "COMMITTED",
        "formal_written": True,
        "state_applied": True,
        "route_updated": True,
        "qa_result": "PASS",
        "formal_path": formal_ref,
        "formal_utf8_sha256": formal_sha,
        "state_before_ref": before_ref,
        "state_before_sha256": _sha256(before_path),
        "state_after_ref": after_ref,
        "state_after_sha256": _sha256(after_path),
        "authorization_ref": f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json",
        "evidence_bundle_ref": f"evidence/{chapter}/CHAPTER_EVIDENCE_BUNDLE.json",
        "project_state_ref": "工程元数据/PROJECT_STATE.json",
        "workflow_version": runtime_version,
        "ruleset_id": runtime_ruleset_id,
        "due_cycle_reviews": _due_reviews(project_root, number=number, stage_ref=stage_ref),
        "automation_note": "Generated only after candidate, semantic, quality-extension and promotion gates passed.",
    }
    _write_json(project_root / "提交事务" / f"COMMIT_{chapter}_R1.json", transaction)


def _select_exact_range_review(project_root: Path, formal_until: int, suffix: str, fallback: str | None) -> str | None:
    exact = project_root / "audits" / f"CH001_CH{formal_until:03d}_{suffix}.json"
    if _review_passes(exact):
        return exact.relative_to(project_root).as_posix()
    return fallback


def _rebuild_index_and_continuity(project_root: Path, state: dict[str, Any]) -> None:
    formal_until = int(state.get("formal_until", 0) or 0)
    index_path = project_root / "工程元数据/EVIDENCE_INDEX.json"
    old_index = _read_json(index_path) if index_path.is_file() else {}
    entries: list[dict[str, Any]] = []
    for number in range(1, formal_until + 1):
        chapter = f"CH{number:03d}"
        prose_matches = sorted((project_root / "正文").glob(f"{chapter}_*.md"))
        if len(prose_matches) != 1:
            raise PromotionFinalizeError(f"PROMOTION_FORMAL_RANGE_INVALID:{chapter}:{len(prose_matches)}")
        prose = prose_matches[0]
        bundle = project_root / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
        contract = project_root / "章节合同" / f"{chapter}_CONTRACT.json"
        authorization = project_root / "章节授权" / f"{chapter}_PREWRITE_AUTHORIZATION.json"
        for required in (bundle, contract, authorization):
            if not required.is_file():
                raise PromotionFinalizeError(f"PROMOTION_INDEX_INPUT_MISSING:{required.relative_to(project_root)}")
        entries.append({
            "chapter": chapter,
            "formal_path": prose.relative_to(project_root).as_posix(),
            "formal_utf8_sha256": _sha256(prose),
            "contract_ref": contract.relative_to(project_root).as_posix(),
            "authorization_ref": authorization.relative_to(project_root).as_posix(),
            "bundle_ref": bundle.relative_to(project_root).as_posix(),
            "bundle_sha256": _sha256(bundle),
            "result": "PASS",
        })

    source_ref = _select_exact_range_review(
        project_root,
        formal_until,
        "SOURCE_REVIEW",
        str(old_index.get("latest_source_review_ref") or "") or None,
    )
    if not source_ref or not (project_root / source_ref).is_file():
        raise PromotionFinalizeError("PROMOTION_SOURCE_REVIEW_REF_MISSING")
    index = {
        "schema_version": "1.0",
        "index_model": "ONE_BUNDLE_PER_CHAPTER",
        "project_id": state["project_id"],
        "workflow_version": state.get("workflow_version"),
        "formal_until": formal_until,
        "chapters": entries,
        "latest_source_review_ref": source_ref,
        "status": "CURRENT",
    }
    _write_json(index_path, index)

    continuity_path = project_root / "工程元数据/CONTINUITY_STATE.json"
    continuity = _read_json(continuity_path)
    content_ref = _select_exact_range_review(
        project_root,
        formal_until,
        "CONTENT_REVIEW",
        str(continuity.get("last_full_range_review_ref") or "") or None,
    )
    if not content_ref or not (project_root / content_ref).is_file():
        raise PromotionFinalizeError("PROMOTION_CONTENT_REVIEW_REF_MISSING")

    content_review = _read_json(project_root / content_ref)
    if isinstance(content_review.get("open_facts"), list):
        continuity["open_facts"] = content_review["open_facts"]
    if isinstance(content_review.get("open_debts"), list):
        continuity["open_debts"] = content_review["open_debts"]
    continuity["formal_until"] = formal_until
    continuity["current_volume"] = state.get("current_volume_id")
    continuity["current_story_stage"] = state.get("current_story_stage_id")
    continuity["last_full_range_review_ref"] = content_ref

    latest_chapter = f"CH{formal_until:03d}"
    latest_transaction = project_root / "提交事务" / f"COMMIT_{latest_chapter}_R1.json"
    latest_ledger = project_root / "章节事实账本" / f"{latest_chapter}.json"
    if not latest_transaction.is_file() or not latest_ledger.is_file():
        raise PromotionFinalizeError(f"PROMOTION_LATEST_TRANSACTION_OR_LEDGER_MISSING:{latest_chapter}")

    blob_set = [
        {
            "chapter": row["chapter"],
            "formal_utf8_sha256": row["formal_utf8_sha256"],
            "bundle_sha256": row["bundle_sha256"],
        }
        for row in entries
    ]
    inputs = {
        "evidence_index_sha256": _sha256(index_path),
        "formal_blob_set_sha256": canonical_sha256(blob_set),
        "content_review_sha256": _sha256(project_root / content_ref),
        "source_review_sha256": _sha256(project_root / source_ref),
        "latest_transaction_sha256": _sha256(latest_transaction),
        "latest_ledger_sha256": _sha256(latest_ledger),
    }
    continuity["continuity_inputs"] = inputs
    continuity["ready_root"] = canonical_sha256(inputs)
    _write_json(continuity_path, continuity)


def _refresh_status_card(project_root: Path, state: dict[str, Any]) -> None:
    path = project_root / "状态卡/PROJECT_STATUS_CARD.json"
    if not path.is_file():
        return
    card = _read_json(path)
    card["phase"] = state.get("phase")
    card["next_chapter"] = state.get("next_chapter")
    card["next_action"] = state.get("next_action")
    card["plain_status"] = (
        f"CH001-{state.get('last_formal_chapter')}已正式完成并通过当前证据链；"
        f"下一章为{state.get('next_chapter')}，当前故事阶段为{state.get('current_story_stage_id')}。"
    )
    card["updated_at"] = _now()
    _write_json(path, card)


def _run(command: list[str], *, cwd: Path) -> None:
    completed = subprocess.run(command, cwd=cwd, text=True)
    if completed.returncode != 0:
        raise PromotionFinalizeError(f"PROMOTION_POST_VALIDATION_FAILED:{completed.returncode}:{' '.join(command)}")


def _generate_integrity(repo_root: Path, project_root: Path) -> None:
    project_rel = project_root.relative_to(repo_root).as_posix()
    _run([
        sys.executable,
        str(repo_root / "scripts/novel_quality_runtime/validate_any_project_integrity.py"),
        str(repo_root),
        project_rel,
        "--write-manifest",
    ], cwd=repo_root)


def finalize_promoted_project(
    *,
    repo_root: Path,
    project_root: Path,
    manifest: dict[str, Any],
    project_state_path: Path,
    status_payload: dict[str, Any],
) -> list[str]:
    runtime_version, runtime_ruleset_id = _runtime_authority(repo_root)
    after = int(status_payload["formal_until_after"])
    rows = list(status_payload.get("chapter_results") or [])
    if not rows:
        raise PromotionFinalizeError("PROMOTION_FINALIZER_ROWS_MISSING")

    state = _read_json(project_state_path)
    if int(state.get("formal_until", 0) or 0) != after:
        raise PromotionFinalizeError("PROMOTION_FINALIZER_STATE_NOT_ADVANCED")

    for row in rows:
        _upgrade_bundle(project_root=project_root, chapter=str(row["chapter"]), runtime_ruleset_id=runtime_ruleset_id)

    base_state = dict(state)
    per_chapter_states: dict[str, dict[str, Any]] = {}
    for row in rows:
        chapter = str(row["chapter"])
        number = int(chapter[2:])
        per_chapter_states[chapter] = _state_after_chapter(project_root, base_state, number)

    final_state = per_chapter_states[str(rows[-1]["chapter"])]
    final_state["branch"] = manifest["production_branch"]
    final_state["last_automation_fingerprint"] = status_payload.get("fingerprint")
    final_state["last_automation_range"] = status_payload.get("processed_range")
    quality = status_payload.get("quality_extension_results") or {}
    final_state["last_quality_extension_range"] = quality.get("range")
    final_state["last_quality_extension_version"] = quality.get("quality_extension_version")
    final_state["machine_validation_claimed"] = True
    final_state["machine_validation_note"] = (
        "Formal promotion, state cursors, due-review bindings, evidence index, continuity and numeric integrity were finalized in one remote-commit transaction."
    )

    for row in rows:
        chapter = str(row["chapter"])
        _write_ledger_and_transaction(
            project_root=project_root,
            chapter=chapter,
            runtime_version=runtime_version,
            runtime_ruleset_id=runtime_ruleset_id,
            after_state=per_chapter_states[chapter],
        )

    final_chapter = str(rows[-1]["chapter"])
    final_state["previous_transaction_ref"] = f"提交事务/COMMIT_{final_chapter}_R1.json"
    _write_json(project_state_path, final_state)
    _rebuild_index_and_continuity(project_root, final_state)
    _refresh_status_card(project_root, final_state)
    _generate_integrity(repo_root, project_root)

    for script in [
        "scripts/novel_quality_runtime/validate_project_state.py",
        "scripts/novel_quality_runtime/validate_chapter_pipeline.py",
        "scripts/novel_quality_runtime/validate_workflow.py",
    ]:
        _run([sys.executable, str(repo_root / script), str(repo_root)], cwd=repo_root)

    return [
        project_state_path.relative_to(project_root).as_posix(),
        "工程元数据/EVIDENCE_INDEX.json",
        "工程元数据/CONTINUITY_STATE.json",
        "audits/EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY.json",
        "状态卡/PROJECT_STATUS_CARD.json",
    ]


def repair_existing_promoted_range(
    *,
    repo_root: Path,
    project_root: Path,
    manifest: dict[str, Any],
    project_state_path: Path,
    first: int,
    last: int,
) -> None:
    """Deterministic recovery for a previously half-finalized promotion.

    No prose is changed. Existing formal/evidence SHA bindings are verified before
    structural artifacts are generated.
    """
    runtime_version, runtime_ruleset_id = _runtime_authority(repo_root)
    state = _read_json(project_state_path)
    state["formal_until"] = last
    state["draft_until"] = max(int(state.get("draft_until", 0) or 0), last)
    base_state = dict(state)
    for number in range(first, last + 1):
        chapter = f"CH{number:03d}"
        _upgrade_bundle(project_root=project_root, chapter=chapter, runtime_ruleset_id=runtime_ruleset_id)
        after_state = _state_after_chapter(project_root, base_state, number)
        _write_ledger_and_transaction(
            project_root=project_root,
            chapter=chapter,
            runtime_version=runtime_version,
            runtime_ruleset_id=runtime_ruleset_id,
            after_state=after_state,
        )
        if number == last:
            state = after_state

    state["previous_transaction_ref"] = f"提交事务/COMMIT_CH{last:03d}_R1.json"
    state["machine_validation_claimed"] = True
    state["machine_validation_note"] = "Recovered deterministic structural artifacts for an already-promoted formal range; no prose changed."
    _write_json(project_state_path, state)
    _rebuild_index_and_continuity(project_root, state)
    _refresh_status_card(project_root, state)
    _generate_integrity(repo_root, project_root)
