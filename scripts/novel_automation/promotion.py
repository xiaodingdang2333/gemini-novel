from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

from .quality_extensions import validate_quality_extension_evidence


class PromotionError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _validate_batch_is_fully_passed(status_payload: dict[str, Any]) -> list[dict[str, Any]]:
    if status_payload.get("status") != "PASS":
        raise PromotionError("PROMOTION_REQUIRES_PASS_STATUS")
    if status_payload.get("batch_first_blocked_chapter") is not None:
        raise PromotionError("PROMOTION_BATCH_CONTAINS_BLOCKED_CHAPTER")
    if status_payload.get("batch_blocking_reasons") not in (None, [], ()):
        raise PromotionError("PROMOTION_BATCH_HAS_BLOCKING_REASONS")
    rows = status_payload.get("chapter_results")
    validation_rows = status_payload.get("validation_results")
    if not isinstance(rows, list) or not rows:
        raise PromotionError("PROMOTION_RESULTS_MISSING")
    if not isinstance(validation_rows, list) or len(validation_rows) != len(rows):
        raise PromotionError("PROMOTION_REQUIRES_FULL_BATCH_VALIDATION")
    if validation_rows != rows:
        raise PromotionError("PROMOTION_PARTIAL_PASS_PREFIX_FORBIDDEN")
    if not isinstance(status_payload.get("fingerprint"), str) or not status_payload["fingerprint"]:
        raise PromotionError("PROMOTION_VALIDATION_FINGERPRINT_MISSING")
    for row in rows:
        chapter = str(row.get("chapter"))
        if row.get("result") != "PASS":
            raise PromotionError(f"PROMOTION_CHAPTER_RESULT_NOT_PASS:{chapter}")
        if row.get("reasons") not in (None, [], ()):
            raise PromotionError(f"PROMOTION_CHAPTER_HAS_REASONS:{chapter}")
        semantic = row.get("semantic_review")
        if not isinstance(semantic, dict) or semantic.get("status") != "PASS":
            raise PromotionError(f"PROMOTION_SEMANTIC_REVIEW_NOT_PASS:{chapter}")
        if semantic.get("review_mode") != "GIT_REVIEW_RECEIPT":
            raise PromotionError(f"PROMOTION_REVIEW_MODE_INVALID:{chapter}")
        for key in ("receipt_path", "receipt_sha256", "draft_sha256"):
            if not isinstance(semantic.get(key), str) or not semantic[key]:
                raise PromotionError(f"PROMOTION_SEMANTIC_EVIDENCE_MISSING:{chapter}:{key}")
        if semantic.get("receipt_path", "").startswith("/") or ".." in Path(semantic.get("receipt_path", "")).parts:
            raise PromotionError(f"PROMOTION_SEMANTIC_EVIDENCE_INVALID:{chapter}")
        length = row.get("length")
        if not isinstance(length, dict) or length.get("result") != "PASS":
            raise PromotionError(f"PROMOTION_LENGTH_NOT_PASS:{chapter}")
        if not isinstance(length.get("body_sha256"), str) or not length["body_sha256"]:
            raise PromotionError(f"PROMOTION_LENGTH_EVIDENCE_MISSING:{chapter}")
    return rows


def _validate_candidate_and_web_review_freshness(*, project_root: Path, rows: list[dict[str, Any]]) -> None:
    for row in rows:
        chapter = str(row["chapter"])
        draft = project_root / row["draft_path"]
        if not draft.is_file():
            raise PromotionError(f"PROMOTION_DRAFT_MISSING:{chapter}")
        semantic = row["semantic_review"]
        if _sha256(draft) != semantic["draft_sha256"]:
            raise PromotionError(f"PROMOTION_DRAFT_CHANGED_AFTER_REVIEW:{chapter}")
        receipt_path = project_root / semantic["receipt_path"]
        if not receipt_path.is_file() or _sha256(receipt_path) != semantic["receipt_sha256"]:
            raise PromotionError(f"PROMOTION_RECEIPT_CHANGED_AFTER_VALIDATION:{chapter}")


