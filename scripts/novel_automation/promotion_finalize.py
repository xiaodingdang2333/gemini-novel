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

from scripts.novel_automation.semantic_evidence import validate_fact_delta
from scripts.novel_quality_runtime.review_evidence import (
    ReviewEvidenceError,
    exact_review_binding,
    find_due_review,
    parse_range,
    validate_range_review,
)
from scripts.novel_quality_runtime.workflow_common import canonical_sha256, compute_metrics
from scripts.novel_automation.workflow_400_cycle import merge_working_memory, LONG_TERM_MEMORY_REF, BATCH_WORKING_MEMORY_REF, is_four_zero, effective_workflow_version as project_effective_workflow_version


class PromotionFinalizeError(RuntimeError):
    pass


def _read_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(payload, dict):
        raise PromotionFinalizeError(f"PROMOTION_JSON_OBJECT_REQUIRED:{path}")
    return payload


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def rollback_project_on_error(project_root: Path) -> Iterator[None]:
    """Restore the exact project tree when any promotion-finalization step fails."""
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


def _terminal_volume_transition(
    project_root: Path,
    state: dict[str, Any],
    number: int,
) -> dict[str, str] | None:
    current_ref = str(state.get("current_volume_ref") or "")
    if not current_ref:
        raise PromotionFinalizeError("PROMOTION_CURRENT_VOLUME_REF_MISSING")
    pointer_path = project_root / current_ref
    if not pointer_path.is_file():
        raise PromotionFinalizeError(f"PROMOTION_CURRENT_VOLUME_POINTER_MISSING:{current_ref}")
    pointer = _read_json(pointer_path)
    current_volume = pointer.get("current_volume") or {}
    if current_volume.get("volume_id") != state.get("current_volume_id"):
        raise PromotionFinalizeError("PROMOTION_CURRENT_VOLUME_ID_MISMATCH")
    if current_volume.get("terminal_volume") is not True:
        return None
    try:
        volume_to = int(current_volume.get("chapter_to", 0) or 0)
    except (TypeError, ValueError):
        volume_to = 0
    if not volume_to or number != volume_to:
        return None
    if pointer.get("next_volume") is not None:
        raise PromotionFinalizeError("PROMOTION_TERMINAL_VOLUME_HAS_NEXT_VOLUME")
    if list(pointer.get("future_volumes") or []):
        raise PromotionFinalizeError("PROMOTION_TERMINAL_VOLUME_HAS_FUTURE_VOLUMES")
    return {
        "volume_id": str(current_volume.get("volume_id") or ""),
        "trigger_chapter": f"CH{number:03d}",
        "next_chapter": f"CH{number + 1:03d}",
    }


