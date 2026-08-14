from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.novel_quality_runtime.validate_any_project_integrity import body_non_whitespace_chars
from scripts.novel_quality_runtime.workflow_common import compute_metrics


class IntegrityBodyMetricsTests(unittest.TestCase):
    def _measure(self, heading: str) -> tuple[int, int]:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "chapter.md"
            path.write_text(f"{heading}\n\n正文 A B。\n第二段。\n", encoding="utf-8")
            return (
                body_non_whitespace_chars(path),
                int(compute_metrics(path)["body_chars_non_whitespace"]),
            )

    def test_chapter_code_heading_uses_canonical_body_metric(self) -> None:
        integrity, canonical = self._measure("# CH001 标题")
        self.assertEqual(integrity, canonical)
        self.assertEqual(integrity, len("正文AB。第二段。"))

    def test_chinese_ordinal_heading_is_excluded_from_body_metric(self) -> None:
        integrity, canonical = self._measure("# 第一章 标题")
        self.assertEqual(integrity, canonical)
        self.assertEqual(integrity, len("正文AB。第二段。"))


if __name__ == "__main__":
    unittest.main()
