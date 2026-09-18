from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "scripts" / "novel_quality_runtime"
if str(RUNTIME) not in sys.path:
    sys.path.insert(0, str(RUNTIME))

from validate_project_state import _production_progress_until
from validate_chapter_pipeline import _semantic_review_executor_for_chapter


class MigratedValidatorCompatTests(unittest.TestCase):
    def test_four_zero_candidate_progress_uses_draft_until(self) -> None:
        self.assertEqual(
            _production_progress_until(
                state_version="4.0.0", formal_until=20, draft_until=25, book_complete=False
            ),
            25,
        )
        self.assertEqual(
            _production_progress_until(
                state_version="3.1.4", formal_until=20, draft_until=25, book_complete=False
            ),
            20,
        )
        self.assertEqual(
            _production_progress_until(
                state_version="4.1.0", formal_until=30, draft_until=39, book_complete=False
            ),
            39,
        )

    def test_four_zero_candidate_window_is_bounded(self) -> None:
        with self.assertRaisesRegex(ValueError, "FOUR_ZERO_CANDIDATE_WINDOW_EXCEEDED"):
            _production_progress_until(
                state_version="4.0.0", formal_until=20, draft_until=31, book_complete=False
            )

    def test_migrated_semantic_owner_switches_at_boundary(self) -> None:
        manifest={"workflow_version":"3.1.4","semantic_review_executor":"SERVER_CODEX"}
        state={
            "workflow_version":"3.1.4",
            "workflow_migration_version":"4.0.0",
            "migration_boundary":{
                "last_historical_chapter":"CH003",
                "first_current_workflow_chapter":"CH004",
            },
        }
        self.assertEqual(
            _semantic_review_executor_for_chapter(manifest=manifest,state=state,chapter="CH003"),
            "SERVER_CODEX",
        )
        self.assertEqual(
            _semantic_review_executor_for_chapter(manifest=manifest,state=state,chapter="CH004"),
            "WEB_CHATGPT",
        )


if __name__ == "__main__":
    unittest.main()
