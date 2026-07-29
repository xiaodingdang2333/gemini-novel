from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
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
                "approval_source": "CHAPTER_REVIEW_RECEIPT",
                "measurement": "BODY_NON_WHITESPACE_CHARACTERS",
                "minimum": 2000,
                "maximum": 4000,
            },
        }

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _receipt(self, *, scopes: list[str]) -> dict:
        now = datetime.now(timezone.utc).replace(microsecond=0)
        started = now - timedelta(minutes=5)
        raw = self.draft.read_bytes()
        return {
            "schema_version": "2.0",
            "project_id": "fixture-legacy-001",
            "chapter": "CH001",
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
                "review_session_id": "retrospective-review-session-0001",
            },
            "dimensions": {
                name: {
                    "result": "PASS",
                    "findings": [f"The legacy chapter has specific evidence for {name} after full retrospective review."],
                }
                for name in REQUIRED_DIMENSIONS
            },
            "findings": ["The entire legacy chapter was read and evaluated under the current ruleset."],
            "owner_approval": {
                "status": "APPROVED",
                "approved_by": "zheng Zhang",
                "approved_at": now.isoformat(),
                "evidence_ref": "approvals/CH001_RETROSPECTIVE_IMPORT.json",
                "approval_scope": scopes,
                "content_sha256": hashlib.sha256(raw).hexdigest(),
            },
        }

    def _write_receipt(self, scopes: list[str]) -> None:
        (self.project / "章节审查" / "CH001_SEMANTIC_REVIEW.json").write_text(
            json.dumps(self._receipt(scopes=scopes), ensure_ascii=False), encoding="utf-8"
        )

    def _validate(self) -> dict:
        return validate_project(
            project_root=self.project,
            manifest=self.manifest,
            project_state={"formal_until": 0},
            branch="novel/fixture",
            input_commit="abc",
        )

    def test_retrospective_import_requires_scoped_owner_approval(self) -> None:
        self._write_receipt([])
        result = self._validate()
        self.assertEqual(result["status"], "BLOCKED")
        self.assertTrue(result["needs_owner_action"])
        self.assertIn("SEMANTIC_REVIEW_OWNER_APPROVAL_SCOPE_INVALID", result["blocking_reasons"])

        self._write_receipt(["RETROSPECTIVE_IMPORT"])
        result = self._validate()
        self.assertEqual(result["status"], "PASS")
        chapter = result["chapter_results"][0]
        self.assertTrue(chapter["retrospective_import"])
        self.assertFalse(chapter["prewrite_authorization_claimed"])
        self.assertNotIn("CHAPTER_TASK_MISSING", chapter["reasons"])
        self.assertNotIn("WRITE_AUTHORIZATION_MISSING", chapter["reasons"])
        self.assertTrue(chapter["observed_length"]["contract_bound"])
        self.assertEqual(chapter["observed_length"]["contract_source"], "RETROSPECTIVE_IMPORT_POLICY")

    def test_missing_retrospective_scope_fails_even_with_other_approval(self) -> None:
        self._write_receipt(["ORIGINALITY_BORDERLINE"])
        result = self._validate()
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("RETROSPECTIVE_IMPORT_OWNER_APPROVAL_REQUIRED", result["blocking_reasons"])

    def test_invalid_prewrite_claim_fails_closed(self) -> None:
        self.manifest["retrospective_import"]["prewrite_authorization_claimed"] = True
        with self.assertRaisesRegex(ValueError, "RETROSPECTIVE_IMPORT_PREWRITE_CLAIM_FORBIDDEN"):
            self._validate()

    def test_invalid_approval_source_fails_closed(self) -> None:
        self.manifest["retrospective_import"]["approval_source"] = "MANIFEST_BOOLEAN"
        with self.assertRaisesRegex(ValueError, "RETROSPECTIVE_IMPORT_APPROVAL_SOURCE_INVALID"):
            self._validate()


if __name__ == "__main__":
    unittest.main()
