from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path
from workflow_common import read_json


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def run(script: str, root: Path) -> None:
    subprocess.run([sys.executable, str(Path(__file__).with_name(script)), str(root)], check=True)


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    version = read_json(root / "VERSION.json")
    if version.get("canonical_workflow_version") != "3.0.0":
        fail("WORKFLOW_VERSION_MISMATCH", version.get("canonical_workflow_version"))
    if version.get("human_entry") != "workflow/3.0.0/WORKFLOW_CURRENT.md":
        fail("HUMAN_ENTRY_MISMATCH")
    if version.get("machine_entry") != "workflow/3.0.0/WORKFLOW_CURRENT.json":
        fail("MACHINE_ENTRY_MISMATCH")
    ruleset = read_json(root / version["effective_ruleset_manifest"])
    if ruleset.get("workflow_version") != "3.0.0" or ruleset.get("status") != "CANONICAL_ACTIVE":
        fail("RULESET_VERSION_OR_STATUS_MISMATCH")
    missing = [path for path in ruleset.get("required_entries", []) if not (root / path).is_file()]
    if missing:
        fail("REQUIRED_ENTRY_MISSING", missing)
    run("validate_project_state.py", root)
    run("validate_chapter_pipeline.py", root)
    print(json.dumps({
        "result": "PASS",
        "workflow_version": "3.0.0",
        "ruleset_id": ruleset.get("ruleset_id"),
        "entry_model": "ONE_HUMAN_ENTRY_ONE_MACHINE_ENTRY"
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
