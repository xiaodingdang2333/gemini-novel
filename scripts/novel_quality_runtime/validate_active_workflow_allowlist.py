from __future__ import annotations

import json
import sys
from pathlib import Path

from workflow_common import load_version, read_json

POLICY_REF = Path("workflow/current/ACTIVE_WORKFLOW_ALLOWLIST.json")
WORKFLOW_DIR = Path(".github/workflows")


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    version = load_version(root)["canonical_workflow_version"]
    policy_path = root / POLICY_REF
    if not policy_path.is_file():
        fail("ACTIVE_WORKFLOW_ALLOWLIST_MISSING", POLICY_REF.as_posix())
    policy = read_json(policy_path)
    if policy.get("workflow_version") != version:
        fail("ACTIVE_WORKFLOW_ALLOWLIST_VERSION_MISMATCH", {"policy": policy.get("workflow_version"), "version": version})

    allowed = set(policy.get("allowed_workflow_files") or [])
    if not allowed or len(allowed) != len(policy.get("allowed_workflow_files") or []):
        fail("ACTIVE_WORKFLOW_ALLOWLIST_INVALID", sorted(allowed))

    workflow_dir = root / WORKFLOW_DIR
    actual = {
        path.name
        for path in workflow_dir.iterdir()
        if path.is_file() and path.suffix.lower() in {".yml", ".yaml"}
    }
    missing = sorted(allowed - actual)
    unexpected = sorted(actual - allowed)
    if missing or unexpected:
        fail("ACTIVE_WORKFLOW_SET_MISMATCH", {
            "missing_allowed_workflows": missing,
            "unexpected_active_workflows": unexpected,
            "allowed": sorted(allowed),
            "actual_count": len(actual),
        })

    print(json.dumps({
        "result": "PASS",
        "workflow_version": version,
        "active_workflow_count": len(actual),
        "active_workflows": sorted(actual),
        "historical_workflows_in_active_directory": 0,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
