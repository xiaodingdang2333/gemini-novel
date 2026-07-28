from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.semantic_review import (
    REVIEW_CAPABILITY_UNAVAILABLE,
    SemanticReviewResult,
    UnavailableSemanticReviewer,
    validate_semantic_result,
)
from scripts.novel_automation.static_policy import find_forbidden_validation_scripts
from scripts.novel_automation.validation_plan import (
    build_validation_plan,
    required_gates_for_profile,
    validate_prerequisites,
)


class ValidationPlanTests(unittest.TestCase):
    def test_missing_task_and_authorization_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft = root / "草稿" / "CH006_Test.md"
            draft.parent.mkdir()
            draft.write_text("# CH006\nbody", encoding="utf-8")
            manifest = {"validation_profile": "english-commercial-fiction"}
            plan = build_validation_plan(root, manifest, [draft])[0]
            self.assertEqual(
                validate_prerequisites(plan),
                ["CHAPTER_TASK_MISSING", "WRITE_AUTHORIZATION_MISSING"],
            )

    def test_profiles_have_language_specific_gates(self) -> None:
        self.assertIn("chinese_readability", required_gates_for_profile("chinese-commercial-fiction"))
        self.assertIn("grammar_and_mechanics", required_gates_for_profile("english-commercial-fiction"))


class SemanticReviewTests(unittest.TestCase):
    def test_unavailable_reviewer_never_passes(self) -> None:
        result = UnavailableSemanticReviewer().review(
            text="Hello.", language="en", profile="english-commercial-fiction", dimensions=("voice_consistency",)
        )
        self.assertEqual(result.status, "BLOCKED")
        self.assertIn(REVIEW_CAPABILITY_UNAVAILABLE, result.required_revisions)

    def test_fake_pass_without_executor_is_rejected(self) -> None:
        fake = SemanticReviewResult(
            status="PASS",
            review_mode="STATIC_PASS",
            executor=None,
            dimensions={"voice_consistency": {"status": "PASS"}},
        )
        reasons = validate_semantic_result(fake, ("voice_consistency",))
        self.assertIn("SEMANTIC_PASS_WITHOUT_REAL_EXECUTOR", reasons)


class StaticPolicyTests(unittest.TestCase):
    def test_specific_chapter_range_script_is_forbidden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "scripts" / "novel_quality_runtime" / "finalize_book_ch009_ch011.py"
            target.parent.mkdir(parents=True)
            target.write_text("print('pass')", encoding="utf-8")
            self.assertEqual(find_forbidden_validation_scripts(root), [target.relative_to(root).as_posix()])


if __name__ == "__main__":
    unittest.main()
