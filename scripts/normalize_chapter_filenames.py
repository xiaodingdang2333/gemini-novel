#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Normalize all formal novel chapter filenames to CHNNN_标题.md.

The migration is content-preserving: chapter file bytes are never edited. Git blob
SHA values are recorded before and after each rename and must remain identical.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
NOVELS_ROOT = ROOT / "novels"
REPORT_PATH = ROOT / "workflow/CHAPTER_FILENAME_NORMALIZATION_REPORT_20260715.json"

CANONICAL_PATTERN = r"^CH(?P<num>\d{3})_(?P<title>.+)\.md$"
CANONICAL_RE = re.compile(CANONICAL_PATTERN)
LEGACY_PATTERNS = [
    re.compile(r"^第\s*(?P<num>\d{1,4})\s*章[_\s-]*(?P<title>.*?)\.md$"),
    re.compile(r"^CH\s*(?P<num>\d{1,4})[_\s-]*(?P<title>.*?)\.md$", re.IGNORECASE),
    re.compile(r"^(?P<num>\d{1,4})[_\s-]+(?P<title>.*?)\.md$"),
]
ALLOWED_NON_CHAPTER_FILES = {"README.md", ".gitkeep"}
STANDARD_ID = "NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2"

# Historical evidence may retain descriptions of the old repository state, but all
# current machine-readable and operational references must follow renamed paths.
REFERENCE_SKIP_PARTS = {"正文", ".github", ".git"}
TEXT_SUFFIXES = {".md", ".json", ".jsonl", ".py", ".yml", ".yaml", ".toml", ".txt"}


@dataclass(frozen=True)
class ChapterFile:
    project: str
    path: Path
    number: int
    title: str
    canonical: bool


def run(*args: str) -> str:
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def git_blob(path: Path) -> str:
    return run("git", "hash-object", str(path.relative_to(ROOT)))


