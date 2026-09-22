#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from first_100k_story_engine import load_and_validate
from workflow_common import load_version, project_workflow_version, read_json


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    project = root / args.project_dir
    static = read_json(project / "00_PROJECT.json")
    state = read_json(project / "工程元数据/PROJECT_STATE.json")
    brief_path = project / "工程元数据/PROJECT_BRIEF.json"
    brief = read_json(brief_path) if brief_path.is_file() else {}
    lock_path = project / "工程元数据/MASTER_PLAN_LOCK.json"
    lock = read_json(lock_path) if lock_path.is_file() else {}
    project_id = str(static.get("project_id") or static.get("book_id") or state.get("project_id") or "")
    version = project_workflow_version(static=static, state=state)
    ref, errors = load_and_validate(
        root=root,
        project=project,
        project_id=project_id,
        project_workflow_version=version,
        brief=brief,
        master_lock=lock,
        static=static,
    )
    payload = {
        "gate": "FIRST_100K_STORY_ENGINE_GATE",
        "project_id": project_id,
        "project_workflow_version": version,
        "artifact_ref": ref,
        "result": "PASS" if not errors else "BLOCKED",
        "blocking_codes": errors,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
