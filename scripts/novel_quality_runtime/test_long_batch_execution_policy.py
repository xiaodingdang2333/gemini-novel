from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import tempfile
from pathlib import Path

MODULE_PATH = Path(__file__).with_name("validate_long_batch_execution_policy.py")
spec = importlib.util.spec_from_file_location("long_batch_validator", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


def root_dir() -> Path:
    return Path(__file__).resolve().parents[2]


def canonical_version() -> str:
    return json.loads((root_dir() / "VERSION.json").read_text(encoding="utf-8"))["canonical_workflow_version"]


def load_policy() -> dict:
    return json.loads((root_dir() / module.POLICY_REF).read_text(encoding="utf-8"))


def load_unique_policy() -> dict:
    return json.loads((root_dir() / module.UNIQUE_POLICY_REF).read_text(encoding="utf-8"))


def expect_blocked(data: dict, expected: str) -> None:
    try:
        module.validate_config(data, canonical_version())
    except module.PolicyError as exc:
        assert expected in str(exc), (expected, exc)
    else:
        raise AssertionError(f"expected PolicyError containing {expected}")


def expect_alignment_blocked(unique: dict, long_batch: dict, expected: str) -> None:
    try:
        module.validate_unique_branch_alignment(unique, long_batch, canonical_version())
    except module.PolicyError as exc:
        assert expected in str(exc), (expected, exc)
    else:
        raise AssertionError(f"expected PolicyError containing {expected}")


def expect_state_blocked(state: dict, expected: str) -> None:
    try:
        module.validate_project_upload_defaults(state)
    except module.PolicyError as exc:
        assert expected in str(exc), (expected, exc)
    else:
        raise AssertionError(f"expected PolicyError containing {expected}")


def main() -> None:
    policy = load_policy()
    unique = load_unique_policy()
    version = canonical_version()
    module.validate_config(policy, version)
    module.validate_unique_branch_alignment(unique, policy, version)
    assert policy["context_window"]["machine_checkpoint_every_chapters"] == 5
    assert policy["context_window"]["server_codex_review_every_chapters"] == 10
    assert policy["server_codex"]["ordinary_chapter_review_forbidden"] is True
    assert policy["server_codex"]["opening_ch001_ch003_review_forbidden"] is True

    changed = copy.deepcopy(policy)
    changed["workflow_version"] = "0.0.0"
    expect_blocked(changed, "POLICY_WORKFLOW_VERSION_MISMATCH")

    changed = copy.deepcopy(policy)
    changed["long_task"]["default_batch_size"] = 10
    expect_blocked(changed, "BATCH_SIZE_MUST_BE_5")

    changed = copy.deepcopy(policy)
    changed["long_task"]["one_task_one_branch"] = True
    expect_blocked(changed, "NOVEL_TASK_BRANCH_OR_PR_MUST_BE_DISABLED:one_task_one_branch")

    changed = copy.deepcopy(policy)
    changed["long_task"]["task_branch_creation"] = True
    expect_blocked(changed, "NOVEL_TASK_BRANCH_OR_PR_MUST_BE_DISABLED:task_branch_creation")

    changed = copy.deepcopy(policy)
    changed["long_task"]["one_task_one_pull_request"] = True
    expect_blocked(changed, "NOVEL_TASK_BRANCH_OR_PR_MUST_BE_DISABLED:one_task_one_pull_request")

    changed = copy.deepcopy(policy)
    changed["git_transport"]["batch_target"] = "TASK_BRANCH"
    expect_blocked(changed, "BATCH_TARGET_MUST_BE_REGISTERED_PRODUCTION_BRANCH")

    changed = copy.deepcopy(policy)
    changed["git_transport"]["per_batch_sequence"][-1] = "MOVE_TASK_BRANCH_REF"
    expect_blocked(changed, "INVALID_BATCH_GIT_SEQUENCE")

    changed = copy.deepcopy(policy)
    changed["branch_lifecycle"]["allowed_non_default_branches_while_running"] = "REGISTERED_ACTIVE_PRODUCTION_BRANCHES_PLUS_OPEN_TASK_HEADS"
    expect_blocked(changed, "RUNNING_BRANCH_POLICY_MUST_REMAIN_ONE_BOOK_ONE_BRANCH")

    changed = copy.deepcopy(policy)
    changed["context_window"]["reload_all_historical_prose_for_normal_continuation"] = True
    expect_blocked(changed, "FULL_HISTORY_RELOAD_MUST_BE_DISABLED")

    changed = copy.deepcopy(policy)
    changed["context_window"]["required_current_context"].remove("CURRENT_STORY_STAGE")
    expect_blocked(changed, "LONG_BATCH_CONTEXT_INCOMPLETE")

    changed_unique = copy.deepcopy(unique)
    changed_unique["web_chatgpt_rules"]["batch_branch_creation"] = "ALLOWED"
    expect_alignment_blocked(changed_unique, policy, "UNIQUE_POLICY_BATCH_BRANCH_NOT_FORBIDDEN")

    changed_unique = copy.deepcopy(unique)
    changed_unique["long_batch_invariants"]["task_branch_creation"] = "ALLOWED"
    expect_alignment_blocked(changed_unique, policy, "UNIQUE_LONG_BATCH_TASK_BRANCH_NOT_FORBIDDEN")

    changed_unique = copy.deepcopy(unique)
    changed_unique["server_rules"]["create_task_branch_for_long_batch"] = True
    expect_alignment_blocked(changed_unique, policy, "SERVER_TASK_BRANCH_CREATION_MUST_BE_FALSE")

    changed = copy.deepcopy(policy)
    changed["publication"]["auto_upload_to_drafts"] = True
    expect_blocked(changed, "AUTO_UPLOAD_MUST_BE_FALSE")

    changed = copy.deepcopy(policy)
    changed["long_task"]["batch_commit_does_not_merge_chapter_evidence"] = False
    expect_blocked(changed, "batch_commit_does_not_merge_chapter_evidence")

    module.validate_project_upload_defaults({"phase": "P1_PROJECT_BRIEF"})
    module.validate_project_upload_defaults({"phase": "P3_BOOK_DIRECTION", "publication_upload_status": "MANUAL_UPLOAD_ONLY", "auto_upload_to_drafts": False})
    expect_state_blocked({"phase": "P3_BOOK_DIRECTION", "auto_upload_to_drafts": True}, "PREPRODUCTION_AUTO_UPLOAD_UNSAFE")
    expect_state_blocked({"phase": "P7_CHAPTER_PRODUCTION"}, "ACTIVE_PROJECT_NOT_MANUAL_UPLOAD_ONLY")
    module.validate_project_upload_defaults({"phase": "P7_CHAPTER_PRODUCTION", "publication_upload_status": "MANUAL_UPLOAD_ONLY", "auto_upload_to_drafts": False})

    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        state_ref = "novels/demo/工程元数据/PROJECT_STATE.json"
        receipt_ref = "novels/demo/audits/PROJECT_STATE_PUBLICATION_DEFAULT_MIGRATION_TEST.json"
        state = {
            "project_id": "demo",
            "publication_upload_status": "MANUAL_UPLOAD_ONLY",
            "auto_upload_to_drafts": False,
            "publication_safety_default_migration_ref": receipt_ref,
        }
        state_path = root / state_ref
        state_path.parent.mkdir(parents=True)
        state_path.write_text(json.dumps(state), encoding="utf-8")
        receipt = {
            "schema_version": "1.0",
            "receipt_type": "PROJECT_STATE_PUBLICATION_SAFE_DEFAULT_MIGRATION",
            "receipt_id": "TEST",
            "result": "PASS",
            "project_id": "demo",
            "project_path": "novels/demo",
            "production_branch": "novel/demo",
            "state_ref": state_ref,
            "reason": "legacy omission",
            "expected_branch_sha": "a" * 40,
            "state_before_sha256": "b" * 64,
            "canonical_policy_ref": module.POLICY_REF.as_posix(),
            "state_after_sha256": hashlib.sha256(state_path.read_bytes()).hexdigest(),
            "state_after_updated_at": "2026-08-31T00:00:00+00:00",
            "created_at": "2026-08-31T00:00:00+00:00",
            "before_fields": {"publication_upload_status": None, "auto_upload_to_drafts": None},
            "after_fields": {"publication_upload_status": "MANUAL_UPLOAD_ONLY", "auto_upload_to_drafts": False},
            "story_or_review_artifacts_modified": False,
        }
        projection = {key: state.get(key) for key in (
            "project_id", "publication_safety_default_migration_ref",
            "publication_upload_status", "auto_upload_to_drafts",
        )}
        receipt["state_after_projection_sha256"] = hashlib.sha256(json.dumps(
            projection, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")).hexdigest()
        receipt_path = root / receipt_ref
        receipt_path.parent.mkdir(parents=True)
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
        module.validate_publication_default_migration(root, state)
        state["formal_until"] = 10
        state_path.write_text(json.dumps(state), encoding="utf-8")
        module.validate_publication_default_migration(root, state)
        receipt["state_after_projection_sha256"] = "0" * 64
        receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
        try:
            module.validate_publication_default_migration(root, state)
        except module.PolicyError as exc:
            assert str(exc) == "PUBLICATION_DEFAULT_MIGRATION_PROJECTION_MISMATCH"
        else:
            raise AssertionError("tampered migration receipt must fail closed")

    print("LONG_BATCH_EXECUTION_POLICY_TESTS_PASS")


if __name__ == "__main__":
    main()
