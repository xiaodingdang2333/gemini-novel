from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any


class PromotionError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def _atomic_copy(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{destination.name}.", dir=str(destination.parent))
    os.close(fd)
    try:
        shutil.copyfile(source, temporary)
        with open(temporary, "rb") as handle:
            os.fsync(handle.fileno())
        os.replace(temporary, destination)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def _validate_batch_is_fully_passed(status_payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Reject every incomplete, partial, stale, or ambiguously validated batch."""
    if status_payload.get("status") != "PASS":
        raise PromotionError("PROMOTION_REQUIRES_PASS_STATUS")
    if status_payload.get("batch_first_blocked_chapter") is not None:
        raise PromotionError("PROMOTION_BATCH_CONTAINS_BLOCKED_CHAPTER")
    batch_reasons = status_payload.get("batch_blocking_reasons")
    if batch_reasons not in (None, [], ()):
        raise PromotionError("PROMOTION_BATCH_HAS_BLOCKING_REASONS")

    rows = status_payload.get("chapter_results")
    validation_rows = status_payload.get("validation_results")
    if not isinstance(rows, list) or not rows:
        raise PromotionError("PROMOTION_RESULTS_MISSING")
    if not isinstance(validation_rows, list) or len(validation_rows) != len(rows):
        raise PromotionError("PROMOTION_REQUIRES_FULL_BATCH_VALIDATION")
    if validation_rows != rows:
        raise PromotionError("PROMOTION_PARTIAL_PASS_PREFIX_FORBIDDEN")

    for row in rows:
        chapter = str(row.get("chapter"))
        if row.get("result") != "PASS":
            raise PromotionError(f"PROMOTION_CHAPTER_RESULT_NOT_PASS:{chapter}")
        reasons = row.get("reasons")
        if reasons not in (None, [], ()):
            raise PromotionError(f"PROMOTION_CHAPTER_HAS_REASONS:{chapter}")
        semantic = row.get("semantic_review")
        if not isinstance(semantic, dict) or semantic.get("status") != "PASS":
            raise PromotionError(f"PROMOTION_SEMANTIC_REVIEW_NOT_PASS:{chapter}")
        if semantic.get("review_mode") != "GIT_REVIEW_RECEIPT":
            raise PromotionError(f"PROMOTION_REVIEW_MODE_INVALID:{chapter}")
        for key in ("receipt_path", "receipt_sha256", "draft_sha256"):
            if not isinstance(semantic.get(key), str) or not semantic[key]:
                raise PromotionError(f"PROMOTION_SEMANTIC_EVIDENCE_MISSING:{chapter}:{key}")
        length = row.get("length")
        if not isinstance(length, dict) or length.get("result") != "PASS":
            raise PromotionError(f"PROMOTION_LENGTH_NOT_PASS:{chapter}")
        if not isinstance(length.get("body_sha256"), str) or not length["body_sha256"]:
            raise PromotionError(f"PROMOTION_LENGTH_EVIDENCE_MISSING:{chapter}")
    return rows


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
    expected_numbers = list(range(before + 1, after + 1))
    actual_numbers = [int(str(row["chapter"])[2:]) for row in rows]
    if actual_numbers != expected_numbers:
        raise PromotionError("PROMOTION_CHAPTERS_NOT_CONTIGUOUS")

    formal_root = project_root / manifest["formal_directory"]
    evidence_root = project_root / "evidence"
    state = json.loads(project_state_path.read_text(encoding="utf-8-sig"))
    if int(state.get("formal_until", 0)) != before:
        raise PromotionError("PROJECT_STATE_CHANGED_DURING_VALIDATION")

    changed: list[str] = []
    prepared: list[tuple[Path, Path, dict[str, Any]]] = []
    for row in rows:
        draft = project_root / row["draft_path"]
        if not draft.is_file():
            raise PromotionError(f"PROMOTION_DRAFT_MISSING:{row['chapter']}")
        semantic = row["semantic_review"]
        if _sha256(draft) != semantic["draft_sha256"]:
            raise PromotionError(f"PROMOTION_DRAFT_CHANGED_AFTER_REVIEW:{row['chapter']}")
        receipt_path = project_root / semantic["receipt_path"]
        if not receipt_path.is_file() or _sha256(receipt_path) != semantic["receipt_sha256"]:
            raise PromotionError(f"PROMOTION_RECEIPT_CHANGED_AFTER_VALIDATION:{row['chapter']}")

        destination = formal_root / draft.name
        evidence = {
            "schema_version": "2.0",
            "workflow_version": manifest["workflow_version"],
            "project_id": manifest["project_id"],
            "chapter": row["chapter"],
            "draft_ref": row["draft_path"],
            "formal_ref": destination.relative_to(project_root).as_posix(),
            "draft_utf8_sha256": semantic["draft_sha256"],
            "formal_utf8_sha256": semantic["draft_sha256"],
            "review_receipt_ref": semantic["receipt_path"],
            "review_receipt_sha256": semantic["receipt_sha256"],
            "length": row["length"],
            "semantic_review": semantic,
            "task_ref": row.get("task_path"),
            "authorization_ref": row.get("authorization_path"),
            "validation_fingerprint": status_payload.get("fingerprint"),
            "final_decision": {"result": "PASS", "fail_closed": True},
        }
        prepared.append((draft, destination, evidence))

    # No formal file or state is changed until every chapter and evidence input is rechecked.
    for draft, destination, evidence in prepared:
        _atomic_copy(draft, destination)
        if _sha256(destination) != evidence["formal_utf8_sha256"]:
            raise PromotionError(f"PROMOTION_FORMAL_COPY_SHA_MISMATCH:{evidence['chapter']}")
        changed.append(destination.relative_to(project_root).as_posix())
        evidence_path = evidence_root / evidence["chapter"] / "CHAPTER_EVIDENCE_BUNDLE.json"
        _atomic_write_text(evidence_path, json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
        changed.append(evidence_path.relative_to(project_root).as_posix())

    state["formal_until"] = after
    state["branch"] = manifest["production_branch"]
    state["last_automation_fingerprint"] = status_payload["fingerprint"]
    state["last_automation_range"] = status_payload.get("processed_range")
    _atomic_write_text(project_state_path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    changed.append(project_state_path.relative_to(project_root).as_posix())
    return changed
