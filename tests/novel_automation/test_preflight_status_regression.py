from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.novel_dispatcher import _promotion_preflight_blocked_status
from scripts.novel_automation.promotion_preflight import PromotionPreflightError
from scripts.novel_automation.receipts import _build_public_status_card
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

    def _fixture_receipt_dir(self, root: Path) -> Path:
        project = root / "novels" / "Fixture"
        (project / "工程元数据").mkdir(parents=True)
        (project / "audits").mkdir(parents=True)
        state = {
            "project_id": "fixture",
            "workflow_version": "3.1.4",
            "phase": "P7_CHAPTER_PRODUCTION",
            "formal_until": 45,
            "next_chapter": "CH046",
            "next_action": "BUILD_CH046_TASK_FROM_CURRENT_STORY_STAGE",
        }
        (project / "工程元数据" / "PROJECT_STATE.json").write_text(
            json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return project / "audits"

    def test_promotion_only_block_is_user_visible_as_checking(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            receipt_dir = self._fixture_receipt_dir(Path(temporary))
            status = build_status(
                project_id="fixture", project_path="novels/Fixture", branch="novel/fixture",
                workflow_version="3.1.4", validation_profile="test",
                formal_until_before=45, formal_until_after=45, status="BLOCKED",
                input_commit="abc", discovered_range="CH046-CH046",
                first_blocked_chapter="CH046", blocking_reasons=["PROMOTION_DISABLED_BY_MODE"],
                batch_first_blocked_chapter="CH046", batch_blocking_reasons=["PROMOTION_DISABLED_BY_MODE"],
                needs_owner_action=False,
            )
            card = _build_public_status_card(receipt_dir=receipt_dir, status_payload=status)
            self.assertIsNotNone(card)
            self.assertEqual(card["display_status"], "正在检查")
            self.assertEqual(card["next_handler"], "服务器")
            self.assertFalse(card["user_action_required"])
            self.assertNotIn("PROMOTION_DISABLED_BY_MODE", card["plain_status"])

    def test_machine_checked_in_progress_is_writing_not_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            receipt_dir = self._fixture_receipt_dir(Path(temporary))
            status = build_status(
                project_id="fixture", project_path="novels/Fixture", branch="novel/fixture",
                workflow_version="4.1.0", validation_profile="test",
                formal_until_before=10, formal_until_after=10, status="MACHINE_CHECKED",
                input_commit="abc", discovered_range="CH011-CH011", processed_range="CH011-CH011",
                chapter_results=[{"chapter": "CH011", "result": "PASS"}],
                validation_results=[{"chapter": "CH011", "result": "PASS"}],
                needs_owner_action=False,
            )
            card = _build_public_status_card(receipt_dir=receipt_dir, status_payload=status)
            self.assertEqual(card["display_status"], "正在写")
            self.assertEqual(card["next_handler"], "网页ChatGPT")
            self.assertFalse(card["user_action_required"])
            self.assertIn("机器检查", card["plain_status"])

    def test_evidence_rebind_is_checking_not_user_blocker(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            receipt_dir = self._fixture_receipt_dir(Path(temporary))
            reason = "SEMANTIC_REVIEW_DRAFT_SHA_MISMATCH:CH046"
            status = build_status(
                project_id="fixture", project_path="novels/Fixture", branch="novel/fixture",
                workflow_version="3.1.4", validation_profile="test",
                formal_until_before=45, formal_until_after=45, status="BLOCKED",
                input_commit="abc", discovered_range="CH046-CH046",
                first_blocked_chapter="CH046", blocking_reasons=[reason],
                batch_first_blocked_chapter="CH046", batch_blocking_reasons=[reason],
                needs_owner_action=False,
            )
            card = _build_public_status_card(receipt_dir=receipt_dir, status_payload=status)
            self.assertEqual(card["display_status"], "正在检查")
            self.assertEqual(card["next_handler"], "网页ChatGPT")
            self.assertFalse(card["user_action_required"])

    def test_owner_decision_is_the_only_user_action_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            receipt_dir = self._fixture_receipt_dir(Path(temporary))
            status = build_status(
                project_id="fixture", project_path="novels/Fixture", branch="novel/fixture",
                workflow_version="3.1.4", validation_profile="test",
                formal_until_before=45, formal_until_after=45, status="NEEDS_OWNER",
                input_commit="abc", discovered_range="CH046-CH046",
                first_blocked_chapter="CH046", blocking_reasons=["OWNER_DECISION_REQUIRED"],
                needs_owner_action=True,
            )
            card = _build_public_status_card(receipt_dir=receipt_dir, status_payload=status)
            self.assertEqual(card["display_status"], "已阻塞")
            self.assertEqual(card["next_handler"], "用户")
            self.assertTrue(card["user_action_required"])
            self.assertTrue(card["user_action"])



if __name__ == "__main__":
    unittest.main()
