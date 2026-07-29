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


class FormalChangeGateTests(unittest.TestCase):
    def test_added_formal_requires_matching_evidence(self) -> None:
        path = "novels/Book/正文/CH001_Test.md"
        formal = b"chapter body"
        evidence_path = "novels/Book/evidence/CH001/CHAPTER_EVIDENCE_BUNDLE.json"
        evidence = {
            "workflow_version": "3.0.1",
            "project_id": "book-1",
            "chapter": "CH001",
            "formal_ref": path,
            "formal_utf8_sha256": hashlib.sha256(formal).hexdigest(),
            "draft_ref": "novels/Book/草稿/CH001_Test.md",
            "draft_utf8_sha256": hashlib.sha256(formal).hexdigest(),
            "review_receipt_ref": "novels/Book/章节审查/CH001_SEMANTIC_REVIEW.json",
            "review_receipt_sha256": hashlib.sha256(b"receipt").hexdigest(),
            "length": {"result": "PASS", "body_sha256": hashlib.sha256(b"body").hexdigest()},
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

    def test_added_formal_rejects_missing_evidence(self) -> None:
        path = "novels/Book/正文/CH001_Test.md"
        with patch("scripts.novel_automation.formal_change_gate._git_bytes", return_value=None):
            with self.assertRaises(FormalChangeGateError):
                _validate_added("head", "novels/Book", "CH001", path)

    def test_modified_formal_requires_published_edit_approval(self) -> None:
        path = "novels/Book/正文/CH001_Test.md"
        before = b"before"
        after = b"after"

        def fake_git_bytes(ref: str, requested: str) -> bytes | None:
            if requested == path:
                return before if ref == "base" else after
            return None

        with patch("scripts.novel_automation.formal_change_gate._git_bytes", side_effect=fake_git_bytes):
            with self.assertRaises(FormalChangeGateError):
                _validate_edit_or_delete("base", "head", "novels/Book", "CH001", path)

    def test_modified_formal_accepts_hash_bound_approval(self) -> None:
        path = "novels/Book/正文/CH001_Test.md"
        approval_path = "novels/Book/章节审查/CH001_FORMAL_EDIT_APPROVAL.json"
        before = b"before"
        after = b"after"
        approval = {
            "schema_version": "1.0",
            "project_id": "book-1",
            "chapter": "CH001",
            "scope": "PUBLISHED_FORMAL_EDIT",
            "approved_by": "owner",
            "approved_at": "2026-07-29T19:00:00+08:00",
            "evidence_ref": "conversation:approval",
            "prior_sha256": hashlib.sha256(before).hexdigest(),
            "proposed_sha256": hashlib.sha256(after).hexdigest(),
        }

        def fake_git_bytes(ref: str, requested: str) -> bytes | None:
            if requested == path:
                return before if ref == "base" else after
            if requested == approval_path:
                return json.dumps(approval).encode()
            return None

        with patch("scripts.novel_automation.formal_change_gate._git_bytes", side_effect=fake_git_bytes):
            _validate_edit_or_delete("base", "head", "novels/Book", "CH001", path)

    def test_deleted_formal_requires_deleted_marker(self) -> None:
        path = "novels/Book/正文/CH001_Test.md"
        approval_path = "novels/Book/章节审查/CH001_FORMAL_EDIT_APPROVAL.json"
        before = b"before"
        approval = {
            "schema_version": "1.0",
            "project_id": "book-1",
            "chapter": "CH001",
            "scope": "PUBLISHED_FORMAL_EDIT",
            "approved_by": "owner",
            "approved_at": "2026-07-29T19:00:00+08:00",
            "evidence_ref": "conversation:approval",
            "prior_sha256": hashlib.sha256(before).hexdigest(),
            "proposed_sha256": "DELETED",
        }

        def fake_git_bytes(ref: str, requested: str) -> bytes | None:
            if requested == path:
                return before if ref == "base" else None
            if requested == approval_path:
                return json.dumps(approval).encode()
            return None

        with patch("scripts.novel_automation.formal_change_gate._git_bytes", side_effect=fake_git_bytes):
            _validate_edit_or_delete("base", "head", "novels/Book", "CH001", path)


if __name__ == "__main__":
    unittest.main()
