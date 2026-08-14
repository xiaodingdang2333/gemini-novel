from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.promotion import PromotionError, apply_successful_promotion
from scripts.novel_automation.quality_extensions import run_quality_extensions


class PromotionTests(unittest.TestCase):
    def _fixture(self, root: Path) -> tuple[Path, dict, Path, dict]:
        project = root / "novels" / "Book"
        for directory in ("草稿", "正文", "工程元数据", "章节审查", "tasks", "authorizations", "audits"):
            (project / directory).mkdir(parents=True)
        draft = project / "草稿" / "CH006_Test.md"
        draft.write_text("# CH006 Test\nBody text.\n", encoding="utf-8")
        receipt = project / "章节审查" / "CH006_SEMANTIC_REVIEW.json"
        receipt.write_text('{"review_result":"PASS"}\n', encoding="utf-8")
        draft_sha = hashlib.sha256(draft.read_bytes()).hexdigest()
        receipt_sha = hashlib.sha256(receipt.read_bytes()).hexdigest()

        contract = project / "tasks/CH006_TASK.json"
        contract.write_text(json.dumps({
            "workflow_version": "3.1.4",
            "contract_content_sha256": "c" * 64,
        }), encoding="utf-8")
        authorization = project / "authorizations/CH006_WRITE_AUTHORIZATION.json"
        authorization.write_text(json.dumps({"result": "AUTHORIZED"}), encoding="utf-8")

        state_path = project / "工程元数据" / "PROJECT_STATE.json"
        state_path.write_text(json.dumps({"formal_until": 5, "branch": "novel/book"}), encoding="utf-8")
        manifest = {
            "project_id": "book-1",
            "project_path": "novels/Book",
            "production_branch": "novel/book",
            "workflow_version": "3.0.1",
            "language": "zh-CN",
            "validation_profile": "test",
            "formal_directory": "正文",
            "draft_directory": "草稿",
            "receipt_directory": "audits",
        }
        quality = run_quality_extensions(
            project_root=project,
            manifest=manifest,
            project_state={"formal_until": 5},
            candidate_paths=[draft],
        ).payload
        row = {
            "chapter": "CH006",
            "result": "PASS",
            "reasons": [],
            "draft_path": "草稿/CH006_Test.md",
            "task_path": "tasks/CH006_TASK.json",
            "authorization_path": "authorizations/CH006_WRITE_AUTHORIZATION.json",
            "length": {
                "result": "PASS",
                "body_sha256": "body-sha",
                "measurement": "BODY_NON_WHITESPACE_CHARACTERS",
                "measured": 8,
                "minimum": 1,
                "maximum": 100,
            },
            "semantic_review": {
                "status": "PASS",
                "review_mode": "GIT_REVIEW_RECEIPT",
                "executor": "WEB_CHATGPT_CHAPTER_REVIEW",
                "receipt_path": "章节审查/CH006_SEMANTIC_REVIEW.json",
                "receipt_sha256": receipt_sha,
                "draft_sha256": draft_sha,
            },
        }
        status = {
            "status": "PASS",
            "formal_until_before": 5,
            "formal_until_after": 6,
            "fingerprint": "abc",
            "processed_range": "CH006-CH006",
            "chapter_results": [row],
            "validation_results": [row],
            "batch_first_blocked_chapter": None,
            "batch_blocking_reasons": [],
            "quality_extension_results": quality,
        }
        return project, manifest, state_path, status

    def test_pass_promotes_compact_source_bound_evidence_and_state(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            changed = apply_successful_promotion(
                project_root=project,
                manifest=manifest,
                project_state_path=state_path,
                status_payload=status,
            )
            self.assertTrue((project / "正文" / "CH006_Test.md").is_file())
            evidence = json.loads(
                (project / "evidence" / "CH006" / "CHAPTER_EVIDENCE_BUNDLE.json").read_text(encoding="utf-8")
            )
            self.assertEqual(evidence["schema_version"], "3.1")
            self.assertEqual(manifest["workflow_version"], "3.0.1")
            self.assertEqual(evidence["workflow_version"], "3.1.4")
            self.assertEqual(evidence["semantic_review"]["ref"], "章节审查/CH006_SEMANTIC_REVIEW.json")
            self.assertEqual(evidence["quality_extension"]["result"], "PASS")
            self.assertTrue(evidence["quality_extension"]["ref"].startswith("audits/QUALITY_EXTENSION_"))
            for redundant in (
                "final_decision", "draft_utf8_sha256", "quality_extension_evidence",
                "review_receipt_ref", "review_receipt_sha256", "semantic",
                "continuity", "creative_craft", "source_contamination", "formal_path", "task_ref",
            ):
                self.assertNotIn(redundant, evidence)
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(state["formal_until"], 6)
            self.assertIn("正文/CH006_Test.md", changed)

    def test_blocked_status_cannot_promote(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            status["status"] = "BLOCKED"
            with self.assertRaisesRegex(PromotionError, "PROMOTION_REQUIRES_PASS_STATUS"):
                apply_successful_promotion(project_root=project, manifest=manifest, project_state_path=state_path, status_payload=status)
            self.assertFalse((project / "正文" / "CH006_Test.md").exists())

    def test_partial_pass_prefix_cannot_promote(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            blocked = dict(status["chapter_results"][0])
            blocked["chapter"] = "CH007"
            blocked["result"] = "BLOCKED"
            blocked["reasons"] = ["SEMANTIC_REVIEW_RECEIPT_MISSING"]
            status["validation_results"] = [status["chapter_results"][0], blocked]
            status["batch_first_blocked_chapter"] = "CH007"
            status["batch_blocking_reasons"] = ["SEMANTIC_REVIEW_RECEIPT_MISSING"]
            with self.assertRaises(PromotionError):
                apply_successful_promotion(project_root=project, manifest=manifest, project_state_path=state_path, status_payload=status)
            self.assertFalse((project / "正文" / "CH006_Test.md").exists())

    def test_missing_full_validation_results_cannot_promote(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            status.pop("validation_results")
            with self.assertRaisesRegex(PromotionError, "PROMOTION_REQUIRES_FULL_BATCH_VALIDATION"):
                apply_successful_promotion(project_root=project, manifest=manifest, project_state_path=state_path, status_payload=status)

    def test_draft_change_after_validation_blocks_promotion(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            (project / "草稿" / "CH006_Test.md").write_text("changed after review", encoding="utf-8")
            with self.assertRaisesRegex(PromotionError, "PROMOTION_DRAFT_CHANGED_AFTER_REVIEW"):
                apply_successful_promotion(project_root=project, manifest=manifest, project_state_path=state_path, status_payload=status)
            self.assertFalse((project / "正文" / "CH006_Test.md").exists())

    def test_receipt_change_after_validation_blocks_promotion(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            (project / "章节审查" / "CH006_SEMANTIC_REVIEW.json").write_text("changed", encoding="utf-8")
            with self.assertRaisesRegex(PromotionError, "PROMOTION_RECEIPT_CHANGED_AFTER_VALIDATION"):
                apply_successful_promotion(project_root=project, manifest=manifest, project_state_path=state_path, status_payload=status)

    def test_state_change_during_validation_blocks_promotion(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            state_path.write_text(json.dumps({"formal_until": 6, "branch": "novel/book"}), encoding="utf-8")
            with self.assertRaisesRegex(PromotionError, "PROJECT_STATE_CHANGED_DURING_VALIDATION"):
                apply_successful_promotion(project_root=project, manifest=manifest, project_state_path=state_path, status_payload=status)

    def test_non_contiguous_result_cannot_promote(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            status["chapter_results"][0]["chapter"] = "CH007"
            status["validation_results"] = status["chapter_results"]
            with self.assertRaisesRegex(PromotionError, "PROMOTION_CHAPTERS_NOT_CONTIGUOUS"):
                apply_successful_promotion(project_root=project, manifest=manifest, project_state_path=state_path, status_payload=status)

    def test_mid_transaction_failure_rolls_back_formal_and_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            original_replace = __import__("os").replace
            calls = {"count": 0}

            def fail_on_second_target(source, target):
                calls["count"] += 1
                if calls["count"] == 2:
                    raise OSError("injected commit failure")
                return original_replace(source, target)

            with patch("scripts.novel_automation.promotion.os.replace", side_effect=fail_on_second_target):
                with self.assertRaisesRegex(PromotionError, "PROMOTION_TRANSACTION_ROLLED_BACK"):
                    apply_successful_promotion(project_root=project, manifest=manifest, project_state_path=state_path, status_payload=status)
            self.assertFalse((project / "正文" / "CH006_Test.md").exists())
            self.assertFalse((project / "evidence" / "CH006" / "CHAPTER_EVIDENCE_BUNDLE.json").exists())
            self.assertEqual(json.loads(state_path.read_text(encoding="utf-8"))["formal_until"], 5)


if __name__ == "__main__":
    unittest.main()
