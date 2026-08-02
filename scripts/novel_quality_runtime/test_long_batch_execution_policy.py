from __future__ import annotations

import copy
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


def expect_blocked(data: dict, expected: str) -> None:
    try:
        module.validate_config(data, canonical_version())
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
    version = canonical_version()
    module.validate_config(policy, version)

    changed = copy.deepcopy(policy)
    changed["workflow_version"] = "0.0.0"
    expect_blocked(changed, "POLICY_WORKFLOW_VERSION_MISMATCH")

    changed = copy.deepcopy(policy)
    changed["long_task"]["default_batch_size"] = 10
    expect_blocked(changed, "BATCH_SIZE_MUST_BE_5")

    changed = copy.deepcopy(policy)
    changed["context_window"]["reload_all_historical_prose_for_normal_continuation"] = True
    expect_blocked(changed, "FULL_HISTORY_RELOAD_MUST_BE_DISABLED")

    changed = copy.deepcopy(policy)
    changed["context_window"]["required_current_context"].remove("CURRENT_STORY_STAGE")
    expect_blocked(changed, "LONG_BATCH_CONTEXT_INCOMPLETE")

    changed = copy.deepcopy(policy)
    changed["long_task"]["delete_task_branch_after_pull_request_closed"] = False
    expect_blocked(changed, "delete_task_branch_after_pull_request_closed")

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
        (root / module.POLICY_REF.parent).mkdir(parents=True)
        (root / module.POLICY_REF).write_text(json.dumps(policy, ensure_ascii=False), encoding="utf-8")
        try:
            module.validate_repository(root)
        except (module.PolicyError, FileNotFoundError) as exc:
            assert "REQUIRED_EXECUTION_FILES_MISSING" in str(exc) or "VERSION.json" in str(exc)
        else:
            raise AssertionError("repository validation should fail without required files")

    print("LONG_BATCH_EXECUTION_POLICY_TESTS_PASS")


if __name__ == "__main__":
    main()
