from __future__ import annotations

import unittest

from scripts.novel_automation.novel_dispatcher import _promotion_preflight_blocked_status
from scripts.novel_automation.promotion_preflight import PromotionPreflightError
from scripts.novel_automation.status import build_status


class PreflightStatusRegressionTests(unittest.TestCase):
    def test_preflight_failure_becomes_persistable_project_blocker(self) -> None:
        passed = build_status(
            project_id="fixture",
            project_path="novels/Fixture",
            branch="novel/fixture",
            workflow_version="3.1.4",
            validation_profile="chinese-commercial-fiction",
            formal_until_before=45,
            formal_until_after=46,
            status="PASS",
            input_commit="abc123",
            discovered_range="CH046-CH046",
            processed_range="CH046-CH046",
            chapter_results=[{"chapter": "CH046", "result": "PASS"}],
            validation_results=[{"chapter": "CH046", "result": "PASS"}],
            project_state_sha256="state-sha",
        )
        blocked = _promotion_preflight_blocked_status(
            passed,
            PromotionPreflightError(
                "PROMOTION_PREFLIGHT_FAILED:PromotionFinalizeError:IMMUTABLE_CONTRACT_HASH_MISMATCH:CH046"
            ),
        )
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["formal_until_after"], 45)
        self.assertEqual(blocked["first_blocked_chapter"], "CH046")
        self.assertIn("IMMUTABLE_CONTRACT_HASH_MISMATCH", blocked["blocking_reasons"][0])
        self.assertEqual(blocked["validation_results"][0]["chapter"], "CH046")
        self.assertTrue(blocked["retryable"])


if __name__ == "__main__":
    unittest.main()
