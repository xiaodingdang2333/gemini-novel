import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import jsonschema

from scripts.novel_automation.agy_author_session import (
    FACT_FIELDS, SCENE_PLAN_FIELDS, author_turn, context_packet, validate_candidate, prewrite_plan,
)
from scripts.novel_automation.agy_batch_intake import configure_reviewer


class AuthorContractTests(unittest.TestCase):
    def prepared_fixture(self, runner):
        project = runner / "worktrees/BOOK/novels/test"
        (project / "工程元数据").mkdir(parents=True)
        state = {"phase": "P7_CHAPTER_PRODUCTION", "chapter_production_authorized": True,
                 "execution_owner": "antigravity", "execution_origin": "antigravity",
                 "current_volume_ref": "volume.md", "current_story_stage_ref": "stage.json"}
        (project / "工程元数据/PROJECT_STATE.json").write_text(json.dumps(state))
        (project / "volume.md").write_text("CH001｜3000—3500字：fixture plan only\n")
        (project / "stage.json").write_text(json.dumps({"chapter_range": {"from": 1, "to": 5}}))
        (runner / "state").mkdir()
        (runner / "state/BOOK.json").write_text(json.dumps({"project_path": "novels/test",
            "base_main_commit": "a" * 40, "expected_chapters": ["CH001"], "base_approved_until": 0}))
        return project

    def test_invalid_scene_plan_prevents_prose_turn(self):
        with tempfile.TemporaryDirectory() as td:
            runner = Path(td)
            project = self.prepared_fixture(runner)
            envelope = {"conversation_id": "native-plan-session", "status": "SUCCESS",
                        "response": '{"chapter":"CH001"}',
                        "stream_init": {"model": "gemini-3.1-pro-high", "agent": "novel-author"}}
            with patch("scripts.novel_automation.agy_author_session.subprocess.run",
                       return_value=SimpleNamespace(returncode=0, stdout="", stderr="")), \
                 patch("scripts.novel_automation.agy_author_session.run_stream_turn",
                       return_value=(envelope, "")) as invoke:
                with self.assertRaises(jsonschema.ValidationError):
                    author_turn(source_repo=runner, runner_root=runner, project_id="BOOK", instruction="fixture")
                self.assertEqual(invoke.call_count, 1)
                self.assertFalse((project / "草稿").exists())

    def test_draft_follows_saved_plan_in_same_conversation(self):
        with tempfile.TemporaryDirectory() as td:
            runner = Path(td)
            project = self.prepared_fixture(runner)
            plan = {"chapter": "CH001", **{field: "fixture planning field content only" for field in SCENE_PLAN_FIELDS}}
            candidate = self.candidate()
            candidate["author_self_check"]["notes"] = "numeric fixture only; no literary PASS claim"
            def envelope(payload):
                return ({"conversation_id": "native-plan-session", "status": "SUCCESS",
                         "response": json.dumps(payload),
                         "stream_init": {"model": "gemini-3.1-pro-high", "agent": "novel-author"}}, "")
            with patch("scripts.novel_automation.agy_author_session.subprocess.run",
                       return_value=SimpleNamespace(returncode=0, stdout="", stderr="")), \
                 patch("scripts.novel_automation.agy_author_session.run_stream_turn",
                       side_effect=[envelope(plan), envelope(candidate)]) as invoke:
                author_turn(source_repo=runner, runner_root=runner, project_id="BOOK", instruction="fixture")
                self.assertEqual(invoke.call_count, 2)
                self.assertIn("native-plan-session", invoke.call_args_list[1].args[0])
                plan_path = next((runner / "authors").rglob("*-scene-plan.json"))
                self.assertTrue(json.loads(plan_path.read_text())["created_before_prose"])
                self.assertEqual(len(list((project / "草稿").glob("*.md"))), 1)

    def test_prewrite_rejects_chapter_without_volume_plan_row(self):
        with tempfile.TemporaryDirectory() as td:
            project = Path(td)
            (project / "volume.md").write_text("CH002：fixture only\n")
            (project / "stage.json").write_text(json.dumps({"chapter_range": {"from": 1, "to": 5}}))
            with self.assertRaisesRegex(ValueError, "NOT_IN_CURRENT_VOLUME"):
                prewrite_plan(project, {"current_volume_ref": "volume.md",
                                       "current_story_stage_ref": "stage.json"}, "CH001")

    def test_prewrite_rejects_chapter_outside_current_stage(self):
        with tempfile.TemporaryDirectory() as td:
            project = Path(td)
            (project / "volume.md").write_text("CH001：fixture only\n")
            (project / "stage.json").write_text(json.dumps({"chapter_range": {"from": 2, "to": 5}}))
            with self.assertRaisesRegex(ValueError, "OUTSIDE_CURRENT_STORY_STAGE"):
                prewrite_plan(project, {"current_volume_ref": "volume.md",
                                       "current_story_stage_ref": "stage.json"}, "CH001")

    def test_prewrite_source_changes_change_bound_hash(self):
        with tempfile.TemporaryDirectory() as td:
            project = Path(td)
            (project / "volume.md").write_text("CH001｜3000—3500字：fixture goal\n")
            (project / "stage.json").write_text(json.dumps({"chapter_range": {"from": 1, "to": 5}}))
            state = {"current_volume_ref": "volume.md", "current_story_stage_ref": "stage.json"}
            first = prewrite_plan(project, state, "CH001")
            (project / "volume.md").write_text("CH001｜3000—3500字：changed goal\n")
            second = prewrite_plan(project, state, "CH001")
            self.assertNotEqual(first["sources"], second["sources"])
            self.assertEqual(first["planned_target_length"], {"min": 3000, "max": 3500})

    def candidate(self):
        # A numeric fixture only; it is deliberately not literary PASS evidence.
        return {"chapter": "CH001", "title": "测试标题", "body": "汉" * 2500,
                "author_self_check": {"result": "PASS", "completed_before_advance": True,
                                      "notes": "numeric fixture"},
                "fact_delta": {field: [] for field in FACT_FIELDS}}

    def test_punctuation_and_english_cannot_replace_required_hanzi(self):
        p = self.candidate()
        p["body"] = "汉" * 2499 + "!" * 3000 + "abc" * 1000
        with self.assertRaisesRegex(ValueError, "HANZI_BELOW_2500"):
            validate_candidate(p, "CH001")

    def test_self_check_failure_never_advances(self):
        p = self.candidate()
        p["author_self_check"]["result"] = "REVISION_REQUIRED"
        with self.assertRaisesRegex(ValueError, "SELF_CHECK_NOT_PASS"):
            validate_candidate(p, "CH001")

    def test_missing_fact_delta_field_blocks(self):
        p = self.candidate()
        del p["fact_delta"]["knowledge_changes"]
        with self.assertRaisesRegex(ValueError, "FACT_DELTA_FIELD_INVALID"):
            validate_candidate(p, "CH001")

    def test_preplanning_phase_cannot_invoke_author(self):
        with tempfile.TemporaryDirectory() as td:
            runner = Path(td)
            workspace = runner / "worktrees/BOOK"
            project = workspace / "novels/test"
            (project / "工程元数据").mkdir(parents=True)
            (project / "工程元数据/PROJECT_STATE.json").write_text(json.dumps({"phase": "P1_PROJECT_BRIEF"}))
            (runner / "state").mkdir()
            (runner / "state/BOOK.json").write_text(json.dumps({"project_path": "novels/test"}))
            with patch("scripts.novel_automation.agy_author_session.subprocess.run") as invoke:
                with self.assertRaisesRegex(ValueError, "NOT_IN_APPROVED"):
                    author_turn(source_repo=runner, runner_root=runner, project_id="BOOK", instruction="test")
                invoke.assert_not_called()

    def test_production_phase_without_authorization_cannot_invoke_model(self):
        with tempfile.TemporaryDirectory() as td:
            runner = Path(td)
            project = runner / "worktrees/BOOK/novels/test"
            (project / "工程元数据").mkdir(parents=True)
            (project / "工程元数据/PROJECT_STATE.json").write_text(json.dumps({
                "phase": "P7_CHAPTER_PRODUCTION", "chapter_production_authorized": False,
            }))
            (runner / "state").mkdir()
            (runner / "state/BOOK.json").write_text(json.dumps({"project_path": "novels/test"}))
            with patch("scripts.novel_automation.agy_author_session.subprocess.run") as invoke:
                with self.assertRaisesRegex(ValueError, "PRODUCTION_NOT_AUTHORIZED"):
                    author_turn(source_repo=runner, runner_root=runner, project_id="BOOK", instruction="test")
                invoke.assert_not_called()

    def test_changed_prior_candidate_is_not_used_as_original_memory(self):
        with tempfile.TemporaryDirectory() as td:
            project = Path(td)
            (project / "工程元数据").mkdir()
            (project / "工程元数据/PROJECT_STATE.json").write_text("{}")
            (project / "草稿").mkdir()
            (project / "草稿/CH001_test.md").write_text("changed")
            with self.assertRaisesRegex(ValueError, "PRIOR_CANDIDATE_CHANGED"):
                context_packet(project, {"base_main_commit": "a" * 40},
                               [{"draft_ref": "草稿/CH001_test.md", "draft_sha256": "0" * 64}])

    def test_old_migration_shell_environment_cannot_select_old_reviewer(self):
        with patch.dict("os.environ", {"NOVEL_ISOLATED_REVIEW_COMMAND": "old-agy-worktree",
                                      "NOVEL_ISOLATED_REVIEW_CALIBRATION_RECEIPT": "old-pass"}):
            import os
            configure_reviewer()
            self.assertIn(str(Path(__file__).resolve().parents[2]), os.environ["NOVEL_ISOLATED_REVIEW_COMMAND"])
            self.assertNotIn("old-pass", os.environ["NOVEL_ISOLATED_REVIEW_CALIBRATION_RECEIPT"])
