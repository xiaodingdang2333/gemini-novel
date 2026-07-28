from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.discovery import (
    continuous_draft_range,
    detect_gap_after_start,
    discover_chapter_files,
    discover_projects,
    format_range,
)


class DiscoveryTests(unittest.TestCase):
    def test_discovers_enabled_production_manifest_without_server_config(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            meta = root / "novels" / "Book" / "工程元数据"
            meta.mkdir(parents=True)
            manifest = {
                "schema_version": "1.0",
                "project_id": "book-001",
                "project_path": "novels/Book",
                "production_branch": "novel/book",
                "workflow_version": "3.0.1",
                "language": "en",
                "platform": "GoodNovel",
                "enabled": True,
                "validation_profile": "english-commercial-fiction",
                "formal_until_source": "工程元数据/PROJECT_STATE.json",
                "draft_directory": "草稿",
                "formal_directory": "正文",
                "receipt_directory": "audits",
                "chapter_naming_pattern": "CH{number:03d}_*.md",
            }
            (meta / "AUTOMATION_MANIFEST.json").write_text(
                json.dumps(manifest), encoding="utf-8"
            )
            projects = discover_projects(root)
            self.assertEqual(len(projects), 1)
            self.assertEqual(projects[0].identity.production_branch, "novel/book")

    def test_archived_project_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            meta = root / "novels" / "Book" / "工程元数据"
            meta.mkdir(parents=True)
            manifest = {
                "project_id": "book-001",
                "project_path": "novels/Book",
                "production_branch": "novel/book-ch001-ch005",
                "enabled": True,
                "branch_role": "ARCHIVED_NON_PRODUCTION",
            }
            (meta / "AUTOMATION_MANIFEST.json").write_text(
                json.dumps(manifest), encoding="utf-8"
            )
            self.assertEqual(discover_projects(root), [])

    def test_continuous_range_starts_after_formal_until(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            draft = Path(temp)
            for number in (6, 7, 8, 10):
                (draft / f"CH{number:03d}_Title.md").write_text("# title\nbody", encoding="utf-8")
            chapters = discover_chapter_files(draft)
            continuous = continuous_draft_range(formal_until=5, draft_chapters=chapters)
            self.assertEqual([chapter.number for chapter in continuous], [6, 7, 8])
            self.assertEqual(format_range(continuous), "CH006-CH008")
            self.assertEqual(detect_gap_after_start(formal_until=5, draft_chapters=chapters), (9, 10))

    def test_missing_first_chapter_does_not_skip_forward(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            draft = Path(temp)
            (draft / "CH007_Title.md").write_text("# title\nbody", encoding="utf-8")
            chapters = discover_chapter_files(draft)
            self.assertEqual(continuous_draft_range(formal_until=5, draft_chapters=chapters), [])
            self.assertEqual(detect_gap_after_start(formal_until=5, draft_chapters=chapters), (6, 7))


if __name__ == "__main__":
    unittest.main()
