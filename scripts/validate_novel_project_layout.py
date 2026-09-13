#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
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
CHINESE_TEXT_RE = re.compile(r"[\u3400-\u9fff]")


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


def _parse_time(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _project_localization_time(project: Path) -> datetime | None:
    """Find the earliest reliable project-creation/confirmation timestamp.

    Historical projects without a reliable timestamp are never retroactively forced
    into the Chinese-readable layer. New projects are expected to have PROJECT_BRIEF.
    """
    candidates: list[datetime] = []
    sources = [
        (project / "工程元数据/PROJECT_BRIEF.json", ["confirmed_at", "created_at"]),
        (project / "工程元数据/PROJECT_BOOTSTRAP_RECEIPT.json", ["materialized_at", "created_at"]),
        (project / "工程元数据/PROJECT_STATE.json", ["created_at"]),
        (project / "00_PROJECT.json", ["created_at", "confirmed_at"]),
    ]
    for path, fields in sources:
        if not path.is_file():
            continue
        try:
            payload = load_json(path)
        except (OSError, json.JSONDecodeError):
            continue
        for field in fields:
            parsed = _parse_time(payload.get(field))
            if parsed is not None:
                candidates.append(parsed)
    return min(candidates) if candidates else None


def _json_has_chinese_key(path: Path) -> bool:
    try:
        payload = load_json(path)
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(payload, dict):
        return False
    return any(CHINESE_TEXT_RE.search(str(key)) for key in payload)


def chinese_human_layer_requirements(
    project: Path,
    profile: dict[str, Any],
    state: dict[str, Any],
) -> tuple[bool, list[str], list[str]]:
    """Return whether Chinese-first applies, missing readable files, and content issues."""
    config = profile.get("new_project_chinese_human_layer") or {}
    effective = _parse_time(profile.get("new_project_chinese_human_layer_effective_at"))
    created = _project_localization_time(project)
    if not config.get("required") or effective is None or created is None or created < effective:
        return False, [], []

    missing: list[str] = []
    issues: list[str] = []
    refs: list[str] = []

    reading_entry = str(config.get("reading_entry") or "")
    if reading_entry:
        refs.append(reading_entry)
    refs.extend(str(item) for item in config.get("core_files", []) if item)

    rank = PHASE_RANK.get(str(state.get("phase") or ""), 0)
    dependent = config.get("phase_dependent_files") or {}
    if rank >= 4:
        refs.extend(str(item) for item in dependent.get("整书方向确认后", []) if item)
    if rank >= 5:
        refs.extend(str(item) for item in dependent.get("总纲锁定后", []) if item)
    if rank >= 7:
        refs.extend(str(item) for item in dependent.get("发布资料确认后", []) if item)
    if int(state.get("formal_until", 0) or 0) >= 3:
        refs.extend(str(item) for item in dependent.get("前三章后", []) if item)

    for ref in dict.fromkeys(refs):
        path = project / ref
        if not path.is_file():
            missing.append(ref)
            continue
        if path.suffix.lower() == ".json" and not _json_has_chinese_key(path):
            issues.append(f"中文可读文件缺少中文字段:{ref}")
        elif path.suffix.lower() in {".md", ".txt"}:
            try:
                text = path.read_text(encoding="utf-8-sig")
            except OSError:
                issues.append(f"中文可读文件无法读取:{ref}")
            else:
                if not CHINESE_TEXT_RE.search(text):
                    issues.append(f"中文可读文件缺少中文内容:{ref}")
    return True, sorted(set(missing)), sorted(set(issues))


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


def phase_required_files(
    project: Path,
    profile: dict[str, Any],
    state: dict[str, Any],
    issues: list[str],
    *,
    four_zero_project: bool = False,
) -> list[str]:
    missing: list[str] = []; rank = PHASE_RANK.get(str(state.get("phase") or ""), 0); configured = profile.get("phase_dependent_files") or {}
    if rank >= 5: missing.extend(name for name in configured.get("MASTER_PLAN_OR_LATER", []) if not (project / name).is_file())
    if rank >= 6:
        for pattern in configured.get("STORY_STAGE_OR_LATER", []):
            if not list(project.glob(pattern)): missing.append(pattern)
    if int(state.get("formal_until", 0) or 0) > 0: missing.extend(name for name in configured.get("AFTER_FIRST_FORMAL_CHAPTER", []) if not (project / name).is_file())
    if four_zero_project and rank >= 7:
        missing.extend(
            name for name in (configured.get("CHAPTER_PRODUCTION_OR_LATER_4_X", []) or configured.get("CHAPTER_PRODUCTION_OR_LATER_4_0_0_ONLY", []))
            if not (project / name).is_file()
        )
    if rank == 0: issues.append("UNKNOWN_PROJECT_PHASE_FOR_LAYOUT")
    return sorted(set(missing))


def validate_project(project: Path, standard: dict[str, Any], workflow_version: str) -> dict[str, Any]:
    static_path = project / "00_PROJECT.json"; state_path = project / "工程元数据/PROJECT_STATE.json"
    static = load_json(static_path) if static_path.is_file() else {}; state = load_json(state_path) if state_path.is_file() else {}
    state_version = state.get("workflow_migration_version") or state.get("workflow_version")
    effective_project_version = state_version or static.get("workflow_version")
    four_zero_project = str(effective_project_version or "") in {"4.0.0", "4.1.0"}
    quality_family = current_quality_family()
    compatible_versions = ({"3.0.1"} | quality_family) if workflow_version in quality_family else {workflow_version}
    profile_name = "CURRENT" if static.get("workflow_version") in compatible_versions or state_version in compatible_versions else "LEGACY"
    profile = standard["profiles"][profile_name]
    issues: list[str] = []
    naming = standard.get("project_directory_naming") or {}
    naming_effective = _parse_time(naming.get("effective_at"))
    project_time = _project_localization_time(project)
    migration_required = bool((state.get("directory_title_migration") or {}).get("required"))
    title_directory_required = migration_required or bool(naming_effective and project_time and project_time >= naming_effective)
    if profile_name == "CURRENT" and title_directory_required and static.get("title") and project.name != static.get("title"):
        issues.append("PROJECT_DIRECTORY_MUST_MATCH_BOOK_TITLE")
    missing_root_files = sorted(name for name in profile.get("required_root_files", []) if not (project / name).is_file())
    required_directories = list(profile.get("required_root_directories", [])); created_under_current = static.get("workflow_version") in quality_family
    if profile_name == "CURRENT" and created_under_current: required_directories.extend(profile.get("new_project_required_root_directories", []))
    if profile_name == "CURRENT" and str(effective_project_version or "") == workflow_version and workflow_version == "4.1.0":
        required_directories.extend(profile.get("current_version_required_root_directories", []))
    missing_root_directories = sorted(name for name in required_directories if not (project / name).is_dir())
    missing_files = sorted(name for name in profile.get("required_files", []) if not (project / name).is_file())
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
    chinese_first_applies = False
    chinese_missing: list[str] = []
    if profile_name == "CURRENT":
        missing_files.extend(phase_required_files(
            project, profile, state, issues, four_zero_project=four_zero_project
        ))
        if created_under_current:
            rank = PHASE_RANK.get(str(state.get("phase") or ""), 0); new_dependent = profile.get("new_project_phase_dependent_files") or {}
            if rank >= 4: missing_files.extend(name for name in new_dependent.get("BOOK_DIRECTION_OR_LATER", []) if not (project / name).is_file())
            if int(state.get("formal_until", 0) or 0) >= 3: missing_files.extend(name for name in new_dependent.get("AFTER_CH003", []) if not (project / name).is_file())
            chinese_first_applies, chinese_missing, chinese_issues = chinese_human_layer_requirements(project, profile, state)
            missing_files.extend(chinese_missing)
            issues.extend(chinese_issues)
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
    return {
        "project": project.name,
        "project_path": str(project.relative_to(ROOT)),
        "profile": profile_name,
        "phase": state.get("phase"),
        "created_under_current_workflow": created_under_current,
        "chinese_first_human_layer_required": chinese_first_applies,
        "chinese_first_human_layer_missing": chinese_missing,
        "result": "PASS" if passed else "FAIL",
        "结果中文": "已通过" if passed else "未通过",
        "missing_root_files": missing_root_files,
        "missing_root_directories": missing_root_directories,
        "missing_files": missing_files,
        "issues": issues,
        "chapter_filename_validation": filenames,
    }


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
    report = {"schema_version": "2.4", "workflow_version": version, "standard_id": standard["standard_id"], "validation_scope": scope, "project_count": len(results), "result": "PASS" if passed else "FAIL", "结果中文": "已通过" if passed else "未通过", "projects": results}
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.json_output:
        output = args.json_output if args.json_output.is_absolute() else ROOT / args.json_output; output.parent.mkdir(parents=True, exist_ok=True); output.write_text(rendered, encoding="utf-8")
    print(rendered); return 0 if passed else 1

if __name__ == "__main__": raise SystemExit(main())