def _volume_rollover_transition(
    project_root: Path,
    state: dict[str, Any],
    number: int,
) -> dict[str, str] | None:
    current_ref = str(state.get("current_volume_ref") or "")
    if not current_ref:
        raise PromotionFinalizeError("PROMOTION_CURRENT_VOLUME_REF_MISSING")
    pointer_path = project_root / current_ref
    if not pointer_path.is_file():
        raise PromotionFinalizeError(f"PROMOTION_CURRENT_VOLUME_POINTER_MISSING:{current_ref}")
    pointer = _read_json(pointer_path)
    current_volume = pointer.get("current_volume") or {}
    if current_volume.get("volume_id") != state.get("current_volume_id"):
        raise PromotionFinalizeError("PROMOTION_CURRENT_VOLUME_ID_MISMATCH")
    # For rolling-detail projects, chapter_to is only the current planning horizon,
    # not an actual volume boundary. Reaching it must continue inside the same
    # volume and resolve the next story stage instead of demanding next_volume.
    range_semantics = str(current_volume.get("chapter_range_semantics") or "")
    if range_semantics in {
        "ROLLING_DETAIL_HORIZON_NOT_VOLUME_LENGTH_QUOTA",
        "ROLLING_DETAIL_HORIZON_ONLY",
    }:
        return None
    try:
        volume_to = int(current_volume.get("chapter_to", 0) or 0)
    except (TypeError, ValueError):
        volume_to = 0
    if not volume_to or number != volume_to:
        return None

    next_volume = pointer.get("next_volume")
    if not isinstance(next_volume, dict):
        raise PromotionFinalizeError(f"PROMOTION_NEXT_VOLUME_POINTER_MISSING:CH{number + 1:03d}")
    next_volume_id = str(next_volume.get("volume_id") or "")
    next_plan_ref = str(next_volume.get("plan_ref") or "")
    try:
        next_volume_from = int(next_volume.get("chapter_from", 0) or 0)
    except (TypeError, ValueError):
        next_volume_from = 0
    if not next_volume_id or not next_plan_ref or next_volume_from != number + 1:
        raise PromotionFinalizeError(
            f"PROMOTION_NEXT_VOLUME_POINTER_INVALID:CH{number + 1:03d}:{next_volume_id}:{next_volume_from}"
        )
    if not (project_root / next_plan_ref).is_file():
        raise PromotionFinalizeError(f"PROMOTION_NEXT_VOLUME_PLAN_MISSING:{next_plan_ref}")
    return {
        "from_volume_id": str(current_volume.get("volume_id") or ""),
        "to_volume_id": next_volume_id,
        "next_volume_plan_ref": next_plan_ref,
        "trigger_chapter": f"CH{number:03d}",
        "next_chapter": f"CH{number + 1:03d}",
    }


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

    terminal = _terminal_volume_transition(project_root, state, number)
    if terminal is not None:
        state["phase"] = str(state.get("phase") or "P7_CHAPTER_PRODUCTION")
        state["chapter_production_authorized"] = False
        state["book_complete"] = True
        state["terminal_volume_id"] = terminal["volume_id"]
        state["terminal_chapter"] = terminal["trigger_chapter"]
        state["terminal_completion"] = terminal
        state["next_action"] = "BOOK_COMPLETE_NO_FURTHER_CHAPTERS"
        state.pop("rolling_detail_transition", None)
    else:
        rollover = _volume_rollover_transition(project_root, state, number)
        if rollover is not None:
            state["phase"] = "P8_ROLLING_DETAIL"
            state["chapter_production_authorized"] = False
            state["rolling_detail_transition"] = rollover
            state["next_action"] = f"DETAIL_{rollover['to_volume_id']}_FOR_CH{number + 1:03d}"
        else:
            stage_id, stage_ref = _story_stage_for_next(project_root, state, number + 1)
            state["current_story_stage_id"] = stage_id
            state["current_story_stage_ref"] = stage_ref
            state["next_action"] = f"BUILD_CH{number + 1:03d}_TASK_FROM_CURRENT_STORY_STAGE"
    workflow = str(state.get("workflow_migration_version") or state.get("workflow_version") or "")
    if workflow in {"4.0.0", "4.1.0", "4.2.0"}:
        for key in ("current_candidate_chapter", "current_candidate_title", "current_candidate_ref"):
            state.pop(key, None)
        state["promotion_allowed"] = False

        if state.get("book_complete") is True:
            state["status"] = f"FORMAL_PROMOTION_COMPLETED_THROUGH_CH{number:03d}_BOOK_COMPLETE"
            state["status_中文"] = f"已正式晋升至 CH{number:03d}，全书已完成。"
        elif state.get("phase") == "P8_ROLLING_DETAIL":
            state["status"] = f"FORMAL_PROMOTION_COMPLETED_THROUGH_CH{number:03d}_ROLLING_DETAIL_REQUIRED"
            state["status_中文"] = (
                f"已正式晋升至 CH{number:03d}；下一章为 CH{number + 1:03d}，"
                "需先完成下一卷滚动细化。"
            )
        else:
            state["status"] = f"FORMAL_PROMOTION_COMPLETED_THROUGH_CH{number:03d}_READY_FOR_CH{number + 1:03d}"
            if number % 10 == 0:
                start = number - 9
                state["status_中文"] = (
                    f"CH{start:03d}–CH{number:03d} 已完成十章强审并正式晋升，"
                    f"准备 CH{number + 1:03d}。"
                )
            else:
                state["status_中文"] = (
                    f"已正式晋升至 CH{number:03d}，准备 CH{number + 1:03d}。"
                )

        if number % 10 == 0:
            start = number - 9
            state["codex_review_status"] = (
                f"PASSED_CH{start:03d}_CH{number:03d}_NEXT_DUE_CH{number + 10:03d}"
            )

    state["updated_at"] = _now()
    return state


