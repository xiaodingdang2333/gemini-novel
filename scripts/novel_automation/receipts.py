from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .status import build_status


class ReceiptError(ValueError):
    pass


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_receipts(
    *,
    receipt_dir: Path,
    status_payload: dict[str, Any],
    run_payload: dict[str, Any] | None = None,
    failure_payload: dict[str, Any] | None = None,
) -> None:
    status = str(status_payload.get("status"))
    build_status(**{key: status_payload[key] for key in (
        "project_id", "project_path", "branch", "input_commit", "workflow_version",
        "validation_profile", "formal_until_before", "formal_until_after",
        "discovered_range", "processed_range", "status", "chapter_results",
        "blocking_reasons", "first_blocked_chapter", "needs_owner_action",
        "retryable", "runner_version", "started_at", "finished_at"
    )}, output_commit=status_payload.get("output_commit"))
    _write_json(receipt_dir / "AUTOMATION_STATUS.json", status_payload)
    if status == "PASS":
        if run_payload is None:
            raise ReceiptError("PASS requires LAST_RUN payload")
        _write_json(receipt_dir / "LAST_RUN.json", run_payload)
    elif status in {"BLOCKED", "NEEDS_OWNER", "INTERNAL_ERROR"}:
        if failure_payload is None:
            raise ReceiptError(f"{status} requires LAST_FAILURE payload")
        _write_json(receipt_dir / "LAST_FAILURE.json", failure_payload)


def same_fingerprint(existing_path: Path, fingerprint: str) -> bool:
    if not existing_path.is_file():
        return False
    try:
        payload = json.loads(existing_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return False
    return payload.get("fingerprint") == fingerprint
