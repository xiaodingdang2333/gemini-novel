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


def apply_successful_promotion(
    *,
    project_root: Path,
    manifest: dict[str, Any],
    project_state_path: Path,
    status_payload: dict[str, Any],
) -> list[str]:
    if status_payload.get("status") != "PASS":
        raise PromotionError("PROMOTION_REQUIRES_PASS_STATUS")
    before = int(status_payload["formal_until_before"])
    after = int(status_payload["formal_until_after"])
    rows = status_payload.get("chapter_results")
    if not isinstance(rows, list) or after - before != len(rows):
        raise PromotionError("PROMOTION_RANGE_RESULT_COUNT_MISMATCH")
    expected_numbers = list(range(before + 1, after + 1))
    actual_numbers = [int(str(row["chapter"])[2:]) for row in rows]
    if actual_numbers != expected_numbers:
        raise PromotionError("PROMOTION_CHAPTERS_NOT_CONTIGUOUS")
    blocked_rows = [str(row.get("chapter")) for row in rows if row.get("result") != "PASS"]
    if blocked_rows:
        raise PromotionError("PROMOTION_CHAPTER_RESULT_NOT_PASS:" + ",".join(blocked_rows))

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
        destination = formal_root / draft.name
        evidence = {
            "schema_version": "1.0",
            "workflow_version": manifest["workflow_version"],
            "project_id": manifest["project_id"],
            "chapter": row["chapter"],
            "draft_ref": row["draft_path"],
            "formal_ref": destination.relative_to(project_root).as_posix(),
            "formal_utf8_sha256": _sha256(draft),
            "length": row.get("length"),
            "semantic_review": row.get("semantic_review"),
            "task_ref": row.get("task_path"),
            "authorization_ref": row.get("authorization_path"),
            "final_decision": {"result": "PASS"},
        }
        prepared.append((draft, destination, evidence))

    # All validation above is complete before any formal file or state is changed.
    for draft, destination, evidence in prepared:
        _atomic_copy(draft, destination)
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
