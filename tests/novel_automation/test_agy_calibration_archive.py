from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.agy_calibration_archive import (
    BINDING_REF, CASES, HELPERS, RECEIPT_REF, SCOPE,
    archive_runtime_calibration, verify_formal_calibration_archive,
)
from scripts.novel_automation.agy_batch_evidence import validate_formal_batches


class CalibrationArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = self.root / "project"
        (self.project / "audits").mkdir(parents=True)
        hashes = {}
        for ref in HELPERS:
            path = self.root / ref
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("unit-test runtime fixture, not a native review")
            hashes[ref] = hashlib.sha256(path.read_bytes()).hexdigest()
        hashes["native_agy_executable"] = "a" * 64
        executor = f"agy:{'a' * 64}:gemini-3.1-pro-high:effort-high"
        self.command = "python3 /original/server/scripts/novel_quality_runtime/isolated_agy_cli.py"
        self.receipt = {
            "schema_version": "1.0", "result": "PASS",
            "reviewer_command_sha256": hashlib.sha256(self.command.encode()).hexdigest(),
            "executor": executor, "cases_total": len(CASES), "cases_passed": len(CASES),
            "order_swap_stable": True, "native_runtime_sha256": hashes,
            "calibrated_at": "2026-10-05T03:55:40+00:00",
            "case_results": [{"case_id": case["id"], "result": "PASS",
                "forward_pass": True, "swapped_pass": True,
                **{key: {"exit_code": 0, "expected_choice": choice,
                         "stdout_sha256": "b" * 64, "executor": executor}
                   for key, choice in (("forward_diagnostic", "A"), ("swapped_diagnostic", "B"))}}
                for case in CASES],
        }
        self.write()

    def write(self):
        raw = json.dumps(self.receipt).encode()
        (self.project / RECEIPT_REF).write_bytes(raw)
        (self.project / BINDING_REF).write_text(json.dumps({
            "schema_version": "1.0", "scope": SCOPE, "receipt_ref": RECEIPT_REF,
            "receipt_sha256": hashlib.sha256(raw).hexdigest(),
            "original_reviewer_command": self.command, "permits_model_execution": False,
        }))

    def verify(self):
        return verify_formal_calibration_archive(self.project, self.root)

    def test_static_verification_does_not_need_original_path_or_native_binary(self):
        reasons, receipt = self.verify()
        self.assertEqual(reasons, [])
        self.assertEqual(receipt, self.receipt)

    def test_receipt_tampering_is_rejected(self):
        with (self.project / RECEIPT_REF).open("ab") as out:
            out.write(b" ")
        self.assertIn("RECEIPT_CHANGED", self.verify()[0][0])

    def test_changed_helper_requires_recalibration_and_formal_rebaseline(self):
        (self.root / HELPERS[0]).write_text("changed runtime")
        self.assertIn("REVIEW_RUNTIME_CHANGED", self.verify()[0][0])

    def test_failed_swapped_turn_cannot_be_hidden_under_top_level_pass(self):
        self.receipt["case_results"][0]["swapped_diagnostic"]["exit_code"] = 1
        self.write()
        self.assertIn("ACTUAL_TURN_EVIDENCE_INVALID", self.verify()[0][0])

    def test_missing_or_duplicate_case_is_rejected(self):
        self.receipt["case_results"][0] = self.receipt["case_results"][1]
        self.write()
        self.assertIn("CASE_SET_INVALID", self.verify()[0][0])

    def test_symlink_and_execution_permission_are_rejected(self):
        path = self.project / BINDING_REF
        data = json.loads(path.read_text())
        data["permits_model_execution"] = True
        path.write_text(json.dumps(data))
        self.assertIn("SCOPE_INVALID", self.verify()[0][0])
        path.unlink()
        path.symlink_to(self.root / "outside.json")
        self.assertIn("UNSAFE_PATH", self.verify()[0][0])

    def test_archive_does_not_rescue_failed_live_calibration(self):
        with patch("scripts.novel_automation.isolated_review._calibration_receipt",
                   return_value=(["LIVE_RUNTIME_CHANGED"], None)):
            with self.assertRaisesRegex(ValueError, "LIVE_CALIBRATION_ARCHIVE_REJECTED"):
                archive_runtime_calibration(project=self.project, root=self.root,
                    command=self.command, receipt_path=self.project / RECEIPT_REF)

    def test_production_formal_validation_ignores_archive_and_requires_live_gate(self):
        with patch("scripts.novel_automation.agy_batch_evidence._calibration_receipt",
                   return_value=(["LIVE_CALIBRATION_MISSING"], None)) as live:
            self.assertEqual(validate_formal_batches(self.project, 5), ["LIVE_CALIBRATION_MISSING"])
            live.assert_called_once()


if __name__ == "__main__":
    unittest.main()
