import json
import hashlib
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
    def setUp(self):
        # These tests mock native execution; the real live prerequisite failure
        # is exercised independently below before any model invocation.
        gate = patch('scripts.novel_automation.agy_author_session.validate_live_review_prerequisites')
        gate.start()
        self.addCleanup(gate.stop)

    def prepared_fixture(self, runner):
        project = runner / "worktrees/BOOK/novels/test"
        (project / "工程元数据").mkdir(parents=True)
        state = {"phase": "P7_CHAPTER_PRODUCTION", "chapter_production_authorized": True,
                 "execution_owner": "antigravity", "execution_origin": "antigravity",
                 "current_volume_ref": "volume.md", "current_story_stage_ref": "stage.json"}
        (project / "工程元数据/PROJECT_STATE.json").write_text(json.dumps(state))
        manifest = json.loads((Path(__file__).resolve().parents[2] /
                               "workflow/current/NEW_PROJECT_AUTOMATION_MANIFEST.template.json").read_text())
        manifest.update(project_id="BOOK", project_path="novels/test", title="fixture",
                        production_branch=None)
        (project / "工程元数据/AUTOMATION_MANIFEST.json").write_text(json.dumps(manifest))
        (project / "项目级要求").mkdir()
        memory = {"schema_version": "1.0", "project_id": "BOOK", "formal_until": 0,
                  **{key: [] for key in ("facts", "character_states", "relationships", "knowledge_boundaries",
                     "open_tasks", "open_debts", "foreshadowing", "promises", "causal_chains", "history_index")}}
        (project / "工程元数据/长期记忆.json").write_text(json.dumps(memory))
        publication = project / "工程元数据/PUBLICATION_PACKAGE.json"
        publication.write_text(json.dumps({"project_id": "BOOK", "human_confirmed": True}))
        (project / "工程元数据/PUBLICATION_PACKAGE_LOCK.json").write_text(json.dumps({
            "project_id": "BOOK", "status": "LOCKED",
            "package_sha256": hashlib.sha256(publication.read_bytes()).hexdigest(),
        }))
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

