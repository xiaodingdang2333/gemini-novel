#!/usr/bin/env python3
"""Validate Git handoff contracts for server integration.

This script intentionally avoids third-party JSON Schema dependencies. It checks
the fields that matter for the web/server production contract.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

ACCOUNT_AUTHORS = {
    "account-a": "西大水怪",
    "account-b": "桃枝醒醒",
    "account-c": "泡芙软呼呼",
}

AI_USE = {"yes", "no"}
SAMPLE_STATUS = {"pending", "claimed", "running", "completed", "failed", "manual_material_required", "partially_completed"}
PRIORITIES = {"low", "normal", "high", "urgent"}
IDENTITY = {"exact", "high", "medium", "low", "unknown"}
LEGAL_ACCESS = {
    "public_domain",
    "open_license",
    "official_download",
    "user_authorized_material",
    "automation_allowed",
    "manual_review_required",
    "unknown",
}
RESULT_STATUS = {"running", "completed", "failed", "manual_material_required", "partially_completed"}
UPLOAD_STATUS = {
    "not_ready",
    "qa_pending",
    "ready_for_draft_upload",
    "upload_claimed",
    "upload_running",
    "uploaded_to_drafts",
    "upload_failed",
}
WRITE_STATUS = {"pending", "claimed", "running", "completed", "failed"}


def load_json(path: Path) -> tuple[Any | None, str | None]:
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except Exception as exc:  # noqa: BLE001 - CLI should report all parse errors.
        return None, str(exc)


def require(obj: dict[str, Any], field: str, path: Path, errors: list[str]) -> Any:
    if field not in obj:
        errors.append(f"{path}: missing required field {field}")
        return None
    return obj[field]


def validate_sample_request(path: Path, errors: list[str]) -> None:
    data, err = load_json(path)
    if err:
        errors.append(f"{path}: invalid JSON: {err}")
        return
    if not isinstance(data, dict):
        errors.append(f"{path}: top-level value must be an object")
        return

    for field in [
        "schema_version",
        "request_id",
        "status",
        "created_at",
        "requested_by",
        "requesting_book_branch",
        "target_platform",
        "genre",
        "research_purpose",
        "priority",
        "books",
    ]:
        require(data, field, path, errors)

    if data.get("schema_version") not in {"1.0", "1.1", "1.2"}:
        errors.append(f"{path}: schema_version must be 1.0, 1.1, or 1.2")
    if data.get("status") not in SAMPLE_STATUS:
        errors.append(f"{path}: invalid status {data.get('status')!r}")
    if data.get("priority") not in PRIORITIES:
        errors.append(f"{path}: invalid priority {data.get('priority')!r}")
    min_effective = data.get("min_effective_samples")
    max_attempts = data.get("max_attempts")
    if min_effective is not None and (not isinstance(min_effective, int) or min_effective < 1):
        errors.append(f"{path}: min_effective_samples must be a positive integer")
    if max_attempts is not None and (not isinstance(max_attempts, int) or max_attempts < 1):
        errors.append(f"{path}: max_attempts must be a positive integer")
    active_request = data.get("status") in {"pending", "claimed", "running"}
    if active_request and isinstance(min_effective, int) and isinstance(max_attempts, int) and max_attempts < min_effective * 5:
        errors.append(f"{path}: max_attempts must be at least min_effective_samples * 5")
    fallback_round = data.get("fallback_round", 0)
    if not isinstance(fallback_round, int) or not 0 <= fallback_round <= 3:
        errors.append(f"{path}: fallback_round must be an integer from 0 to 3")

    books = data.get("books")
    if not isinstance(books, list) or not books:
        errors.append(f"{path}: books must be a non-empty array")
    else:
        if active_request and isinstance(max_attempts, int) and len(books) < max_attempts:
            errors.append(f"{path}: books must contain at least max_attempts candidates")
        for index, book in enumerate(books):
            if not isinstance(book, dict):
                errors.append(f"{path}: books[{index}] must be an object")
                continue
            for field in ["title", "author", "channel", "identity_confidence"]:
                value = book.get(field)
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"{path}: books[{index}].{field} must be a non-empty string")
            if book.get("identity_confidence") not in IDENTITY:
                errors.append(f"{path}: books[{index}].identity_confidence is invalid")
            if "legal_access_basis" in book and book.get("legal_access_basis") not in LEGAL_ACCESS:
                errors.append(f"{path}: books[{index}].legal_access_basis is invalid")
            if book.get("automation_allowed") is True:
                basis = book.get("legal_access_basis", data.get("legal_access_basis"))
                if basis in {None, "unknown", "manual_review_required"}:
                    errors.append(f"{path}: books[{index}] automation_allowed=true requires an allowed legal_access_basis")

    if data.get("analysis_engine") == "server_codex":
        if data.get("allow_codex") is not True:
            errors.append(f"{path}: server_codex requires allow_codex=true")
        if data.get("codex_scope") != "packet_deep_teardown":
            errors.append(f"{path}: server_codex requires codex_scope=packet_deep_teardown")

    if "legal_access_basis" in data and data.get("legal_access_basis") not in LEGAL_ACCESS:
        errors.append(f"{path}: invalid legal_access_basis {data.get('legal_access_basis')!r}")
    if data.get("automation_allowed") is True:
        basis = data.get("legal_access_basis")
        if basis in {None, "unknown", "manual_review_required"}:
            errors.append(f"{path}: automation_allowed=true requires an allowed legal_access_basis")


def validate_sample_status(path: Path, errors: list[str]) -> None:
    data, err = load_json(path)
    if err:
        errors.append(f"{path}: invalid JSON: {err}")
        return
    if not isinstance(data, dict):
        errors.append(f"{path}: top-level value must be an object")
        return
    for field in ["schema_version", "request_id", "status", "updated_at", "effective_sample_count", "books"]:
        require(data, field, path, errors)
    if data.get("schema_version") != "1.0":
        errors.append(f"{path}: schema_version must be 1.0")
    if data.get("status") not in RESULT_STATUS:
        errors.append(f"{path}: invalid status {data.get('status')!r}")
    if not isinstance(data.get("effective_sample_count"), int) or data.get("effective_sample_count", -1) < 0:
        errors.append(f"{path}: effective_sample_count must be a non-negative integer")


def validate_project_upload(path: Path, errors: list[str]) -> None:
    data, err = load_json(path)
    if err:
        errors.append(f"{path}: invalid JSON: {err}")
        return
    if not isinstance(data, dict):
        errors.append(f"{path}: top-level value must be an object")
        return

    # Only projects opting into server upload need the full upload contract.
    if data.get("auto_upload_to_drafts") is not True:
        return

    for field in [
        "book_id",
        "book_title",
        "workflow_version",
        "fanqie_account",
        "expected_author_name",
        "fanqie_book_id",
        "ai_use",
        "upload_status",
    ]:
        require(data, field, path, errors)

    account = data.get("fanqie_account")
    if account not in ACCOUNT_AUTHORS:
        errors.append(f"{path}: invalid fanqie_account {account!r}")
    elif data.get("expected_author_name") != ACCOUNT_AUTHORS[account]:
        errors.append(
            f"{path}: expected_author_name must be {ACCOUNT_AUTHORS[account]!r} for {account}"
        )
    if data.get("ai_use") not in AI_USE:
        errors.append(f"{path}: ai_use must be yes or no")
    if data.get("upload_status") not in UPLOAD_STATUS:
        errors.append(f"{path}: invalid upload_status {data.get('upload_status')!r}")

    ready = data.get("upload_status") == "ready_for_draft_upload"
    evidence = data.get("ready_evidence")
    if ready:
        if not isinstance(data.get("fanqie_book_id"), str) or not data["fanqie_book_id"].strip():
            errors.append(f"{path}: ready project requires fanqie_book_id")
        if not isinstance(evidence, dict):
            errors.append(f"{path}: ready project requires ready_evidence object")
        else:
            if evidence.get("qa_passed") is not True:
                errors.append(f"{path}: ready project requires ready_evidence.qa_passed=true")
            if evidence.get("current_blob_validated") is not True:
                errors.append(f"{path}: ready project requires ready_evidence.current_blob_validated=true")
            if evidence.get("human_review_required") is True and evidence.get("human_review_status") != "approved":
                errors.append(f"{path}: human review is required but not approved")


def validate_server_write_request(path: Path, errors: list[str]) -> None:
    data, err = load_json(path)
    if err:
        errors.append(f"{path}: invalid JSON: {err}")
        return
    if not isinstance(data, dict):
        errors.append(f"{path}: top-level value must be an object")
        return

    for field in [
        "schema_version",
        "request_id",
        "status",
        "created_at",
        "requested_by",
        "project_path",
        "target_mode",
        "chapter_count",
        "quality_profile",
        "allow_server_codex",
    ]:
        require(data, field, path, errors)

    if data.get("schema_version") != "1.0":
        errors.append(f"{path}: schema_version must be 1.0")
    if data.get("status") not in WRITE_STATUS:
        errors.append(f"{path}: invalid status {data.get('status')!r}")
    if data.get("target_mode") != "continue_formal":
        errors.append(f"{path}: target_mode must be continue_formal")
    if data.get("quality_profile") != "v2.2-LTS-strong":
        errors.append(f"{path}: quality_profile must be v2.2-LTS-strong")
    if data.get("allow_server_codex") is not True:
        errors.append(f"{path}: allow_server_codex must be true")
    if not isinstance(data.get("chapter_count"), int) or not 1 <= data.get("chapter_count", 0) <= 4:
        errors.append(f"{path}: chapter_count must be an integer from 1 to 4")
    if "start_after_chapter" in data and (
        not isinstance(data.get("start_after_chapter"), int) or data.get("start_after_chapter", -1) < 0
    ):
        errors.append(f"{path}: start_after_chapter must be a non-negative integer")
    project_path = data.get("project_path")
    if isinstance(project_path, str) and project_path.strip():
        target = (ROOT / project_path).resolve()
        novels_root = (ROOT / "novels").resolve()
        if not target.is_relative_to(novels_root):
            errors.append(f"{path}: project_path must point under novels/")
        elif not (target / "00_PROJECT.json").exists():
            errors.append(f"{path}: project_path does not contain 00_PROJECT.json")


def main() -> int:
    errors: list[str] = []

    for path in sorted((ROOT / "sample-requests" / "pending").glob("*.json")):
        validate_sample_request(path, errors)

    for path in sorted((ROOT / "sample-results").glob("*/status.json")):
        validate_sample_status(path, errors)

    for path in sorted((ROOT / "server-write-requests" / "pending").glob("*.json")):
        validate_server_write_request(path, errors)

    for path in sorted((ROOT / "novels").glob("*/00_PROJECT.json")):
        validate_project_upload(path, errors)

    if errors:
        print("server integration contract validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print("server integration contract validation passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
