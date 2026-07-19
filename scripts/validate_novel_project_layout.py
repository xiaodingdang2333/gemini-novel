#!/usr/bin/env python3
"""Validate new, touched or active novel projects against the canonical layout."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STANDARD = ROOT / "workflow/v2.2-LTS/NOVEL_PROJECT_LAYOUT_STANDARD.json"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def validate_chapter_filenames(project: Path, standard: dict[str, Any]) -> dict[str, Any]:
    config = standard.get("chapter_filename_standard") or {}
    formal_dir_name = str(config.get("directory") or "正文")
    canonical_pattern = str(config.get("regex") or r"^CH(?P<num>\d{3})_(?P<title>.+)\.md$")
    allowed = set(config.get("allowed_non_chapter_files") or ["README.md", ".gitkeep"])
    minimum, maximum = [int(value) for value in (config.get("number_range") or [1, 999])]
    pattern = re.compile(canonical_pattern)
    formal_dir = project / formal_dir_name
    invalid: list[str] = []
    out_of_range: list[str] = []
    by_number: dict[int, list[str]] = {}
    chapter_files: list[str] = []
    if formal_dir.is_dir():
        for entry in sorted(formal_dir.iterdir(), key=lambda path: path.name):
            if not entry.is_file() or entry.suffix.lower() != ".md" or entry.name in allowed:
                continue
            match = pattern.fullmatch(entry.name)
            if not match:
                invalid.append(entry.name)
                continue
            number = int(match.group("num"))
            chapter_files.append(entry.name)
            by_number.setdefault(number, []).append(entry.name)
            if not minimum <= number <= maximum:
                out_of_range.append(entry.name)
    return {
        "canonical_regex": canonical_pattern,
        "chapter_count": len(chapter_files),
        "invalid_filenames": invalid,
        "duplicate_chapter_numbers": {f"CH{number:03d}": names for number, names in sorted(by_number.items()) if len(names) > 1},
        "out_of_range_chapters": out_of_range,
    }


def git_blob_sha(path: Path) -> str:
    """Return the Git blob id for the exact bytes that a quality gate reviewed."""
    return subprocess.check_output(
        ["git", "hash-object", str(path.relative_to(ROOT))], cwd=ROOT, text=True
    ).strip()


def validate_formal_ready_bindings(project: Path, standard: dict[str, Any]) -> dict[str, Any]:
    """Fail closed when a candidate is placed in 正文 before READY promotion.

    Filename validation alone cannot distinguish a properly promoted chapter from
    a hand-moved candidate. Every file in the formal directory must therefore
    have a current-blob READY entry in the project quality registry.
    """
    config = standard.get("chapter_filename_standard") or {}
    formal_dir = project / str(config.get("directory") or "正文")
    pattern = re.compile(str(config.get("regex") or r"^CH(?P<num>\d{3})_(?P<title>.+)\.md$"))
    registry_path = project / "工程元数据/QUALITY_GATE_REGISTRY.json"
    issues: list[str] = []
    checked: list[dict[str, str]] = []
    registry: dict[str, Any] = {}
    if formal_dir.is_dir() and any(formal_dir.glob("CH*.md")):
        if not registry_path.is_file():
            return {"registry": str(registry_path.relative_to(project)), "checked": checked, "issues": ["QUALITY_GATE_REGISTRY_MISSING_FOR_FORMAL_CHAPTERS"]}
        try:
            registry = load_json(registry_path)
        except Exception as exc:
            return {"registry": str(registry_path.relative_to(project)), "checked": checked, "issues": [f"QUALITY_GATE_REGISTRY_UNREADABLE:{exc}"]}
    chapters = registry.get("chapters") if isinstance(registry.get("chapters"), dict) else {}
    for path in sorted(formal_dir.glob("*.md")) if formal_dir.is_dir() else []:
        match = pattern.fullmatch(path.name)
        if not match:
            continue
        chapter = f"CH{int(match.group('num')):03d}"
        blob_sha = git_blob_sha(path)
        entry = chapters.get(chapter)
        checked.append({"chapter": chapter, "blob_sha": blob_sha})
        if not isinstance(entry, dict):
            issues.append(f"{chapter}:FORMAL_CHAPTER_WITHOUT_QUALITY_REGISTRY_ENTRY")
            continue
        if entry.get("current_blob_sha") != blob_sha:
            issues.append(f"{chapter}:FORMAL_CHAPTER_READY_BLOB_MISMATCH")
        if entry.get("quality_state") != "READY":
            issues.append(f"{chapter}:FORMAL_CHAPTER_QUALITY_STATE_NOT_READY")
        # Historical V16 registries used `holistic_ready`; newer registries may
        # use `ready_validator`. Both must bind a PASS to the exact file blob.
        ready = entry.get("ready_validator") or entry.get("holistic_ready")
        if not isinstance(ready, dict) or ready.get("result") != "PASS" or ready.get("blob_sha") != blob_sha:
            issues.append(f"{chapter}:FORMAL_CHAPTER_READY_VALIDATOR_NOT_CURRENT_PASS")
    return {"registry": str(registry_path.relative_to(project)), "checked": checked, "issues": issues}


def validate_project(project: Path, standard: dict[str, Any]) -> dict[str, Any]:
    required_files = set(standard["required_root_files"])
    project_state_path = project / "工程元数据/PROJECT_STATE.json"
    project_state = load_json(project_state_path) if project_state_path.is_file() else {}
    profiles = standard.get("layout_profiles") or {}
    profile_name = "v16_single_state" if project_state.get("state_model") == "V16_SINGLE_DYNAMIC_SOURCE" else "legacy"
    profile = profiles.get(profile_name) or {}
    required_dirs = set(profile.get("required_root_directories") or standard["required_root_directories"])
    required_engineering = set(profile.get("required_engineering_files") or standard["required_engineering_files"])
    forbidden_engineering = set(profile.get("forbidden_engineering_files") or [])
    optional_patterns = [re.compile(pattern) for pattern in standard.get("allowed_optional_root_file_patterns", [])]
    deprecated_dirs = set(standard.get("deprecated_root_directories", {}))
    deprecated_files = set(standard.get("deprecated_root_files", {}))

    missing_files = sorted(name for name in required_files if not (project / name).is_file())
    missing_dirs = sorted(name for name in required_dirs if not (project / name).is_dir())
    missing_engineering = sorted(rel for rel in required_engineering if not (project / rel).is_file())
    forbidden_engineering_present = sorted(rel for rel in forbidden_engineering if (project / rel).exists())

    project_json_path = project / "00_PROJECT.json"
    project_json = load_json(project_json_path) if project_json_path.is_file() else {}
    if project_json.get("master_plan_gate_required") is True:
        if not (project / "工程元数据/MASTER_PLAN_LOCK.json").is_file():
            missing_engineering.append("工程元数据/MASTER_PLAN_LOCK.json")
        decisions = list((project / "audits").glob("HUMAN_MASTER_PLAN_DECISION_*.json")) if (project / "audits").is_dir() else []
        if not decisions:
            missing_engineering.append("audits/HUMAN_MASTER_PLAN_DECISION_YYYYMMDD.json")
    missing_engineering = sorted(set(missing_engineering))

    unexpected: list[str] = []
    deprecated: list[str] = []
    for entry in sorted(project.iterdir(), key=lambda path: path.name):
        if entry.is_dir():
            if entry.name in deprecated_dirs:
                deprecated.append(entry.name)
            elif entry.name not in required_dirs:
                unexpected.append(entry.name + "/")
            continue
        if entry.name in deprecated_files:
            deprecated.append(entry.name)
        elif entry.name in required_files or any(pattern.match(entry.name) for pattern in optional_patterns):
            continue
        else:
            unexpected.append(entry.name)

    layout_issues: list[str] = []
    layout_path = project / "工程元数据/PROJECT_LAYOUT.json"
    chapter_standard = standard.get("chapter_filename_standard") or {}
    expected_pattern = str(chapter_standard.get("regex") or r"^CH(?P<num>\d{3})_(?P<title>.+)\.md$")
    expected_format = str(chapter_standard.get("format") or "CH{num:03d}_{title}.md")
    if layout_path.is_file():
        try:
            layout = load_json(layout_path)
            checks = {
                "layout_standard_id": standard["standard_id"],
                "project_root": f"novels/{project.name}",
                "workflow_router_path": "00_作品总控.md",
                "formal_dir": "正文",
                "candidate_dir": "草稿",
                "checkpoint_dir": "检查点",
                "commit_transaction_dir": "提交事务",
                "audit_dir": "audits",
                "chapter_filename_format": expected_format,
            }
            for field, expected in checks.items():
                if layout.get(field) != expected:
                    layout_issues.append(f"{field}: expected {expected!r}, got {layout.get(field)!r}")
            if layout.get("chapter_filename_patterns") != [expected_pattern]:
                layout_issues.append(f"chapter_filename_patterns must equal {[expected_pattern]!r}")
        except Exception as exc:
            layout_issues.append(f"invalid PROJECT_LAYOUT.json: {exc}")

    project_json_issues: list[str] = []
    if project_json_path.is_file():
        if project_json.get("workflow_router_ref") != "00_作品总控.md":
            project_json_issues.append("workflow_router_ref must be 00_作品总控.md")
        if project_json.get("project_layout_ref") != "工程元数据/PROJECT_LAYOUT.json":
            project_json_issues.append("project_layout_ref must be 工程元数据/PROJECT_LAYOUT.json")
        if "story_state" in project_json or "chapter_contract" in project_json:
            project_json_issues.append("00_PROJECT.json must not own story_state/chapter_contract")

    filenames = validate_chapter_filenames(project, standard)
    formal_ready = validate_formal_ready_bindings(project, standard)
    filename_issues = bool(filenames["invalid_filenames"] or filenames["duplicate_chapter_numbers"] or filenames["out_of_range_chapters"])
    passed = not any([missing_files, missing_dirs, missing_engineering, forbidden_engineering_present, unexpected, deprecated, layout_issues, project_json_issues, filename_issues, formal_ready["issues"]])
    return {
        "project": project.name,
        "project_path": str(project.relative_to(ROOT)),
        "result": "PASS" if passed else "FAIL",
        "missing_root_files": missing_files,
        "missing_root_directories": missing_dirs,
        "missing_engineering_files": missing_engineering,
        "forbidden_engineering_files_present": forbidden_engineering_present,
        "layout_profile": profile_name,
        "deprecated_entries": deprecated,
        "unexpected_root_entries": unexpected,
        "project_layout_issues": layout_issues,
        "project_json_issues": project_json_issues,
        "chapter_filename_validation": filenames,
        "formal_ready_validation": formal_ready,
    }


def active_project() -> str:
    current = load_json(ROOT / "CURRENT.json")
    system = current.get("system") or {}
    task = current.get("current_task") or {}
    return str(system.get("active_project_path") or task.get("project_path") or "")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--standard", type=Path, default=DEFAULT_STANDARD)
    parser.add_argument("--novels-root", type=Path, default=ROOT / "novels")
    parser.add_argument("--project-dir", action="append", default=[])
    parser.add_argument("--all-projects", action="store_true")
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args()

    standard = load_json(args.standard)
    novels_root = args.novels_root.resolve()
    if args.all_projects:
        projects = sorted((path for path in novels_root.iterdir() if path.is_dir()), key=lambda path: path.name)
        scope = "ALL_PROJECTS_EXPLICIT"
    else:
        refs = list(dict.fromkeys(args.project_dir or [active_project()]))
        if not refs or not refs[0]:
            raise SystemExit("No project selected; pass --project-dir or set CURRENT.system.active_project_path")
        projects = []
        for ref in refs:
            path = (ROOT / ref).resolve()
            if not path.is_dir() or path.parent != novels_root:
                raise SystemExit(f"Invalid direct novel project: {ref}")
            projects.append(path)
        scope = "SELECTED_NEW_TOUCHED_OR_ACTIVE"

    results = [validate_project(project, standard) for project in projects]
    passed = all(row["result"] == "PASS" for row in results)
    report = {
        "schema_version": "1.2",
        "standard_id": standard["standard_id"],
        "validation_scope": scope,
        "project_count": len(results),
        "result": "PASS" if passed else "FAIL",
        "projects": results,
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.json_output:
        output = args.json_output if args.json_output.is_absolute() else ROOT / args.json_output
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    print(rendered)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
