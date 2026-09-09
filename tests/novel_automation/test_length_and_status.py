from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.length_contract import (
    LengthContract,
    LengthContractError,
    count_english_words,
    count_non_whitespace_characters,
    load_length_contract,
    validate_length,
)
from scripts.novel_automation.quality_extensions import attach_quality_extension_to_status
from scripts.novel_automation.receipts import ReceiptError, _validate_status_payload
from scripts.novel_automation.status import build_status, materially_equal_status


class LengthAndStatusTests(unittest.TestCase):
    def test_chinese_non_whitespace_count_excludes_markdown_heading(self) -> None:
        text = "# CH001 第一章\n你 好\n世界"
        self.assertEqual(count_non_whitespace_characters(text), 4)

    def test_english_word_count_handles_hyphens_and_apostrophes(self) -> None:
        text = "# CH001 Chapter One\nShe didn't accept the six-figure, board-approved offer."
        self.assertEqual(count_english_words(text), 8)
        curly_text = "# CH001 Chapter One\nShe didn’t accept the six-figure offer."
        self.assertEqual(count_english_words(curly_text), 7)

    def test_chinese_numbered_heading_is_not_body(self) -> None:
        for heading in ("# 第一章 这个名字不能写", "# 第003章 归还以后"):
            self.assertEqual(count_non_whitespace_characters(heading + "\n你 好\n世界"), 4)
        self.assertEqual(count_non_whitespace_characters("第一章里的人\n你好"), 8)

    def test_missing_contract_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(LengthContractError, "LENGTH_CONTRACT_MISSING"):
                load_length_contract(Path(temp) / "missing.json")

    def test_contract_cannot_be_derived_from_current_body(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "contract.json"
            path.write_text(
                json.dumps(
                    {
                        "version": "1.0",
                        "measurement": "WORD_COUNT",
                        "minimum": 1800,
                        "maximum": 2600,
                        "current_body_length": 2100,
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                LengthContractError,
                "LENGTH_CONTRACT_DERIVED_FROM_CURRENT_BODY_FORBIDDEN",
            ):
                load_length_contract(path)

    def test_length_gate_reports_below_and_above(self) -> None:
        contract = LengthContract("WORD_COUNT", 3, 4, "test", "1.0")
        self.assertEqual(validate_length("# CH001 T\none two", contract).reasons, ("BELOW_MINIMUM",))
        self.assertEqual(validate_length("# CH001 T\none two three", contract).result, "PASS")
        self.assertEqual(
            validate_length("# CH001 T\none two three four five", contract).reasons,
            ("ABOVE_MAXIMUM",),
        )

    def test_same_failure_produces_same_fingerprint(self) -> None:
        kwargs = {
            "project_id": "book-001",
            "project_path": "novels/Book",
            "branch": "novel/book",
            "workflow_version": "3.0.1",
            "validation_profile": "english-commercial-fiction",
            "formal_until_before": 5,
            "formal_until_after": 5,
            "status": "BLOCKED",
            "input_commit": "abc",
            "discovered_range": "CH006-CH008",
            "first_blocked_chapter": "CH006",
            "blocking_reasons": ["BELOW_MINIMUM"],
            "chapter_results": [{"chapter": "CH006", "result": "BLOCKED"}],
        }
        left = build_status(**kwargs)
        right = build_status(**kwargs)
        self.assertTrue(materially_equal_status(left, right))
        changed = build_status(**{**kwargs, "input_commit": "def"})
        self.assertFalse(materially_equal_status(left, changed))

    def test_quality_extension_bound_fingerprint_validates_and_detects_tampering(self) -> None:
        base = build_status(
            project_id="book-001",
            project_path="novels/Book",
            branch="novel/book",
            workflow_version="3.1.0",
            validation_profile="workflow-3.1.0-current",
            formal_until_before=0,
            formal_until_after=3,
            status="PASS",
            input_commit="abc",
            discovered_range="CH001_CH003",
            processed_range="CH001_CH003",
            blocking_reasons=[],
            chapter_results=[{"chapter": "CH001", "result": "PASS"}],
            needs_owner_action=False,
            retryable=True,
        )
        quality = {
            "schema_version": "1.0",
            "status": "PASS",
            "range": "CH001_CH003",
            "chapter_sha256": {"CH001": "deadbeef"},
        }
        bound = attach_quality_extension_to_status(base, quality)
        _validate_status_payload(bound)

        tampered = dict(bound)
        tampered["quality_extension_results"] = {**quality, "status": "BLOCKED"}
        with self.assertRaisesRegex(ReceiptError, "AUTOMATION_STATUS_FINGERPRINT_MISMATCH"):
            _validate_status_payload(tampered)


if __name__ == "__main__":
    unittest.main()
