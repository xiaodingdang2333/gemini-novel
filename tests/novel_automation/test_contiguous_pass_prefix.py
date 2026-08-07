from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scripts.novel_automation.git_review_receipt import REQUIRED_DIMENSIONS
from scripts.novel_automation.promotion import PromotionError, apply_successful_promotion
from scripts.novel_automation.quality_extensions import attach_quality_extension_to_status, run_quality_extensions
from scripts.novel_automation.validate_and_promote_project import validate_project


class ContiguousBatchFailClosedTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name) / "novels" / "Fixture"
        for directory in ("草稿", "章节审查", "正文", "audits", "工程元数据"):
            (self.project / directory).mkdir(parents=True)
        self.state_path = self.project / "工程元数据" / "PROJECT_STATE.json"
        self.state_path.write_text(json.dumps({"formal_until": 0}), encoding="utf-8")
        self.manifest = {
            "schema_version": "1.0",
            "project_id": "fixture-prefix-001",
            "project_path": "novels/Fixture",
            "production_branch": "novel/fixture-prefix",
            "workflow_version": "3.0.1",
            "language": "zh-CN",
            "platform": "test",
            "enabled": True,
            "validation_profile": "chinese-commercial-fiction",
            "semantic_review_mode": "GIT_REVIEW_RECEIPT",
            "draft_directory": "草稿",
            "formal_directory": "正文",
            "receipt_directory": "audits",
            "chapter_naming_pattern": "CH{number:03d}_*.md",
            "retrospective_import": {
                "enabled": True,
                "through_chapter": 2,
                "prewrite_authorization_claimed": False,
                "approval_source": "CHAPTER_REVIEW_RECEIPT",
                "measurement": "BODY_NON_WHITESPACE_CHARACTERS",
                "minimum": 2000,
                "maximum": 4000,
            },
            "artifact_layout": {
                "review_receipt": {
                    "directories": ["章节审查"],
                    "patterns": ["{chapter}_GIT_REVIEW_RECEIPT.json"],
                }
            },
        }
        self.dimensions = REQUIRED_DIMENSIONS

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _write_draft(self, number: int) -> Path:
        path = self.project / "草稿" / f"CH{number:03d}_Fixture.md"
        # Keep fixture chapters long enough for the historical length contract while
        # deliberately using different lexical material so the 3.1 duplicate-text
        # scanner does not confuse test fixture reuse with a production defect.
        body_by_number = {
            1: "雨棚下的旧售票窗被风吹得发响，值班人逐张核对车票和登记簿，直到末班车进站才发现编号断了一页。",
            2: "仓库门口的磅秤一直偏着半格，保管员重新拆开麻袋核对封条，等叉车停稳后才发现入库单少了一联。",
        }
        body = body_by_number.get(number, f"第{number}章测试现场包含独立人物行动、具体物件和连续因果。")
        path.write_text(f"# CH{number:03d}\n" + body * 55, encoding="utf-8")
        return path

    def _write_receipt(self, number: int, draft: Path) -> None:
        chapter = f"CH{number:03d}"
        now = datetime.now(timezone.utc).replace(microsecond=0)
        started = now - timedelta(minutes=5)
        raw = draft.read_bytes()
        receipt = {
            "schema_version": "2.0",
            "project_id": self.manifest["project_id"],
            "chapter": chapter,
            "draft_sha256": hashlib.sha256(raw).hexdigest(),
            "draft_byte_count": len(raw),
            "reviewer_type": "WEB_CHATGPT_CHAPTER_REVIEW",
            "review_result": "PASS",
            "reviewed_at": now.isoformat(),
            "review_execution": {
                "full_text_read": True,
                "started_at": started.isoformat(),
                "completed_at": now.isoformat(),
                "source_byte_count": len(raw),
                "source_line_count": len(raw.decode("utf-8-sig").splitlines()),
                "review_session_id": f"fixture-prefix-review-{number:04d}",
            },
            "dimensions": {
                name: {
                    "result": "PASS",
                    "findings": [f"{chapter} has specific evidence for {name} and the reviewed text supports this decision."],
                }
                for name in self.dimensions
            },
            "findings": [f"{chapter} was fully read and contains chapter-specific review evidence."],
            "owner_approval": {
                "status": "APPROVED",
                "approved_by": "zheng Zhang",
                "approved_at": now.isoformat(),
                "evidence_ref": f"approvals/{chapter}_RETROSPECTIVE_IMPORT.json",
                "approval_scope": ["RETROSPECTIVE_IMPORT"],
                "content_sha256": hashlib.sha256(raw).hexdigest(),
            },
        }
        (self.project / "章节审查" / f"{chapter}_GIT_REVIEW_RECEIPT.json").write_text(
            json.dumps(receipt, ensure_ascii=False), encoding="utf-8"
        )

    def _validate(self) -> dict:
        return validate_project(
            project_root=self.project,
            manifest=self.manifest,
            project_state={"formal_until": 0},
            branch=self.manifest["production_branch"],
            input_commit="abc",
        )

    def _attach_quality(self, result: dict, drafts: list[Path]) -> dict:
        quality = run_quality_extensions(
            project_root=self.project,
            manifest=self.manifest,
            project_state={"formal_until": 0},
            candidate_paths=drafts,
            execute_isolated_review=False,
        )
        self.assertEqual(quality.status, "PASS", quality.blocking_reasons)
        return attach_quality_extension_to_status(result, quality.payload)

    def test_missing_later_receipt_blocks_entire_batch(self) -> None:
        first = self._write_draft(1)
        self._write_draft(2)
        self._write_receipt(1, first)

        result = self._validate()

        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["formal_until_after"], 0)
        self.assertIsNone(result["processed_range"])
        self.assertEqual(result["chapter_results"], [])
        self.assertEqual(result["first_blocked_chapter"], "CH002")
        self.assertEqual([row["chapter"] for row in result["validation_results"]], ["CH001", "CH002"])
        with self.assertRaises(PromotionError):
            apply_successful_promotion(
                project_root=self.project,
                manifest=self.manifest,
                project_state_path=self.state_path,
                status_payload=result,
            )
        self.assertEqual(json.loads(self.state_path.read_text(encoding="utf-8"))["formal_until"], 0)
        self.assertFalse((self.project / "正文" / first.name).exists())

    def test_first_missing_receipt_remains_blocked(self) -> None:
        self._write_draft(1)
        result = self._validate()

        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["formal_until_after"], 0)
        self.assertEqual(result["first_blocked_chapter"], "CH001")
        self.assertIn("SEMANTIC_REVIEW_RECEIPT_MISSING", result["blocking_reasons"])

    def _materialize_current_promotion_refs(self, result: dict) -> None:
        rows = result.get("validation_results") or []

        for row in rows:
            chapter = str(row["chapter"])

            task_ref = str(row.get("task_path") or f"tasks/{chapter}_TASK.json")
            authorization_ref = str(
                row.get("authorization_path")
                or f"authorizations/{chapter}_WRITE_AUTHORIZATION.json"
            )

            row["task_path"] = task_ref
            row["authorization_path"] = authorization_ref

            task = self.project / task_ref
            task.parent.mkdir(parents=True, exist_ok=True)
            task.write_text(
                json.dumps({"contract_content_sha256": "c" * 64}),
                encoding="utf-8",
            )

            authorization = self.project / authorization_ref
            authorization.parent.mkdir(parents=True, exist_ok=True)
            authorization.write_text(
                json.dumps({"result": "AUTHORIZED"}),
                encoding="utf-8",
            )

        # Keep both status views aligned if they are distinct lists.
        by_chapter = {
            str(row["chapter"]): row
            for row in rows
        }
        for row in result.get("chapter_results") or []:
            canonical = by_chapter.get(str(row.get("chapter")))
            if canonical is not None:
                row["task_path"] = canonical["task_path"]
                row["authorization_path"] = canonical["authorization_path"]

    def test_two_passing_chapters_are_promoted_together(self) -> None:
        first = self._write_draft(1)
        second = self._write_draft(2)
        self._write_receipt(1, first)
        self._write_receipt(2, second)

        result = self._validate()

        self.assertEqual(result["status"], "PASS")
        self._materialize_current_promotion_refs(result)
        self.assertEqual(result["formal_until_after"], 2)
        self.assertEqual(result["processed_range"], "CH001-CH002")
        self.assertEqual([row["chapter"] for row in result["chapter_results"]], ["CH001", "CH002"])
        result = self._attach_quality(result, [first, second])
        apply_successful_promotion(
            project_root=self.project,
            manifest=self.manifest,
            project_state_path=self.state_path,
            status_payload=result,
        )
        self.assertTrue((self.project / "正文" / first.name).is_file())
        self.assertTrue((self.project / "正文" / second.name).is_file())
        self.assertEqual(json.loads(self.state_path.read_text(encoding="utf-8"))["formal_until"], 2)


if __name__ == "__main__":
    unittest.main()
