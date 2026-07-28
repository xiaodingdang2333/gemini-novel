from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.novel_automation.git_review_receipt import REQUIRED_DIMENSIONS
from scripts.novel_automation.promotion import apply_successful_promotion
from scripts.novel_automation.validate_and_promote_project import validate_project


class ContiguousPassPrefixTests(unittest.TestCase):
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
                "owner_approved_for_import": True,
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
        self.dimensions = tuple(dict.fromkeys(REQUIRED_DIMENSIONS + (
            "creative_craft",
            "source_contamination",
            "chinese_readability",
            "platform_readability",
        )))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _write_draft(self, number: int) -> Path:
        path = self.project / "草稿" / f"CH{number:03d}_Fixture.md"
        path.write_text(f"# CH{number:03d}\n" + "测试正文" * 600, encoding="utf-8")
        return path

    def _write_receipt(self, number: int, draft: Path) -> None:
        chapter = f"CH{number:03d}"
        receipt = {
            "schema_version": "1.0",
            "project_id": self.manifest["project_id"],
            "chapter": chapter,
            "draft_sha256": hashlib.sha256(draft.read_bytes()).hexdigest(),
            "reviewer_type": "WEB_CHATGPT_OWNER_SUPERVISED",
            "review_result": "PASS",
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "dimensions": {name: {"result": "PASS", "findings": []} for name in self.dimensions},
            "findings": [],
            "owner_approved": True,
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

    def test_promotes_only_passing_prefix_when_next_receipt_is_missing(self) -> None:
        first = self._write_draft(1)
        self._write_draft(2)
        self._write_receipt(1, first)

        result = self._validate()

        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["formal_until_after"], 1)
        self.assertEqual(result["processed_range"], "CH001-CH001")
        self.assertEqual([row["chapter"] for row in result["chapter_results"]], ["CH001"])
        self.assertTrue(all(row["result"] == "PASS" for row in result["chapter_results"]))

        apply_successful_promotion(
            project_root=self.project,
            manifest=self.manifest,
            project_state_path=self.state_path,
            status_payload=result,
        )
        state = json.loads(self.state_path.read_text(encoding="utf-8"))
        self.assertEqual(state["formal_until"], 1)
        self.assertTrue((self.project / "正文" / first.name).is_file())
        self.assertFalse(any((self.project / "正文").glob("CH002_*.md")))

    def test_first_missing_receipt_remains_blocked(self) -> None:
        self._write_draft(1)
        result = self._validate()

        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["formal_until_after"], 0)
        self.assertEqual(result["first_blocked_chapter"], "CH001")
        self.assertIn("SEMANTIC_REVIEW_RECEIPT_MISSING", result["blocking_reasons"])

    def test_two_passing_chapters_are_promoted_together(self) -> None:
        first = self._write_draft(1)
        second = self._write_draft(2)
        self._write_receipt(1, first)
        self._write_receipt(2, second)

        result = self._validate()

        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["formal_until_after"], 2)
        self.assertEqual(result["processed_range"], "CH001-CH002")
        self.assertEqual(
            [row["chapter"] for row in result["chapter_results"]],
            ["CH001", "CH002"],
        )


if __name__ == "__main__":
    unittest.main()