def _materialize_four_zero_canonical_artifacts(*, project_root: Path, row: dict[str, Any]) -> None:
    """Bridge validated 4.0 candidate artifacts into the canonical formal evidence layout.

    Chapter production validates the current human-facing task/write-authorization
    artifacts under 章节任务 and 写作授权. Formal evidence remains normalized to
    the long-lived 章节合同 and 章节授权 paths consumed by the evidence index and
    integrity validators. The bridge is deterministic: contract bytes/content must
    match, and the authorization changes only its equivalent contract reference.
    """
    chapter = str(row.get("chapter") or "")
    if not chapter.startswith("CH"):
        raise PromotionFinalizeError(f"PROMOTION_CANONICAL_CHAPTER_INVALID:{chapter}")

    source_contract_ref = str(row.get("task_path") or "")
    source_authorization_ref = str(row.get("authorization_path") or "")
    source_contract = project_root / source_contract_ref
    source_authorization = project_root / source_authorization_ref
    if not source_contract_ref or not source_contract.is_file():
        raise PromotionFinalizeError(f"PROMOTION_CANONICAL_SOURCE_CONTRACT_MISSING:{chapter}:{source_contract_ref}")
    if not source_authorization_ref or not source_authorization.is_file():
        raise PromotionFinalizeError(f"PROMOTION_CANONICAL_SOURCE_AUTHORIZATION_MISSING:{chapter}:{source_authorization_ref}")

    contract_payload = _read_json(source_contract)
    authorization_payload = _read_json(source_authorization)
    target_contract_ref = f"章节合同/{chapter}_CONTRACT.json"
    target_authorization_ref = f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json"
    target_contract = project_root / target_contract_ref
    target_authorization = project_root / target_authorization_ref

    if target_contract.is_file():
        if _read_json(target_contract) != contract_payload:
            raise PromotionFinalizeError(f"PROMOTION_CANONICAL_CONTRACT_MISMATCH:{chapter}")
    else:
        target_contract.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_contract, target_contract)

    expected_source_refs = {source_contract_ref, target_contract_ref}
    if authorization_payload.get("immutable_contract_ref") not in expected_source_refs:
        raise PromotionFinalizeError(f"PROMOTION_CANONICAL_AUTHORIZATION_CONTRACT_REF_INVALID:{chapter}")
    if authorization_payload.get("authorized_contract_sha256") != contract_payload.get("contract_content_sha256"):
        raise PromotionFinalizeError(f"PROMOTION_CANONICAL_AUTHORIZATION_CONTRACT_SHA_MISMATCH:{chapter}")
    canonical_authorization = dict(authorization_payload)
    canonical_authorization["immutable_contract_ref"] = target_contract_ref
    if target_authorization.is_file():
        if _read_json(target_authorization) != canonical_authorization:
            raise PromotionFinalizeError(f"PROMOTION_CANONICAL_AUTHORIZATION_MISMATCH:{chapter}")
    else:
        _write_json(target_authorization, canonical_authorization)

    bundle_path = project_root / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
    bundle = _read_json(bundle_path)
    if bundle.get("contract_ref") not in expected_source_refs:
        raise PromotionFinalizeError(f"PROMOTION_CANONICAL_BUNDLE_CONTRACT_REF_INVALID:{chapter}")
    if bundle.get("authorization_ref") not in {source_authorization_ref, target_authorization_ref}:
        raise PromotionFinalizeError(f"PROMOTION_CANONICAL_BUNDLE_AUTHORIZATION_REF_INVALID:{chapter}")
    bundle["contract_ref"] = target_contract_ref
    bundle["authorization_ref"] = target_authorization_ref
    _write_json(bundle_path, bundle)


