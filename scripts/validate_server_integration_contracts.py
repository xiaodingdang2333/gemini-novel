#!/usr/bin/env python3
"""Validate current Git handoff contracts for server integration."""
from __future__ import annotations

import json
import re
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
    "manual_review_required",
    "unknown",
}
AUTOMATION_LEGAL_ACCESS = {
    "public_domain",
    "open_license",
    "official_download",
    "user_authorized_material",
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
WRITE_STATUS = {"pending", "claimed", "running", "completed", "failed", "cancelled"}
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def load_json(path: Path) -> tuple[Any | None, str | None]:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig")), None
    except Exception as exc:  # noqa: BLE001 - CLI reports every parse error.
        return None, str(exc)


def require(obj: dict[str, Any], field: str, path: Path, errors: list[str]) -> Any:
    if field not in obj:
        errors.append(f"{path}: missing required field {field}")
        return None
    return obj[field]


def current_workflow() -> tuple[str, str]:
    version = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8-sig"))
    ruleset = json.loads((ROOT / version["effective_ruleset_manifest"]).read_text(encoding="utf-8-sig"))
    return version["canonical_workflow_version"], ruleset["ruleset_id"]


def validate_sample_request(path: Path, errors: list[str]) -> None:
    data, err = load_json(path)
    if err:
        errors.append(f"{path}: invalid JSON: {err}")
        return
    if not isinstance(data, dict):
        errors.append(f"{path}: top-level value must be an object")
        return

    for field in [
        "schema_version", "request_id", "status", "created_at", "requested_by",
        "requesting_book_branch", "target_platform", "genre", "research_purpose",
        "priority", "books",
    ]:
        require(data, field, path, errors)

    if data.get("schema_version") not in {"1.1", "1.2", "1.3"}:
        errors.append(f"{path}: schema_version must be 1.1, 1.2, or 1.3")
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
                if basis not in AUTOMATION_LEGAL_ACCESS:
                    errors.append(f"{path}: books[{index}] automation_allowed=true requires a lawful access basis")

    if data.get("analysis_engine") == "server_codex":
        if data.get("allow_codex") is not True:
            errors.append(f"{path}: server_codex requires allow_codex=true")
        if data.get("codex_scope") != "packet_deep_teardown":
            errors.append(f"{path}: server_codex requires codex_scope=packet_deep_teardown")

    if "legal_access_basis" in data and data.get("legal_access_basis") not in LEGAL_ACCESS:
        errors.append(f"{path}: invalid legal_access_basis {data.get('legal_access_basis')!r}")
    if data.get("automation_allowed") is True and data.get("legal_access_basis") not in AUTOMATION_LEGAL_ACCESS:
        errors.append(f"{path}: automation_allowed=true requires a lawful access basis")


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
    if data.get("schema_version") not in {"1.0", "1.1"}:
        errors.append(f"{path}: schema_version must be 1.0 or 1.1")
    if data.get("status") not in RESULT_STATUS:
        errors.append(f"{path}: invalid status {data.get('status')!r}")
    if not isinstance(data.get("effective_sample_count"), int) or data.get("effective_sample_count", -1) < 0:
        errors.append(f"{path}: effective_sample_count must be a non-negative integer")


def validate_project_upload(path: Path, errors: list[str], workflow_version: str) -> None:
    data, err = load_json(path)
    if err:
        errors.append(f"{path}: invalid JSON: {err}")
        return
    if not isinstance(data, dict):
        errors.append(f"{path}: top-level value must be an object")
        return

    # Historical projects are not silently promoted into the current server-upload contract.
    if data.get("workflow_version") != workflow_version or data.get("auto_upload_to_drafts") is not True:
        return

    for field in [
        "project_id", "title", "workflow_version", "fanqie_account",
        "expected_author_name", "fanqie_book_id", "ai_use", "upload_status",
        "upload_range", "upload_authorization_ref", "formal_exact_blob_set_sha256",
        "idempotent_target_key",
    ]:
        require(data, field, path, errors)

    account = data.get("fanqie_account")
    if account not in ACCOUNT_AUTHORS:
        errors.append(f"{path}: invalid fanqie_account {account!r}")
    elif data.get("expected_author_name") != ACCOUNT_AUTHORS[account]:
        errors.append(f"{path}: expected_author_name must be {ACCOUNT_AUTHORS[account]!r} for {account}")
    if data.get("ai_use") not in AI_USE:
        errors.append(f"{path}: ai_use must be yes or no")
    if data.get("upload_status") not in UPLOAD_STATUS:
        errors.append(f"{path}: invalid upload_status {data.get('upload_status')!r}")

    upload_range = data.get("upload_range")
    if not isinstance(upload_range, dict):
        errors.append(f"{path}: upload_range must be an object")
    else:
        start = upload_range.get("from_chapter")
        end = upload_range.get("to_chapter")
        if not isinstance(start, int) or not isinstance(end, int) or start < 1 or end < start:
            errors.append(f"{path}: upload_range must be a positive contiguous range")
    if not isinstance(data.get("upload_authorization_ref"), str) or not data.get("upload_authorization_ref", "").strip():
        errors.append(f"{path}: upload_authorization_ref must be non-empty")
    if not isinstance(data.get("formal_exact_blob_set_sha256"), str) or not HEX64.fullmatch(data.get("formal_exact_blob_set_sha256", "")):
        errors.append(f"{path}: formal_exact_blob_set_sha256 must be a lowercase SHA-256")
    if not isinstance(data.get("idempotent_target_key"), str) or not data.get("idempotent_target_key", "").strip():
        errors.append(f"{path}: idempotent_target_key must be non-empty")

    if data.get("upload_status") == "ready_for_draft_upload":
        evidence = data.get("ready_evidence")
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


def validate_server_write_request(path: Path, errors: list[str], workflow_version: str, ruleset_id: str) -> None:
    data, err = load_json(path)
    if err:
        errors.append(f"{path}: invalid JSON: {err}")
        return
    if not isinstance(data, dict):
        errors.append(f"{path}: top-level value must be an object")
        return

    required = [
        "schema_version", "request_id", "status", "created_at", "requested_by",
        "project_path", "target_mode", "chapter_count", "execution_mode",
        "quality_profile", "workflow_version", "allow_server_codex",
        "execution_origin", "session_owner", "ownership_started_at", "base_branch",
        "target_branch", "base_commit_sha", "workflow_router_blob_sha",
        "project_state_blob_sha", "expected_formal_until", "latest_commit_id",
        "effective_ruleset_id", "effective_ruleset_manifest_sha",
        "quality_gate_registry_blob_sha", "project_layout_blob_sha",
        "current_volume_blob_sha", "story_stage_blob_sha",
        "auto_upload_to_drafts_after_write",
    ]
    for field in required:
        require(data, field, path, errors)

    if data.get("schema_version") != "1.4":
        errors.append(f"{path}: schema_version must be 1.4")
    if data.get("status") not in WRITE_STATUS:
        errors.append(f"{path}: invalid status {data.get('status')!r}")
    if data.get("target_mode") != "continue_formal":
        errors.append(f"{path}: target_mode must be continue_formal")
    if data.get("workflow_version") != workflow_version:
        errors.append(f"{path}: workflow_version must be {workflow_version}")
    if data.get("quality_profile") != "workflow-3.0.1-current":
        errors.append(f"{path}: quality_profile must be workflow-3.0.1-current")
    if data.get("effective_ruleset_id") != ruleset_id:
        errors.append(f"{path}: effective_ruleset_id does not match the current ruleset")
    if data.get("allow_server_codex") is not True:
        errors.append(f"{path}: allow_server_codex must be true")
    if data.get("base_branch") != "main":
        errors.append(f"{path}: base_branch must be main")
    if data.get("auto_upload_to_drafts_after_write") is not False:
        errors.append(f"{path}: auto_upload_to_drafts_after_write must be false")

    chapter_count = data.get("chapter_count")
    if not isinstance(chapter_count, int) or not 1 <= chapter_count <= 100:
        errors.append(f"{path}: chapter_count must be an integer from 1 to 100")
    elif chapter_count <= 5:
        if data.get("execution_mode") != "small_task":
            errors.append(f"{path}: 1-5 chapters require execution_mode=small_task")
    else:
        if data.get("execution_mode") != "long_task":
            errors.append(f"{path}: 6+ chapters require execution_mode=long_task")
        if data.get("target_branch") == "main":
            errors.append(f"{path}: long task target_branch must not be main")
        if data.get("long_batch_policy_ref") != "workflow/current/LONG_BATCH_EXECUTION_POLICY.json":
            errors.append(f"{path}: long task requires the current long-batch policy")
        if data.get("one_task_one_pull_request") is not True:
            errors.append(f"{path}: long task requires one_task_one_pull_request=true")

    for field in [
        "base_commit_sha", "workflow_router_blob_sha", "project_state_blob_sha",
        "effective_ruleset_manifest_sha", "quality_gate_registry_blob_sha",
        "project_layout_blob_sha", "current_volume_blob_sha", "story_stage_blob_sha",
    ]:
        value = data.get(field)
        if not isinstance(value, str) or not HEX40.fullmatch(value):
            errors.append(f"{path}: {field} must be a 40-character lowercase Git SHA")

    if data.get("execution_origin") == "web_chatgpt":
        if data.get("session_owner") != "web_chatgpt":
            errors.append(f"{path}: web origin requires session_owner=web_chatgpt")
        if data.get("user_explicit_server_authorization") is not True:
            errors.append(f"{path}: web origin requires explicit server authorization")
        if data.get("authorization_source") != "current_conversation":
            errors.append(f"{path}: web origin authorization_source must be current_conversation")
    elif data.get("execution_origin") == "server_codex":
        if data.get("session_owner") != "server_codex":
            errors.append(f"{path}: server origin requires session_owner=server_codex")
        if data.get("server_session_user_command_recorded") is not True:
            errors.append(f"{path}: server origin requires a recorded user command")
    else:
        errors.append(f"{path}: invalid execution_origin")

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
    workflow_version, ruleset_id = current_workflow()

    for path in sorted((ROOT / "sample-requests" / "pending").glob("*.json")):
        validate_sample_request(path, errors)
    for path in sorted((ROOT / "sample-results").glob("*/status.json")):
        validate_sample_status(path, errors)
    for path in sorted((ROOT / "server-write-requests" / "pending").glob("*.json")):
        validate_server_write_request(path, errors, workflow_version, ruleset_id)
    for path in sorted((ROOT / "novels").glob("*/00_PROJECT.json")):
        validate_project_upload(path, errors, workflow_version)

    if errors:
        print("server integration contract validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"server integration contract validation passed for workflow {workflow_version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
