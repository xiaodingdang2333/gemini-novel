from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from workflow_common import active_project_record, load_version, load_registry, read_json

POLICY_REF = Path("workflow/current/LONG_BATCH_EXECUTION_POLICY.json")
UNIQUE_POLICY_REF = Path("workflow/current/UNIQUE_PRODUCTION_BRANCH_POLICY.json")
REQUIRED_FILES = (
    UNIQUE_POLICY_REF,
    Path("workflow/current/AGY_SERVER_BATCH_POLICY.json"),
    Path("workflow/current/AGY_BATCH_PACKAGE.schema.json"),
    Path("workflow/current/SERVER_BATCH_REVIEW_RESULT.schema.json"),
    Path("scripts/novel_automation/server_batch_intake.py"),
    Path("tests/novel_automation/test_server_batch_intake.py"),
)
PRODUCTION_PHASES = {
    "P6_CHAPTER_PRODUCTION", "P7_CHAPTER_PRODUCTION", "CURRENT_VOLUME_READY",
    "CHAPTER_PRODUCTION", "READY_TO_WRITE", "PUBLICATION_READY",
    "P8_ROLLING_DETAIL", "P9_UPLOAD_AND_FINISH",
}


class PolicyError(ValueError):
    pass


def require(condition: bool, code: str) -> None:
    if not condition:
        raise PolicyError(code)


def validate_config(data: dict[str, Any], workflow_version: str) -> None:
    require(data.get("workflow_version") == workflow_version, "POLICY_WORKFLOW_VERSION_MISMATCH")
    require(data.get("status") == "CANONICAL_EXECUTION_POLICY", "POLICY_NOT_CANONICAL")
    require(data.get("policy_id") == "SERVER_LOCAL_AGY_FIVE_CHAPTER_BATCH_EXECUTION_4_2_0", "POLICY_ID_INVALID")

    batch = data.get("batch", {})
    require(batch.get("size") == 5 and batch.get("exact") is True, "BATCH_MUST_BE_EXACTLY_FIVE")
    require(batch.get("author_same_context_required") is True, "WEB_SAME_CONTEXT_REQUIRED")
    require(batch.get("each_chapter_self_check_must_pass_before_advance") is True, "WEB_SELF_CHECK_PASS_GATE_REQUIRED")
    require(batch.get("server_pass_and_push_required_before_next") is False, "SERVER_PASS_MUST_NOT_AUTO_PUSH")
    require(batch.get("server_review_pass_required_before_human_gate") is True, "SERVER_REVIEW_PASS_GATE_REQUIRED")
    require(batch.get("human_approval_required_before_git") is True, "HUMAN_APPROVAL_BEFORE_GIT_REQUIRED")
    require(batch.get("five_server_chapter_pass_results_required_before_next") is True, "FIVE_CHAPTER_PASS_RESULTS_REQUIRED")
    require(batch.get("next_batch_gate") == "HUMAN_APPROVED_AND_PUSHED", "NEXT_BATCH_GATE_INVALID")

    transport = data.get("transport", {})
    require(transport.get("author_to_reviewer") == "SERVER_LOCAL_REVIEW_WORKSPACE", "SERVER_LOCAL_TRANSPORT_REQUIRED")
    require(transport.get("candidate_git_transport") == "FORBIDDEN", "CANDIDATE_GIT_TRANSPORT_MUST_BE_FORBIDDEN")
    require(transport.get("server_to_git_after_pass") == "FORBIDDEN_UNTIL_EXPLICIT_HUMAN_APPROVAL", "SERVER_GIT_AFTER_PASS_MUST_BE_FORBIDDEN")
    require(transport.get("server_to_git_after_human_approval") == "DIRECT_PUSH_ORIGIN_MAIN", "SERVER_GIT_AFTER_HUMAN_APPROVAL_INVALID")
    require(transport.get("git_autowatch") == "DISABLED", "GIT_AUTOWATCH_MUST_BE_DISABLED")

    context = data.get("author_context", {})
    require(context.get("load_from_git_once_per_batch") is True, "BATCH_BASELINE_LOAD_REQUIRED")
    require(context.get("recent_full_formal_chapters") == 5, "RECENT_FULL_CHAPTER_COUNT_MUST_BE_5")
    require(context.get("maintain_in_memory_batch_fact_delta_each_chapter") is True, "IN_BATCH_MEMORY_REQUIRED")
    require(context.get("cross_session_unsubmitted_batch_forbidden") is True, "CROSS_SESSION_UNSUBMITTED_BATCH_MUST_BE_FORBIDDEN")
    require(context.get("on_context_loss") == "RESTART_FROM_LAST_APPROVED_MAIN_BOUNDARY", "CONTEXT_LOSS_POLICY_INVALID")

    codex = data.get("server_agy", {})
    require(codex.get("review_every_chapters") == 5, "SERVER_CODEX_REVIEW_INTERVAL_MUST_BE_5")
    require(codex.get("isolated_quality_review_may_modify_prose") is False, "ISOLATED_REVIEW_PROSE_EDIT_FORBIDDEN")
    require(codex.get("ordinary_per_chapter_call_forbidden") is True, "ORDINARY_PER_CHAPTER_MODEL_CALL_MUST_BE_FORBIDDEN")
    require(codex.get("model") == "gemini-3.1-pro-high", "SERVER_REVIEW_MODEL_MUST_BE_AGY_PRO_HIGH")
    require(codex.get("reasoning") == "high", "SERVER_REVIEW_REASONING_MUST_BE_HIGH")

    git = data.get("git", {})
    require(git.get("approved_history_branch") == "main", "APPROVED_HISTORY_BRANCH_MUST_BE_MAIN")
    require(git.get("production_branch_transport") == "DEPRECATED_NOT_USED", "PRODUCTION_BRANCH_TRANSPORT_MUST_BE_DEPRECATED")
    require(git.get("author_git_writes") == "FORBIDDEN", "WEB_GIT_WRITES_MUST_BE_FORBIDDEN")
    require(git.get("server_commit_scope") == "ONE_HUMAN_APPROVED_FIVE_CHAPTER_BATCH_PLUS_APPROVAL_RECEIPT", "SERVER_COMMIT_SCOPE_INVALID")