def _finalize_bundle(*, project_root: Path, chapter: str, runtime_ruleset_id: str) -> None:
    path = project_root / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
    bundle = _read_json(path)
    if bundle.get("schema_version") != "3.1":
        raise PromotionFinalizeError(f"PROMOTION_NEW_BUNDLE_SCHEMA_REQUIRED:{chapter}:{bundle.get('schema_version')}")
    formal_ref = str(bundle.get("formal_ref") or "")
    formal_path = project_root / formal_ref
    if not formal_ref or not formal_path.is_file():
        raise PromotionFinalizeError(f"PROMOTION_FORMAL_MISSING_FOR_BUNDLE:{chapter}")
    formal_sha = _sha256(formal_path)
    if bundle.get("formal_utf8_sha256") != formal_sha:
        raise PromotionFinalizeError(f"PROMOTION_BUNDLE_FORMAL_SHA_MISMATCH:{chapter}")

    contract_ref = str(bundle.get("contract_ref") or "")
    contract_path = project_root / contract_ref
    if not contract_ref or not contract_path.is_file():
        raise PromotionFinalizeError(f"PROMOTION_CONTRACT_REF_INVALID:{chapter}")
    contract = _read_json(contract_path)
    if bundle.get("contract_content_sha256") != contract.get("contract_content_sha256"):
        raise PromotionFinalizeError(f"PROMOTION_CONTRACT_SHA_BINDING_INVALID:{chapter}")

    semantic = bundle.get("semantic_review")
    if not isinstance(semantic, dict) or semantic.get("result") != "PASS":
        raise PromotionFinalizeError(f"PROMOTION_SEMANTIC_BINDING_MISSING:{chapter}")
    review_ref = str(semantic.get("ref") or "")
    review_path = project_root / review_ref
    if not review_ref or not review_path.is_file() or _sha256(review_path) != semantic.get("sha256"):
        raise PromotionFinalizeError(f"PROMOTION_SEMANTIC_RECEIPT_SHA_MISMATCH:{chapter}")
    if semantic.get("draft_sha256") != formal_sha:
        raise PromotionFinalizeError(f"PROMOTION_SEMANTIC_DRAFT_SHA_MISMATCH:{chapter}")

    quality = bundle.get("quality_extension")
    if not isinstance(quality, dict) or quality.get("result") != "PASS":
        raise PromotionFinalizeError(f"PROMOTION_QUALITY_BINDING_MISSING:{chapter}")
    quality_ref = str(quality.get("ref") or "")
    quality_path = project_root / quality_ref
    if not quality_ref or not quality_path.is_file() or _sha256(quality_path) != quality.get("sha256"):
        raise PromotionFinalizeError(f"PROMOTION_QUALITY_RECEIPT_SHA_MISMATCH:{chapter}")

    numeric = bundle.get("numeric")
    if not isinstance(numeric, dict):
        raise PromotionFinalizeError(f"PROMOTION_NUMERIC_BINDING_MISSING:{chapter}")
    length_contract = numeric.get("length_contract")
    if not isinstance(length_contract, dict):
        raise PromotionFinalizeError(f"PROMOTION_LENGTH_CONTRACT_MISSING:{chapter}")
    numeric["metrics"] = compute_metrics(formal_path)
    bundle["numeric"] = numeric
    bundle["ruleset_id"] = runtime_ruleset_id
    _write_json(path, bundle)


def _review_fact_delta(project_root: Path, bundle: dict[str, Any], chapter: str) -> tuple[dict[str, list[str]], str, str]:
    semantic = bundle.get("semantic_review") or {}
    ref = str(semantic.get("ref") or "")
    path = project_root / ref
    if not ref or not path.is_file():
        raise PromotionFinalizeError(f"PROMOTION_SEMANTIC_RECEIPT_MISSING:{chapter}")
    sha = _sha256(path)
    if semantic.get("sha256") != sha:
        raise PromotionFinalizeError(f"PROMOTION_SEMANTIC_RECEIPT_SHA_MISMATCH:{chapter}")
    payload = _read_json(path)
    delta = payload.get("fact_delta")
    errors = validate_fact_delta(delta)
    if errors:
        raise PromotionFinalizeError(f"PROMOTION_FACT_DELTA_INVALID:{chapter}:{','.join(errors)}")
    return dict(delta), ref, sha


