from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scripts.novel_automation.git_review_receipt import (
    REQUIRED_DIMENSIONS,
    load_and_validate_receipt,
)
from scripts.novel_automation.validate_and_promote_project import validate_project
from test_production_control_plane_activation import ProductionControlPlaneActivationTests  # noqa: F401


ALL_DIMS = tuple(dict.fromkeys(REQUIRED_DIMENSIONS + (
    "grammar_and_mechanics",
    "idiomatic_word_choice_and_collocation",
    "dialogue_naturalness",
    "narrative_rhythm",
    "cultural_and_genre_register",
    "chinese_to_english_transfer_risk",
    "voice_consistency",
)))


class GitReviewReceiptTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.project = self.root / "novels" / "Fixture"
        for directory in ("草稿", "章节任务", "写作授权", "章节合同", "章节审查", "正文", "audits"):
            (self.project / directory).mkdir(parents=True)
        self.manifest = {
            "schema_version": "1.0",
            "project_id": "fixture-001",
            "project_path": "novels/Fixture",
            "production_branch": "novel/fixture",
            "workflow_version": "3.0.1",
            "language": "en",
            "platform": "test",
            "enabled": True,
            "validation_profile": "english-commercial-fiction",
            "draft_directory": "草稿",
            "formal_directory": "正文",
            "receipt_directory": "audits",
            "chapter_naming_pattern": "CH{number:03d}_*.md",
            "semantic_review_mode": "GIT_REVIEW_RECEIPT",
        }
        self.state = {"formal_until": 0, "branch": "novel/fixture"}
        self.draft = self.project / "草稿" / "CH001_Test.md"
        self.draft.write_bytes(b"# CH001\n" + b"word " * 120)
        (self.project / "章节任务" / "CH001_TASK.json").write_text("{}")
        (self.project / "写作授权" / "CH001_WRITE_AUTHORIZATION.json").write_text("{}")
        (self.project / "章节合同" / "CH001_LENGTH_CONTRACT.json").write_text(json.dumps({
            "measurement": "WORD_COUNT",
            "minimum": 100,
            "maximum": 300,
            "version": "1.0",
        }))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _receipt(self, **overrides: object) -> dict:
        now = datetime.now(timezone.utc).replace(microsecond=0)
        started = now - timedelta(minutes=5)
        dimensions = {
            name: {
                "result": "PASS",
                "findings": [f"{name} evidence is specific to chapter one and supports the recorded decision."],
            }
            for name in ALL_DIMS
        }
        draft_bytes = self.draft.read_bytes()
        payload = {
            "schema_version": "2.0",
            "project_id": "fixture-001",
            "chapter": "CH001",
            "draft_sha256": hashlib.sha256(draft_bytes).hexdigest(),
            "draft_byte_count": len(draft_bytes),
            "reviewer_type": "WEB_CHATGPT_CHAPTER_REVIEW",
            "review_result": "PASS",
            "reviewed_at": now.isoformat(),
            "review_execution": {
                "full_text_read": True,
                "started_at": started.isoformat(),
                "completed_at": now.isoformat(),
                "source_byte_count": len(draft_bytes),
                "source_line_count": len(draft_bytes.decode("utf-8-sig").splitlines()),
                "review_session_id": "fixture-review-session-0001",
            },
            "dimensions": dimensions,
            "findings": ["The full chapter was read and each required dimension has chapter-specific evidence."],
            "owner_approval": {"status": "NOT_REQUIRED"},
        }
        payload.update(overrides)
        return payload

    def _write_receipt(self, payload: dict | None = None) -> Path:
        path = self.project / "章节审查" / "CH001_SEMANTIC_REVIEW.json"
        path.write_text(json.dumps(payload or self._receipt()), encoding="utf-8")
        return path

    def _validate(self):
        return load_and_validate_receipt(
            project_root=self.project,
            manifest=self.manifest,
            chapter="CH001",
            draft_path=self.draft,
            required_dimensions=ALL_DIMS,
        )

    def test_valid_receipt_and_raw_sha_binding(self) -> None:
        path = self._write_receipt()
        result = self._validate()
        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.receipt_path, "章节审查/CH001_SEMANTIC_REVIEW.json")
        self.assertTrue(path.exists())

    def test_draft_change_invalidates_receipt(self) -> None:
        self._write_receipt()
        self.draft.write_bytes(self.draft.read_bytes() + b"\n")
        result = self._validate()
        self.assertIn("SEMANTIC_REVIEW_DRAFT_SHA_MISMATCH", result.required_revisions)
        self.assertIn("SEMANTIC_REVIEW_DRAFT_BYTE_COUNT_MISMATCH", result.required_revisions)

    def test_audited_title_only_prior_sha_can_preserve_semantic_receipt(self) -> None:
        payload = self._receipt()
        prior_sha = payload["draft_sha256"]
        self._write_receipt(payload)
        original = self.draft.read_bytes()
        newline = original.find(b"\n")
        body = original[newline + 1:]
        self.draft.write_bytes(b"# CH001 renamed title\n" + body)
        result = load_and_validate_receipt(
            project_root=self.project,
            manifest=self.manifest,
            chapter="CH001",
            draft_path=self.draft,
            required_dimensions=ALL_DIMS,
            accepted_prior_draft_sha256=prior_sha,
        )
        self.assertEqual(result.status, "PASS")
        self.assertNotIn("SEMANTIC_REVIEW_DRAFT_SHA_MISMATCH", result.required_revisions)
        self.assertNotIn("SEMANTIC_REVIEW_DRAFT_BYTE_COUNT_MISMATCH", result.required_revisions)
        self.assertNotIn("SEMANTIC_REVIEW_SOURCE_BYTE_COUNT_MISMATCH", result.required_revisions)

    def test_unproven_prior_sha_does_not_preserve_semantic_receipt(self) -> None:
        payload = self._receipt()
        self._write_receipt(payload)
        original = self.draft.read_bytes()
        newline = original.find(b"\n")
        self.draft.write_bytes(b"# CH001 renamed title\n" + original[newline + 1:])
        result = load_and_validate_receipt(
            project_root=self.project,
            manifest=self.manifest,
            chapter="CH001",
            draft_path=self.draft,
            required_dimensions=ALL_DIMS,
            accepted_prior_draft_sha256="0" * 64,
        )
        self.assertIn("SEMANTIC_REVIEW_DRAFT_SHA_MISMATCH", result.required_revisions)
        self.assertIn("SEMANTIC_REVIEW_DRAFT_BYTE_COUNT_MISMATCH", result.required_revisions)

    def test_server_receipt_requires_server_project_and_keeps_real_identity(self) -> None:
        self._write_receipt(self._receipt(reviewer_type="SERVER_CODEX_CHAPTER_REVIEW"))
        self.assertIn("SEMANTIC_REVIEW_REVIEWER_TYPE_INVALID", self._validate().required_revisions)
        self.manifest["semantic_review_executor"] = "SERVER_CODEX"
        result = self._validate()
        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.executor, "SERVER_CODEX_CHAPTER_REVIEW")
        self.draft.write_bytes(self.draft.read_bytes() + b"\nchanged")
        self.assertIn("SEMANTIC_REVIEW_DRAFT_SHA_MISMATCH", self._validate().required_revisions)

    def test_server_project_rejects_web_identity(self) -> None:
        self.manifest["semantic_review_executor"] = "SERVER_CODEX"
        self._write_receipt()
        self.assertIn("SEMANTIC_REVIEW_REVIEWER_TYPE_INVALID", self._validate().required_revisions)

    def test_empty_or_placeholder_findings_fail_closed(self) -> None:
        empty = self._receipt()
        empty["dimensions"]["continuity"]["findings"] = []
        self._write_receipt(empty)
        self.assertIn("SEMANTIC_REVIEW_DIMENSION_EVIDENCE_INVALID:continuity", self._validate().required_revisions)

        placeholder = self._receipt()
        placeholder["dimensions"]["continuity"]["findings"] = ["全部通过，没有问题"]
        self._write_receipt(placeholder)
        self.assertIn("SEMANTIC_REVIEW_DIMENSION_EVIDENCE_INVALID:continuity", self._validate().required_revisions)

        explicit_template_placeholder = self._receipt()
        explicit_template_placeholder["dimensions"]["source_contamination"]["findings"] = ["模板：待补具体来源污染证据"]
        self._write_receipt(explicit_template_placeholder)
        self.assertIn(
            "SEMANTIC_REVIEW_DIMENSION_EVIDENCE_INVALID:source_contamination",
            self._validate().required_revisions,
        )

    def test_substantive_template_word_inside_finding_is_not_placeholder(self) -> None:
        payload = self._receipt()
        payload["dimensions"]["source_contamination"]["findings"] = [
            "人物、保险事件与共同房产均由当前项目连续展开，没有复制外部作品专名、独特事件模板或近邻表达。"
        ]
        self._write_receipt(payload)
        result = self._validate()
        self.assertEqual(result.status, "PASS")
        self.assertNotIn(
            "SEMANTIC_REVIEW_DIMENSION_EVIDENCE_INVALID:source_contamination",
            result.required_revisions,
        )

    def test_full_text_execution_evidence_is_required(self) -> None:
        payload = self._receipt()
        payload["review_execution"]["full_text_read"] = False
        self._write_receipt(payload)
        self.assertIn("SEMANTIC_REVIEW_FULL_TEXT_NOT_ATTESTED", self._validate().required_revisions)

    def test_normal_chapter_does_not_require_owner_approval(self) -> None:
        self._write_receipt(self._receipt(owner_approval={"status": "NOT_REQUIRED"}))
        self.assertEqual(self._validate().status, "PASS")

    def test_borderline_originality_requires_scoped_owner_approval(self) -> None:
        payload = self._receipt()
        payload["dimensions"]["originality_risk"] = {
            "result": "BORDERLINE",
            "findings": ["A market-standard premise overlap remains, but no copied expression or distinctive sequence was found."],
        }
        payload["review_result"] = "PASS_WITH_OWNER_APPROVAL"
        self._write_receipt(payload)
        result = self._validate()
        self.assertIn("SEMANTIC_REVIEW_BORDERLINE_OWNER_APPROVAL_REQUIRED", result.required_revisions)

        payload["owner_approval"] = {
            "status": "APPROVED",
            "approved_by": "zheng Zhang",
            "approved_at": payload["reviewed_at"],
            "evidence_ref": "approvals/CH001_ORIGINALITY_BORDERLINE_APPROVAL.json",
            "approval_scope": ["ORIGINALITY_BORDERLINE"],
            "content_sha256": hashlib.sha256(self.draft.read_bytes()).hexdigest(),
        }
        self._write_receipt(payload)
        self.assertEqual(self._validate().status, "PASS")

    def test_borderline_scope_must_exactly_match_dimensions(self) -> None:
        payload = self._receipt()
        payload["dimensions"]["source_contamination"] = {
            "result": "BORDERLINE",
            "findings": ["One imported research phrase needs risk acceptance, while the chapter remains independently structured."],
        }
        payload["review_result"] = "PASS_WITH_OWNER_APPROVAL"
        payload["owner_approval"] = {
            "status": "APPROVED",
            "approved_by": "zheng Zhang",
            "approved_at": payload["reviewed_at"],
            "evidence_ref": "approvals/CH001_SOURCE_RISK_APPROVAL.json",
            "approval_scope": ["ORIGINALITY_BORDERLINE"],
        }
        self._write_receipt(payload)
        self.assertIn("SEMANTIC_REVIEW_BORDERLINE_APPROVAL_SCOPE_MISMATCH", self._validate().required_revisions)

    def test_non_risk_dimension_cannot_be_owner_overridden(self) -> None:
        payload = self._receipt()
        payload["dimensions"]["continuity"] = {
            "result": "BORDERLINE",
            "findings": ["The chapter transition remains uncertain and requires substantive continuity repair before promotion."],
        }
        payload["review_result"] = "PASS_WITH_OWNER_APPROVAL"
        payload["owner_approval"] = {
            "status": "APPROVED",
            "approved_by": "zheng Zhang",
            "approved_at": payload["reviewed_at"],
            "evidence_ref": "approvals/CH001_INVALID_CONTINUITY_OVERRIDE.json",
            "approval_scope": ["ORIGINALITY_BORDERLINE"],
        }
        self._write_receipt(payload)
        self.assertIn("SEMANTIC_REVIEW_BORDERLINE_NOT_APPROVABLE:continuity", self._validate().required_revisions)

    def test_blocked_dimension_cannot_be_overridden(self) -> None:
        payload = self._receipt()
        payload["dimensions"]["source_contamination"] = {
            "result": "BLOCKED",
            "findings": ["Distinctive source wording is present and must be rewritten before the chapter can be promoted."],
        }
        payload["review_result"] = "BLOCKED"
        payload["owner_approval"] = {
            "status": "APPROVED",
            "approved_by": "zheng Zhang",
            "approved_at": payload["reviewed_at"],
            "evidence_ref": "approvals/CH001_BLOCKED_RISK_APPROVAL.json",
            "approval_scope": ["SOURCE_CONTAMINATION_BORDERLINE"],
        }
        self._write_receipt(payload)
        self.assertIn("SEMANTIC_REVIEW_DIMENSION_BLOCKED", self._validate().required_revisions)

    def test_missing_receipt_blocks_project(self) -> None:
        result = validate_project(
            project_root=self.project,
            manifest=self.manifest,
            project_state=self.state,
            branch="novel/fixture",
            input_commit="abc",
        )
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("SEMANTIC_REVIEW_RECEIPT_MISSING", result["blocking_reasons"])

    def test_git_receipt_pass_is_recorded_in_validation(self) -> None:
        self._write_receipt()
        result = validate_project(
            project_root=self.project,
            manifest=self.manifest,
            project_state=self.state,
            branch="novel/fixture",
            input_commit="abc",
        )
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["chapter_results"][0]["semantic_review"]["review_mode"], "GIT_REVIEW_RECEIPT")

    def test_receipt_change_changes_business_fingerprint(self) -> None:
        self._write_receipt()
        first = validate_project(
            project_root=self.project,
            manifest=self.manifest,
            project_state=self.state,
            branch="novel/fixture",
            input_commit="abc",
        )
        changed = self._receipt()
        changed["dimensions"]["continuity"]["findings"] = [
            "The chapter directly continues the prior decision and preserves the established event sequence."
        ]
        self._write_receipt(changed)
        second = validate_project(
            project_root=self.project,
            manifest=self.manifest,
            project_state=self.state,
            branch="novel/fixture",
            input_commit="abc",
        )
        self.assertNotEqual(first["fingerprint"], second["fingerprint"])

    def test_unsafe_and_ambiguous_receipts_fail_closed(self) -> None:
        self.manifest["artifact_layout"] = {
            "review_receipt": {"directories": ["../outside"], "patterns": ["{chapter}.json"]}
        }
        result = self._validate()
        self.assertTrue(any("PATH" in reason or "ESCAPES" in reason for reason in result.required_revisions))

        self.manifest.pop("artifact_layout")
        self._write_receipt()
        (self.project / "章节审查" / "CH001_copy_SEMANTIC_REVIEW.json").write_text(json.dumps(self._receipt()))
        self.manifest["artifact_layout"] = {
            "review_receipt": {
                "directories": ["章节审查"],
                "patterns": ["{chapter}_SEMANTIC_REVIEW.json", "{chapter}_copy_SEMANTIC_REVIEW.json"],
            }
        }
        result = self._validate()
        self.assertIn("AMBIGUOUS_ARTIFACT", result.required_revisions[0])


if __name__ == "__main__":
    unittest.main()