def validate_unique_branch_alignment(unique: dict[str, Any], long_batch: dict[str, Any], workflow_version: str) -> None:
    require(unique.get("status") == "HISTORICAL_DEPRECATED_FOR_4_2_0", "LEGACY_BRANCH_POLICY_MUST_BE_DEPRECATED")
    require(unique.get("active_for_new_production") is False, "LEGACY_BRANCH_POLICY_MUST_BE_INACTIVE")
    require(unique.get("deprecated_by") == "workflow/current/AGY_SERVER_BATCH_POLICY.json", "LEGACY_BRANCH_REPLACEMENT_MISMATCH")
    require((long_batch.get("git") or {}).get("production_branch_transport") == "DEPRECATED_NOT_USED", "CURRENT_POLICY_STILL_USES_PRODUCTION_BRANCH")


def validate_project_upload_defaults(state: dict[str, Any]) -> None:
    phase = str(state.get("phase") or "")
    upload_status = state.get("publication_upload_status")
    auto_upload = state.get("auto_upload_to_drafts")
    if phase in PRODUCTION_PHASES:
        require(str(upload_status or "").startswith("MANUAL_UPLOAD_ONLY"), "ACTIVE_PROJECT_NOT_MANUAL_UPLOAD_ONLY")
        require(auto_upload is False, "ACTIVE_PROJECT_AUTO_UPLOAD_MUST_BE_FALSE")
        return
    if upload_status is not None:
        require(str(upload_status).startswith("MANUAL_UPLOAD_ONLY"), "PREPRODUCTION_UPLOAD_STATUS_UNSAFE")
    if auto_upload is not None:
        require(auto_upload is False, "PREPRODUCTION_AUTO_UPLOAD_UNSAFE")


