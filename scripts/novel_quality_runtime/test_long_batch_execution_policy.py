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


def load_policy() -> dict:
    root = Path(__file__).resolve().parents[2]
    return json.loads((root / module.POLICY_REF).read_text(encoding="utf-8"))


def expect_blocked(data: dict, expected: str) -> None:
    try:
        module.validate_config(data)
    except module.PolicyError as exc:
        assert expected in str(exc), (expected, exc)
    else:
        raise AssertionError(f"expected PolicyError containing {expected}")


def main() -> None:
    policy = load_policy()
    module.validate_config(policy)

    changed = copy.deepcopy(policy)
    changed["long_task"]["default_batch_size"] = 10
    expect_blocked(changed, "BATCH_SIZE_MUST_BE_5")

    changed = copy.deepcopy(policy)
    changed["context_window"]["reload_all_historical_prose_for_normal_continuation"] = True
    expect_blocked(changed, "FULL_HISTORY_RELOAD_MUST_BE_DISABLED")

    changed = copy.deepcopy(policy)
    changed["long_task"]["delete_task_branch_after_pull_request_closed"] = False
    expect_blocked(changed, "delete_task_branch_after_pull_request_closed")

    changed = copy.deepcopy(policy)
    changed["publication"]["auto_upload_to_drafts"] = True
    expect_blocked(changed, "AUTO_UPLOAD_MUST_BE_FALSE")

    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        (root / module.POLICY_REF.parent).mkdir(parents=True)
        (root / module.POLICY_REF).write_text(json.dumps(policy, ensure_ascii=False), encoding="utf-8")
        try:
            module.validate_repository(root)
        except module.PolicyError as exc:
            assert "REQUIRED_EXECUTION_FILES_MISSING" in str(exc)
        else:
            raise AssertionError("repository validation should fail without required files")

    print("LONG_BATCH_EXECUTION_POLICY_TESTS_PASS")


if __name__ == "__main__":
    main()
