from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .batch_artifacts import write_batch_artifacts
from .status import build_status, canonical_fingerprint


class ReceiptError(ValueError):
    pass


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _validate_status_payload(payload: dict[str, Any]) -> None:
    required = (
        "project_id", "project_path", "branch", "workflow_version",
        "validation_profile", "formal_until_before", "formal_until_after",
        "status", "chapter_results", "blocking_reasons",
        "needs_owner_action", "retryable",
    )
    missing = [key for key in required if key not in payload]
    if missing:
        raise ReceiptError("AUTOMATION_STATUS_FIELDS_MISSING:" + ",".join(missing))
    rebuilt = build_status(
        project_id=payload["project_id"],
        project_path=payload["project_path"],
        branch=payload["branch"],
        workflow_version=payload["workflow_version"],
        validation_profile=payload["validation_profile"],
        formal_until_before=payload["formal_until_before"],
        formal_until_after=payload["formal_until_after"],
        status=payload["status"],
        input_commit=payload.get("input_commit"),
        output_commit=payload.get("output_commit"),
        discovered_range=payload.get("discovered_range"),
        processed_range=payload.get("processed_range"),
        first_blocked_chapter=payload.get("first_blocked_chapter"),
        blocking_reasons=payload["blocking_reasons"],
        chapter_results=payload["chapter_results"],
        validation_results=payload.get("validation_results"),
        batch_first_blocked_chapter=payload.get("batch_first_blocked_chapter"),
        batch_blocking_reasons=payload.get("batch_blocking_reasons", ()),
        needs_owner_action=payload["needs_owner_action"],
        retryable=payload["retryable"],
        started_at=payload.get("started_at"),
        finished_at=payload.get("finished_at"),
        project_state_sha256=payload.get("project_state_sha256"),
    )
    expected_fingerprint = rebuilt["fingerprint"]
    if "quality_extension_results" in payload:
        expected_fingerprint = canonical_fingerprint({
            "base_fingerprint": expected_fingerprint,
            "quality_extension_results": payload["quality_extension_results"],
        })
    if payload.get("fingerprint") != expected_fingerprint:
        raise ReceiptError("AUTOMATION_STATUS_FINGERPRINT_MISMATCH")


def write_receipts(
    *,
    receipt_dir: Path,
    status_payload: dict[str, Any],
    run_payload: dict[str, Any] | None = None,
    failure_payload: dict[str, Any] | None = None,
) -> None:
    _validate_status_payload(status_payload)
    status = str(status_payload["status"])
    _write_json(receipt_dir / "AUTOMATION_STATUS.json", status_payload)
    write_batch_artifacts(receipt_dir=receipt_dir, status_payload=status_payload, batch_size=10)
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
