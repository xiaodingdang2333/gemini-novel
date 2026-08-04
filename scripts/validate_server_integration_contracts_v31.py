#!/usr/bin/env python3
"""Validate 3.1.x server contracts while reusing the mature sample validators."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validate_server_integration_contracts import validate_sample_request, validate_sample_status

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
ACCOUNT_AUTHORS = {
    "account-a": {"西大水怪", "我看不然"},
    "account-b": {"桃枝醒醒"},
    "account-c": {"泡芙软乎乎", "泡芙软呼呼"},
}


def load(path: Path, errors: list[str]) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        errors.append(f"{path}: invalid JSON: {exc}")
        return None
    if not isinstance(payload, dict):
        errors.append(f"{path}: top-level value must be an object")
        return None
    return payload


def current_authority() -> tuple[str, str]:
    version = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8-sig"))
    ruleset = json.loads((ROOT / version["effective_ruleset_manifest"]).read_text(encoding="utf-8-sig"))
    return str(version["canonical_workflow_version"]), str(ruleset["ruleset_id"])


def require(data: dict[str, Any], field: str, path: Path, errors: list[str]) -> Any:
    if field not in data:
        errors.append(f"{path}: missing required field {field}")
        return None
    return data[field]


def validate_write(path: Path, errors: list[str], workflow_version: str, ruleset_id: str) -> None:
    data = load(path, errors)
    if data is None:
        return
    required = [
        "schema_version","request_id","status","created_at","requested_by","project_path","target_mode",
        "chapter_count","execution_mode","quality_profile","workflow_version","allow_server_codex",
        "execution_origin","session_owner","ownership_started_at","base_branch","target_branch",
        "base_commit_sha","workflow_router_blob_sha","project_state_blob_sha","expected_formal_until",
        "latest_commit_id","effective_ruleset_id","effective_ruleset_manifest_sha",
        "quality_gate_registry_blob_sha","project_layout_blob_sha","current_volume_blob_sha",
        "story_stage_blob_sha","auto_upload_to_drafts_after_write",
    ]
    for field in required:
        require(data, field, path, errors)
    if data.get("schema_version") != "1.5": errors.append(f"{path}: schema_version must be 1.5")
    if data.get("workflow_version") != workflow_version: errors.append(f"{path}: workflow_version must be {workflow_version}")
    expected_profile = f"workflow-{workflow_version}-current"
    if data.get("quality_profile") != expected_profile: errors.append(f"{path}: quality_profile must be {expected_profile}")
    if data.get("effective_ruleset_id") != ruleset_id: errors.append(f"{path}: effective_ruleset_id must match current ruleset")
    if data.get("target_mode") != "continue_formal" or data.get("allow_server_codex") is not True: errors.append(f"{path}: explicit server writing contract invalid")
    if data.get("base_branch") != "main" or data.get("auto_upload_to_drafts_after_write") is not False: errors.append(f"{path}: server write must use main base and must not auto-upload")
    count = data.get("chapter_count")
    if not isinstance(count, int) or not 1 <= count <= 100:
        errors.append(f"{path}: chapter_count must be 1..100")
    elif count <= 5 and data.get("execution_mode") != "small_task": errors.append(f"{path}: 1-5 chapters require small_task")
    elif count >= 6:
        if data.get("execution_mode") != "long_task" or data.get("target_branch") == "main" or data.get("one_task_one_pull_request") is not True: errors.append(f"{path}: 6+ chapters require one non-main PR branch")
        if data.get("long_batch_policy_ref") != "workflow/current/LONG_BATCH_EXECUTION_POLICY.json": errors.append(f"{path}: current long-batch policy required")
    for field in ("base_commit_sha","workflow_router_blob_sha","project_state_blob_sha","effective_ruleset_manifest_sha","quality_gate_registry_blob_sha","project_layout_blob_sha","current_volume_blob_sha","story_stage_blob_sha"):
        if not isinstance(data.get(field), str) or not HEX40.fullmatch(data[field]): errors.append(f"{path}: {field} must be lowercase Git SHA")
    if data.get("execution_origin") == "web_chatgpt":
        if data.get("session_owner") != "web_chatgpt" or data.get("user_explicit_server_authorization") is not True or data.get("authorization_source") != "current_conversation": errors.append(f"{path}: web-origin server writing lacks current-conversation authorization")
    elif data.get("execution_origin") == "server_codex":
        if data.get("session_owner") != "server_codex" or data.get("server_session_user_command_recorded") is not True: errors.append(f"{path}: server-origin request lacks recorded user command")
    else:
        errors.append(f"{path}: invalid execution_origin")


def validate_upload(path: Path, errors: list[str], workflow_version: str) -> None:
    data = load(path, errors)
    if data is None or data.get("workflow_version") != workflow_version or data.get("auto_upload_to_drafts") is not True:
        return
    for field in ("project_id","title","fanqie_account","expected_author_name","fanqie_book_id","ai_use","upload_status","upload_range","upload_authorization_ref","formal_exact_blob_set_sha256","idempotent_target_key"):
        require(data, field, path, errors)
    authors = ACCOUNT_AUTHORS.get(str(data.get("fanqie_account")))
    if authors is None or data.get("expected_author_name") not in authors: errors.append(f"{path}: account and author do not match")
    if not isinstance(data.get("formal_exact_blob_set_sha256"), str) or not HEX64.fullmatch(data["formal_exact_blob_set_sha256"]): errors.append(f"{path}: formal_exact_blob_set_sha256 invalid")
    upload_range = data.get("upload_range")
    if not isinstance(upload_range, dict) or not isinstance(upload_range.get("from_chapter"), int) or not isinstance(upload_range.get("to_chapter"), int) or upload_range["from_chapter"] < 1 or upload_range["to_chapter"] < upload_range["from_chapter"]: errors.append(f"{path}: upload_range invalid")
    if data.get("upload_status") == "ready_for_draft_upload":
        evidence = data.get("ready_evidence")
        if not isinstance(evidence, dict):
            errors.append(f"{path}: ready_evidence required")
        else:
            for field in ("qa_passed","current_blob_validated","editorial_readiness_pass"):
                if evidence.get(field) is not True: errors.append(f"{path}: ready_evidence.{field} must be true")
            if not isinstance(evidence.get("editorial_readiness_ref"), str) or not evidence["editorial_readiness_ref"].strip(): errors.append(f"{path}: editorial_readiness_ref required")
            if not isinstance(evidence.get("editorial_readiness_sha256"), str) or not HEX64.fullmatch(evidence["editorial_readiness_sha256"]): errors.append(f"{path}: editorial_readiness_sha256 invalid")
            if evidence.get("human_review_required") is True and evidence.get("human_review_status") != "approved": errors.append(f"{path}: required human review is not approved")


def main() -> int:
    errors: list[str] = []
    workflow_version, ruleset_id = current_authority()
    for path in sorted((ROOT / "sample-requests/pending").glob("*.json")): validate_sample_request(path, errors)
    for path in sorted((ROOT / "sample-results").glob("*/status.json")): validate_sample_status(path, errors)
    for path in sorted((ROOT / "server-write-requests/pending").glob("*.json")): validate_write(path, errors, workflow_version, ruleset_id)
    for path in sorted((ROOT / "novels").glob("*/00_PROJECT.json")): validate_upload(path, errors, workflow_version)
    if errors:
        print("server integration contract validation failed:")
        for error in errors: print(f"- {error}")
        return 1
    print(f"server integration contract validation passed for workflow {workflow_version}")
    return 0


if __name__ == "__main__": sys.exit(main())