class LockedPlanningContextTests(unittest.TestCase):
    def test_revision_does_not_reintroduce_rejected_target_as_prior_fact(self):
        with tempfile.TemporaryDirectory() as td:
            project = Path(td)
            state = project / '工程元数据/PROJECT_STATE.json'
            state.parent.mkdir(parents=True)
            state.write_text('{}')
            rows = []
            for chapter, text in [('CH005', 'prior candidate fixture'),
                                  ('CH006', 'rejected target fixture')]:
                ref = f'草稿/{chapter}_fixture.md'
                path = project / ref
                path.parent.mkdir(exist_ok=True)
                path.write_text(text)
                rows.append({'chapter': chapter, 'draft_ref': ref,
                    'draft_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                    'fact_delta': {'facts_added': [text]}})
            packet = context_packet(project, {'base_main_commit': 'a' * 40}, rows,
                                    revision_target='CH006')
            self.assertIn(rows[0]['draft_ref'], packet['files'])
            self.assertNotIn(rows[1]['draft_ref'], packet['files'])
            self.assertEqual([row['chapter'] for row in packet['batch_working_memory']], ['CH005'])
            # Excluding rejected facts must still catch unexplained file edits.
            (project / rows[1]['draft_ref']).write_text('unrecorded mutation')
            with self.assertRaisesRegex(ValueError, 'PRIOR_CANDIDATE_CHANGED'):
                context_packet(project, {'base_main_commit': 'a' * 40}, rows,
                               revision_target='CH006')

    def test_author_receives_locked_reader_cards_and_opening_without_research(self):
        with tempfile.TemporaryDirectory() as td:
            project = Path(td)
            originals = {
                '工程元数据/PROJECT_STATE.json': '{}',
                'L0_全书层/全书总纲.md': 'locked master original',
                'L2_读者体验/V01_STAGE01.json': '{"reader_question":"locked reader question"}',
                '工程元数据/开局设计/LONGFORM_OPENING_DESIGN.json': '{"first_200_abnormal_fact":"locked opening event"}',
            }
            for ref, content in {**originals, '工程元数据/P2_NATIVE_RESEARCH.json': 'excluded raw research'}.items():
                path = project / ref; path.parent.mkdir(parents=True, exist_ok=True);path.write_text(content)
            packet = context_packet(project, {'base_main_commit': 'a'*40}, [])
            for ref, content in originals.items():
                self.assertEqual(packet['files'][ref], content)
            self.assertNotIn('工程元数据/P2_NATIVE_RESEARCH.json', packet['files'])

class PromotionPrerequisiteTests(unittest.TestCase):
    prepared_fixture = AuthorContractTests.prepared_fixture
    def test_missing_live_calibration_and_stale_formal_proof_block_before_native_call(self):
        for reason in ['ISOLATED_REVIEW_CALIBRATION_RECEIPT_MISSING',
                       'ISOLATED_REVIEW_EXECUTOR_NOT_CALIBRATED']:
            with self.subTest(reason=reason), tempfile.TemporaryDirectory() as td:
                runner = Path(td)
                self.prepared_fixture(runner)
                with patch('scripts.novel_automation.agy_author_session.subprocess.run',
                           return_value=SimpleNamespace(returncode=0, stdout='', stderr='')), \
                     patch('scripts.novel_automation.agy_batch_evidence.validate_formal_batches',
                           return_value=[reason]), \
                     patch('scripts.novel_automation.agy_author_session.run_stream_turn') as native:
                    with self.assertRaisesRegex(ValueError, 'AUTHOR_LIVE_REVIEW_PREREQUISITES_FAILED'):
                        author_turn(source_repo=runner, runner_root=runner, project_id='BOOK', instruction='fixture')
                    native.assert_not_called()

    def test_missing_manifest_or_memory_blocks_before_model(self):
        for name in ['AUTOMATION_MANIFEST.json','长期记忆.json','PUBLICATION_PACKAGE_LOCK.json']:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as td:
                runner=Path(td);project=self.prepared_fixture(runner)
                (project/'工程元数据'/name).unlink()
                with patch('scripts.novel_automation.agy_author_session.run_stream_turn') as native:
                    with self.assertRaisesRegex(ValueError,'PRODUCTION_PREREQUISITE_MISSING'):
                        author_turn(source_repo=runner,runner_root=runner,project_id='BOOK',instruction='fixture')
                    native.assert_not_called()

    def test_changed_publication_package_cannot_invoke_author(self):
        with tempfile.TemporaryDirectory() as td:
            runner = Path(td)
            project = self.prepared_fixture(runner)
            publication = project / "工程元数据/PUBLICATION_PACKAGE.json"
            publication.write_text(json.dumps({"project_id": "BOOK", "human_confirmed": True,
                                               "synopsis": "unapproved change"}))
            with patch('scripts.novel_automation.agy_author_session.run_stream_turn') as native:
                with self.assertRaisesRegex(ValueError, 'PUBLICATION_LOCK_NOT_BOUND'):
                    author_turn(source_repo=runner,runner_root=runner,project_id='BOOK',instruction='fixture')
                native.assert_not_called()

    def test_memory_with_unapproved_formal_boundary_blocks_before_model(self):
        with tempfile.TemporaryDirectory() as td:
            runner=Path(td);project=self.prepared_fixture(runner)
            path=project/'工程元数据/长期记忆.json';memory=json.loads(path.read_text());memory['formal_until']=1
            path.write_text(json.dumps(memory))
            with patch('scripts.novel_automation.agy_author_session.run_stream_turn') as native:
                with self.assertRaisesRegex(ValueError,'FORMAL_BOUNDARY_MISMATCH'):
                    author_turn(source_repo=runner,runner_root=runner,project_id='BOOK',instruction='fixture')
                native.assert_not_called()

class FirstThreeCheckpointTests(unittest.TestCase):
    def test_ch004_cannot_skip_voice_and_opening_payoff(self):
        from scripts.novel_automation.agy_author_session import validate_first_three_before_ch004
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(ValueError,'FIRST_THREE_GATE_MISSING_BEFORE_CH004'):
                validate_first_three_before_ch004(Path(td),'BOOK',[])

    def test_changed_first_three_bytes_invalidate_checkpoint(self):
        from scripts.novel_automation.agy_author_session import validate_first_three_before_ch004
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/'工程元数据/开局审计').mkdir(parents=True)
            voice={'schema_version':'1.0','project_id':'BOOK','status':'LOCKED','source_range':'CH001_CH003',
                   'narrative_distance':'fixture narrative distance','explanation_boundary':'fixture explanation boundary',
                   'character_observation_differences':{'角色':'fixture observation'},'dialogue_boundaries':{'角色':{}},
                   'forbidden_generic_patterns':['fixture pattern one','fixture pattern two','fixture pattern three'],
                   'locked_at':'2026-10-05T00:00:00Z'}
            (p/'工程元数据/BOOK_VOICE_CARD.json').write_text(json.dumps(voice))
            rows=[{'chapter':f'CH{i:03d}','draft_sha256':str(i)*64} for i in range(1,4)]
            audit={'project_id':'BOOK','workflow_version':'4.2.0','status':'PASS',
                   'first_three_chapter_payoff':{'status':'PASS','core_selling_point_materially_demonstrated':True,
                     'at_least_one_real_cognition_or_situation_change':True,'opening_promise_not_abandoned':True},
                   'audited_chapter_sha256':{r['chapter']:r['draft_sha256'] for r in rows}}
            (p/'工程元数据/开局审计/LONGFORM_OPENING_AUDIT.json').write_text(json.dumps(audit))
            validate_first_three_before_ch004(p,'BOOK',rows)
            rows[0]['draft_sha256']='f'*64
            with self.assertRaisesRegex(ValueError,'EXACT_DRAFT_SHA_MISMATCH'):
                validate_first_three_before_ch004(p,'BOOK',rows)
