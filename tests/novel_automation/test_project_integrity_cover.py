from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_quality_runtime.validate_any_project_integrity import validate_publication


class OptionalCoverTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name) / "Project"
        (self.project / "发布资料").mkdir(parents=True)
        (self.project / "工程元数据").mkdir()
        for name in ("README.md", "书名与作者.md", "简介.md", "封面要求.md"):
            (self.project / "发布资料" / name).write_text("ok", encoding="utf-8")
        (self.project / "发布资料" / "标签.json").write_text("[]", encoding="utf-8")
        (self.project / "发布资料" / "主角展示位.json").write_text("{}", encoding="utf-8")
        (self.project / "工程元数据" / "PUBLICATION_PACKAGE_LOCK.json").write_text(json.dumps({"status": "LOCKED"}), encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _package(self, **extra: object) -> None:
        data = {"status": "HUMAN_CONFIRMED_LOCKED", "title": "Book", **extra}
        (self.project / "工程元数据" / "PUBLICATION_PACKAGE.json").write_text(json.dumps(data), encoding="utf-8")

    def test_repository_managed_cover_without_blob_is_allowed(self) -> None:
        self._package(cover_management_mode="REPOSITORY_MANAGED")
        result = validate_publication(self.project, {})
        self.assertFalse(result["cover_binary_required_for_prose"])
        self.assertEqual(result["cover_files"], [])

    def test_platform_managed_cover_without_owner_confirmation_is_allowed_for_prose(self) -> None:
        self._package(cover_management_mode="PLATFORM_MANAGED", platform="GoodNovel")
        result = validate_publication(self.project, {})
        self.assertFalse(result["cover_binary_required_for_prose"])

    def test_existing_cover_is_reported_but_not_required(self) -> None:
        self._package()
        cover = self.project / "发布资料" / "最终封面.png"
        cover.write_bytes(b"png-placeholder")
        result = validate_publication(self.project, {})
        self.assertEqual(result["cover_files"], ["发布资料/最终封面.png"])


if __name__ == "__main__":
    unittest.main()
