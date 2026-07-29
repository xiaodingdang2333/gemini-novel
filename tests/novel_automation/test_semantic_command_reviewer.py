from __future__ import annotations

import json
import shlex
import sys
import unittest

from scripts.novel_automation.semantic_review import CommandSemanticReviewer


class CommandSemanticReviewerTests(unittest.TestCase):
    def _command(self, payload: dict, exit_code: int = 0) -> str:
        source = f"import json,sys; json.load(sys.stdin); print({json.dumps(json.dumps(payload))}); sys.exit({exit_code})"
        return f"{shlex.quote(sys.executable)} -c {shlex.quote(source)}"

    def test_real_command_pass_requires_every_dimension(self) -> None:
        payload = {
            "status": "PASS", "review_mode": "MODEL_API",
            "executor": "test-reviewer",
            "dimensions": {"continuity": {"status": "PASS"}, "voice": {"status": "PASS"}},
            "required_revisions": [],
        }
        reviewer = CommandSemanticReviewer(self._command(payload))
        result = reviewer.review(text="Text", language="en", profile="english", dimensions=("continuity", "voice"))
        self.assertEqual(result.status, "PASS")

    def test_missing_dimension_is_forced_to_blocked(self) -> None:
        payload = {
            "status": "PASS", "review_mode": "MODEL_API", "executor": "test-reviewer",
            "dimensions": {"continuity": {"status": "PASS"}},
        }
        reviewer = CommandSemanticReviewer(self._command(payload))
        result = reviewer.review(text="Text", language="en", profile="english", dimensions=("continuity", "voice"))
        self.assertEqual(result.status, "BLOCKED")
        self.assertIn("SEMANTIC_REVIEW_DIMENSIONS_MISSING", result.required_revisions)

    def test_unavailable_mode_is_rejected(self) -> None:
        payload = {
            "status": "PASS", "review_mode": "UNAVAILABLE", "executor": "fake",
            "dimensions": {"continuity": {"status": "PASS"}},
        }
        reviewer = CommandSemanticReviewer(self._command(payload))
        result = reviewer.review(text="Text", language="en", profile="english", dimensions=("continuity",))
        self.assertEqual(result.status, "BLOCKED")
        self.assertIn("SEMANTIC_PASS_WITHOUT_REAL_EXECUTOR", result.required_revisions)

    def test_nonzero_exit_is_blocked(self) -> None:
        reviewer = CommandSemanticReviewer(self._command({}, exit_code=7))
        result = reviewer.review(text="Text", language="en", profile="english", dimensions=("continuity",))
        self.assertEqual(result.status, "BLOCKED")
        self.assertIn("REVIEW_EXECUTOR_EXIT:7", result.required_revisions)


if __name__ == "__main__":
    unittest.main()
