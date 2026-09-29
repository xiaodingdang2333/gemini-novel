import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]

class Workflow420QualityOverLengthGateTests(unittest.TestCase):
    def test_machine_gate_makes_length_advisory(self) -> None:
        gates = json.loads((ROOT / "workflow/current/MACHINE_GATES.json").read_text(encoding="utf-8"))
        policy = gates["chapter_length_quality_priority_4_2"]
        self.assertFalse(policy["chapter_target_length_is_hard_gate"])
        self.assertFalse(policy["below_or_above_reference_range_auto_block"])
        self.assertTrue(policy["expansion_requires_specific_story_gap"])
        self.assertTrue(policy["complete_short_chapter_may_pass"])
        self.assertEqual(policy["extreme_short_chapter_hard_review_threshold"], 1200)
        self.assertEqual(policy["batch_short_cluster_lt1500_count"], 2)
        self.assertEqual(policy["batch_short_cluster_lt1800_count"], 3)
        self.assertTrue(policy["padding_to_cross_threshold_forbidden"])
        self.assertIn("ABNORMALLY_SHORT_CHAPTER", policy["hard_block_codes"])
        self.assertIn("SHORT_CHAPTER_CLUSTER_LT1500", policy["hard_block_codes"])
        self.assertIn("SHORT_CHAPTER_CLUSTER_LT1800", policy["hard_block_codes"])
        self.assertIn("PADDING_ONLY_CONTENT", policy["hard_block_codes"])

    def test_isolated_review_enforces_quality_over_length(self) -> None:
        review = json.loads((ROOT / "workflow/current/ISOLATED_CODEX_REVIEW_POLICY.json").read_text(encoding="utf-8"))
        policy = review["chapter_length_quality_priority"]
        self.assertTrue(policy["target_length_is_advisory"])
        self.assertTrue(policy["do_not_fail_only_for_below_or_above_target"])
        self.assertTrue(policy["hard_fail_if_padding_added_for_length"])
        self.assertEqual(policy["extreme_short_chapter_threshold"], 1200)
        self.assertEqual(policy["batch_short_cluster_lt1500_count"], 2)
        self.assertEqual(policy["batch_short_cluster_lt1800_count"], 3)
        self.assertTrue(policy["do_not_recommend_padding_to_cross_threshold"])

if __name__ == "__main__":
    unittest.main()