def _stage_volume_end(project_root: Path, stage_ref: str) -> int:
    stage = _read_json(project_root / stage_ref)
    volume_id = str(stage.get("volume_id") or "")
    endings: list[int] = []
    for path in (project_root / "L2_故事阶段").glob(f"{volume_id}_STAGE*.json"):
        item = _read_json(path)
        endings.append(int((item.get("chapter_range") or {}).get("to", 0) or 0))
    return max(endings) if endings else 0


def _due_reviews(project_root: Path, *, project_id: str, number: int, stage_ref: str, four_zero_project: bool) -> dict[str, dict[str, Any]]:
    if four_zero_project:
        return {}
    expected: list[str] = []
    if number % 5 == 0:
        expected.append("SMALL_REVIEW")
    if number == _stage_volume_end(project_root, stage_ref):
        expected.append("VOLUME_DEEP_REVIEW")
    if number % 100 == 0:
        expected.append("GLOBAL_REVIEW")
    stage = _read_json(project_root / stage_ref)
    result: dict[str, dict[str, Any]] = {}
    for name in expected:
        try:
            path, payload = find_due_review(
                project=project_root,
                project_id=project_id,
                number=number,
                stage=stage,
                review_name=name,
            )
        except ReviewEvidenceError as exc:
            raise PromotionFinalizeError(str(exc)) from exc
        result[name] = exact_review_binding(project_root, path, payload)
    return result


def _open_debts_after(contract: dict[str, Any], delta: dict[str, list[str]]) -> list[str]:
    current = [str(item) for item in (contract.get("inherited_open_debts") or [])]
    resolved = set(delta["debts_resolved"])
    result = [item for item in current if item not in resolved]
    for item in delta["debts_opened"]:
        if item not in result:
            result.append(item)
    return result


def _write_ledger_and_transaction(
    *,
    project_root: Path,
    chapter: str,
    workflow_version: str,
    effective_ruleset_id: str,
    four_zero_project: bool,
    after_state: dict[str, Any],
) -> None:
    number = int(chapter[2:])
    bundle_path = project_root / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
    bundle = _read_json(bundle_path)
    formal_ref = str(bundle["formal_ref"])
    formal_path = project_root / formal_ref
    formal_sha = _sha256(formal_path)
    contract_path = project_root / str(bundle["contract_ref"])
    contract = _read_json(contract_path)
    authorization_path = project_root / str(bundle["authorization_ref"])
    authorization = _read_json(authorization_path)
    delta, review_ref, review_sha = _review_fact_delta(project_root, bundle, chapter)

    before_ref = str(authorization.get("authorized_state_ref") or "")
    before_path = project_root / before_ref
    if not before_ref or not before_path.is_file():
        raise PromotionFinalizeError(f"PROMOTION_AUTHORIZED_STATE_MISSING:{chapter}:{before_ref}")

    after_ref = f"状态快照/{chapter}_AFTER.json"
    after_path = project_root / after_ref
    _write_json(after_path, after_state)

    ledger_ref = f"章节事实账本/{chapter}.json"
    ledger_path = project_root / ledger_ref
    ledger = {
        "schema_version": "1.2",
        "ledger_id": f"CHLEDGER-{chapter}",
        "chapter": chapter,
        "formal_path": formal_ref,
        "formal_utf8_sha256": formal_sha,
        "fact_delta": delta,
        "open_debts": _open_debts_after(contract, delta),
        "semantic_review_ref": review_ref,
        "semantic_review_sha256": review_sha,
        "semantic_fact_delta_mode": "WEB_REVIEW_SOURCE_OF_TRUTH_MACHINE_BOUND_ONLY",
        "status": "COMMITTED",
    }
    _write_json(ledger_path, ledger)

    stage_ref = str(contract.get("story_stage_ref") or "")
    due = _due_reviews(
        project_root,
        project_id=str(bundle.get("project_id") or ""),
        number=number,
        stage_ref=stage_ref,
        four_zero_project=four_zero_project,
    )
    transaction = {
        "schema_version": "3.2",
        "commit_id": f"COMMIT_{chapter}_R1",
        "chapter": chapter,
        "formal_version": f"{chapter}-R1",
        "status": "COMMITTED",
        "formal_path": formal_ref,
        "formal_utf8_sha256": formal_sha,
        "state_before_ref": before_ref,
        "state_before_sha256": _sha256(before_path),
        "state_after_ref": after_ref,
        "state_after_sha256": _sha256(after_path),
        "authorization_ref": authorization_path.relative_to(project_root).as_posix(),
        "authorization_sha256": _sha256(authorization_path),
        "evidence_bundle_ref": bundle_path.relative_to(project_root).as_posix(),
        "evidence_bundle_sha256": _sha256(bundle_path),
        "ledger_ref": ledger_ref,
        "ledger_sha256": _sha256(ledger_path),
        "project_state_ref": "工程元数据/PROJECT_STATE.json",
        "workflow_version": workflow_version,
        "ruleset_id": effective_ruleset_id,
        "due_cycle_reviews": due,
    }
    _write_json(project_root / "提交事务" / f"COMMIT_{chapter}_R1.json", transaction)


