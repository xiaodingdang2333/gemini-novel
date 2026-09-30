from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.isolated_review import _combined_batch_sha, _validate_targeted_output, run_isolated_review
from scripts.novel_automation.quality_extension_common import ChapterInput
from scripts.novel_automation.semantic_evidence import validate_fact_delta
from scripts.novel_quality_runtime.review_evidence import ReviewEvidenceError, validate_range_review
from scripts.novel_quality_runtime.workflow_migration_check import assess_record


class Workflow314QualityConvergenceTests(unittest.TestCase):
    def test_fact_delta_requires_real_progress(self) -> None:
        empty = {
            "facts_added": [],
            "debts_opened": [],
            "debts_resolved": [],
            "character_state_changes": [],
            "relationship_state_changes": [],
        }
        self.assertIn("SEMANTIC_FACT_DELTA_EMPTY_CHAPTER", validate_fact_delta(empty))
        valid = dict(empty)
        valid["facts_added"] = ["关键证词首次证明预测公布后当事人的行为发生变化"]
        self.assertEqual(validate_fact_delta(valid), [])

    def _review_fixture(self, root: Path) -> tuple[Path, Path]:
        project = root / "novels/Book"
        (project / "正文").mkdir(parents=True)
        sha_map = {}
        for number in range(1, 6):
            path = project / "正文" / f"CH{number:03d}_x.md"
            path.write_text(f"# CH{number:03d}\n正文{number}\n", encoding="utf-8")
            sha_map[f"CH{number:03d}"] = hashlib.sha256(path.read_bytes()).hexdigest()
        review = project / "review.json"
        review.write_text(json.dumps({
            "project_id": "book",
            "review_type": "FIVE_CHAPTER_SMALL_REVIEW",
            "chapter_range": "CH001-CH005",
            "chapter_sha256": sha_map,
            "progression": {"result": "PASS"},
            "repetition": {"result": "PASS"},
            "unresolved_information": {"result": "PASS"},
            "length_exception_impact": {"result": "PASS"},
            "next_group_adjustment": "下一组继续推进新的因果证据。",
            "result": "PASS",
        }, ensure_ascii=False), encoding="utf-8")
        return project, review

    def test_range_review_rejects_stale_formal_sha(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, review = self._review_fixture(Path(td))
            validate_range_review(
                project=project,
                path=review,
                project_id="book",
                expected_type="FIVE_CHAPTER_SMALL_REVIEW",
                expected_start=1,
                expected_end=5,
            )
            (project / "正文/CH005_x.md").write_text("# CH005\n正文已经改变\n", encoding="utf-8")
            with self.assertRaises(ReviewEvidenceError):
                validate_range_review(
                    project=project,
                    path=review,
                    project_id="book",
                    expected_type="FIVE_CHAPTER_SMALL_REVIEW",
                    expected_start=1,
                    expected_end=5,
                )

    def test_range_review_cannot_be_reused_for_wrong_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, review = self._review_fixture(Path(td))
            with self.assertRaises(ReviewEvidenceError):
                validate_range_review(
                    project=project,
                    path=review,
                    project_id="book",
                    expected_type="FIVE_CHAPTER_SMALL_REVIEW",
                    expected_start=6,
                    expected_end=10,
                )

    def test_compatible_patch_without_project_mutation_needs_no_new_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project = root / "novels/demo"
            (project / "工程元数据").mkdir(parents=True)
            (project / "audits").mkdir(parents=True)
            state_ref = "novels/demo/工程元数据/PROJECT_STATE.json"
            layout_ref = "novels/demo/工程元数据/PROJECT_LAYOUT.json"
            (root / state_ref).write_text(json.dumps({
                "project_id": "demo", "workflow_version": "3.1.0", "formal_until": 0,
            }), encoding="utf-8")
            (root / layout_ref).write_text(json.dumps({
                "layout_standard_id": "CURRENT_LAYOUT",
            }), encoding="utf-8")
            result = assess_record(
                root,
                {
                    "project_id": "demo",
                    "project_path": "novels/demo",
                    "project_state_ref": state_ref,
                    "project_layout_ref": layout_ref,
                },
                current_version="3.1.4",
                compatible_versions={"3.1.0", "3.1.4"},
                policy={"migration_catalog": []},
                layout_standard={"standard_id": "CURRENT_LAYOUT", "authority": {}},
            )
            self.assertEqual(result["result"], "PASS")
            self.assertEqual(result["mode"], "COMPATIBLE_PATCH_NO_PROJECT_MUTATION")

    def _isolated_chapter(self, root: Path, number: int, text: str) -> ChapterInput:
        path = root / f"CH{number:03d}.md"
        path.write_text(text, encoding="utf-8")
        return ChapterInput(
            chapter=f"CH{number:03d}",
            number=number,
            path=path,
            raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            text=text,
        )

    def _isolated_chapters(self, root: Path, *, changed_27: bool = False) -> list[ChapterInput]:
        return [
            self._isolated_chapter(root, number, f"正文 {number}" + (" 已修改" if number == 27 and changed_27 else ""))
            for number in range(26, 31)
        ]

    def _isolated_contract_metadata(self) -> dict[str, str]:
        return {
            "review_policy_sha256": "1" * 64,
            "review_runtime_sha256": "2" * 64,
            "review_instruction_contract_sha256": "3" * 64,
            "review_context_sha256": "4" * 64,
            "review_contract_sha256": "5" * 64,
        }

    def _isolated_payload(
        self,
        chapters: list[ChapterInput],
        *,
        result: str = "TARGETED_REVISION_REQUIRED",
        findings: list[dict[str, str]] | None = None,
    ) -> dict[str, object]:
        dimensions = {
            name: {"result": "PASS", "findings": [f"{name} 已核对并有具体证据。"]}
            for name in (
                "promise_delivery",
                "causality_progression",
                "character_agency",
                "subtext_and_reality",
                "ai_texture",
                "non_replaceability",
            )
        }
        if findings is None and result == "TARGETED_REVISION_REQUIRED":
            findings = [{
                "severity": "HIGH",
                "chapter": "CH027",
                "location": "关键段落",
                "evidence": "旧问题仍需定向复核。",
                "reason": "用于收敛回归测试。",
                "minimal_revision": "只修当前问题。",
                "preserve": "保留既有剧情结果。",
            }]
        ledger = [{
            "chapter": chapter.chapter,
            "dominant_mode": "EVENT_CONFLICT",
            "structural_signature": "CONFLICT_CHOICE_CONSEQUENCE",
            "material_event": "人物面对外部事件并采取行动。",
            "story_state_change": "目标或风险发生实质变化。",
            "external_pressure": "外部人物主动施加压力。",
            "irreversible_or_relationship_consequence": "选择造成不可逆后果。",
            "reader_payoff": "本章兑现前序期待。",
            "deletion_test": "MATERIAL_CHANGE",
            "production_metadata_leakage": False,
        } for chapter in chapters]
        return {
            "schema_version": "1.0",
            "reviewer_type": "SERVER_AGY_CONTEXT_ISOLATED",
            "agy_execution": {"conversation_id": "fresh-test-review",
                              "filesystem_boundary": "BWRAP_PRIVATE_ROOT_PACKET_READ_ONLY",
                              "filesystem_boundary_probe": "BOUNDARY_VERIFIED"},
            "executor": "test-executor",
            "context_isolation": True,
            "repository_access": False,
            "review_reason": "BOUNDARY_CH030",
            "range": "CH026_CH030",
            "batch_sha256": _combined_batch_sha(chapters),
            "chapter_sha256": {chapter.chapter: chapter.raw_sha256 for chapter in chapters},
            "requirements_sha256": "requirements-sha",
            **self._isolated_contract_metadata(),
            "review_instruction_sha256": "6" * 64,
            "review_mode": "FULL_REVIEW",
            "result": result,
            "dimensions": dimensions,
            "structural_audit": {
                "chapter_ledger": ledger,
                "macro_repetition": {
                    "result": "PASS",
                    "repeated_pattern_chapters": [],
                    "reason": "逐章事件和后果不同，没有同一验证循环主导。",
                },
            },
            "findings": findings or [],
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }

    def _isolated_requirements(self) -> dict[str, object]:
        return {"requirements_sha256": "requirements-sha", "is_empty": True, "source_files": []}

    def _write_isolated_receipt(self, root: Path, chapters: list[ChapterInput]) -> Path:
        receipt = root / "audits/ISOLATED_AGY_REVIEW_CH026_CH030.json"
        receipt.write_text(json.dumps(self._isolated_payload(chapters), ensure_ascii=False), encoding="utf-8")
        return receipt

    def _run_isolated_with_fake_reviewer(
        self,
        root: Path,
        chapters: list[ChapterInput],
        fake_run,
    ) -> tuple[list[str], dict[str, object] | None]:
        with (
            patch.dict(os.environ, {"NOVEL_ISOLATED_REVIEW_COMMAND": "fake-reviewer"}, clear=False),
            patch(
                "scripts.novel_automation.isolated_review._calibration_receipt",
                return_value=([], {"executor": "test-executor"}),
            ),
            patch(
                "scripts.novel_automation.isolated_review._review_contract_metadata",
                return_value=self._isolated_contract_metadata(),
            ),
            patch("scripts.novel_automation.isolated_review.subprocess.run", side_effect=fake_run),
        ):
            return run_isolated_review(
                project_root=root,
                chapters=chapters,
                requirements=self._isolated_requirements(),
                receipt_directory="audits",
                review_reason="BOUNDARY_CH030",
            )

    def test_review_contract_change_forces_fresh_full_review(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "audits").mkdir()
            chapters = self._isolated_chapters(root)
            receipt = self._write_isolated_receipt(root, chapters)
            prior = json.loads(receipt.read_text(encoding="utf-8"))
            prior["review_contract_sha256"] = "9" * 64
            receipt.write_text(json.dumps(prior, ensure_ascii=False), encoding="utf-8")
            stale_state = {
                "schema_version": "1.0",
                "review_reason": "BOUNDARY_CH030",
                "range": "CH026_CH030",
                "requirements_sha256": "requirements-sha",
                "review_contract_sha256": "9" * 64,
                "initial_batch_sha256": _combined_batch_sha(chapters),
                "last_batch_sha256": _combined_batch_sha(chapters),
                "last_receipt_sha256": "8" * 64,
                "targeted_rechecks_completed": 3,
                "max_targeted_rechecks": 3,
                "status": "MANUAL_ADJUDICATION_REQUIRED",
                "changed_chapters": ["CH027"],
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            state_path = root / "audits/ISOLATED_REVIEW_CONVERGENCE_CH026_CH030.json"
            state_path.write_text(json.dumps(stale_state, ensure_ascii=False), encoding="utf-8")
            captured: dict[str, object] = {}

            def fake_run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
                packet = Path(str(kwargs["cwd"]))
                metadata = json.loads((packet / "PACKET_METADATA.json").read_text(encoding="utf-8"))
                captured.update(metadata)
                captured["prior_exists"] = (packet / "PRIOR_ISOLATED_REVIEW.json").is_file()
                payload = self._isolated_payload(chapters, result="PASS", findings=[])
                return subprocess.CompletedProcess(args[0], 0, stdout=json.dumps(payload), stderr="")

            reasons, evidence = self._run_isolated_with_fake_reviewer(root, chapters, fake_run)
            self.assertEqual(reasons, [])
            self.assertIsNotNone(evidence)
            self.assertEqual(captured["review_mode"], "FULL_REVIEW")
            self.assertFalse(captured["prior_exists"])
            refreshed = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(refreshed["status"], "PASS")
            self.assertEqual(
                refreshed["review_contract_sha256"],
                self._isolated_contract_metadata()["review_contract_sha256"],
            )

    def test_stale_targeted_receipt_becomes_targeted_recheck(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "audits").mkdir()
            old = self._isolated_chapters(root)
            self._write_isolated_receipt(root, old)
            current = self._isolated_chapters(root, changed_27=True)
            captured: dict[str, object] = {}

            def fake_run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
                packet = Path(str(kwargs["cwd"]))
                metadata = json.loads((packet / "PACKET_METADATA.json").read_text(encoding="utf-8"))
                captured.update(metadata)
                captured["prior_exists"] = (packet / "PRIOR_ISOLATED_REVIEW.json").is_file()
                payload = self._isolated_payload(current, result="PASS", findings=[])
                return subprocess.CompletedProcess(args[0], 0, stdout=json.dumps(payload), stderr="")

            reasons, evidence = self._run_isolated_with_fake_reviewer(root, current, fake_run)
            self.assertEqual(reasons, [])
            self.assertIsNotNone(evidence)
            self.assertEqual(captured["review_mode"], "TARGETED_RECHECK")
            self.assertEqual(captured["changed_chapters"], ["CH027"])
            self.assertTrue(captured["prior_exists"])
            state = json.loads((root / "audits/ISOLATED_REVIEW_CONVERGENCE_CH026_CH030.json").read_text(encoding="utf-8"))
            self.assertEqual(state["status"], "PASS")
            self.assertEqual(state["targeted_rechecks_completed"], 1)

    def test_targeted_rechecks_accumulate_changed_chapters_across_rounds(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "audits").mkdir()
            old = self._isolated_chapters(root)
            self._write_isolated_receipt(root, old)

            round_one = self._isolated_chapters(root, changed_27=True)

            def first_run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
                payload = self._isolated_payload(round_one, result="TARGETED_REVISION_REQUIRED")
                return subprocess.CompletedProcess(args[0], 0, stdout=json.dumps(payload), stderr="")

            reasons, _ = self._run_isolated_with_fake_reviewer(root, round_one, first_run)
            self.assertEqual(reasons, ["ISOLATED_REVIEW_TARGETED_REVISION_REQUIRED"])

            state_path = root / "audits/ISOLATED_REVIEW_CONVERGENCE_CH026_CH030.json"
            first_state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(first_state["changed_chapters"], ["CH027"])
            self.assertEqual(first_state["targeted_rechecks_completed"], 1)

            round_two = [
                self._isolated_chapter(
                    root,
                    number,
                    (
                        "正文 27 已修改"
                        if number == 27
                        else ("正文 28 第二轮修改" if number == 28 else f"正文 {number}")
                    ),
                )
                for number in range(26, 31)
            ]

            def second_run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
                payload = self._isolated_payload(round_two, result="PASS", findings=[])
                return subprocess.CompletedProcess(args[0], 0, stdout=json.dumps(payload), stderr="")

            reasons, evidence = self._run_isolated_with_fake_reviewer(root, round_two, second_run)
            self.assertEqual(reasons, [])
            self.assertIsNotNone(evidence)

            final_state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(final_state["status"], "PASS")
            self.assertEqual(final_state["targeted_rechecks_completed"], 2)
            self.assertEqual(final_state["changed_chapters"], ["CH027", "CH028"])

    def test_targeted_recheck_rejects_unrelated_new_finding(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "audits").mkdir()
            old = self._isolated_chapters(root)
            self._write_isolated_receipt(root, old)
            current = self._isolated_chapters(root, changed_27=True)
            unrelated = [{
                "severity": "HIGH",
                "chapter": "CH026",
                "location": "未修改段落",
                "evidence": "这是本轮才新挖出的旧稿问题。",
                "reason": "不应在定向复核中重新自由挑错。",
                "minimal_revision": "修改未改章节。",
                "preserve": "保留原结构。",
            }]

            def fake_run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
                payload = self._isolated_payload(current, findings=unrelated)
                return subprocess.CompletedProcess(args[0], 0, stdout=json.dumps(payload), stderr="")

            reasons, evidence = self._run_isolated_with_fake_reviewer(root, current, fake_run)
            self.assertIsNone(evidence)
            self.assertIn(
                "ISOLATED_REVIEW_TARGETED_FINDING_OUTSIDE_CONVERGENCE_SCOPE:CH026",
                reasons,
            )

    def test_targeted_recheck_allows_prior_location_counterpart_chapter(self) -> None:
        prior_review = {
            "findings": [{
                "severity": "WARNING",
                "chapter": "CH012",
                "location": "与CH014对照：储物间时间锚点",
                "evidence": "跨章时间不清。",
                "reason": "连续性疑点。",
                "minimal_revision": "调整时间锚点。",
                "preserve": "保留资源交接。",
            }]
        }
        payload = {
            "result": "PASS",
            "findings": [{
                "severity": "WARNING",
                "chapter": "CH014",
                "location": "与CH012对照：储物间时间锚点",
                "evidence": "仍为同一已知跨章疑点。",
                "reason": "同一问题重新锚定到关联章节。",
                "minimal_revision": "调整时间锚点。",
                "preserve": "保留资源交接。",
            }],
        }
        self.assertEqual(
            _validate_targeted_output(payload, ["CH017"], prior_review),
            [],
        )

    def test_max_targeted_rechecks_requires_manual_adjudication_without_model_call(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "audits").mkdir()
            old = self._isolated_chapters(root)
            receipt = self._write_isolated_receipt(root, old)
            current = self._isolated_chapters(root, changed_27=True)
            state = {
                "schema_version": "1.0",
                "review_reason": "BOUNDARY_CH030",
                "range": "CH026_CH030",
                "requirements_sha256": "requirements-sha",
                "review_contract_sha256": self._isolated_contract_metadata()["review_contract_sha256"],
                "initial_batch_sha256": _combined_batch_sha(old),
                "last_batch_sha256": _combined_batch_sha(old),
                "last_receipt_sha256": hashlib.sha256(receipt.read_bytes()).hexdigest(),
                "targeted_rechecks_completed": 3,
                "max_targeted_rechecks": 3,
                "status": "TARGETED_RECHECK_REQUIRED",
                "changed_chapters": ["CH027"],
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            (root / "audits/ISOLATED_REVIEW_CONVERGENCE_CH026_CH030.json").write_text(
                json.dumps(state, ensure_ascii=False), encoding="utf-8"
            )

            with (
                patch.dict(os.environ, {"NOVEL_ISOLATED_REVIEW_COMMAND": "fake-reviewer"}, clear=False),
                patch(
                    "scripts.novel_automation.isolated_review._calibration_receipt",
                    return_value=([], {"executor": "test-executor"}),
                ),
                patch(
                    "scripts.novel_automation.isolated_review._review_contract_metadata",
                    return_value=self._isolated_contract_metadata(),
                ),
                patch("scripts.novel_automation.isolated_review.subprocess.run") as reviewer,
            ):
                reasons, evidence = run_isolated_review(
                    project_root=root,
                    chapters=current,
                    requirements=self._isolated_requirements(),
                    receipt_directory="audits",
                    review_reason="BOUNDARY_CH030",
                )
            reviewer.assert_not_called()
            self.assertIsNone(evidence)
            self.assertEqual(reasons, ["ISOLATED_REVIEW_MANUAL_ADJUDICATION_REQUIRED"])
            stored = json.loads((root / "audits/ISOLATED_REVIEW_CONVERGENCE_CH026_CH030.json").read_text(encoding="utf-8"))
            self.assertEqual(stored["status"], "MANUAL_ADJUDICATION_REQUIRED")

    def test_exact_targeted_receipt_bootstraps_convergence_without_rerun(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "audits").mkdir()
            chapters = self._isolated_chapters(root)
            self._write_isolated_receipt(root, chapters)
            with (
                patch.dict(os.environ, {"NOVEL_ISOLATED_REVIEW_COMMAND": "fake-reviewer"}, clear=False),
                patch(
                    "scripts.novel_automation.isolated_review._calibration_receipt",
                    return_value=([], {"executor": "test-executor"}),
                ),
                patch(
                    "scripts.novel_automation.isolated_review._review_contract_metadata",
                    return_value=self._isolated_contract_metadata(),
                ),
                patch("scripts.novel_automation.isolated_review.subprocess.run") as reviewer,
            ):
                reasons, evidence = run_isolated_review(
                    project_root=root,
                    chapters=chapters,
                    requirements=self._isolated_requirements(),
                    receipt_directory="audits",
                    review_reason="BOUNDARY_CH030",
                )
            reviewer.assert_not_called()
            self.assertEqual(reasons, ["ISOLATED_REVIEW_TARGETED_REVISION_REQUIRED"])
            self.assertIsNotNone(evidence)
            state = json.loads((root / "audits/ISOLATED_REVIEW_CONVERGENCE_CH026_CH030.json").read_text(encoding="utf-8"))
            self.assertEqual(state["targeted_rechecks_completed"], 0)
            self.assertEqual(state["status"], "TARGETED_RECHECK_REQUIRED")

    def test_current_repository_has_no_authority_conflict(self) -> None:
        root = Path(__file__).resolve().parents[2]
        completed = subprocess.run(
            [sys.executable, str(root / "scripts/novel_quality_runtime/validate_quality_authority.py"), str(root)],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


if __name__ == "__main__":
    unittest.main()

# ROUND 2.3 regression intent:
# - patch version difference alone must never manufacture migration work;
# - a real project-local obligation must not be bypassed by no-op compatibility;
# - receipt is evidence for an obligation, not the trigger that creates one.
# ROUND 3.1.4 convergence hotfix intent:
# - a prose SHA change after TARGETED_REVISION_REQUIRED must enter TARGETED_RECHECK, not a new FULL_REVIEW;
# - unrelated old problems on unchanged chapters must not be rediscovered as new blockers during targeted recheck;
# - semantic revision churn must stop after a bounded number of targeted rounds and require manual adjudication.
