#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STANDARD = ROOT / "workflow/current/PROJECT_LAYOUT_STANDARD.json"
PHASE_RANK = {
    "P1_PROJECT_BRIEF": 1, "PROJECT_BRIEF": 1, "P2_RESEARCH": 2, "RESEARCH": 2,
    "P3_BOOK_DIRECTION": 3, "BOOK_DIRECTION": 3, "P4_MASTER_PLAN": 4, "MASTER_PLAN": 4,
    "P5_STORY_STAGE": 5, "STORY_STAGE": 5, "P6_PUBLICATION_PACKAGE": 6,
    "PUBLICATION_PACKAGE": 6, "P6_CHAPTER_PRODUCTION": 7, "P7_CHAPTER_PRODUCTION": 7,
    "CURRENT_VOLUME_READY": 7, "CHAPTER_PRODUCTION": 7, "READY_TO_WRITE": 7,
    "PUBLICATION_READY": 7, "P8_ROLLING_DETAIL": 8, "P9_UPLOAD_AND_FINISH": 9,
}


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def current_quality_family() -> set[str]:
    version = load_json(ROOT / "VERSION.json")
    values = version.get("new_project_quality_workflow_versions")
    if isinstance(values, list) and values and all(isinstance(item, str) and item for item in values):
        return set(values)
    canonical = str(version.get("canonical_workflow_version") or "")
    return {canonical} if canonical else set()


def active_project() -> str:
    current = load_json(ROOT / "CURRENT.json")
    return str((current.get("system") or {}).get("active_project_path") or (current.get("current_task") or {}).get("project_path") or "")


def chapter_filename_result(project: Path, standard: dict[str, Any]) -> dict[str, Any]:
    config = standard["chapter_filename_standard"]; pattern = re.compile(config["regex"])
    formal = project / config["directory"]; allowed = set(config.get("allowed_non_chapter_files") or [])
    minimum, maximum = [int(value) for value in config.get("number_range", [1, 999])]
    invalid: list[str] = []; out_of_range: list[str] = []; by_number: dict[int, list[str]] = {}
    for path in sorted(formal.glob("*.md")) if formal.is_dir() else []:
        if path.name in allowed: continue
        match = pattern.fullmatch(path.name)
        if not match: invalid.append(path.name); continue
        number = int(match.group("num")); by_number.setdefault(number, []).append(path.name)
        if not minimum <= number <= maximum: out_of_range.append(path.name)
    return {"invalid_filenames": invalid, "duplicate_chapter_numbers": {f"CH{number:03d}": names for number, names in sorted(by_number.items()) if len(names) > 1}, "out_of_range_chapters": out_of_range}


def phase_required_files(project: Path, profile: dict[str, Any], state: dict[str, Any], issues: list[str]) -> list[str]:
    missing: list[str] = []; rank = PHASE_RANK.get(str(state.get("phase") or ""), 0); configured = profile.get("phase_dependent_files") or {}
    if rank >= 5: missing.extend(name for name in configured.get("MASTER_PLAN_OR_LATER", []) if not (project / name).is_file())
    if rank >= 6:
        for pattern in configured.get("STORY_STAGE_OR_LATER", []):
            if not list(project.glob(pattern)): missing.append(pattern)
    if int(state.get("formal_until", 0) or 0) > 0: missing.extend(name for name in configured.get("AFTER_FIRST_FORMAL_CHAPTER", []) if not (project / name).is_file())
    if rank == 0: issues.append("UNKNOWN_PROJECT_PHASE_FOR_LAYOUT")
    return sorted(set(missing))