def _quality_evidence_binding(status_payload: dict[str, Any]) -> dict[str, Any]:
    quality = status_payload.get("quality_extension_results")
    if not isinstance(quality, dict):
        raise PromotionError("PROMOTION_QUALITY_EXTENSION_RESULTS_MISSING")
    ref = quality.get("receipt_ref")
    sha = quality.get("receipt_sha256")
    if quality.get("status") != "PASS" or not isinstance(ref, str) or not ref:
        raise PromotionError("PROMOTION_IMMUTABLE_QUALITY_RECEIPT_MISSING")
    if not isinstance(sha, str) or len(sha) != 64:
        raise PromotionError("PROMOTION_IMMUTABLE_QUALITY_RECEIPT_SHA_MISSING")
    return {
        "result": "PASS",
        "range": quality.get("range"),
        "ref": ref,
        "sha256": sha,
    }


def apply_successful_promotion(
    *,
    project_root: Path,
    manifest: dict[str, Any],
    project_state_path: Path,
    status_payload: dict[str, Any],
) -> list[str]:
    rows = _validate_batch_is_fully_passed(status_payload)
    before = int(status_payload["formal_until_before"])
    after = int(status_payload["formal_until_after"])
    if after - before != len(rows):
        raise PromotionError("PROMOTION_RANGE_RESULT_COUNT_MISMATCH")
    if [int(str(row["chapter"])[2:]) for row in rows] != list(range(before + 1, after + 1)):
        raise PromotionError("PROMOTION_CHAPTERS_NOT_CONTIGUOUS")

    _validate_candidate_and_web_review_freshness(project_root=project_root, rows=rows)
    candidate_paths = [project_root / row["draft_path"] for row in rows]
    quality = status_payload.get("quality_extension_results")
    quality_errors = validate_quality_extension_evidence(
        project_root=project_root,
        candidate_paths=candidate_paths,
        payload=quality if isinstance(quality, dict) else None,
    )
    if quality_errors:
        raise PromotionError("PROMOTION_QUALITY_EXTENSION_INVALID:" + ",".join(quality_errors))
    quality_binding = _quality_evidence_binding(status_payload)

    formal_root = project_root / manifest["formal_directory"]
    evidence_root = project_root / "evidence"
    state = json.loads(project_state_path.read_text(encoding="utf-8-sig"))
    if int(state.get("formal_until", 0)) != before:
        raise PromotionError("PROJECT_STATE_CHANGED_DURING_VALIDATION")
    expected_state_sha = status_payload.get("project_state_sha256")
    if expected_state_sha:
        actual_state_sha = hashlib.sha256(
            json.dumps(state, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        if actual_state_sha != expected_state_sha:
            raise PromotionError("PROJECT_STATE_CHANGED_DURING_VALIDATION")

    prepared: list[tuple[Path, Path, Path, dict[str, Any]]] = []
    staging = Path(tempfile.mkdtemp(prefix=".promotion-staging-", dir=str(project_root)))
    try:
        for row in rows:
            chapter = str(row["chapter"])
            draft = project_root / row["draft_path"]
            semantic = row["semantic_review"]
            destination = formal_root / draft.name
            if destination.exists():
                raise PromotionError(f"PROMOTION_FORMAL_TARGET_EXISTS:{chapter}")
            staged_formal = staging / "formal" / draft.name
            staged_evidence = staging / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
            staged_formal.parent.mkdir(parents=True, exist_ok=True)
            staged_evidence.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(draft, staged_formal)
            if _sha256(staged_formal) != semantic["draft_sha256"]:
                raise PromotionError(f"PROMOTION_STAGED_COPY_SHA_MISMATCH:{chapter}")

            contract_ref = str(row.get("task_path") or "")
            authorization_ref = str(row.get("authorization_path") or "")
            contract_path = project_root / contract_ref
            authorization_path = project_root / authorization_ref
            if not contract_ref or not contract_path.is_file():
                raise PromotionError(f"PROMOTION_CONTRACT_REF_MISSING:{chapter}")
            if not authorization_ref or not authorization_path.is_file():
                raise PromotionError(f"PROMOTION_AUTHORIZATION_REF_MISSING:{chapter}")
            contract = json.loads(contract_path.read_text(encoding="utf-8-sig"))
            contract_sha = contract.get("contract_content_sha256")
            if not isinstance(contract_sha, str) or len(contract_sha) != 64:
                raise PromotionError(f"PROMOTION_CONTRACT_CONTENT_SHA_MISSING:{chapter}")
            contract_workflow_version = contract.get("workflow_version")
            if not isinstance(contract_workflow_version, str) or not contract_workflow_version:
                contract_workflow_version = manifest["workflow_version"]

            length = row["length"]
            evidence = {
                "schema_version": "3.1",
                "workflow_version": contract_workflow_version,
                "ruleset_id": None,
                "project_id": manifest["project_id"],
                "chapter": chapter,
                "draft_ref": row["draft_path"],
                "formal_ref": destination.relative_to(project_root).as_posix(),
                "formal_utf8_sha256": semantic["draft_sha256"],
                "contract_ref": contract_ref,
                "contract_content_sha256": contract_sha,
                "authorization_ref": authorization_ref,
                "numeric": {
                    "metrics": {},
                    "measurement": length.get("measurement"),
                    "body_sha256": length.get("body_sha256"),
                    "length_contract": {
                        "min": length.get("minimum"),
                        "max": length.get("maximum"),
                    },
                },
                "semantic_review": {
                    "result": "PASS",
                    "ref": semantic["receipt_path"],
                    "sha256": semantic["receipt_sha256"],
                    "draft_sha256": semantic["draft_sha256"],
                    "reviewer_type": semantic.get("executor"),
                },
                "quality_extension": quality_binding,
                "validation_fingerprint": status_payload.get("fingerprint"),
            }
            staged_evidence.write_text(
                json.dumps(evidence, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            prepared.append((staged_formal, destination, staged_evidence, evidence))

        staged_state = staging / "PROJECT_STATE.json"
        state["formal_until"] = after
        state["branch"] = manifest["production_branch"]
        state["last_automation_fingerprint"] = status_payload["fingerprint"]
        state["last_automation_range"] = status_payload.get("processed_range")
        state["last_quality_extension_range"] = quality.get("range") if isinstance(quality, dict) else None
        state["last_quality_extension_version"] = quality.get("quality_extension_version") if isinstance(quality, dict) else None
        staged_state.write_text(
            json.dumps(state, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        targets = [(staged, destination) for staged, destination, _, _ in prepared]
        targets += [
            (staged_evidence, evidence_root / row["chapter"] / "CHAPTER_EVIDENCE_BUNDLE.json")
            for (_, _, staged_evidence, _), row in zip(prepared, rows)
        ]
        targets.append((staged_state, project_state_path))

        backups: list[tuple[Path, Path]] = []
        replaced: list[Path] = []
        try:
            for staged, target in targets:
                target.parent.mkdir(parents=True, exist_ok=True)
                backup = staging / "backup" / str(len(backups))
                if target.exists():
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(target, backup)
                    backups.append((backup, target))
                os.replace(staged, target)
                replaced.append(target)
        except Exception as exc:
            for target in reversed(replaced):
                if target.exists():
                    target.unlink()
            for backup, target in reversed(backups):
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(backup, target)
            raise PromotionError(f"PROMOTION_TRANSACTION_ROLLED_BACK:{type(exc).__name__}") from exc

        return [target.relative_to(project_root).as_posix() for _, target in targets]
    finally:
        shutil.rmtree(staging, ignore_errors=True)
