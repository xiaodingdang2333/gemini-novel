from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_quality_runtime.validate_any_project_integrity import validate_publication


class PlatformManagedCoverTests(unittest.TestCase):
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

    def test_platform_managed_confirmed_cover_does_not_need_local_blob(self) -> None:
        self._package(
            cover_management_mode="PLATFORM_MANAGED", cover_storage="EXTERNAL_PLATFORM",
            cover_upload_status="COMPLETED_BY_OWNER", platform="GoodNovel",
            local_cover_required=False, owner_confirmation_date="2026-07-29",
        )
        result = validate_publication(self.project, {})
        self.assertEqual(result["cover_management_mode"], "PLATFORM_MANAGED")

    def test_repository_managed_cover_without_blob_is_blocked(self) -> None:
        self._package()
        with self.assertRaises(SystemExit):
            validate_publication(self.project, {})

    def test_platform_managed_without_owner_confirmation_is_blocked(self) -> None:
        self._package(
            cover_management_mode="PLATFORM_MANAGED", cover_storage="EXTERNAL_PLATFORM",
            cover_upload_status="COMPLETED_BY_OWNER", platform="GoodNovel",
            local_cover_required=False,
        )
        with self.assertRaises(SystemExit):
            validate_publication(self.project, {})


if __name__ == "__main__":
    unittest.main()
