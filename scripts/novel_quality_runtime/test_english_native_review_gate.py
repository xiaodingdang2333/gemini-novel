from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from validate_english_native_review import is_english_project, validate_five_chapter_review, validate_review


class EnglishNativeReviewGateTests(unittest.TestCase):
    def test_activation_by_language(self) -> None:
        self.assertTrue(is_english_project({"language": "English"}, {}))
        self.assertTrue(is_english_project({"primary_language": "english"}, {}))
        self.assertFalse(is_english_project({"language": "Chinese"}, {}))

    def test_activation_by_drafting_policy(self) -> None:
        self.assertTrue(is_english_project({}, {
            "draft_language_policy": "CONCEIVE_AND_DRAFT_IN_ENGLISH_NO_SENTENCE_BY_SENTENCE_TRANSLATION"
        }))

    def test_valid_chapter_review_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / "正文").mkdir()
            (project / "audits").mkdir()
            prose = project / "正文/CH001_Test.md"
            prose.write_text("# Chapter 1\n\nNatural English prose.\n", encoding="utf-8")
            dimensions = {
                name: {"status": "PASS"}
                for name in {
                    "grammar_and_mechanics",
                    "idiomatic_word_choice_and_collocation",
                    "dialogue_naturalness",
                    "narrative_rhythm",
                    "cultural_and_genre_register",
                    "chinese_to_english_transfer_risk",
                    "voice_consistency",
                    "platform_readability",
                }
            }
            payload = {
                "audit_type": "NATIVE_ENGLISH_CHAPTER_REVIEW",
                "chapter": 1,
                "chapter_ref": "正文/CH001_Test.md",
                "dimensions": dimensions,
                "result": "PASS",
                "formal_promotion_valid": True,
                "human_native_editor_involved": False,
                "limitation": "Model review is not a human-editor certificate.",
            }
            (project / "audits/NATIVE_ENGLISH_REVIEW_CH001.json").write_text(
                json.dumps(payload), encoding="utf-8"
            )
            validate_review(project, 1, prose)

    def test_missing_five_chapter_review_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / "audits").mkdir()
            with self.assertRaises(SystemExit):
                validate_five_chapter_review(project, 5)

    def test_valid_five_chapter_review_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / "audits").mkdir()
            checks = {
                name: {"status": "PASS"}
                for name in {
                    "cross_chapter_voice_consistency",
                    "terminology_consistency",
                    "register_drift",
                    "repeated_non_native_patterns",
                }
            }
            payload = {"result": "PASS", "checks": checks}
            (project / "audits/NATIVE_ENGLISH_CROSS_CHAPTER_REVIEW_CH001_CH005.json").write_text(
                json.dumps(payload), encoding="utf-8"
            )
            validate_five_chapter_review(project, 5)


if __name__ == "__main__":
    unittest.main()
