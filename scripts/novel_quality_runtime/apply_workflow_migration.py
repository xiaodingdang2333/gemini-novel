from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    from .workflow_common import active_project_record, load_version, read_json
    from .workflow_migration_check import assess_active_project
except ImportError:
    from workflow_common import active_project_record, load_version, read_json
    from workflow_migration_check import assess_active_project


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _run(command: list[str], *, cwd: Path) -> None:
    completed = subprocess.run(command, cwd=cwd, text=True)
    if completed.returncode != 0:
        raise RuntimeError(f"MIGRATION_COMMAND_FAILED:{completed.returncode}:{' '.join(command)}")


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    assessment = assess_active_project(root)
    if assessment.get("result") == "PASS":
        print(json.dumps({"result": "PASS", "mode": "NO_MIGRATION_REQUIRED", "assessment": assessment}, ensure_ascii=False, indent=2))
        return 0
    if assessment.get("result") != "MIGRATION_REQUIRED":
        print(json.dumps({"result": "BLOCKED", "assessment": assessment}, ensure_ascii=False, indent=2))
        return 1

    version = load_version(root)
    current_version = str(version["canonical_workflow_version"])
    current, _, active = active_project_record(root)
    project_path = str(active["project_path"])
    project = root / project_path
    state = read_json(root / active["project_state_ref"])
    layout_path = root / active["project_layout_ref"]
    layout = read_json(layout_path)
    layout_standard = read_json(root / "workflow/current/PROJECT_LAYOUT_STANDARD.json")
    standard_id = str(layout_standard["standard_id"])
    project_version = str(state.get("workflow_version") or active.get("workflow_version") or "")
    actions = list(assessment.get("required_actions") or [])
    performed: list[str] = []

    if "GENERATE_EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY" in actions:
        _run([
            sys.executable,
            str(root / "scripts/novel_quality_runtime/validate_any_project_integrity.py"),
            str(root),
            project_path,
            "--write-manifest",
        ], cwd=root)
        performed.append("GENERATE_EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY")

    if "REFRESH_PROJECT_LAYOUT_STANDARD_ID" in actions:
        layout["layout_standard_id"] = standard_id
        layout["layout_standard_ref"] = "workflow/current/PROJECT_LAYOUT_STANDARD.json"
        _write_json(layout_path, layout)
        performed.append("REFRESH_PROJECT_LAYOUT_STANDARD_ID")

    receipt_ref = str(assessment["migration_receipt_ref"])
    receipt = {
        "schema_version": "1.0",
        "project_id": state["project_id"],
        "project_path": project_path,
        "from_workflow_version": project_version,
        "to_workflow_version": current_version,
        "migration_actions": performed,
        "project_workflow_version_preserved": True,
        "integrity_receipt_ref": assessment.get("integrity_receipt_ref"),
        "project_layout_ref": active["project_layout_ref"],
        "layout_standard_id_after": standard_id,
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "result": "PASS",
        "note": "Backward-compatible patch migration. Project workflow version and historical prose evidence remain unchanged.",
    }
    _write_json(project / receipt_ref, receipt)
    performed.append("WRITE_WORKFLOW_MIGRATION_RECEIPT")

    _run([
        sys.executable,
        str(root / "scripts/validate_novel_project_layout.py"),
        "--project-dir",
        project_path,
    ], cwd=root)

    after = assess_active_project(root)
    if after.get("result") != "PASS":
        print(json.dumps({"result": "BLOCKED", "code": "MIGRATION_POSTCHECK_FAILED", "assessment": after}, ensure_ascii=False, indent=2))
        return 1

    print(json.dumps({
        "result": "PASS",
        "workflow_version": current_version,
        "project_id": state["project_id"],
        "project_path": project_path,
        "performed_actions": performed,
        "migration_receipt_ref": receipt_ref,
        "project_workflow_version_preserved": True,
        "active_project_id": (current.get("system") or {}).get("active_project_id"),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
