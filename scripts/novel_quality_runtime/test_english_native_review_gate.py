from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from validate_english_native_review import (
    REQUIRED_DIMENSIONS,
    is_english_project,
    validate_five_chapter_review,
    validate_review,
)
from workflow_common import sha256_file


class EnglishNativeReviewGateTests(unittest.TestCase):
    def make_project(self) -> tuple[tempfile.TemporaryDirectory, Path, Path]:
        temp = tempfile.TemporaryDirectory()
        project = Path(temp.name)
        (project / "正文").mkdir()
        (project / "audits").mkdir()
        prose = project / "正文/CH001_Test.md"
        prose.write_text("# Chapter 1\n\nNatural English prose.\n", encoding="utf-8")
        return temp, project, prose

    def valid_payload(self, prose: Path) -> dict:
        return {
            "audit_type": "NATIVE_ENGLISH_CHAPTER_REVIEW",
            "chapter": 1,
            "chapter_ref": "正文/CH001_Test.md",
            "formal_utf8_sha256": sha256_file(prose),
            "dimensions": {name: {"status": "PASS"} for name in REQUIRED_DIMENSIONS},
            "result": "PASS",
            "formal_promotion_valid": True,
            "human_native_editor_involved": False,
            "limitation": "Model review is not a human-editor certificate.",
        }

    def write_review(self, project: Path, payload: dict) -> None:
        (project / "audits/NATIVE_ENGLISH_REVIEW_CH001.json").write_text(
            json.dumps(payload), encoding="utf-8"
        )

    def test_activation_by_language(self) -> None:
        self.assertTrue(is_english_project({"language": "English"}, {}))
        self.assertTrue(is_english_project({"primary_language": "english"}, {}))
        self.assertFalse(is_english_project({"language": "Chinese"}, {}))

    def test_activation_by_drafting_policy_or_explicit_gate(self) -> None:
        self.assertTrue(
            is_english_project(
                {},
                {
                    "draft_language_policy": (
                        "CONCEIVE_AND_DRAFT_IN_ENGLISH_NO_SENTENCE_BY_SENTENCE_TRANSLATION"
                    )
                },
            )
        )
        self.assertTrue(is_english_project({}, {"native_english_style_gate": "HARD_GATE_ACTIVE"}))

    def test_valid_chapter_review_passes(self) -> None:
        temp, project, prose = self.make_project()
        try:
            self.write_review(project, self.valid_payload(prose))
            validate_review(project, 1, prose)
        finally:
            temp.cleanup()

    def test_missing_chapter_review_blocks(self) -> None:
        temp, project, prose = self.make_project()
        try:
            with self.assertRaises(SystemExit):
                validate_review(project, 1, prose)
        finally:
            temp.cleanup()

    def test_failed_dimension_blocks(self) -> None:
        temp, project, prose = self.make_project()
        try:
            payload = self.valid_payload(prose)
            payload["dimensions"]["dialogue_naturalness"]["status"] = "FAIL"
            self.write_review(project, payload)
            with self.assertRaises(SystemExit):
                validate_review(project, 1, prose)
        finally:
            temp.cleanup()

    def test_stale_review_sha_blocks_after_prose_change(self) -> None:
        temp, project, prose = self.make_project()
        try:
            self.write_review(project, self.valid_payload(prose))
            prose.write_text("# Chapter 1\n\nChanged English prose.\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                validate_review(project, 1, prose)
        finally:
            temp.cleanup()

    def test_unsupported_human_editor_claim_blocks(self) -> None:
        temp, project, prose = self.make_project()
        try:
            payload = self.valid_payload(prose)
            payload["human_native_editor_involved"] = True
            self.write_review(project, payload)
            with self.assertRaises(SystemExit):
                validate_review(project, 1, prose)
        finally:
            temp.cleanup()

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
