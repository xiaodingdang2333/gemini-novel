from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from workflow_common import active_project_record, load_version, read_json

PHASE_RANK = {
    "P1_PROJECT_BRIEF": 1,
    "PROJECT_BRIEF": 1,
    "P2_RESEARCH": 2,
    "RESEARCH": 2,
    "P3_BOOK_DIRECTION": 3,
    "BOOK_DIRECTION": 3,
    "P4_MASTER_PLAN": 4,
    "MASTER_PLAN": 4,
    "P5_STORY_STAGE": 5,
    "STORY_STAGE": 5,
    "P6_PUBLICATION_PACKAGE": 6,
    "PUBLICATION_PACKAGE": 6,
    "P7_CHAPTER_PRODUCTION": 7,
    "CURRENT_VOLUME_READY": 7,
    "CHAPTER_PRODUCTION": 7,
    "READY_TO_WRITE": 7,
    "PUBLICATION_READY": 7,
    "P8_ROLLING_DETAIL": 8,
    "P9_UPLOAD_AND_FINISH": 9,
}


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def run(command: list[str], root: Path) -> None:
    completed = subprocess.run(command, cwd=root, text=True)
    if completed.returncode != 0:
        fail("CHILD_VALIDATION_FAILED", {"command": command, "exit_code": completed.returncode})


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    version = load_version(root)
    workflow_version = version.get("canonical_workflow_version")
    if not workflow_version:
        fail("WORKFLOW_VERSION_MISSING")

    current, _, active = active_project_record(root)
    project_path = str(active["project_path"])
    project = root / project_path
    state = read_json(root / active["project_state_ref"])
    phase = str(state.get("phase") or "")
    rank = PHASE_RANK.get(phase)
    if rank is None:
        fail("UNKNOWN_PROJECT_PHASE", phase)

    runtime_dir = Path(__file__).resolve().parent
    validated = []

    run([sys.executable, str(runtime_dir / "validate_active_workflow_allowlist.py"), str(root)], root)
    validated.append("active_github_actions_allowlist")
    run([sys.executable, str(runtime_dir / "validate_workflow_structure.py"), str(root)], root)
    validated.append("routing_and_ruleset_closure")
    run([sys.executable, str(runtime_dir / "validate_long_batch_execution_policy.py"), str(root)], root)
    validated.append("long_batch_execution_policy")
    run([sys.executable, str(root / "scripts/validate_server_integration_contracts.py")], root)
    validated.append("server_integration_contracts")
    run([sys.executable, str(root / "scripts/validate_novel_project_layout.py"), "--project-dir", project_path], root)
    validated.append("layout")
    run([sys.executable, str(runtime_dir / "validate_project_phase_gate.py"), str(root)], root)
    validated.append("phase_gates")
    run([sys.executable, str(runtime_dir / "validate_project_state.py"), str(root)], root)
    validated.append("project_state")
    run([sys.executable, str(runtime_dir / "validate_longform_opening_traction.py"), str(root)], root)
    validated.append("longform_opening_traction")

    migration = bool(state.get("migration_boundary"))
    if rank >= 5 or migration or (project / "工程元数据/MASTER_PLAN_LOCK.json").is_file():
        run([sys.executable, str(runtime_dir / "validate_master_plan_lock.py"), "--project-dir", project_path], root)
        validated.append("rolling_plan")

    if int(state.get("formal_until", 0) or 0) > 0:
        run([sys.executable, str(runtime_dir / "validate_chapter_pipeline.py"), str(root)], root)
        validated.append("chapter_evidence_chain")
        run([sys.executable, str(runtime_dir / "validate_english_native_review.py"), str(root)], root)
        validated.append("english_native_review_gate")

    ruleset = read_json(root / version["effective_ruleset_manifest"])
    print(json.dumps({
        "result": "PASS",
        "workflow_version": workflow_version,
        "ruleset_id": ruleset.get("ruleset_id"),
        "entry_model": "VERSION_TO_WORKFLOW_CURRENT",
        "active_project_id": (current.get("system") or {}).get("active_project_id"),
        "project_phase": phase,
        "validated_components": validated,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
