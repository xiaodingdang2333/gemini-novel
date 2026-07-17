#!/usr/bin/env python3
"""Validate every direct novel project under novels/ against the canonical layout."""

from __future__ import annotations

import argparse
import json
import re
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
    number_range = config.get("number_range") or [1, 999]
    minimum = int(number_range[0])
    maximum = int(number_range[1])
    pattern = re.compile(canonical_pattern)
    formal_dir = project / formal_dir_name

    invalid: list[str] = []
    duplicates: dict[str, list[str]] = {}
    out_of_range: list[str] = []
    chapter_files: list[str] = []
    by_number: dict[int, list[str]] = {}

    if not formal_dir.is_dir():
        return {
            "canonical_regex": canonical_pattern,
            "chapter_count": 0,
            "invalid_filenames": [],
            "duplicate_chapter_numbers": {},
            "out_of_range_chapters": [],
        }

    for entry in sorted(formal_dir.iterdir(), key=lambda p: p.name):
        if not entry.is_file() or entry.suffix.lower() != ".md" or entry.name in allowed:
            continue
        match = pattern.fullmatch(entry.name)
        if not match:
            invalid.append(entry.name)
            continue
        number = int(match.group("num"))
        chapter_files.append(entry.name)
        by_number.setdefault(number, []).append(entry.name)
        if number < minimum or number > maximum:
            out_of_range.append(entry.name)

    duplicates = {
        f"CH{number:03d}": names
        for number, names in sorted(by_number.items())
        if len(names) > 1
    }
    return {
        "canonical_regex": canonical_pattern,
        "chapter_count": len(chapter_files),
        "invalid_filenames": invalid,
        "duplicate_chapter_numbers": duplicates,
        "out_of_range_chapters": out_of_range,
    }


