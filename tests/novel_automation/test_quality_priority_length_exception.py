import unittest

from scripts.novel_quality_runtime.quality_priority_length_exception import (
    valid_quality_priority_length_exception,
)


class QualityPriorityLengthExceptionTests(unittest.TestCase):
    def payload(self, sha: str) -> dict:
        return {
            "numeric": {
                "quality_priority_length_exception": {
                    "result": "PASS",
                    "exact_formal_sha256": sha,
                    "human_approved": True,
                    "machine_issued": False,
                    "semantic_review_pass": True,
                    "rejected_padding_options": True,
                    "quality_degradation_risk": True,
                }
            }
        }

    def test_accepts_exact_human_quality_exception(self) -> None:
        self.assertTrue(valid_quality_priority_length_exception(self.payload("abc"), "abc"))

    def test_rejects_sha_mismatch(self) -> None:
        self.assertFalse(valid_quality_priority_length_exception(self.payload("abc"), "def"))

    def test_rejects_machine_or_unapproved_exception(self) -> None:
        payload = self.payload("abc")
        payload["numeric"]["quality_priority_length_exception"]["human_approved"] = False
        self.assertFalse(valid_quality_priority_length_exception(payload, "abc"))
        payload = self.payload("abc")
        payload["numeric"]["quality_priority_length_exception"]["machine_issued"] = True
        self.assertFalse(valid_quality_priority_length_exception(payload, "abc"))


if __name__ == "__main__":
    unittest.main()
