from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.formal_edit_revalidation import _require_human_approved_edit_unlock
from scripts.novel_automation.isolated_review import _blocking_structural_chapters, _review_instruction


class HumanApprovedFreezeTests(unittest.TestCase):
    def test_human_approved_sha_is_frozen_without_explicit_unlock(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "audits").mkdir()
            prior = hashlib.sha256(b"approved").hexdigest()
            receipt = {
                "result": "APPROVED",
                "chapter_sha256": {"CH011": prior},
                "user_confirmation": {"result": "APPROVED", "explicit": True},
            }
            (root / "audits/HUMAN_BATCH_APPROVAL_CH011_CH015.json").write_text(
                json.dumps(receipt), encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "HUMAN_APPROVED_CHAPTER_FROZEN:CH011"):
                _require_human_approved_edit_unlock(
                    project_root=root, chapter="CH011", prior_sha256=prior
                )

    def test_exact_sha_bound_unlock_allows_revalidation(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "audits").mkdir()
            prior = hashlib.sha256(b"approved").hexdigest()
            receipt = {
                "result": "APPROVED",
                "chapter_sha256": {"CH011": prior},
                "user_confirmation": {"result": "APPROVED", "explicit": True},
            }
            (root / "audits/HUMAN_BATCH_APPROVAL_CH011_CH015.json").write_text(json.dumps(receipt), encoding="utf-8")
            unlock = {
                "result": "APPROVED",
                "explicit_user_authorization": True,
                "chapter": "CH011",
                "prior_sha256": prior,
            }
            (root / "audits/HUMAN_FORMAL_EDIT_UNLOCK_CH011.json").write_text(json.dumps(unlock), encoding="utf-8")
            _require_human_approved_edit_unlock(project_root=root, chapter="CH011", prior_sha256=prior)

    def test_formal_edit_review_blocks_only_explicitly_unlocked_chapter(self):
        metadata={
            "chapter_sha256":{
                "CH031":"a"*64,"CH032":"b"*64,"CH033":"c"*64,"CH034":"d"*64,"CH035":"e"*64,
            },
            "review_reason":"FORMAL_EDIT_REVALIDATION:EDITABLE_CH031:CH031_CH035",
        }
        self.assertEqual(_blocking_structural_chapters(metadata),{"CH031"})
        text=_review_instruction(
            review_reason=metadata["review_reason"],
            requirements_present=False,
            four_zero_project=True,
            review_profile="FOUR_X_FIVE_CHAPTER",
        )
        self.assertIn("唯一允许整改",text)
        self.assertIn("CH031",text)
        self.assertIn("HUMAN_APPROVED_FROZEN_CONTEXT",text)

    def test_formal_edit_revalidation_uses_chapter_scoped_evidence_directory(self):
        source=(Path(__file__).resolve().parents[2]/"scripts/novel_automation/formal_edit_revalidation.py").read_text(encoding="utf-8")
        self.assertIn('formal_edit_receipt_directory = f"{receipt_directory}/formal-edit/{chapter}"', source)
        self.assertIn("receipt_directory=formal_edit_receipt_directory", source)

    def test_cross_window_instruction_makes_approved_history_read_only(self):
        text = _review_instruction(
            review_reason="CROSS_WINDOW_CH011_CH030_EDITABLE_CH026_CH030_TWENTY_CHAPTER_BOUNDARY",
            requirements_present=False,
            four_zero_project=True,
            review_profile="FOUR_X_CROSS_WINDOW",
        )
        self.assertIn("HUMAN_APPROVED_FROZEN_CONTEXT", text)
        self.assertIn("EDITABLE_CHxxx_CHyyy", text)
        self.assertIn("不能单独触发 TARGETED_REVISION_REQUIRED", text)


if __name__ == "__main__":
    unittest.main()
