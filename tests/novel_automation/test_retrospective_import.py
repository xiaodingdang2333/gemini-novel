from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.novel_automation.git_review_receipt import REQUIRED_DIMENSIONS
from scripts.novel_automation.validate_and_promote_project import validate_project


class RetrospectiveImportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name) / "novels" / "Fixture"
        for directory in ("草稿", "章节审查", "正文", "audits"):
            (self.project / directory).mkdir(parents=True)
        self.draft = self.project / "草稿" / "CH001_Legacy.md"
        self.draft.write_text("# CH001\n" + "旧稿内容" * 600, encoding="utf-8")
        self.manifest = {
            "schema_version": "1.0",
            "project_id": "fixture-legacy-001",
            "project_path": "novels/Fixture",
            "production_branch": "novel/fixture",
            "workflow_version": "3.0.1",
            "language": "zh-CN",
            "platform": "test",
            "enabled": True,
            "validation_profile": "chinese-commercial-fiction",
            "draft_directory": "草稿",
            "formal_directory": "正文",
            "receipt_directory": "audits",
            "chapter_naming_pattern": "CH{number:03d}_*.md",
            "semantic_review_mode": "GIT_REVIEW_RECEIPT",
            "retrospective_import": {
                "enabled": True,
                "through_chapter": 1,
                "prewrite_authorization_claimed": False,
                "owner_approved_for_import": True,
                "measurement": "BODY_NON_WHITESPACE_CHARACTERS",
                "minimum": 2000,
                "maximum": 4000,
            },
        }
        dimensions = tuple(dict.fromkeys(REQUIRED_DIMENSIONS + (
            "creative_craft", "source_contamination", "chinese_readability", "platform_readability",
        )))
        receipt = {
            "schema_version": "1.0",
            "project_id": "fixture-legacy-001",
            "chapter": "CH001",
            "draft_sha256": hashlib.sha256(self.draft.read_bytes()).hexdigest(),
            "reviewer_type": "WEB_CHATGPT_OWNER_SUPERVISED",
            "review_result": "PASS",
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
            "dimensions": {name: {"result": "PASS", "findings": []} for name in dimensions},
            "findings": [],
            "owner_approved": True,
        }
        (self.project / "章节审查" / "CH001_SEMANTIC_REVIEW.json").write_text(
            json.dumps(receipt, ensure_ascii=False), encoding="utf-8"
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_retrospective_import_does_not_require_prewrite_artifacts(self) -> None:
        result = validate_project(
            project_root=self.project,
            manifest=self.manifest,
            project_state={"formal_until": 0},
            branch="novel/fixture",
            input_commit="abc",
        )
        self.assertEqual(result["status"], "PASS")
        chapter = result["chapter_results"][0]
        self.assertTrue(chapter["retrospective_import"])
        self.assertFalse(chapter["prewrite_authorization_claimed"])
        self.assertNotIn("CHAPTER_TASK_MISSING", chapter["reasons"])
        self.assertNotIn("WRITE_AUTHORIZATION_MISSING", chapter["reasons"])
        self.assertTrue(chapter["observed_length"]["contract_bound"])
        self.assertEqual(chapter["observed_length"]["contract_source"], "RETROSPECTIVE_IMPORT_POLICY")

    def test_invalid_prewrite_claim_fails_closed(self) -> None:
        self.manifest["retrospective_import"]["prewrite_authorization_claimed"] = True
        with self.assertRaisesRegex(ValueError, "RETROSPECTIVE_IMPORT_PREWRITE_CLAIM_FORBIDDEN"):
            validate_project(
                project_root=self.project,
                manifest=self.manifest,
                project_state={"formal_until": 0},
                branch="novel/fixture",
                input_commit="abc",
            )


if __name__ == "__main__":
    unittest.main()
