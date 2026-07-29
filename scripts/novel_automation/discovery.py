from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .project_identity import ProjectIdentity, ProjectIdentityError, identity_from_manifest, load_json

CHAPTER_RE = re.compile(r"^CH(?P<number>\d{3})_(?P<title>.+)\.md$")


@dataclass(frozen=True)
class DiscoveredProject:
    root: Path
    manifest_path: Path
    identity: ProjectIdentity
    manifest: dict


@dataclass(frozen=True)
class ChapterFile:
    number: int
    chapter_id: str
    title_slug: str
    path: Path


def discover_projects(repo_root: Path) -> list[DiscoveredProject]:
    novels_root = repo_root / "novels"
    if not novels_root.is_dir():
        return []

    discovered: list[DiscoveredProject] = []
    for manifest_path in sorted(novels_root.glob("*/工程元数据/AUTOMATION_MANIFEST.json")):
        manifest = load_json(manifest_path)
        identity = identity_from_manifest(manifest)
        if manifest.get("enabled") is not True:
            continue
        if identity.project_status != "ACTIVE_PRODUCTION":
            continue
        if identity.branch_role != "PRODUCTION":
            continue
        project_root = repo_root / identity.project_path
        expected_manifest = project_root / "工程元数据" / "AUTOMATION_MANIFEST.json"
        if expected_manifest.resolve() != manifest_path.resolve():
            raise ProjectIdentityError(
                f"MANIFEST_PROJECT_PATH_MISMATCH:{manifest_path}:{identity.project_path}"
            )
        discovered.append(
            DiscoveredProject(
                root=project_root,
                manifest_path=manifest_path,
                identity=identity,
                manifest=manifest,
            )
        )
    return discovered


def discover_chapter_files(directory: Path) -> dict[int, ChapterFile]:
    chapters: dict[int, ChapterFile] = {}
    if not directory.is_dir():
        return chapters
    for path in sorted(directory.iterdir()):
        if not path.is_file():
            continue
        match = CHAPTER_RE.match(path.name)
        if not match:
            continue
        number = int(match.group("number"))
        if number in chapters:
            raise ProjectIdentityError(f"DUPLICATE_CHAPTER_NUMBER:CH{number:03d}")
        chapters[number] = ChapterFile(
            number=number,
            chapter_id=f"CH{number:03d}",
            title_slug=match.group("title"),
            path=path,
        )
    return chapters


def continuous_draft_range(
    *,
    formal_until: int,
    draft_chapters: dict[int, ChapterFile],
) -> list[ChapterFile]:
    next_number = formal_until + 1
    if next_number not in draft_chapters:
        return []

    result: list[ChapterFile] = []
    while next_number in draft_chapters:
        result.append(draft_chapters[next_number])
        next_number += 1
    return result


def detect_gap_after_start(
    *,
    formal_until: int,
    draft_chapters: dict[int, ChapterFile],
) -> tuple[int, int] | None:
    numbers = sorted(number for number in draft_chapters if number > formal_until)
    if not numbers:
        return None
    expected = formal_until + 1
    for number in numbers:
        if number != expected:
            return expected, number
        expected += 1
    return None


def format_range(chapters: Iterable[ChapterFile]) -> str | None:
    rows = list(chapters)
    if not rows:
        return None
    return f"{rows[0].chapter_id}-{rows[-1].chapter_id}"
