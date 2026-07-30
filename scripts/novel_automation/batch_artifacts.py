from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def _draft_binding(project_root: Path, row: dict[str, Any]) -> dict[str, Any] | None:
    draft_ref = row.get("draft_path")
    if not isinstance(draft_ref, str) or not draft_ref.strip():
        return None
    root = project_root.resolve()
    draft = (root / draft_ref).resolve()
    if draft != root and root not in draft.parents:
        return {
            "draft_ref": draft_ref,
            "status": "UNSAFE_PATH",
        }
    if not draft.is_file():
        return {
            "draft_ref": draft_ref,
            "status": "MISSING",
        }
    try:
        raw = draft.read_bytes()
        text = raw.decode("utf-8-sig")
    except OSError:
        return {
            "draft_ref": draft_ref,
            "status": "UNREADABLE",
        }
    except UnicodeDecodeError:
        return {
            "draft_ref": draft_ref,
            "status": "NOT_UTF8",
            "raw_sha256": hashlib.sha256(raw).hexdigest(),
            "byte_count": len(raw),
        }
    return {
        "draft_ref": draft_ref,
        "status": "BOUND",
        "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "byte_count": len(raw),
        "line_count": len(text.splitlines()),
    }


def build_batch_validation_result(
    status_payload: dict[str, Any],
    *,
    project_root: Path | None = None,
) -> dict[str, Any]:
    source_rows = list(status_payload.get("validation_results") or status_payload.get("chapter_results") or [])
    rows: list[dict[str, Any]] = []
    for source in source_rows:
        row = dict(source)
        if project_root is not None:
            binding = _draft_binding(project_root, row)
            if binding is not None:
                row["draft_binding"] = binding
        rows.append(row)
    return {
        "schema_version": "1.1",
        "project_id": status_payload["project_id"],
        "branch": status_payload["branch"],
        "source_commit": status_payload.get("source_commit"),
        "fingerprint": status_payload.get("fingerprint"),
        "requested_range": status_payload.get("requested_range") or status_payload.get("discovered_range"),
        "promoted_range": status_payload.get("promoted_range"),
        "formal_until_before": status_payload["formal_until_before"],
        "formal_until_after": status_payload["formal_until_after"],
        "status": status_payload["status"],
        "first_blocked_chapter": (
            status_payload.get("batch_first_blocked_chapter")
            or status_payload.get("first_blocked_chapter")
        ),
        "blocking_reasons": (
            status_payload.get("batch_blocking_reasons")
            or status_payload.get("blocking_reasons")
            or []
        ),
        "chapter_results": rows,
        "checked_at": status_payload.get("checked_at"),
    }


def build_web_review_queue(
    status_payload: dict[str, Any],
    *,
    batch_size: int = 10,
) -> dict[str, Any]:
    if batch_size < 1:
        raise ValueError("BATCH_SIZE_MUST_BE_POSITIVE")
    blocked = status_payload.get("batch_first_blocked_chapter") or status_payload.get("first_blocked_chapter")
    if blocked:
        start = int(str(blocked)[2:])
        queue_status = "BLOCKED_CHAPTER_REVIEW_REQUIRED"
    else:
        start = int(status_payload["formal_until_after"]) + 1
        queue_status = "READY_FOR_WEB_REVIEW"
    end = start + batch_size - 1
    return {
        "schema_version": "1.0",
        "project_id": status_payload["project_id"],
        "branch": status_payload["branch"],
        "status": queue_status,
        "review_range": f"CH{start:03d}-CH{end:03d}",
        "context_range": f"CH{max(1, start - 1):03d}-CH{end + 1:03d}",
        "batch_size": batch_size,
        "previous_batch_result": {
            "source_commit": status_payload.get("source_commit"),
            "fingerprint": status_payload.get("fingerprint"),
            "requested_range": status_payload.get("requested_range") or status_payload.get("discovered_range"),
            "promoted_range": status_payload.get("promoted_range"),
            "formal_until": status_payload["formal_until_after"],
            "first_blocked_chapter": blocked,
            "blocking_reasons": (
                status_payload.get("batch_blocking_reasons")
                or status_payload.get("blocking_reasons")
                or []
            ),
        },
    }


def write_batch_artifacts(
    *,
    receipt_dir: Path,
    status_payload: dict[str, Any],
    batch_size: int = 10,
) -> list[Path]:
    batch_result_path = receipt_dir / "BATCH_VALIDATION_RESULT.json"
    queue_path = receipt_dir / "WEB_REVIEW_QUEUE.json"
    _atomic_write_json(
        batch_result_path,
        build_batch_validation_result(status_payload, project_root=receipt_dir.parent),
    )
    _atomic_write_json(queue_path, build_web_review_queue(status_payload, batch_size=batch_size))
    return [batch_result_path, queue_path]
