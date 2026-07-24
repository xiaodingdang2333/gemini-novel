from __future__ import annotations
import json
import re
import sys
from pathlib import Path
from workflow_common import read_json

DYNAMIC_KEYS = {
    "status", "project_status", "prose_production_status", "formal_until",
    "canonical_formal_until", "current_formal_chapter", "next_chapter",
    "next_action", "formal_quality_state", "latest_ready_ref",
    "latest_commit_id", "latest_commit_status", "latest_chapter_ledger_ref",
    "latest_state_snapshot_ref", "latest_hot_state_ref", "candidate_contract_ref",
    "candidate_contract_status", "prewrite_validation_receipt_ref",
    "current_required_terminal_state", "phase", "current_arc", "current_volume_id",
    "publication_status", "upload_status", "publication_upload_status",
    "master_plan_gate_status",
}


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    version = read_json(root / "VERSION.json")
    if version.get("canonical_workflow_version") != "3.0.0":
        fail("WORKFLOW_VERSION_MISMATCH", version.get("canonical_workflow_version"))
    current = read_json(root / "CURRENT.json")
    project_id = current["system"]["active_project_id"]
    entry = current["novels"][project_id]
    state_ref = entry.get("project_state_ref")
    if not state_ref:
        fail("CURRENT_PROJECT_STATE_REF_MISSING")
    state = read_json(root / state_ref)
    if state.get("project_id") != project_id:
        fail("PROJECT_STATE_ID_MISMATCH")
    if current.get("current_task", {}).get("project_state_ref") != state_ref:
        fail("CURRENT_TASK_STATE_REF_MISMATCH")
    stale = sorted(DYNAMIC_KEYS.intersection(entry))
    if stale:
        fail("CURRENT_PROJECT_DUPLICATED_DYNAMIC_KEYS", stale)
    stale_task = sorted(DYNAMIC_KEYS.intersection(current.get("current_task", {})))
    if stale_task:
        fail("CURRENT_TASK_DUPLICATED_DYNAMIC_KEYS", stale_task)
    terminal = current.get("short_command_protocol", {}).get("current_required_terminal_state", "")
    if re.search(r"CH\d{3}", terminal):
        fail("SHORT_COMMAND_STALE_CHAPTER_ENCODED", terminal)

    project = root / state["project_path"]
    static = read_json(project / "00_PROJECT.json")
    stale_static = sorted(DYNAMIC_KEYS.intersection(static))
    if stale_static:
        fail("STATIC_PROJECT_HAS_DYNAMIC_KEYS", stale_static)
    if static.get("project_state_ref") != "工程元数据/PROJECT_STATE.json":
        fail("STATIC_PROJECT_STATE_POINTER_MISMATCH")

    registry = read_json(root / "workflow/PROJECT_REGISTRY.json")
    matches = [item for item in registry.get("projects", []) if item.get("project_id") == project_id]
    if len(matches) != 1:
        fail("PROJECT_REGISTRY_ENTRY_COUNT", len(matches))
    registered = matches[0]
    stale_registry = sorted(DYNAMIC_KEYS.intersection(registered))
    if stale_registry:
        fail("PROJECT_REGISTRY_HAS_DYNAMIC_KEYS", stale_registry)
    if registered.get("project_state_ref") != state_ref:
        fail("PROJECT_REGISTRY_STATE_POINTER_MISMATCH")

    formal_until = int(state["formal_until"])
    prose = {}
    for path in (project / "正文").glob("CH*.md"):
        match = re.match(r"CH(\d{3})_", path.name)
        if not match:
            fail("ILLEGAL_FORMAL_FILENAME", path.as_posix())
        number = int(match.group(1))
        if number in prose:
            fail("DUPLICATE_FORMAL_CHAPTER", number)
        prose[number] = path
    expected = set(range(1, formal_until + 1))
    if set(prose) != expected:
        fail("FORMAL_RANGE_MISMATCH", {"expected": sorted(expected), "actual": sorted(prose)})

    for number in sorted(expected):
        chapter = f"CH{number:03d}"
        required = [
            project / "章节合同" / f"{chapter}_CONTRACT.json",
            project / "章节授权" / f"{chapter}_PREWRITE_AUTHORIZATION.json",
            project / "章节事实账本" / f"{chapter}.json",
            project / "提交事务" / f"COMMIT_{chapter}_R1.json",
            project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json",
        ]
        missing = [path.relative_to(root).as_posix() for path in required if not path.is_file()]
        if missing:
            fail("CHAPTER_ARTIFACT_MISSING", missing)

    print(json.dumps({
        "result": "PASS",
        "workflow_version": "3.0.0",
        "project_id": project_id,
        "formal_until": formal_until,
        "next_chapter": state["next_chapter"],
        "phase": state["phase"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