def validate_publication_default_migration(root: Path, state: dict[str, Any]) -> None:
    ref = state.get("publication_safety_default_migration_ref")
    if ref is None:
        return
    require(isinstance(ref, str) and ref.startswith("novels/") and "/audits/" in ref, "PUBLICATION_DEFAULT_MIGRATION_REF_INVALID")
    path = root / ref
    require(path.is_file(), "PUBLICATION_DEFAULT_MIGRATION_RECEIPT_MISSING")
    receipt = read_json(path)
    project_path = str(path.relative_to(root)).split("/audits/", 1)[0]
    expected_state_ref = project_path + "/工程元数据/PROJECT_STATE.json"
    require(receipt.get("schema_version") == "1.0", "PUBLICATION_DEFAULT_MIGRATION_SCHEMA_INVALID")
    require(receipt.get("receipt_type") == "PROJECT_STATE_PUBLICATION_SAFE_DEFAULT_MIGRATION", "PUBLICATION_DEFAULT_MIGRATION_TYPE_INVALID")
    receipt_id = receipt.get("receipt_id")
    require(isinstance(receipt_id, str) and receipt_id and all(c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for c in receipt_id), "PUBLICATION_DEFAULT_MIGRATION_RECEIPT_ID_INVALID")
    require(path.name == f"PROJECT_STATE_PUBLICATION_DEFAULT_MIGRATION_{receipt_id}.json", "PUBLICATION_DEFAULT_MIGRATION_RECEIPT_PATH_INVALID")
    require(receipt.get("result") == "PASS" and receipt.get("project_id") == state.get("project_id"), "PUBLICATION_DEFAULT_MIGRATION_ID_INVALID")
    require(receipt.get("project_path") == project_path, "PUBLICATION_DEFAULT_MIGRATION_PROJECT_PATH_INVALID")
    require(receipt.get("state_ref") == expected_state_ref, "PUBLICATION_DEFAULT_MIGRATION_STATE_REF_INVALID")
    require(isinstance(receipt.get("reason"), str) and receipt["reason"].strip(), "PUBLICATION_DEFAULT_MIGRATION_REASON_MISSING")
    require(isinstance(receipt.get("production_branch"), str) and receipt["production_branch"].startswith("novel/"), "PUBLICATION_DEFAULT_MIGRATION_BRANCH_INVALID")
    require(isinstance(receipt.get("expected_branch_sha"), str) and len(receipt["expected_branch_sha"]) == 40 and all(c in "0123456789abcdef" for c in receipt["expected_branch_sha"]), "PUBLICATION_DEFAULT_MIGRATION_BRANCH_SHA_INVALID")
    require(isinstance(receipt.get("state_before_sha256"), str) and len(receipt["state_before_sha256"]) == 64 and all(c in "0123456789abcdef" for c in receipt["state_before_sha256"]), "PUBLICATION_DEFAULT_MIGRATION_BEFORE_SHA_INVALID")
    require(isinstance(receipt.get("state_after_sha256"), str) and len(receipt["state_after_sha256"]) == 64 and all(c in "0123456789abcdef" for c in receipt["state_after_sha256"]), "PUBLICATION_DEFAULT_MIGRATION_AFTER_SHA_INVALID")
    require(receipt.get("before_fields") == {"publication_upload_status": None, "auto_upload_to_drafts": None}, "PUBLICATION_DEFAULT_MIGRATION_BEFORE_VALUES_INVALID")
    require(receipt.get("after_fields") == {"publication_upload_status": "MANUAL_UPLOAD_ONLY", "auto_upload_to_drafts": False}, "PUBLICATION_DEFAULT_MIGRATION_VALUES_INVALID")
    require(receipt.get("canonical_policy_ref") == POLICY_REF.as_posix(), "PUBLICATION_DEFAULT_MIGRATION_POLICY_REF_INVALID")
    require(receipt.get("story_or_review_artifacts_modified") is False, "PUBLICATION_DEFAULT_MIGRATION_SCOPE_INVALID")
    require(isinstance(receipt.get("state_after_updated_at"), str) and receipt["state_after_updated_at"], "PUBLICATION_DEFAULT_MIGRATION_STATE_TIME_INVALID")
    require(isinstance(receipt.get("created_at"), str) and receipt["created_at"], "PUBLICATION_DEFAULT_MIGRATION_CREATED_AT_INVALID")
    projection = {
        "project_id": state.get("project_id"),
        "publication_safety_default_migration_ref": ref,
        "publication_upload_status": state.get("publication_upload_status"),
        "auto_upload_to_drafts": state.get("auto_upload_to_drafts"),
    }
    projection_sha = hashlib.sha256(json.dumps(
        projection, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")).hexdigest()
    require(projection_sha == receipt.get("state_after_projection_sha256"), "PUBLICATION_DEFAULT_MIGRATION_PROJECTION_MISMATCH")


def validate_repository(root: Path, *, repository_only: bool = False) -> dict[str, Any]:
    version = load_version(root)
    workflow_version = version["canonical_workflow_version"]
    policy_path = root / POLICY_REF
    unique_path = root / UNIQUE_POLICY_REF
    require(policy_path.is_file(), "POLICY_FILE_MISSING")
    require(unique_path.is_file(), "UNIQUE_POLICY_FILE_MISSING")
    data = read_json(policy_path)
    unique = read_json(unique_path)
    validate_config(data, workflow_version)
    validate_unique_branch_alignment(unique, data, workflow_version)
    missing = [path.as_posix() for path in REQUIRED_FILES if not (root / path).is_file()]
    require(not missing, f"REQUIRED_EXECUTION_FILES_MISSING:{','.join(missing)}")

    if repository_only:
        current = read_json(root / "CURRENT.json")
        registry = load_registry(root, current)
        require(not registry.get("projects"), "REPOSITORY_ONLY_REQUIRES_EMPTY_REGISTRY")
        require(all((current.get("system") or {}).get(key) is None for key in
                    ("active_project_id", "active_project_path", "project_state_ref")),
                "REPOSITORY_ONLY_REQUIRES_NO_ACTIVE_PROJECT")
        return {"result": "PASS", "validation_scope": "REPOSITORY_ONLY_NO_NOVEL",
                "workflow_version": workflow_version, "policy_id": data["policy_id"],
                "batch_size": 5, "transport": data["transport"]["author_to_reviewer"]}
    current, registry, active = active_project_record(root)
    active_project_id = (current.get("system") or {}).get("active_project_id")
    state = read_json(root / active["project_state_ref"])
    require(state.get("project_id") == active_project_id, "ACTIVE_PROJECT_STATE_MISMATCH")
    validate_publication_default_migration(root, state)
    legacy_registered = {
        row.get("production_branch") for row in registry.get("projects", [])
        if isinstance(row, dict) and row.get("project_status") == "ACTIVE_PRODUCTION" and row.get("production_branch")
    }
    validate_project_upload_defaults(state)
    ruleset = read_json(root / version["effective_ruleset_manifest"])
    require(ruleset.get("workflow_version") == workflow_version, "RULESET_WORKFLOW_VERSION_MISMATCH")
    require((ruleset.get("long_batch_execution_policy") or POLICY_REF.as_posix()) == POLICY_REF.as_posix(), "RULESET_LONG_BATCH_POLICY_REF_MISMATCH")
    return {
        "result": "PASS",
        "workflow_version": workflow_version,
        "policy_id": data["policy_id"],
        "legacy_branch_policy_id": unique["policy_id"],
        "legacy_branch_policy_status": unique["status"],
        "batch_size": 5,
        "transport": data["transport"]["author_to_reviewer"],
        "server_review_model": data["server_agy"]["model"],
        "server_review_every_chapters": data["server_agy"]["review_every_chapters"],
        "active_project_id": active_project_id,
        "legacy_registered_production_branches": sorted(legacy_registered),
        "project_phase": state.get("phase"),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--repository-only", action="store_true")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    try:
        result = validate_repository(root, repository_only=args.repository_only)
    except (PolicyError, KeyError, json.JSONDecodeError, FileNotFoundError, ValueError) as exc:
        print(json.dumps({"result": "BLOCKED", "code": str(exc)}, ensure_ascii=False, indent=2))
        raise SystemExit(1)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
