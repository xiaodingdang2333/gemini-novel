#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.cross_window_gate import check_cross_window_gate


class TestCrossWindowGate(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.novel_dir = Path(self.tmpdir.name)
        self.audits_dir = self.novel_dir / "audits"
        self.audits_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_non_milestone_passes(self):
        self.assertTrue(check_cross_window_gate(str(self.novel_dir), 19))
        self.assertTrue(check_cross_window_gate(str(self.novel_dir), 34))

    def test_milestone_20_blocked_without_receipt(self):
        self.assertFalse(check_cross_window_gate(str(self.novel_dir), 20))
        self.assertFalse(check_cross_window_gate(str(self.novel_dir), 40))

    def test_volume_end_blocked_without_receipt(self):
        self.assertFalse(check_cross_window_gate(str(self.novel_dir), 35, is_volume_end=True))

    def test_milestone_passes_with_valid_receipt(self):
        receipt_file = self.audits_dir / "ISOLATED_AGY_CROSS_WINDOW_REVIEW_CH021_CH040.json"
        receipt_file.write_text('{"status": "PASS", "decision": "APPROVED"}', encoding="utf-8")
        self.assertTrue(check_cross_window_gate(str(self.novel_dir), 40))


if __name__ == "__main__":
    unittest.main()