def _select_full_review(
    *,
    project_root: Path,
    project_id: str,
    formal_until: int,
    kind: str,
    existing_ref: str | None,
) -> tuple[str, int, str]:
    if kind == "CONTENT":
        suffix = "CONTENT_REVIEW"
        review_type = "FULL_RANGE_CONTENT_CONTINUITY_REVIEW"
    elif kind == "SOURCE":
        suffix = "SOURCE_REVIEW"
        review_type = "FULL_RANGE_SOURCE_CONTAMINATION_REVIEW"
    else:
        raise PromotionFinalizeError(f"PROMOTION_FULL_REVIEW_KIND_INVALID:{kind}")
    exact = project_root / "audits" / f"CH001_CH{formal_until:03d}_{suffix}.json"
    path = exact if exact.is_file() else (project_root / existing_ref if existing_ref else exact)
    try:
        payload = validate_range_review(
            project=project_root,
            path=path,
            project_id=project_id,
            expected_type=review_type,
            expected_start=1,
            formal_until=formal_until,
        )
        _, review_until = parse_range(payload["chapter_range"])
    except ReviewEvidenceError as exc:
        raise PromotionFinalizeError(f"PROMOTION_{kind}_REVIEW_INVALID:{exc}") from exc
    return path.relative_to(project_root).as_posix(), review_until, _sha256(path)


