from __future__ import annotations

import json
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
    resolve_chapter_artifact,
    validate_prerequisites,
)
from scripts.novel_automation.length_contract import LengthContractError, load_length_contract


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

    def test_legacy_authorization_path_is_resolved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "章节授权" / "AUTH_CH006.json"
            path.parent.mkdir(); path.write_text("{}", encoding="utf-8")
            self.assertEqual(
                resolve_chapter_artifact(root, "CH006", {"authorization": {
                    "directories": ["写作授权", "章节授权"],
                    "patterns": ["{chapter}_WRITE_AUTHORIZATION.json", "AUTH_{chapter}.json"],
                }}, "authorization"), path,
            )

    def test_legacy_contract_path_and_nested_task_path_are_resolved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            task = root / "工程元数据" / "章节任务" / "CH006_TASK.json"
            contract = root / "章节合同" / "CH006_CONTRACT.json"
            task.parent.mkdir(parents=True); contract.parent.mkdir()
            task.write_text("{}", encoding="utf-8"); contract.write_text("{}", encoding="utf-8")
            self.assertEqual(resolve_chapter_artifact(root, "CH006", {
                "task": {"directories": ["章节任务", "工程元数据/章节任务"], "patterns": ["{chapter}_TASK.json"]},
            }, "task"), task)
            self.assertEqual(resolve_chapter_artifact(root, "CH006", {
                "length_contract": {"directories": ["章节合同"], "patterns": ["{chapter}_CONTRACT.json"]},
            }, "length_contract"), contract)

    def test_identical_compatibility_copies_are_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for directory in ("写作授权", "章节授权"):
                path = root / directory / "AUTH_CH006.json"; path.parent.mkdir(); path.write_text("{}", encoding="utf-8")
            self.assertEqual(resolve_chapter_artifact(root, "CH006", {
                "authorization": {"directories": ["写作授权", "章节授权"], "patterns": ["AUTH_{chapter}.json"]},
            }, "authorization").name, "AUTH_CH006.json")

    def test_conflicting_compatibility_copies_are_ambiguous(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for directory, content in (("写作授权", "one"), ("章节授权", "two")):
                path = root / directory / "AUTH_CH006.json"; path.parent.mkdir(); path.write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "AMBIGUOUS_ARTIFACT"):
                resolve_chapter_artifact(root, "CH006", {
                    "authorization": {"directories": ["写作授权", "章节授权"], "patterns": ["AUTH_{chapter}.json"]},
                }, "authorization")

    def test_missing_artifact_returns_explicit_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = resolve_chapter_artifact(Path(tmp), "CH006", None, "task")
            self.assertFalse(path.exists())
            self.assertTrue(str(path).endswith("章节任务/CH006_TASK.json"))

    def test_artifact_template_path_traversal_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "PATH_TRAVERSAL"):
                resolve_chapter_artifact(Path(tmp), "CH006", {
                    "task": {"directories": ["../outside"], "patterns": ["{chapter}_TASK.json"]},
                }, "task")


class LegacyContractTests(unittest.TestCase):
    def test_markdown_word_contract_requires_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "CONTRACT_CH006.md"
            path.write_text("Target length: 1,000–1,300 English words.\n", encoding="utf-8")
            with self.assertRaisesRegex(LengthContractError, "PROVENANCE_UNVERIFIED"):
                load_length_contract(path)
            contract = load_length_contract(path, provenance={"declared_before_draft": True})
            self.assertEqual((contract.measurement, contract.minimum, contract.maximum), ("WORD_COUNT", 1000, 1300))

    def test_planned_target_length_legacy_json_maps_without_body_derivation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "CH006_CONTRACT.json"
            path.write_text('{"planned_target_length":{"min":2000,"max":2800}}', encoding="utf-8")
            contract = load_length_contract(path)
            self.assertEqual((contract.measurement, contract.minimum, contract.maximum), ("BODY_NON_WHITESPACE_CHARACTERS", 2000, 2800))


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

    def test_legacy_script_ref_catalog_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "scripts" / "novel_quality_runtime" / "finalize_book_ch009_ch011.py"
            target.parent.mkdir(parents=True)
            target.write_text("print('pass')", encoding="utf-8")
            catalog = root / "automation" / "DEPRECATED_PROJECT_SCRIPTS.json"
            catalog.parent.mkdir()
            catalog.write_text(json.dumps({"entries": [{
                "script_ref": "scripts/novel_quality_runtime/finalize_book_ch009_ch011.py",
                "replacement_ref": "scripts/novel_automation/validate_and_promote_project.py",
                "status": "DEPRECATED",
                "disposition": "REMOVED_FROM_CANONICAL_PRODUCTION_BRANCH",
            }]}), encoding="utf-8")
            self.assertEqual(find_forbidden_validation_scripts(root), [])


if __name__ == "__main__":
    unittest.main()
