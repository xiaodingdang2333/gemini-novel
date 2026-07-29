from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.length_contract import count_english_words
from scripts.novel_quality_runtime.retrospective_above_maximum_review import (
    build_review,
    validate_review,
)


class RetrospectiveAboveMaximumReviewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path("/home/admin/chatgpt-novel-production-system")
        self.project = Path(self.tmp.name) / "novels" / "Fixture"
        (self.project / "正文").mkdir(parents=True)
        (self.project / "章节合同").mkdir()
        (self.project / "工程元数据").mkdir()
        (self.project / "audits").mkdir()
        self.prose = self.project / "正文" / "CH001_Test.md"
        self.prose.write_text("# CH001\n" + "word " * 14, encoding="utf-8")
        self.contract = self.project / "章节合同" / "CONTRACT_CH001.md"
        self.contract.write_text("# CH001\nTarget length: 10–10 English words.\n", encoding="utf-8")
        (self.project / "工程元数据" / "PROJECT_STATE.json").write_text(
            json.dumps({"project_id": "fixture"}), encoding="utf-8"
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def review(self) -> dict:
        return build_review(repo_root=self.root, project=self.project, chapter="CH001", prose=self.prose, contract_path=self.contract)

    def test_existing_formal_small_overage_requires_owner(self) -> None:
        review = self.review()
        self.assertEqual(review["actual_words"], count_english_words(self.prose.read_text()))
        self.assertEqual(review["variance_words"], 4)
        self.assertEqual(validate_review(review, project=self.project, repo_root=self.root, prose=self.prose, contract_path=self.contract, expected_chapter="CH001")["owner_approval_required"], True)

    def test_candidate_cannot_use_formal_path(self) -> None:
        review = self.review()
        review["chapter_status"] = "candidate"
        with self.assertRaisesRegex(ValueError, "NOT_FORMAL"):
            validate_review(review, project=self.project, repo_root=self.root, prose=self.prose, contract_path=self.contract, expected_chapter="CH001")

    def test_new_chapter_cannot_bypass_contract(self) -> None:
        review = self.review()
        review["review_type"] = "RETROSPECTIVE_NEW_CHAPTER"
        with self.assertRaisesRegex(ValueError, "REVIEW_TYPE_INVALID"):
            validate_review(review, project=self.project, repo_root=self.root, prose=self.prose, contract_path=self.contract, expected_chapter="CH001")

    def test_wrong_numeric_variance_fails(self) -> None:
        review = self.review()
        review["variance_words"] += 1
        with self.assertRaisesRegex(ValueError, "VARIANCE_MISMATCH"):
            validate_review(review, project=self.project, repo_root=self.root, prose=self.prose, contract_path=self.contract, expected_chapter="CH001")

    def test_missing_provenance_fails(self) -> None:
        review = self.review()
        del review["git_provenance"]
        with self.assertRaisesRegex(ValueError, "PROVENANCE_MISSING"):
            validate_review(review, project=self.project, repo_root=self.root, prose=self.prose, contract_path=self.contract, expected_chapter="CH001")

    def test_owner_approval_is_required_for_pass(self) -> None:
        review = self.review()
        review["review_result"] = "OWNER_APPROVED_TO_RETAIN"
        with self.assertRaisesRegex(ValueError, "OWNER_APPROVAL_MISSING"):
            validate_review(review, project=self.project, repo_root=self.root, prose=self.prose, contract_path=self.contract, expected_chapter="CH001")


if __name__ == "__main__":
    unittest.main()