def sha256_bytes(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clean_title(raw: str, path: Path) -> str:
    title = raw.strip().strip("_- ")
    title = re.sub(r"^第\s*\d{1,4}\s*章[_\s-]*", "", title).strip().strip("_- ")
    title = re.sub(r"^CH\s*\d{1,4}[_\s-]*", "", title, flags=re.IGNORECASE).strip().strip("_- ")
    if title:
        return title

    try:
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            candidate = line.strip().lstrip("#").strip()
            if not candidate:
                continue
            candidate = re.sub(r"^第\s*\d{1,4}\s*章[_\s-]*", "", candidate).strip()
            candidate = re.sub(r"^CH\s*\d{1,4}[_\s-]*", "", candidate, flags=re.IGNORECASE).strip()
            if candidate:
                return candidate
            break
    except UnicodeDecodeError:
        pass
    return "未命名"


def parse_chapter(path: Path, project: str) -> ChapterFile | None:
    if path.name in ALLOWED_NON_CHAPTER_FILES:
        return None

    match = CANONICAL_RE.fullmatch(path.name)
    if match:
        return ChapterFile(
            project=project,
            path=path,
            number=int(match.group("num")),
            title=match.group("title"),
            canonical=True,
        )

    for pattern in LEGACY_PATTERNS:
        match = pattern.fullmatch(path.name)
        if match:
            number = int(match.group("num"))
            if not 1 <= number <= 999:
                raise ValueError(f"{path}: chapter number {number} is outside supported range 001-999")
            return ChapterFile(
                project=project,
                path=path,
                number=number,
                title=clean_title(match.group("title"), path),
                canonical=False,
            )
    raise ValueError(f"Unrecognized formal chapter filename: {path.relative_to(ROOT)}")


def inventory() -> tuple[list[ChapterFile], list[str]]:
    chapters: list[ChapterFile] = []
    projects: list[str] = []
    for project_dir in sorted((p for p in NOVELS_ROOT.iterdir() if p.is_dir()), key=lambda p: p.name):
        projects.append(project_dir.name)
        formal_dir = project_dir / "正文"
        if not formal_dir.is_dir():
            continue
        project_chapters: list[ChapterFile] = []
        for path in sorted(formal_dir.iterdir(), key=lambda p: p.name):
            if not path.is_file() or path.suffix.lower() != ".md":
                continue
            parsed = parse_chapter(path, project_dir.name)
            if parsed is not None:
                project_chapters.append(parsed)

        by_number: dict[int, list[str]] = {}
        for chapter in project_chapters:
            by_number.setdefault(chapter.number, []).append(chapter.path.name)
        duplicates = {num: names for num, names in by_number.items() if len(names) > 1}
        if duplicates:
            raise ValueError(f"{project_dir.name}: duplicate chapter numbers: {duplicates}")
        chapters.extend(project_chapters)
    return chapters, projects


def target_for(chapter: ChapterFile) -> Path:
    title = chapter.title.strip().strip("_- ") or "未命名"
    return chapter.path.with_name(f"CH{chapter.number:03d}_{title}.md")


def update_project_layouts(projects: list[str], apply: bool) -> list[str]:
    changed: list[str] = []
    for project in projects:
        path = NOVELS_ROOT / project / "工程元数据/PROJECT_LAYOUT.json"
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        desired_patterns = [CANONICAL_PATTERN]
        needs = (
            data.get("layout_standard_id") != STANDARD_ID
            or data.get("chapter_filename_patterns") != desired_patterns
            or data.get("chapter_filename_format") != "CH{num:03d}_{title}.md"
        )
        if not needs:
            continue
        changed.append(str(path.relative_to(ROOT)))
        if apply:
            data["layout_standard_id"] = STANDARD_ID
            data["chapter_filename_patterns"] = desired_patterns
            data["chapter_filename_format"] = "CH{num:03d}_{title}.md"
            data["chapter_filename_example"] = "CH001_章节标题.md"
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return changed


def should_scan_reference(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    if any(part in REFERENCE_SKIP_PARTS for part in rel.parts):
        return False
    return path.suffix.lower() in TEXT_SUFFIXES


def update_references(mapping: dict[str, str], apply: bool) -> list[str]:
    if not mapping:
        return []
    changed: list[str] = []
    tracked = run("git", "ls-files").splitlines()
    replacements = sorted(mapping.items(), key=lambda item: len(item[0]), reverse=True)
    for rel_text in tracked:
        path = ROOT / rel_text
        if not path.is_file() or not should_scan_reference(path):
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            continue
        updated = text
        for old, new in replacements:
            updated = updated.replace(old, new)
        if updated == text:
            continue
        changed.append(rel_text)
        if apply:
            path.write_text(updated, encoding="utf-8")
    return changed


def verify_canonical() -> dict[str, Any]:
    chapters, projects = inventory()
    invalid = [str(ch.path.relative_to(ROOT)) for ch in chapters if not ch.canonical]
    by_project: dict[str, int] = {}
    for chapter in chapters:
        by_project[chapter.project] = by_project.get(chapter.project, 0) + 1
    return {
        "project_count": len(projects),
        "chapter_count": len(chapters),
        "chapter_count_by_project": dict(sorted(by_project.items())),
        "invalid_filenames": invalid,
        "result": "PASS" if not invalid else "FAIL",
    }


def normalize(apply: bool) -> dict[str, Any]:
    chapters, projects = inventory()
    mapping: dict[str, str] = {}
    renames: list[dict[str, Any]] = []
    already = 0

    for chapter in chapters:
        target = target_for(chapter)
        if chapter.path == target and chapter.canonical:
            already += 1
            continue
        if target.exists() and target != chapter.path:
            raise FileExistsError(f"Target already exists: {target.relative_to(ROOT)}")

        old_rel = str(chapter.path.relative_to(ROOT))
        new_rel = str(target.relative_to(ROOT))
        before_blob = git_blob(chapter.path)
        before_sha256 = sha256_bytes(chapter.path)
        mapping[old_rel] = new_rel

        if apply:
            subprocess.check_call(["git", "mv", old_rel, new_rel], cwd=ROOT)
            after_blob = git_blob(target)
            after_sha256 = sha256_bytes(target)
            if before_blob != after_blob or before_sha256 != after_sha256:
                raise RuntimeError(f"Content changed while renaming {old_rel} -> {new_rel}")
        else:
            after_blob = before_blob
            after_sha256 = before_sha256

        renames.append(
            {
                "project": chapter.project,
                "chapter": f"CH{chapter.number:03d}",
                "old_path": old_rel,
                "new_path": new_rel,
                "git_blob_before": before_blob,
                "git_blob_after": after_blob,
                "sha256_before": before_sha256,
                "sha256_after": after_sha256,
                "content_unchanged": before_blob == after_blob and before_sha256 == after_sha256,
            }
        )

    layout_changes = update_project_layouts(projects, apply=apply)
    reference_changes = update_references(mapping, apply=apply)

    verification = verify_canonical() if apply else {
        "result": "PENDING_APPLY" if renames else "PASS",
        "chapter_count": len(chapters),
        "invalid_filenames": [item["old_path"] for item in renames],
    }

    report = {
        "schema_version": "1.0",
        "normalization_id": "CHAPTER_FILENAME_NORMALIZATION_20260715",
        "canonical_format": "CH{num:03d}_{title}.md",
        "canonical_regex": CANONICAL_PATTERN,
        "content_policy": "RENAME_ONLY_CHAPTER_BYTES_MUST_NOT_CHANGE",
        "project_count": len(projects),
        "chapter_count": len(chapters),
        "already_canonical_count": already,
        "renamed_count": len(renames),
        "renames": renames,
        "project_layout_files_updated": layout_changes,
        "reference_files_updated": reference_changes,
        "verification": verification,
        "result": "PASS" if verification.get("result") == "PASS" and all(r["content_unchanged"] for r in renames) else ("PLAN" if not apply else "FAIL"),
    }

    if apply:
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args()

    try:
        report = normalize(apply=args.apply)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(rendered, encoding="utf-8")
    print(rendered)
    if args.check:
        return 0 if report["renamed_count"] == 0 and report["verification"].get("result") == "PASS" else 1
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
