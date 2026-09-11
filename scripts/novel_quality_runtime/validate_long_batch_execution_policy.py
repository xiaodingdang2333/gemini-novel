from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from workflow_common import active_project_record, load_version, read_json

POLICY_REF = Path("workflow/current/LONG_BATCH_EXECUTION_POLICY.json")
UNIQUE_POLICY_REF = Path("workflow/current/UNIQUE_PRODUCTION_BRANCH_POLICY.json")
REQUIRED_FILES = (
    UNIQUE_POLICY_REF,
    Path("scripts/maintenance/cleanup_remote_branches.py"),
    Path(".github/workflows/remote-branch-lifecycle.yml"),
    Path(".github/workflows/long-batch-execution-policy.yml"),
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
    require(data.get("applies_to") == "ALL_CURRENT_AND_MIGRATED_NOVEL_PROJECTS", "SCOPE_NOT_CURRENT")
    require(data.get("quality_ruleset_relationship") == "EXECUTION_TRANSPORT_ONLY_DOES_NOT_WEAKEN_CURRENT_QUALITY_GATES", "QUALITY_GATES_MAY_BE_WEAKENED")
    require(data.get("branch_policy_ref") == UNIQUE_POLICY_REF.as_posix(), "UNIQUE_BRANCH_POLICY_REF_MISMATCH")

    long_task = data.get("long_task", {})
    require(long_task.get("minimum_chapter_count") == 6, "LONG_TASK_THRESHOLD_MUST_BE_6")
    require(long_task.get("default_batch_size") == 5, "BATCH_SIZE_MUST_BE_5")
    require(long_task.get("one_book_one_production_branch") is True, "ONE_BOOK_ONE_PRODUCTION_BRANCH_REQUIRED")
    for key in (
        "one_task_one_branch",
        "one_task_one_pull_request",
        "task_branch_creation",
        "task_pull_request_creation",
        "open_draft_pull_request_immediately",
        "full_ci_only_when_pull_request_ready",
        "auto_merge_after_required_ci_passes",
        "delete_task_branch_after_pull_request_closed",
    ):
        require(long_task.get(key) is False, f"NOVEL_TASK_BRANCH_OR_PR_MUST_BE_DISABLED:{key}")
    require(long_task.get("full_ci_on_registered_production_branch") is True, "FULL_CI_MUST_RUN_ON_REGISTERED_PRODUCTION_BRANCH")
    for key in (
        "each_chapter_keeps_independent_task_authorization_evidence_and_transaction",
        "batch_commit_does_not_merge_chapter_evidence",
    ):
        require(long_task.get(key) is True, f"LONG_TASK_FLAG_REQUIRED:{key}")

    transport = data.get("git_transport", {})
    require(transport.get("mode") == "GITHUB_GIT_DATA_API", "GIT_DATA_API_REQUIRED")
    require(transport.get("batch_target") == "REGISTERED_ACTIVE_PRODUCTION_BRANCH", "BATCH_TARGET_MUST_BE_REGISTERED_PRODUCTION_BRANCH")
    require(transport.get("forbid_per_file_commits_for_long_tasks") is True, "PER_FILE_LONG_TASK_COMMITS_NOT_FORBIDDEN")
    require(transport.get("forbid_task_branch_creation") is True, "TASK_BRANCH_CREATION_NOT_FORBIDDEN")
    require(
        transport.get("per_batch_sequence") == [
            "CREATE_BLOBS",
            "CREATE_TREE_FROM_CURRENT_PRODUCTION_TREE",
            "CREATE_ONE_COMMIT_FOR_BATCH",
            "MOVE_REGISTERED_PRODUCTION_BRANCH_REF",
        ],
        "INVALID_BATCH_GIT_SEQUENCE",
    )

    context = data.get("context_window", {})
    require(context.get("recent_full_chapter_count") == 5, "RECENT_FULL_CHAPTER_COUNT_MUST_BE_5")
    require(context.get("hot_state_refresh_every_chapters") == 5, "HOT_STATE_REFRESH_MUST_BE_5")
    require(context.get("machine_checkpoint_every_chapters") == 5, "MACHINE_CHECKPOINT_MUST_BE_5")
    require(context.get("server_codex_review_every_chapters") == 10, "SERVER_CODEX_REVIEW_MUST_BE_10")
    require(context.get("web_session_handoff_every_chapters_for_new_projects") == 0, "MID_CYCLE_WEB_HANDOFF_MUST_BE_DISABLED")
    require(context.get("volume_deep_review_at_volume_end") is True, "VOLUME_DEEP_REVIEW_REQUIRED")
    require(context.get("full_book_review_every_chapters") == 100, "FULL_BOOK_REVIEW_MUST_BE_100")
    require(context.get("reload_all_historical_prose_for_normal_continuation") is False, "FULL_HISTORY_RELOAD_MUST_BE_DISABLED")
    expected_context = {
        "VERSION_AND_CURRENT_RULESET", "PROJECT_STATE", "LOCKED_MASTER_PLAN",
        "CURRENT_VOLUME_PLAN", "CURRENT_STORY_STAGE", "PROJECT_REQUIREMENTS_WHEN_ENABLED",
        "BOOK_VOICE_CARD_WHEN_AVAILABLE", "HOT_STATE", "PREVIOUS_FORMAL_CHAPTER",
        "FACT_LEDGER", "OPEN_DEBTS", "CHARACTER_KNOWLEDGE_BOUNDARIES",
        "FORESHADOWING_REGISTRY", "LONG_TERM_MEMORY", "BATCH_WORKING_MEMORY",
    }
    require(expected_context.issubset(set(context.get("required_current_context") or [])), "LONG_BATCH_CONTEXT_INCOMPLETE")

    lifecycle = data.get("branch_lifecycle", {})
    require(lifecycle.get("default_branch") == "main", "DEFAULT_BRANCH_MUST_BE_MAIN")
    require(lifecycle.get("active_task_definition") == "REGISTERED_ACTIVE_PRODUCTION_BRANCH", "ACTIVE_TASK_BRANCH_DEFINITION_INVALID")
    require(lifecycle.get("registered_active_production_branches_source") == "workflow/PROJECT_REGISTRY.json", "REGISTERED_PRODUCTION_SOURCE_INVALID")
    require(lifecycle.get("allowed_non_default_branches_when_idle") == "REGISTERED_ACTIVE_PRODUCTION_BRANCHES_ONLY", "IDLE_REGISTERED_PRODUCTION_BRANCH_POLICY_INVALID")
    require(lifecycle.get("allowed_non_default_branches_while_running") == "REGISTERED_ACTIVE_PRODUCTION_BRANCHES_ONLY", "RUNNING_BRANCH_POLICY_MUST_REMAIN_ONE_BOOK_ONE_BRANCH")
    require(lifecycle.get("temporary_task_branch_action") == "FORBIDDEN_AND_DELETE_AFTER_SHA_VERIFIED_MIGRATION", "TEMPORARY_TASK_BRANCH_ACTION_INVALID")
    require(lifecycle.get("registered_active_production_branch_action") == "KEEP_UNTIL_PROJECT_INACTIVE_OR_REBOUND", "REGISTERED_PRODUCTION_BRANCH_LIFECYCLE_INVALID")

    publication = data.get("publication", {})
    require(publication.get("default_mode") == "MANUAL_USER_UPLOAD", "MANUAL_UPLOAD_MUST_BE_DEFAULT")
    require(publication.get("auto_upload_to_drafts") is False, "AUTO_UPLOAD_MUST_BE_FALSE")
    require(publication.get("publication_readiness_is_not_a_prose_quality_blocker") is True, "PUBLICATION_MUST_NOT_BLOCK_PROSE_READY")
    require(publication.get("upload_source_must_be_formal_validated_exact_blob") is True, "UPLOAD_SOURCE_MUST_BE_VALIDATED_FORMAL")
    require(publication.get("public_publish_requires_separate_user_authorization") is True, "PUBLIC_PUBLISH_AUTHORIZATION_REQUIRED")

    codex = data.get("server_codex", {})
    require(codex.get("server_writing_requires_explicit_user_authorization") is True, "SERVER_WRITING_CODEX_AUTHORIZATION_REQUIRED")
    require(codex.get("isolated_quality_review_authorized_by_workflow_and_project_manifest") is True, "ISOLATED_REVIEW_NOT_AUTHORIZED")
    require(codex.get("isolated_quality_review_may_modify_prose") is False, "ISOLATED_REVIEW_PROSE_EDIT_FORBIDDEN")
    require(codex.get("isolated_quality_review_requires_calibration") is True, "ISOLATED_REVIEW_CALIBRATION_REQUIRED")
    require(codex.get("isolated_quality_review_uses_whitelist_packet_only") is True, "ISOLATED_REVIEW_WHITELIST_REQUIRED")
    require(codex.get("review_every_chapters") == 10, "SERVER_CODEX_REVIEW_INTERVAL_MUST_BE_10")
    require(codex.get("ordinary_chapter_review_forbidden") is True, "SERVER_CODEX_ORDINARY_CHAPTER_REVIEW_NOT_FORBIDDEN")
    require(codex.get("opening_ch001_ch003_review_forbidden") is True, "SERVER_CODEX_OPENING_REVIEW_NOT_FORBIDDEN")
    require(codex.get("five_chapter_review_forbidden") is True, "SERVER_CODEX_FIVE_CHAPTER_REVIEW_NOT_FORBIDDEN")
    require(data.get("fallback", {}).get("small_task_max_chapters") == 5, "SMALL_TASK_MAX_MUST_BE_5")


def validate_unique_branch_alignment(unique: dict[str, Any], long_batch: dict[str, Any], workflow_version: str) -> None:
    require(unique.get("workflow_version") == workflow_version, "UNIQUE_POLICY_WORKFLOW_VERSION_MISMATCH")
    require(unique.get("status") == "CANONICAL_ACTIVE", "UNIQUE_POLICY_NOT_CANONICAL")
    require(unique.get("rule") == "ONE_NOVEL_AT_MOST_ONE_ACTIVE_PRODUCTION_BRANCH", "UNIQUE_POLICY_RULE_INVALID")
    require(unique.get("production_branch_name_formula") == "novel/<confirmed_book_title>", "PRODUCTION_BRANCH_FORMULA_INVALID")
    require(unique.get("long_batch_execution_policy_ref") == POLICY_REF.as_posix(), "UNIQUE_POLICY_LONG_BATCH_REF_MISMATCH")
    web = unique.get("web_chatgpt_rules", {})
    require(web.get("batch_branch_creation") == "FORBIDDEN", "UNIQUE_POLICY_BATCH_BRANCH_NOT_FORBIDDEN")
    require(web.get("chapter_range_in_branch_name") == "FORBIDDEN", "UNIQUE_POLICY_CHAPTER_RANGE_BRANCH_NOT_FORBIDDEN")
    require(web.get("review_fix_qa_branch_creation") == "FORBIDDEN", "UNIQUE_POLICY_REVIEW_FIX_QA_BRANCH_NOT_FORBIDDEN")
    invariants = unique.get("long_batch_invariants", {})
    require(invariants.get("batch_branch_creation") == "FORBIDDEN", "UNIQUE_LONG_BATCH_BATCH_BRANCH_NOT_FORBIDDEN")
    require(invariants.get("task_branch_creation") == "FORBIDDEN", "UNIQUE_LONG_BATCH_TASK_BRANCH_NOT_FORBIDDEN")
    require(invariants.get("task_pull_request_creation") == "FORBIDDEN_FOR_NOVEL_PRODUCTION", "UNIQUE_LONG_BATCH_TASK_PR_NOT_FORBIDDEN")
    require(invariants.get("batch_target") == "REGISTERED_ACTIVE_PRODUCTION_BRANCH", "UNIQUE_LONG_BATCH_TARGET_INVALID")
    require((unique.get("server_rules") or {}).get("create_task_branch_for_long_batch") is False, "SERVER_TASK_BRANCH_CREATION_MUST_BE_FALSE")
    require((long_batch.get("long_task") or {}).get("one_book_one_production_branch") is True, "CROSS_POLICY_ONE_BOOK_ONE_BRANCH_MISMATCH")
    require((long_batch.get("long_task") or {}).get("task_branch_creation") is False, "CROSS_POLICY_TASK_BRANCH_MISMATCH")
    require((long_batch.get("git_transport") or {}).get("batch_target") == invariants.get("batch_target"), "CROSS_POLICY_BATCH_TARGET_MISMATCH")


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


def validate_repository(root: Path) -> dict[str, Any]:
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

    current, registry, active = active_project_record(root)
    active_project_id = (current.get("system") or {}).get("active_project_id")
    state = read_json(root / active["project_state_ref"])
    require(state.get("project_id") == active_project_id, "ACTIVE_PROJECT_STATE_MISMATCH")
    validate_publication_default_migration(root, state)
    registered = {
        row.get("production_branch") for row in registry.get("projects", [])
        if isinstance(row, dict) and row.get("project_status") == "ACTIVE_PRODUCTION" and row.get("production_branch")
    }
    require(active.get("production_branch") in registered, "ACTIVE_PROJECT_PRODUCTION_BRANCH_NOT_REGISTERED")
    validate_project_upload_defaults(state)
    ruleset = read_json(root / version["effective_ruleset_manifest"])
    require(ruleset.get("workflow_version") == workflow_version, "RULESET_WORKFLOW_VERSION_MISMATCH")
    require((ruleset.get("long_batch_execution_policy") or POLICY_REF.as_posix()) == POLICY_REF.as_posix(), "RULESET_LONG_BATCH_POLICY_REF_MISMATCH")
    return {
        "result": "PASS",
        "workflow_version": workflow_version,
        "policy_id": data["policy_id"],
        "branch_policy_id": unique["policy_id"],
        "one_book_one_production_branch": True,
        "long_task_minimum_chapters": 6,
        "batch_size": 5,
        "recent_full_chapters": 5,
        "active_project_id": active_project_id,
        "registered_active_production_branches": sorted(registered),
        "project_phase": state.get("phase"),
    }


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    try:
        result = validate_repository(root)
    except (PolicyError, KeyError, json.JSONDecodeError, FileNotFoundError, ValueError) as exc:
        print(json.dumps({"result": "BLOCKED", "code": str(exc)}, ensure_ascii=False, indent=2))
        raise SystemExit(1)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
