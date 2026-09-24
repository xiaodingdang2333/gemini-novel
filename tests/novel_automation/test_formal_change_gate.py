from __future__ import annotations

import hashlib
import json
import unittest
from unittest.mock import patch

from scripts.novel_automation.formal_change_gate import (
    FormalChangeGateError,
    _validate_added,
    _validate_edit_or_delete,
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class FormalChangeGateTests(unittest.TestCase):
    def test_added_formal_requires_matching_evidence(self) -> None:
        path = "novels/Book/正文/CH001_Test.md"
        formal = b"chapter body"
        evidence_path = "novels/Book/evidence/CH001/CHAPTER_EVIDENCE_BUNDLE.json"
        evidence = {
            "workflow_version": "3.0.1", "project_id": "book-1", "chapter": "CH001",
            "formal_ref": path, "formal_utf8_sha256": sha(formal),
            "draft_ref": "novels/Book/草稿/CH001_Test.md", "draft_utf8_sha256": sha(formal),
            "review_receipt_ref": "novels/Book/章节审查/CH001_SEMANTIC_REVIEW.json",
            "review_receipt_sha256": sha(b"receipt"),
            "length": {"result": "PASS", "body_sha256": sha(b"body")},
            "semantic_review": {"status": "PASS"},
            "task_ref": "task", "authorization_ref": "auth", "validation_fingerprint": "fingerprint",
            "final_decision": {"result": "PASS"},
        }

        def fake_git_bytes(ref: str, requested: str) -> bytes | None:
            if requested == path:
                return formal
            if requested == evidence_path:
                return json.dumps(evidence).encode()
            if requested == "novels/Book/章节审查/CH001_SEMANTIC_REVIEW.json":
                return b"receipt"
            return None

        with patch("scripts.novel_automation.formal_change_gate._git_bytes", side_effect=fake_git_bytes):
            _validate_added("head", "novels/Book", "CH001", path)

    def test_modified_formal_rejects_old_conversation_only_approval(self) -> None:
        path = "novels/Book/正文/CH001_Test.md"
        before, after = b"before", b"after"
        approval = {
            "schema_version": "1.0", "project_id": "book-1", "chapter": "CH001",
            "scope": "PUBLISHED_FORMAL_EDIT", "approved_by": "owner",
            "approved_at": "2026-07-29T19:00:00+08:00",
            "evidence_ref": "conversation:approval",
            "prior_sha256": sha(before), "proposed_sha256": sha(after),
        }

        def fake_git_bytes(ref: str, requested: str) -> bytes | None:
            if requested == path:
                return before if ref == "base" else after
            if requested.endswith("CH001_FORMAL_EDIT_APPROVAL.json"):
                return json.dumps(approval).encode()
            return None

        with patch("scripts.novel_automation.formal_change_gate._git_bytes", side_effect=fake_git_bytes):
            with self.assertRaises(FormalChangeGateError):
                _validate_edit_or_delete("base", "head", "novels/Book", "CH001", path, project_id="book-1")

    def test_modified_formal_accepts_exact_revalidation_chain(self) -> None:
        path = "novels/Book/正文/CH001_Test.md"
        before, after = b"before", b"after"
        before_sha, after_sha = sha(before), sha(after)
        scan = {"result": "PASS", "chapter_sha256": {"CH001": after_sha}}
        review = {
            "result": "PASS", "chapter_sha256": {"CH001": after_sha},
            "review_contract_sha256": "d" * 64,
        }
        scan_raw = json.dumps(scan, sort_keys=True).encode()
        review_raw = json.dumps(review, sort_keys=True).encode()
        revalidation = {
            "schema_version": "1.0", "project_id": "book-1", "chapter": "CH001",
            "prior_sha256": before_sha, "proposed_sha256": after_sha, "result": "PASS",
            "ai_texture_scan": {
                "ref": "audits/AI_TEXTURE_SCAN_CH001_CH010.json",
                "sha256": sha(scan_raw), "result": "PASS", "chapter_sha256": after_sha,
            },
            "isolated_review": {
                "ref": "audits/ISOLATED_CODEX_REVIEW_CH001_CH010.json",
                "sha256": sha(review_raw), "result": "PASS", "chapter_sha256": after_sha,
                "review_contract_sha256": "d" * 64,
            },
            "completed_at": "2026-09-24T08:00:00+00:00",
        }
        revalidation_raw = json.dumps(revalidation, sort_keys=True).encode()
        approval = {
            "schema_version": "2.0", "project_id": "book-1", "chapter": "CH001",
            "scope": "PUBLISHED_FORMAL_EDIT", "approved_by": "owner",
            "approved_at": "2026-09-24T08:01:00+00:00",
            "edit_kind": "FORMAL_PROSE_OR_TITLE_EDIT",
            "evidence_ref": "章节审查/CH001_FORMAL_EDIT_REVALIDATION.json",
            "evidence_sha256": sha(revalidation_raw),
            "prior_sha256": before_sha, "proposed_sha256": after_sha,
        }

        mapping = {
            "novels/Book/章节审查/CH001_FORMAL_EDIT_APPROVAL.json": json.dumps(approval).encode(),
            "novels/Book/章节审查/CH001_FORMAL_EDIT_REVALIDATION.json": revalidation_raw,
            "novels/Book/audits/AI_TEXTURE_SCAN_CH001_CH010.json": scan_raw,
            "novels/Book/audits/ISOLATED_CODEX_REVIEW_CH001_CH010.json": review_raw,
        }
        def fake_git_bytes(ref: str, requested: str) -> bytes | None:
            if requested == path:
                return before if ref == "base" else after
            return mapping.get(requested)

        with patch("scripts.novel_automation.formal_change_gate._git_bytes", side_effect=fake_git_bytes):
            _validate_edit_or_delete("base", "head", "novels/Book", "CH001", path, project_id="book-1")

    def test_modified_formal_rejects_stale_review_sha(self) -> None:
        path = "novels/Book/正文/CH001_Test.md"
        before, after = b"before", b"after"
        approval = {
            "schema_version": "2.0", "project_id": "book-1", "chapter": "CH001",
            "scope": "PUBLISHED_FORMAL_EDIT", "approved_by": "owner",
            "approved_at": "2026-09-24T08:01:00+00:00",
            "edit_kind": "FORMAL_PROSE_OR_TITLE_EDIT",
            "evidence_ref": "章节审查/CH001_FORMAL_EDIT_REVALIDATION.json",
            "evidence_sha256": "e" * 64,
            "prior_sha256": sha(before), "proposed_sha256": sha(after),
        }
        def fake_git_bytes(ref: str, requested: str) -> bytes | None:
            if requested == path:
                return before if ref == "base" else after
            if requested.endswith("CH001_FORMAL_EDIT_APPROVAL.json"):
                return json.dumps(approval).encode()
            return None
        with patch("scripts.novel_automation.formal_change_gate._git_bytes", side_effect=fake_git_bytes):
            with self.assertRaises(FormalChangeGateError):
                _validate_edit_or_delete("base", "head", "novels/Book", "CH001", path, project_id="book-1")

    def test_deleted_formal_is_fail_closed(self) -> None:
        path = "novels/Book/正文/CH001_Test.md"
        before = b"before"
        def fake_git_bytes(ref: str, requested: str) -> bytes | None:
            if requested == path:
                return before if ref == "base" else None
            return None
        with patch("scripts.novel_automation.formal_change_gate._git_bytes", side_effect=fake_git_bytes):
            with self.assertRaisesRegex(FormalChangeGateError, "FORMAL_EDIT_DELETE_REQUIRES_MANUAL_MIGRATION"):
                _validate_edit_or_delete("base", "head", "novels/Book", "CH001", path)


if __name__ == "__main__":
    unittest.main()