def validate_project(project: Path, standard: dict[str, Any], workflow_version: str) -> dict[str, Any]:
    static_path = project / "00_PROJECT.json"; state_path = project / "工程元数据/PROJECT_STATE.json"
    static = load_json(static_path) if static_path.is_file() else {}; state = load_json(state_path) if state_path.is_file() else {}
    state_version = state.get("workflow_version") or state.get("workflow_migration_version")
    quality_family = current_quality_family()
    compatible_versions = ({"3.0.1"} | quality_family) if workflow_version in quality_family else {workflow_version}
    profile_name = "CURRENT" if static.get("workflow_version") in compatible_versions or state_version in compatible_versions else "LEGACY"
    profile = standard["profiles"][profile_name]
    missing_root_files = sorted(name for name in profile.get("required_root_files", []) if not (project / name).is_file())
    required_directories = list(profile.get("required_root_directories", [])); created_under_current = static.get("workflow_version") in quality_family
    if profile_name == "CURRENT" and created_under_current: required_directories.extend(profile.get("new_project_required_root_directories", []))
    missing_root_directories = sorted(name for name in required_directories if not (project / name).is_dir())
    missing_files = sorted(name for name in profile.get("required_files", []) if not (project / name).is_file()); issues: list[str] = []
    if static_path.is_file():
        if static.get("project_id") != state.get("project_id"): issues.append("STATIC_AND_DYNAMIC_PROJECT_ID_MISMATCH")
        if static.get("workflow_router_ref") != "00_作品总控.md": issues.append("WORKFLOW_ROUTER_REF_INVALID")
        if static.get("project_layout_ref") != "工程元数据/PROJECT_LAYOUT.json": issues.append("PROJECT_LAYOUT_REF_INVALID")
    layout_path = project / "工程元数据/PROJECT_LAYOUT.json"
    if layout_path.is_file():
        layout = load_json(layout_path)
        if profile_name == "CURRENT":
            expected = {"project_root": f"novels/{project.name}", "story_stage_dir": "L2_故事阶段", "status_card_dir": "状态卡"}
            if created_under_current: expected.update({"layout_standard_id": standard["standard_id"], "layout_standard_ref": "workflow/current/PROJECT_LAYOUT_STANDARD.json", "project_requirements_dir": "项目级要求"})
            for field, value in expected.items():
                if layout.get(field) != value: issues.append(f"PROJECT_LAYOUT_FIELD_MISMATCH:{field}")
    if profile_name == "CURRENT":
        missing_files.extend(phase_required_files(project, profile, state, issues))
        if created_under_current:
            rank = PHASE_RANK.get(str(state.get("phase") or ""), 0); new_dependent = profile.get("new_project_phase_dependent_files") or {}
            if rank >= 4: missing_files.extend(name for name in new_dependent.get("BOOK_DIRECTION_OR_LATER", []) if not (project / name).is_file())
            if int(state.get("formal_until", 0) or 0) >= 3: missing_files.extend(name for name in new_dependent.get("AFTER_CH003", []) if not (project / name).is_file())
        pointer_path = project / "L1_卷层/CURRENT_VOLUME.json"
        if pointer_path.is_file():
            pointer = load_json(pointer_path); current = pointer.get("current_volume") or {}
            if not (project / str(current.get("plan_ref") or "")).is_file(): issues.append("CURRENT_VOLUME_PLAN_REF_MISSING")
        rank = PHASE_RANK.get(str(state.get("phase") or ""), 0)
        if rank >= 6 and profile.get("required_story_stage_when_next_chapter"):
            ref = state.get("current_story_stage_ref")
            if not ref or not (project / str(ref)).is_file(): issues.append("CURRENT_STORY_STAGE_REF_MISSING")
    elif profile.get("next_touch_requires_migration") and f"novels/{project.name}" == active_project():
        issues.append("ACTIVE_LEGACY_PROJECT_REQUIRES_MIGRATION")
    missing_files = sorted(set(missing_files)); filenames = chapter_filename_result(project, standard)
    filename_problem = any([filenames["invalid_filenames"], filenames["duplicate_chapter_numbers"], filenames["out_of_range_chapters"]])
    passed = not any([missing_root_files, missing_root_directories, missing_files, issues, filename_problem])
    return {"project": project.name, "project_path": str(project.relative_to(ROOT)), "profile": profile_name, "phase": state.get("phase"), "created_under_current_workflow": created_under_current, "result": "PASS" if passed else "FAIL", "missing_root_files": missing_root_files, "missing_root_directories": missing_root_directories, "missing_files": missing_files, "issues": issues, "chapter_filename_validation": filenames}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--standard", type=Path, default=DEFAULT_STANDARD); parser.add_argument("--novels-root", type=Path, default=ROOT / "novels"); parser.add_argument("--project-dir", action="append", default=[]); parser.add_argument("--all-projects", action="store_true"); parser.add_argument("--json-output", type=Path); args = parser.parse_args()
    version = load_json(ROOT / "VERSION.json")["canonical_workflow_version"]; standard = load_json(args.standard)
    if standard.get("workflow_version") != version: raise SystemExit(f"Layout standard workflow mismatch: {standard.get('workflow_version')} != {version}")
    novels_root = args.novels_root.resolve()
    if args.all_projects:
        projects = sorted((path for path in novels_root.iterdir() if path.is_dir()), key=lambda path: path.name); scope = "ALL_PROJECTS_EXPLICIT"
    else:
        refs = list(dict.fromkeys(args.project_dir or [active_project()]))
        if not refs or not refs[0]: raise SystemExit("No project selected")
        projects = []
        for ref in refs:
            path = (ROOT / ref).resolve()
            if not path.is_dir() or path.parent != novels_root: raise SystemExit(f"Invalid direct novel project: {ref}")
            projects.append(path)
        scope = "SELECTED_NEW_TOUCHED_OR_ACTIVE"
    results = [validate_project(project, standard, version) for project in projects]; passed = all(row["result"] == "PASS" for row in results)
    report = {"schema_version": "2.3", "workflow_version": version, "standard_id": standard["standard_id"], "validation_scope": scope, "project_count": len(results), "result": "PASS" if passed else "FAIL", "projects": results}
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.json_output:
        output = args.json_output if args.json_output.is_absolute() else ROOT / args.json_output; output.parent.mkdir(parents=True, exist_ok=True); output.write_text(rendered, encoding="utf-8")
    print(rendered); return 0 if passed else 1

if __name__ == "__main__": raise SystemExit(main())
