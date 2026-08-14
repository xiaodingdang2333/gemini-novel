from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.novel_quality_runtime.validate_chapter_pipeline import (
    validate_planned_summary_context,
)


class ChapterSummaryPlanBindingTest(unittest.TestCase):
    def test_semantic_paraphrase_is_valid_writer_context(self):
        validate_planned_summary_context(
            {
                "planned_chapter_summary":
                    "物业无法人工放行；她用线下租赁原件临时取回物品，"
                    "智能保险柜仍拒绝她。"
            },
            "CH002",
        )

    def test_empty_summary_remains_fail_closed(self):
        with redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit):
                validate_planned_summary_context(
                    {"planned_chapter_summary": "   "},
                    "CH001",
                )


if __name__ == "__main__":
    unittest.main()
