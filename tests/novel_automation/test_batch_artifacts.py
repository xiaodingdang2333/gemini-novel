from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.batch_artifacts import (
    build_batch_validation_result,
    build_web_review_queue,
    write_batch_artifacts,
)


class BatchArtifactsTests(unittest.TestCase):
    def _status(self):
        return {
            "project_id": "demo-project",
            "branch": "novel/demo",
            "source_commit": "abc123",
            "fingerprint": "fingerprint",
            "requested_range": "CH008-CH012",
            "promoted_range": "CH008-CH010",
            "formal_until_before": 7,
            "formal_until_after": 10,
            "status": "PASS",
            "batch_first_blocked_chapter": "CH011",
            "batch_blocking_reasons": ["LENGTH_TOO_SHORT"],
            "validation_results": [
                {"chapter": "CH008", "result": "PASS", "reasons": []},
                {"chapter": "CH009", "result": "PASS", "reasons": []},
                {"chapter": "CH010", "result": "PASS", "reasons": []},
                {"chapter": "CH011", "result": "BLOCKED", "reasons": ["LENGTH_TOO_SHORT"]},
                {"chapter": "CH012", "result": "PASS", "reasons": []},
            ],
            "checked_at": "2026-07-29T00:00:00+00:00",
        }

    def test_batch_result_retains_all_validated_chapters(self):
        payload = build_batch_validation_result(self._status())
        self.assertEqual(payload["requested_range"], "CH008-CH012")
        self.assertEqual(payload["promoted_range"], "CH008-CH010")
        self.assertEqual(payload["first_blocked_chapter"], "CH011")
        self.assertEqual(len(payload["chapter_results"]), 5)

    def test_queue_restarts_from_first_blocked_chapter(self):
        payload = build_web_review_queue(self._status(), batch_size=10)
        self.assertEqual(payload["status"], "BLOCKED_CHAPTER_REVIEW_REQUIRED")
        self.assertEqual(payload["review_range"], "CH011-CH020")
        self.assertEqual(payload["context_range"], "CH010-CH021")

    def test_queue_advances_after_complete_pass(self):
        status = self._status()
        status["batch_first_blocked_chapter"] = None
        status["batch_blocking_reasons"] = []
        status["formal_until_after"] = 12
        payload = build_web_review_queue(status, batch_size=10)
        self.assertEqual(payload["status"], "READY_FOR_WEB_REVIEW")
        self.assertEqual(payload["review_range"], "CH013-CH022")

    def test_write_batch_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            paths = write_batch_artifacts(receipt_dir=root, status_payload=self._status())
            self.assertEqual({path.name for path in paths}, {
                "BATCH_VALIDATION_RESULT.json",
                "WEB_REVIEW_QUEUE.json",
            })
            self.assertTrue(all(path.is_file() for path in paths))


if __name__ == "__main__":
    unittest.main()
