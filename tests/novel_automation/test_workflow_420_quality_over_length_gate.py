import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]

class Workflow420QualityOverLengthGateTests(unittest.TestCase):
    def test_machine_gate_uses_2000_minimum_only_for_new_candidates(self) -> None:
        gates = json.loads((ROOT / "workflow/current/MACHINE_GATES.json").read_text(encoding="utf-8"))
        policy = gates["chapter_length_quality_priority_4_2"]
        self.assertEqual(policy["new_candidate_chapter_minimum_non_whitespace_chars"], 2000)
        self.assertTrue(policy["minimum_is_hard_gate_for_new_candidates"])
        self.assertTrue(policy["already_promoted_formal_chapters_grandfathered"])
        self.assertTrue(policy["retroactive_rewrite_for_minimum_forbidden"])
        self.assertTrue(policy["padding_to_cross_threshold_forbidden"])
        self.assertTrue(policy["reaching_2000_does_not_imply_quality_pass"])
        self.assertIn("DRAFT_BODY_BELOW_2000_MINIMUM", policy["hard_block_codes"])
        self.assertIn("PADDING_ONLY_CONTENT", policy["hard_block_codes"])

    def test_isolated_review_preserves_quality_and_grandfathering(self) -> None:
        review = json.loads((ROOT / "workflow/current/ISOLATED_CODEX_REVIEW_POLICY.json").read_text(encoding="utf-8"))
        policy = review["chapter_length_quality_priority"]
        self.assertEqual(policy["new_candidate_chapter_minimum_non_whitespace_chars"], 2000)
        self.assertTrue(policy["minimum_is_hard_gate_before_isolated_review"])
        self.assertTrue(policy["already_promoted_formal_chapters_grandfathered"])
        self.assertTrue(policy["do_not_recommend_padding_to_cross_threshold"])
        self.assertTrue(policy["reaching_2000_does_not_imply_quality_pass"])

if __name__ == "__main__":
    unittest.main()
