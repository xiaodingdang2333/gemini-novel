from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.novel_automation.git_review_receipt import (
    REQUIRED_DIMENSIONS,
    load_and_validate_receipt,
)
from scripts.novel_automation.validate_and_promote_project import validate_project


ALL_DIMS = tuple(dict.fromkeys(REQUIRED_DIMENSIONS + (
    "creative_craft", "source_contamination", "grammar_and_mechanics",
    "idiomatic_word_choice_and_collocation", "dialogue_naturalness",
    "narrative_rhythm", "cultural_and_genre_register",
    "chinese_to_english_transfer_risk", "voice_consistency", "platform_readability",
)))


class GitReviewReceiptTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.project = self.root / "novels" / "Fixture"
        for directory in ("草稿", "章节任务", "写作授权", "章节合同", "章节审查", "正文", "audits"):
            (self.project / directory).mkdir(parents=True)
        self.manifest = {
            "schema_version": "1.0", "project_id": "fixture-001", "project_path": "novels/Fixture",
            "production_branch": "novel/fixture", "workflow_version": "3.0.1", "language": "en",
            "platform": "test", "enabled": True, "validation_profile": "english-commercial-fiction",
            "draft_directory": "草稿", "formal_directory": "正文", "receipt_directory": "audits",
            "chapter_naming_pattern": "CH{number:03d}_*.md", "semantic_review_mode": "GIT_REVIEW_RECEIPT",
        }
        self.state = {"formal_until": 0, "branch": "novel/fixture"}
        self.draft = self.project / "草稿" / "CH001_Test.md"
        self.draft.write_bytes(b"# CH001\n" + b"word " * 120)
        (self.project / "章节任务" / "CH001_TASK.json").write_text("{}")
        (self.project / "写作授权" / "CH001_WRITE_AUTHORIZATION.json").write_text("{}")
        (self.project / "章节合同" / "CH001_LENGTH_CONTRACT.json").write_text(json.dumps({
            "measurement": "WORD_COUNT", "minimum": 100, "maximum": 300, "version": "1.0",
        }))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _receipt(self, **overrides: object) -> dict:
        dimensions = {name: {"result": "PASS", "findings": []} for name in ALL_DIMS}
        payload = {
            "schema_version": "1.0", "project_id": "fixture-001", "chapter": "CH001",
            "draft_sha256": hashlib.sha256(self.draft.read_bytes()).hexdigest(),
            "reviewer_type": "WEB_CHATGPT_OWNER_SUPERVISED", "review_result": "PASS",
            "reviewed_at": datetime.now(timezone.utc).isoformat(), "dimensions": dimensions,
            "findings": [], "owner_approved": True,
        }
        payload.update(overrides)
        return payload

    def _write_receipt(self, payload: dict | None = None) -> Path:
        path = self.project / "章节审查" / "CH001_SEMANTIC_REVIEW.json"
        path.write_text(json.dumps(payload or self._receipt()), encoding="utf-8")
        return path

    def test_valid_receipt_and_raw_sha_binding(self) -> None:
        path = self._write_receipt()
        result = load_and_validate_receipt(
            project_root=self.project, manifest=self.manifest, chapter="CH001",
            draft_path=self.draft, required_dimensions=ALL_DIMS,
        )
        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.receipt_path, "章节审查/CH001_SEMANTIC_REVIEW.json")
        self.assertTrue(path.exists())

    def test_draft_change_invalidates_receipt(self) -> None:
        self._write_receipt()
        self.draft.write_bytes(self.draft.read_bytes() + b"\n")
        result = load_and_validate_receipt(
            project_root=self.project, manifest=self.manifest, chapter="CH001",
            draft_path=self.draft, required_dimensions=ALL_DIMS,
        )
        self.assertIn("SEMANTIC_REVIEW_DRAFT_SHA_MISMATCH", result.required_revisions)

    def test_project_chapter_owner_and_dimension_guards(self) -> None:
        self._write_receipt(self._receipt(project_id="other"))
        result = load_and_validate_receipt(project_root=self.project, manifest=self.manifest,
                                           chapter="CH001", draft_path=self.draft, required_dimensions=ALL_DIMS)
        self.assertIn("SEMANTIC_REVIEW_PROJECT_MISMATCH", result.required_revisions)
        self._write_receipt(self._receipt(owner_approved="true"))
        result = load_and_validate_receipt(project_root=self.project, manifest=self.manifest,
                                           chapter="CH001", draft_path=self.draft, required_dimensions=ALL_DIMS)
        self.assertIn("SEMANTIC_REVIEW_OWNER_NOT_APPROVED", result.required_revisions)
        blocked = self._receipt()
        blocked["dimensions"]["continuity"]["result"] = "BLOCKED"
        blocked["review_result"] = "BLOCKED"
        self._write_receipt(blocked)
        result = load_and_validate_receipt(project_root=self.project, manifest=self.manifest,
                                           chapter="CH001", draft_path=self.draft, required_dimensions=ALL_DIMS)
        self.assertIn("SEMANTIC_REVIEW_DIMENSION_BLOCKED", result.required_revisions)

    def test_missing_receipt_blocks_project(self) -> None:
        result = validate_project(project_root=self.project, manifest=self.manifest, project_state=self.state,
                                  branch="novel/fixture", input_commit="abc")
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("SEMANTIC_REVIEW_RECEIPT_MISSING", result["blocking_reasons"])

    def test_git_receipt_pass_is_recorded_in_validation(self) -> None:
        self._write_receipt()
        result = validate_project(project_root=self.project, manifest=self.manifest, project_state=self.state,
                                  branch="novel/fixture", input_commit="abc")
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["chapter_results"][0]["semantic_review"]["review_mode"], "GIT_REVIEW_RECEIPT")

    def test_receipt_change_changes_business_fingerprint(self) -> None:
        self._write_receipt()
        first = validate_project(project_root=self.project, manifest=self.manifest, project_state=self.state,
                                 branch="novel/fixture", input_commit="abc")
        changed = self._receipt()
        changed["dimensions"]["continuity"]["findings"] = ["owner note"]
        self._write_receipt(changed)
        second = validate_project(project_root=self.project, manifest=self.manifest, project_state=self.state,
                                  branch="novel/fixture", input_commit="abc")
        self.assertNotEqual(first["fingerprint"], second["fingerprint"])

    def test_unsafe_and_ambiguous_receipts_fail_closed(self) -> None:
        self.manifest["artifact_layout"] = {"review_receipt": {"directories": ["../outside"], "patterns": ["{chapter}.json"]}}
        result = load_and_validate_receipt(project_root=self.project, manifest=self.manifest,
                                           chapter="CH001", draft_path=self.draft, required_dimensions=ALL_DIMS)
        self.assertTrue(any("PATH" in reason or "ESCAPES" in reason for reason in result.required_revisions))
        self.manifest.pop("artifact_layout")
        self._write_receipt()
        (self.project / "章节审查" / "CH001_copy_SEMANTIC_REVIEW.json").write_text(json.dumps(self._receipt()))
        self.manifest["artifact_layout"] = {"review_receipt": {"directories": ["章节审查"], "patterns": ["{chapter}_SEMANTIC_REVIEW.json", "{chapter}_copy_SEMANTIC_REVIEW.json"]}}
        result = load_and_validate_receipt(project_root=self.project, manifest=self.manifest,
                                           chapter="CH001", draft_path=self.draft, required_dimensions=ALL_DIMS)
        self.assertIn("AMBIGUOUS_ARTIFACT", result.required_revisions[0])


if __name__ == "__main__":
    unittest.main()
