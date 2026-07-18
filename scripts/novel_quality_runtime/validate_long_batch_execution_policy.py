from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

POLICY_REF = Path("workflow/v2.2-LTS/WEB_GITHUB_LONG_BATCH_POLICY.json")
REQUIRED_FILES = (
    Path("workflow/v2.2-LTS/WEB_GITHUB_LONG_BATCH_POLICY.md"),
    Path("scripts/maintenance/cleanup_remote_branches.py"),
    Path(".github/workflows/remote-branch-lifecycle.yml"),
)


class PolicyError(ValueError):
    pass


def require(condition: bool, code: str) -> None:
    if not condition:
        raise PolicyError(code)


def validate_config(data: dict[str, Any]) -> None:
    require(data.get("status") == "CANONICAL_EXECUTION_POLICY", "POLICY_NOT_CANONICAL")
    require(data.get("applies_to") == "ALL_EXISTING_AND_FUTURE_NOVEL_PROJECTS", "SCOPE_NOT_GLOBAL")

    long_task = data.get("long_task", {})
    require(long_task.get("minimum_chapter_count") == 6, "LONG_TASK_THRESHOLD_MUST_BE_6")
    require(long_task.get("default_batch_size") == 5, "BATCH_SIZE_MUST_BE_5")
    for key in (
        "one_task_one_branch",
        "one_task_one_pull_request",
        "open_draft_pull_request_immediately",
        "full_ci_only_when_pull_request_ready",
        "auto_merge_after_required_ci_passes",
        "delete_task_branch_after_pull_request_closed",
    ):
        require(long_task.get(key) is True, f"LONG_TASK_FLAG_REQUIRED:{key}")

    transport = data.get("git_transport", {})
    require(transport.get("mode") == "GITHUB_GIT_DATA_API", "GIT_DATA_API_REQUIRED")
    require(transport.get("forbid_per_file_commits_for_long_tasks") is True, "PER_FILE_LONG_TASK_COMMITS_NOT_FORBIDDEN")
    require(transport.get("per_batch_sequence") == [
        "CREATE_BLOBS",
        "CREATE_TREE_FROM_CURRENT_TASK_TREE",
        "CREATE_ONE_COMMIT_FOR_BATCH",
        "MOVE_TASK_BRANCH_REF",
    ], "INVALID_BATCH_GIT_SEQUENCE")

    context = data.get("context_window", {})
    require(context.get("recent_full_chapter_count") == 5, "RECENT_FULL_CHAPTER_COUNT_MUST_BE_5")
    require(context.get("hot_state_refresh_every_chapters") == 5, "HOT_STATE_REFRESH_MUST_BE_5")
    require(context.get("window_audit_every_chapters") == 10, "WINDOW_AUDIT_MUST_BE_10")
    require(context.get("full_book_audit_every_chapters") == 100, "FULL_BOOK_AUDIT_MUST_BE_100")
    require(context.get("reload_all_historical_prose_for_normal_continuation") is False, "FULL_HISTORY_RELOAD_MUST_BE_DISABLED")

    lifecycle = data.get("branch_lifecycle", {})
    require(lifecycle.get("default_branch") == "main", "DEFAULT_BRANCH_MUST_BE_MAIN")
    require(lifecycle.get("active_task_definition") == "HEAD_BRANCH_OF_AN_OPEN_PULL_REQUEST", "ACTIVE_TASK_MUST_BE_OPEN_PR_HEAD")
    require(lifecycle.get("allowed_non_default_branches_when_idle") == 0, "IDLE_BRANCH_COUNT_MUST_BE_ZERO")
    require(lifecycle.get("closed_or_merged_pull_request_branch_action") == "DELETE", "CLOSED_BRANCH_ACTION_MUST_DELETE")

    publication = data.get("publication", {})
    require(publication.get("default_mode") == "MANUAL_USER_UPLOAD", "MANUAL_UPLOAD_MUST_BE_DEFAULT")
    require(publication.get("auto_upload_to_drafts") is False, "AUTO_UPLOAD_MUST_BE_FALSE")
    require(publication.get("publication_readiness_is_not_a_prose_quality_blocker") is True, "PUBLICATION_MUST_NOT_BLOCK_PROSE_READY")

    fallback = data.get("fallback", {})
    require(fallback.get("small_task_max_chapters") == 5, "SMALL_TASK_MAX_MUST_BE_5")
    require(fallback.get("server_codex_must_not_be_started_without_explicit_user_authorization") is True, "SERVER_CODEX_AUTHORIZATION_REQUIRED")


def validate_repository(root: Path) -> dict[str, Any]:
    policy_path = root / POLICY_REF
    require(policy_path.is_file(), "POLICY_FILE_MISSING")
    data = json.loads(policy_path.read_text(encoding="utf-8"))
    validate_config(data)
    missing = [path.as_posix() for path in REQUIRED_FILES if not (root / path).is_file()]
    require(not missing, f"REQUIRED_EXECUTION_FILES_MISSING:{','.join(missing)}")

    current = json.loads((root / "CURRENT.json").read_text(encoding="utf-8"))
    active_project_id = current["system"]["active_project_id"]
    state_ref = current["system"]["project_state_ref"]
    state = json.loads((root / state_ref).read_text(encoding="utf-8"))
    require(state.get("project_id") == active_project_id, "ACTIVE_PROJECT_STATE_MISMATCH")
    require(state.get("publication_upload_status") == "MANUAL_UPLOAD_ONLY", "ACTIVE_PROJECT_NOT_MANUAL_UPLOAD_ONLY")

    return {
        "result": "PASS",
        "policy_id": data["policy_id"],
        "long_task_minimum_chapters": data["long_task"]["minimum_chapter_count"],
        "batch_size": data["long_task"]["default_batch_size"],
        "recent_full_chapters": data["context_window"]["recent_full_chapter_count"],
        "active_project_id": active_project_id,
    }


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    try:
        result = validate_repository(root)
    except (PolicyError, KeyError, json.JSONDecodeError) as exc:
        print(json.dumps({"result": "BLOCKED", "code": str(exc)}, ensure_ascii=False, indent=2))
        raise SystemExit(1)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