def _rebuild_index_and_continuity(project_root: Path, state: dict[str, Any], *, four_zero_project: bool) -> None:
    formal_until = int(state.get("formal_until", 0) or 0)
    project_id = str(state.get("project_id") or "")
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

    if four_zero_project:
        source_ref, source_until, source_sha = None, formal_until, None
    else:
        source_ref, source_until, source_sha = _select_full_review(
            project_root=project_root,
            project_id=project_id,
            formal_until=formal_until,
            kind="SOURCE",
            existing_ref=str(old_index.get("latest_source_review_ref") or "") or None,
        )
    index = {
        "schema_version": "1.1",
        "index_model": "ONE_BUNDLE_PER_CHAPTER",
        "project_id": project_id,
        "workflow_version": str(state.get("workflow_migration_version") or state.get("workflow_version") or "") if four_zero_project else state.get("workflow_version"),
        "formal_until": formal_until,
        "chapters": entries,
        "latest_source_review_ref": source_ref,
        "latest_source_review_until": source_until,
        "source_review_model": "TEN_CHAPTER_CODEX_REVIEW" if four_zero_project else "FULL_RANGE_SOURCE_REVIEW",
        "status": "CURRENT",
    }
    _write_json(index_path, index)

    continuity_path = project_root / "工程元数据/CONTINUITY_STATE.json"
    continuity = _read_json(continuity_path) if continuity_path.is_file() else {}
    if four_zero_project:
        content_ref, content_until, content_sha = None, formal_until, None
        content_review = {}
    else:
        content_ref, content_until, content_sha = _select_full_review(
            project_root=project_root,
            project_id=project_id,
            formal_until=formal_until,
            kind="CONTENT",
            existing_ref=str(continuity.get("last_full_range_review_ref") or "") or None,
        )
        content_review = _read_json(project_root / content_ref)
    continuity["schema_version"] = "1.1"
    continuity["formal_until"] = formal_until
    continuity["current_volume"] = state.get("current_volume_id")
    continuity["current_story_stage"] = state.get("current_story_stage_id")
    continuity["last_full_range_review_ref"] = content_ref
    continuity["last_full_range_review_until"] = content_until
    continuity["content_review_model"] = "LONG_TERM_MEMORY_PLUS_TEN_CHAPTER_CODEX_REVIEW" if four_zero_project else "FULL_RANGE_CONTENT_REVIEW"
    if isinstance(content_review.get("open_facts"), list):
        continuity["open_facts"] = content_review["open_facts"]
    if isinstance(content_review.get("open_debts"), list):
        continuity["open_debts"] = content_review["open_debts"]

    pending_ledger_refs = [
        f"章节事实账本/CH{number:03d}.json"
        for number in range(content_until + 1, formal_until + 1)
    ]
    for ref in pending_ledger_refs:
        if not (project_root / ref).is_file():
            raise PromotionFinalizeError(f"PROMOTION_PENDING_LEDGER_MISSING:{ref}")
    continuity["pending_fact_delta_refs"] = pending_ledger_refs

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
    pending_ledger_set = [
        {"ref": ref, "sha256": _sha256(project_root / ref)} for ref in pending_ledger_refs
    ]
    inputs = {
        "evidence_index_sha256": _sha256(index_path),
        "formal_blob_set_sha256": canonical_sha256(blob_set),
        "content_review_sha256": content_sha,
        "content_review_until": content_until,
        "source_review_sha256": source_sha,
        "source_review_until": source_until,
        "pending_fact_delta_set_sha256": canonical_sha256(pending_ledger_set),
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
    if state.get("book_complete") is True:
        card["plain_status"] = (
            f"CH001-{state.get('last_formal_chapter')}已正式完成并通过当前证据链；"
            "全书已在锁定终卷边界闭合，章节生产已停止。"
        )
    elif state.get("phase") == "P8_ROLLING_DETAIL":
        card["plain_status"] = (
            f"CH001-{state.get('last_formal_chapter')}已正式完成并通过当前证据链；"
            f"当前卷已闭合，下一章为{state.get('next_chapter')}，需先完成下一卷滚动细化。"
        )
    else:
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
    canonical_version, canonical_ruleset_id = _runtime_authority(repo_root)
    after = int(status_payload["formal_until_after"])
    rows = list(status_payload.get("chapter_results") or [])
    if not rows:
        raise PromotionFinalizeError("PROMOTION_FINALIZER_ROWS_MISSING")

    state = _read_json(project_state_path)
    four_zero_project = is_four_zero(manifest, state)
    if four_zero_project:
        if canonical_version not in {"4.0.0", "4.1.0", "4.2.0"}:
            raise PromotionFinalizeError("PROMOTION_FOUR_X_RUNTIME_NOT_CANONICAL")
        effective_workflow_version = project_effective_workflow_version(manifest, state)
        if effective_workflow_version == "4.1.0":
            effective_ruleset_id = canonical_ruleset_id
        else:
            effective_ruleset_id = str(state.get("ruleset_id") or manifest.get("effective_ruleset_id") or manifest.get("ruleset_id") or "")
            if not effective_ruleset_id:
                raise PromotionFinalizeError("PROMOTION_FOUR_ZERO_PROJECT_RULESET_MISSING")
    else:
        effective_workflow_version = str(state.get("workflow_version") or manifest.get("workflow_version") or "")
        effective_ruleset_id = str(state.get("ruleset_id") or manifest.get("effective_ruleset_id") or manifest.get("ruleset_id") or "")
        if not effective_workflow_version or not effective_ruleset_id:
            raise PromotionFinalizeError("PROMOTION_PROJECT_WORKFLOW_AUTHORITY_MISSING")
    if int(state.get("formal_until", 0) or 0) != after:
        raise PromotionFinalizeError("PROMOTION_FINALIZER_STATE_NOT_ADVANCED")

    for row in rows:
        if four_zero_project:
            _materialize_four_zero_canonical_artifacts(project_root=project_root, row=row)
        _finalize_bundle(
            project_root=project_root,
            chapter=str(row["chapter"]),
            runtime_ruleset_id=effective_ruleset_id,
        )

    rolling_state = dict(state)
    per_chapter_states: dict[str, dict[str, Any]] = {}
    for row in rows:
        chapter = str(row["chapter"])
        number = int(chapter[2:])
        after_state = _state_after_chapter(project_root, rolling_state, number)
        after_state["previous_transaction_ref"] = f"提交事务/COMMIT_{chapter}_R1.json"
        per_chapter_states[chapter] = after_state
        rolling_state = after_state

    final_state = per_chapter_states[str(rows[-1]["chapter"])]
    final_state["branch"] = manifest["production_branch"]
    final_state["last_automation_fingerprint"] = status_payload.get("fingerprint")
    final_state["last_automation_range"] = status_payload.get("processed_range")
    quality = status_payload.get("quality_extension_results") or {}
    final_state["last_quality_extension_range"] = quality.get("range")
    final_state["last_quality_extension_version"] = quality.get("quality_extension_version")
    final_state["machine_validation_claimed"] = True
    final_state["machine_validation_note"] = (
        "Promotion finalized from source receipts; no semantic PASS was synthesized by deterministic code."
    )

    for row in rows:
        chapter = str(row["chapter"])
        _write_ledger_and_transaction(
            project_root=project_root,
            chapter=chapter,
            workflow_version=effective_workflow_version,
            effective_ruleset_id=effective_ruleset_id,
            four_zero_project=four_zero_project,
            after_state=per_chapter_states[chapter],
        )

    if four_zero_project:
        long_path = project_root / LONG_TERM_MEMORY_REF
        working_path = project_root / BATCH_WORKING_MEMORY_REF
        if not long_path.is_file() or not working_path.is_file():
            raise PromotionFinalizeError("PROMOTION_FOUR_ZERO_MEMORY_INPUT_MISSING")
        long_term = _read_json(long_path)
        working = _read_json(working_path)
        merged = merge_working_memory(long_term, working, new_formal_until=after)
        _write_json(long_path, merged)
        _write_json(working_path, {
            "schema_version": "1.0",
            "project_id": str(final_state.get("project_id") or ""),
            "base_formal_until": after,
            "chapters": [],
            "status": "READY_FOR_NEXT_QUALITY_CYCLE",
        })
        final_state["long_term_memory_ref"] = LONG_TERM_MEMORY_REF
        final_state["batch_working_memory_ref"] = BATCH_WORKING_MEMORY_REF
        final_state["long_term_memory_formal_until"] = after
    _write_json(project_state_path, final_state)
    _rebuild_index_and_continuity(project_root, final_state, four_zero_project=four_zero_project)
    _refresh_status_card(project_root, final_state)
    _generate_integrity(repo_root, project_root)

    # One canonical aggregator only. It already invokes project-state, chapter-pipeline,
    # integrity-related structure and all current policy validators.
    _run([
        sys.executable,
        str(repo_root / "scripts/novel_quality_runtime/validate_workflow.py"),
        str(repo_root),
        "--project-path",
        project_root.relative_to(repo_root).as_posix(),
    ], cwd=repo_root)

    return [
        project_state_path.relative_to(project_root).as_posix(),
        "工程元数据/EVIDENCE_INDEX.json",
        "工程元数据/CONTINUITY_STATE.json",
        "audits/EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY.json",
        "状态卡/PROJECT_STATUS_CARD.json",
    ]
