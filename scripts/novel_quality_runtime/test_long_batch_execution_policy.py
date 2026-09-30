from __future__ import annotations

import copy
import importlib.util
import json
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
        raise AssertionError(expected)


def expect_alignment_blocked(unique: dict, policy: dict, expected: str) -> None:
    try:
        module.validate_unique_branch_alignment(unique, policy, canonical_version())
    except module.PolicyError as exc:
        assert expected in str(exc), (expected, exc)
    else:
        raise AssertionError(expected)


def main() -> None:
    policy = load_policy()
    unique = load_unique_policy()
    version = canonical_version()
    module.validate_config(policy, version)
    module.validate_unique_branch_alignment(unique, policy, version)
    assert policy["batch"]["size"] == 5
    assert policy["batch"]["exact"] is True
    assert policy["batch"]["each_chapter_self_check_must_pass_before_advance"] is True
    assert policy["batch"]["five_server_chapter_pass_results_required_before_next"] is True
    assert policy["transport"]["author_to_reviewer"] == "SERVER_LOCAL_REVIEW_WORKSPACE"
    assert policy["transport"]["candidate_git_transport"] == "FORBIDDEN"
    assert policy["server_agy"]["review_every_chapters"] == 5
    assert policy["server_agy"]["model"] == "gemini-3.1-pro-high"
    assert policy["server_agy"]["reasoning"] == "high"
    assert unique["active_for_new_production"] is False

    changed = copy.deepcopy(policy)
    changed["workflow_version"] = "0.0.0"
    expect_blocked(changed, "POLICY_WORKFLOW_VERSION_MISMATCH")

    changed = copy.deepcopy(policy)
    changed["batch"]["size"] = 10
    expect_blocked(changed, "BATCH_MUST_BE_EXACTLY_FIVE")

    changed = copy.deepcopy(policy)
    changed["batch"]["each_chapter_self_check_must_pass_before_advance"] = False
    expect_blocked(changed, "WEB_SELF_CHECK_PASS_GATE_REQUIRED")

    changed = copy.deepcopy(policy)
    changed["transport"]["candidate_git_transport"] = "ALLOWED"
    expect_blocked(changed, "CANDIDATE_GIT_TRANSPORT_MUST_BE_FORBIDDEN")

    changed = copy.deepcopy(policy)
    changed["transport"]["git_autowatch"] = "ENABLED"
    expect_blocked(changed, "GIT_AUTOWATCH_MUST_BE_DISABLED")

    changed = copy.deepcopy(policy)
    changed["server_agy"]["review_every_chapters"] = 10
    expect_blocked(changed, "SERVER_CODEX_REVIEW_INTERVAL_MUST_BE_5")

    changed = copy.deepcopy(policy)
    changed["server_agy"]["model"] = "other"
    expect_blocked(changed, "SERVER_REVIEW_MODEL_MUST_BE_AGY_PRO_HIGH")

    changed = copy.deepcopy(policy)
    changed["git"]["author_git_writes"] = "ALLOWED"
    expect_blocked(changed, "WEB_GIT_WRITES_MUST_BE_FORBIDDEN")

    changed_unique = copy.deepcopy(unique)
    changed_unique["active_for_new_production"] = True
    expect_alignment_blocked(changed_unique, policy, "LEGACY_BRANCH_POLICY_MUST_BE_INACTIVE")

    module.validate_project_upload_defaults({"phase": "P1_PROJECT_BRIEF"})
    module.validate_project_upload_defaults({"phase": "P7_CHAPTER_PRODUCTION", "publication_upload_status": "MANUAL_UPLOAD_ONLY", "auto_upload_to_drafts": False})
    print("LONG_BATCH_EXECUTION_POLICY_TESTS_PASS")


if __name__ == "__main__":
    main()
