from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.promotion_preflight import (
    _exact_post_validation_diagnostic,
    _structured_json_objects,
)


class PromotionPreflightDiagnosticTests(unittest.TestCase):
    def test_extracts_blocked_json_from_mixed_validator_output(self) -> None:
        text = '''noise before
{
  "result": "PASS",
  "component": "earlier"
}
more noise
{
  "result": "BLOCKED",
  "code": "IMMUTABLE_CONTRACT_HASH_MISMATCH",
  "detail": "CH046"
}
'''
        objects = _structured_json_objects(text)
        self.assertEqual(len(objects), 2)
        self.assertEqual(objects[-1]["code"], "IMMUTABLE_CONTRACT_HASH_MISMATCH")

    def test_exact_diagnostic_preserves_ch046_root_code_and_detail(self) -> None:
        completed = subprocess.CompletedProcess(
            args=["python"],
            returncode=1,
            stdout='''{"result":"BLOCKED","code":"IMMUTABLE_CONTRACT_HASH_MISMATCH","detail":"CH046"}\n''',
            stderr="",
        )
        with tempfile.TemporaryDirectory() as td, patch(
            "scripts.novel_automation.promotion_preflight.subprocess.run",
            return_value=completed,
        ):
            root = Path(td)
            diagnostic = _exact_post_validation_diagnostic(root, root)
        self.assertEqual(diagnostic, "IMMUTABLE_CONTRACT_HASH_MISMATCH:CH046")


if __name__ == "__main__":
    unittest.main()