def validate_project(project: Path, standard: dict[str, Any]) -> dict[str, Any]:
    required_files = set(standard["required_root_files"])
    required_dirs = set(standard["required_root_directories"])
    required_engineering = set(standard["required_engineering_files"])
    optional_patterns = [re.compile(p) for p in standard.get("allowed_optional_root_file_patterns", [])]
    deprecated_dirs = set(standard.get("deprecated_root_directories", {}))
    deprecated_files = set(standard.get("deprecated_root_files", {}))

    missing_files = sorted(name for name in required_files if not (project / name).is_file())
    missing_dirs = sorted(name for name in required_dirs if not (project / name).is_dir())
    missing_engineering = sorted(rel for rel in required_engineering if not (project / rel).is_file())

    project_meta = {}
    project_meta_path = project / "00_PROJECT.json"
    if project_meta_path.is_file():
        try:
            project_meta = load_json(project_meta_path)
        except Exception:
            project_meta = {}
    if project_meta.get("master_plan_gate_required") is True:
        for rel in ["工程元数据/MASTER_PLAN_LOCK.json"]:
            if not (project / rel).is_file() and rel not in missing_engineering:
                missing_engineering.append(rel)
        decision_glob = list((project / "audits").glob("HUMAN_MASTER_PLAN_DECISION_*.json")) if (project / "audits").is_dir() else []
        if not decision_glob:
            missing_engineering.append("audits/HUMAN_MASTER_PLAN_DECISION_YYYYMMDD.json")
    missing_engineering = sorted(set(missing_engineering))

    unexpected: list[str] = []
    deprecated: list[str] = []
    for entry in sorted(project.iterdir(), key=lambda p: p.name):
        name = entry.name
        if entry.is_dir():
            if name in deprecated_dirs:
                deprecated.append(name)
            elif name not in required_dirs:
                unexpected.append(name + "/")
            continue

        if name in deprecated_files:
            deprecated.append(name)
            continue
        if name in required_files:
            continue
        if any(pattern.match(name) for pattern in optional_patterns):
            continue
        unexpected.append(name)

    layout_issues: list[str] = []
    layout_path = project / "工程元数据/PROJECT_LAYOUT.json"
    chapter_standard = standard.get("chapter_filename_standard") or {}
    expected_chapter_pattern = str(
        chapter_standard.get("regex") or r"^CH(?P<num>\d{3})_(?P<title>.+)\.md$"
    )
    expected_chapter_format = str(chapter_standard.get("format") or "CH{num:03d}_{title}.md")

    if layout_path.is_file():
        try:
            layout = load_json(layout_path)
            expected_root = f"novels/{project.name}"
            checks = {
                "layout_standard_id": standard["standard_id"],
                "project_root": expected_root,
                "workflow_router_path": "00_作品总控.md",
                "formal_dir": "正文",
                "candidate_dir": "草稿",
                "checkpoint_dir": "检查点",
                "commit_transaction_dir": "提交事务",
                "audit_dir": "audits",
                "chapter_filename_format": expected_chapter_format,
            }
            for field, expected in checks.items():
                if layout.get(field) != expected:
                    layout_issues.append(f"{field}: expected {expected!r}, got {layout.get(field)!r}")
            expected_patterns = [expected_chapter_pattern]
            if layout.get("chapter_filename_patterns") != expected_patterns:
                layout_issues.append(
                    "chapter_filename_patterns: expected canonical-only "
                    f"{expected_patterns!r}, got {layout.get('chapter_filename_patterns')!r}"
                )
        except Exception as exc:  # noqa: BLE001
            layout_issues.append(f"invalid PROJECT_LAYOUT.json: {exc}")

    project_json_issues: list[str] = []
    project_json_path = project / "00_PROJECT.json"
    if project_json_path.is_file():
        try:
            data = load_json(project_json_path)
            if data.get("workflow_router_ref") != "00_作品总控.md":
                project_json_issues.append("workflow_router_ref must be 00_作品总控.md")
            if data.get("project_layout_ref") != "工程元数据/PROJECT_LAYOUT.json":
                project_json_issues.append("project_layout_ref must be 工程元数据/PROJECT_LAYOUT.json")
            if "story_state" in data or "chapter_contract" in data:
                project_json_issues.append("00_PROJECT.json must not own story_state/chapter_contract")
        except Exception as exc:  # noqa: BLE001
            project_json_issues.append(f"invalid 00_PROJECT.json: {exc}")

    chapter_filename_validation = validate_chapter_filenames(project, standard)
    chapter_filename_issues = bool(
        chapter_filename_validation["invalid_filenames"]
        or chapter_filename_validation["duplicate_chapter_numbers"]
        or chapter_filename_validation["out_of_range_chapters"]
    )

    passed = not (
        missing_files
        or missing_dirs
        or missing_engineering
        or unexpected
        or deprecated
        or layout_issues
        or project_json_issues
        or chapter_filename_issues
    )
    return {
        "project": project.name,
        "result": "PASS" if passed else "FAIL",
        "missing_root_files": missing_files,
        "missing_root_directories": missing_dirs,
        "missing_engineering_files": missing_engineering,
        "deprecated_entries": deprecated,
        "unexpected_root_entries": unexpected,
        "project_layout_issues": layout_issues,
        "project_json_issues": project_json_issues,
        "chapter_filename_validation": chapter_filename_validation,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--standard", type=Path, default=DEFAULT_STANDARD)
    parser.add_argument("--novels-root", type=Path, default=ROOT / "novels")
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args()

    standard = load_json(args.standard)
    projects = sorted((p for p in args.novels_root.iterdir() if p.is_dir()), key=lambda p: p.name)
    results = [validate_project(project, standard) for project in projects]
    passed = all(item["result"] == "PASS" for item in results)
    report = {
        "schema_version": "1.1",
        "standard_id": standard["standard_id"],
        "project_count": len(results),
        "result": "PASS" if passed else "FAIL",
        "projects": results,
    }

    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(rendered, encoding="utf-8")
    print(rendered)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
