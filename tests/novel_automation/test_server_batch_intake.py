from __future__ import annotations
import json
import hashlib
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch
from pathlib import Path

from scripts.novel_automation.quality_extension_common import ChapterInput, _load_chapters
from scripts.novel_automation.isolated_review import _review_profile
from scripts.novel_automation.server_batch_intake import (
    BatchIntakeError, _classify_batch_error, _cross_window_triggers, _expected_chapters,
    _human_approval_request_path, _machine_check, _validate_human_review_briefing,
    _refresh_native_derived_authorities,
    approve_human_gate, prepare_workspace, review_and_publish, validate_package,
)

def git(repo: Path, *args: str) -> str:
    cp=subprocess.run(["git","-C",str(repo),*args],text=True,capture_output=True,check=True)
    return cp.stdout.strip()

class ServerBatchIntakeTests(unittest.TestCase):
    def test_changed_state_during_review_cannot_formalize(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo, _, _ = self.make_repo(root, approved=0)
            runner = root / "runner"
            marker = prepare_workspace(source_repo=repo, runner_root=runner, project_id="BOOK-1")
            workspace = Path(marker["workspace"])
            self.write_batch(workspace, marker)
            project = workspace / marker["project_path"]
            chapters = _load_chapters(sorted((project / "草稿").glob("CH*.md")))
            def changed_state(**kwargs):
                path = project / "工程元数据/PROJECT_STATE.json"
                state = json.loads(path.read_text())
                state["unexpected_change"] = True
                path.write_text(json.dumps(state))
                return [], {"result": "PASS", "ref": "audits/fixture.json", "sha256": "a" * 64}
            with patch("scripts.novel_automation.server_batch_intake._machine_check", return_value=({"result": "PASS"}, chapters, [])), \
                 patch("scripts.novel_automation.server_batch_intake.collect_project_requirements", return_value={"blocking_reasons": []}), \
                 patch("scripts.novel_automation.server_batch_intake.run_resilient_isolated_review", side_effect=changed_state):
                with self.assertRaisesRegex(BatchIntakeError, "PRE_REVIEW_STATE_CHANGED"):
                    review_and_publish(source_repo=repo, runner_root=runner, project_id="BOOK-1")
                self.assertEqual(list((project / "正文").glob("*.md")), [])

    def test_native_unapproved_phase_or_missing_original_validator_blocks_model(self):
        for phase, authorized, expected in (
            ("P1_PROJECT_BRIEF", True, "NATIVE_BATCH_CHAPTER_PRODUCTION_NOT_AUTHORIZED"),
            ("P7_CHAPTER_PRODUCTION", False, "NATIVE_BATCH_CHAPTER_PRODUCTION_NOT_AUTHORIZED"),
            ("P7_CHAPTER_PRODUCTION", True, "NATIVE_BATCH_ORIGINAL_WORKFLOW_VALIDATOR_MISSING"),
            ("P7_CHAPTER_PRODUCTION", True, "NATIVE_BATCH_ORIGINAL_WORKFLOW_PREFLIGHT_FAILED"),
        ):
            with self.subTest(phase=phase, authorized=authorized), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                repo, base_project, _ = self.make_repo(root, approved=0)
                state_path = base_project / "工程元数据/PROJECT_STATE.json"
                state = json.loads(state_path.read_text())
                state.update(phase=phase, chapter_production_authorized=authorized,
                             execution_owner="antigravity", execution_origin="antigravity")
                state_path.write_text(json.dumps(state))
                if expected == "NATIVE_BATCH_ORIGINAL_WORKFLOW_PREFLIGHT_FAILED":
                    validator = repo / "scripts/novel_quality_runtime/validate_workflow.py"
                    validator.parent.mkdir(parents=True)
                    validator.write_text("raise SystemExit(1)\n")
                git(repo, "add", "-A")
                git(repo, "commit", "-m", "native phase fixture")
                git(repo, "push", "origin", "main")
                runner = root / "runner"
                marker = prepare_workspace(source_repo=repo, runner_root=runner, project_id="BOOK-1")
                workspace = Path(marker["workspace"])
                self.write_batch(workspace, marker)
                project = workspace / marker["project_path"]
                chapters = _load_chapters(sorted((project / "草稿").glob("CH*.md")))
                with patch("scripts.novel_automation.server_batch_intake._machine_check", return_value=({"result": "PASS"}, chapters, [])), \
                     patch("scripts.novel_automation.server_batch_intake.collect_project_requirements", return_value={"blocking_reasons": []}), \
                     patch("scripts.novel_automation.server_batch_intake.run_resilient_isolated_review") as reviewer:
                    result = review_and_publish(source_repo=repo, runner_root=runner, project_id="BOOK-1")
                    self.assertEqual(result["status"], "REVISION_REQUIRED")
                    self.assertIn(expected, result["machine_check"]["reasons"])
                    reviewer.assert_not_called()

    def make_repo(self, root: Path, *, approved: int = 30) -> tuple[Path, Path, str]:
        remote=root/"remote.git"
        subprocess.run(["git","init","--bare",str(remote)],check=True,capture_output=True)
        repo=root/"repo"
        subprocess.run(["git","init","-b","main",str(repo)],check=True,capture_output=True)
        git(repo,"config","user.name","test"); git(repo,"config","user.email","test@example.com")
        project=repo/"novels/测试书"
        (project/"工程元数据").mkdir(parents=True)
        (project/"草稿").mkdir()
        (project/"正文").mkdir()
        registry={"projects":[{"project_id":"BOOK-1","title":"测试书","project_path":"novels/测试书"}]}
        (repo/"workflow").mkdir()
        (repo/"workflow/PROJECT_REGISTRY.json").write_text(json.dumps(registry,ensure_ascii=False),encoding="utf-8")
        state={"project_id":"BOOK-1","formal_until":approved,"server_approved_until":approved}
        (project/"工程元数据/PROJECT_STATE.json").write_text(json.dumps(state,ensure_ascii=False),encoding="utf-8")
        manifest={"project_id":"BOOK-1","formal_directory":"正文","draft_directory":"草稿","receipt_directory":"audits","workflow_version":"4.2.0"}
        (project/"工程元数据/AUTOMATION_MANIFEST.json").write_text(json.dumps(manifest,ensure_ascii=False),encoding="utf-8")
        long_term={"schema_version":"1.0","project_id":"BOOK-1","formal_until":approved,
                   "facts":[],"character_states":[],"relationships":[],"knowledge_boundaries":[],
                   "open_tasks":[],"open_debts":[],"foreshadowing":[],"promises":[],"causal_chains":[],
                   "history_index":[]}
        (project/"工程元数据/长期记忆.json").write_text(json.dumps(long_term,ensure_ascii=False),encoding="utf-8")
        git(repo,"add","-A"); git(repo,"commit","-m","base")
        git(repo,"remote","add","origin",str(remote)); git(repo,"push","-u","origin","main")
        base=git(repo,"rev-parse","HEAD")
        return repo,project,base

    def write_batch(self, workspace: Path, marker: dict, *, count: int = 5) -> None:
        project=workspace/marker["project_path"]
        (project/"草稿").mkdir(parents=True,exist_ok=True)
        (project/"正文").mkdir(parents=True,exist_ok=True)
        rows=[]
        for i,ch in enumerate(marker["expected_chapters"][:count],start=1):
            title=f"第{i}个事件"
            ref=f"草稿/{ch}_{title}.md"
            body="# "+ch+"｜"+title+"\n\n"+(title+"带来不同的现场冲突，人物采取行动并让关系、风险和外部局势产生实质变化。")*80+"\n"
            (project/ref).write_text(body,encoding="utf-8")
            delta={k:[] for k in [
                "facts_added","debts_opened","debts_resolved","character_state_changes",
                "relationship_state_changes","knowledge_changes","tasks_opened","tasks_resolved",
                "foreshadowing_opened","foreshadowing_resolved","promises_opened",
                "promises_resolved","causal_links_added"]}
            delta["facts_added"]=[f"{ch}产生一个新事实"]
            rows.append({
                "chapter":ch,"draft_ref":ref,"title":title,
                "author_self_check":{"result":"PASS","completed_before_advance":True},
                "fact_delta":delta,
                "reader_contract": {
                    "material_event": f"{ch}面对外人主动制造的不同难题与冲突。",
                    "character_choice": f"{ch}主角做出带有明确代价的独立选择。",
                    "story_state_change": f"{ch}人物所拥有的资源格局与关系发生实质转变。",
                    "reader_payoff": f"{ch}之前埋下的期待获得具体且有力的回报。",
                    "next_reader_question": f"{ch}留下与核心主线紧密相关的新悬念。",
                },
            })
        package={"schema_version":"1.0","workflow_version":"4.2.0","quality_version":"4.2.1","project_id":"BOOK-1",
                 "base_main_commit":marker["base_main_commit"],
                 "base_approved_until":marker["base_approved_until"],
                 "chapters":rows,"created_at":"2026-09-24T10:00:00Z"}
        (project/"工程元数据/AGY_BATCH_PACKAGE.json").write_text(
            json.dumps(package,ensure_ascii=False,indent=2),encoding="utf-8")

    def test_invalid_project_requirements_block_before_model(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo, _, _ = self.make_repo(root, approved=0)
            runner = root / "runner"
            marker = prepare_workspace(source_repo=repo, runner_root=runner, project_id="BOOK-1")
            workspace = Path(marker["workspace"])
            self.write_batch(workspace, marker)
            project = workspace / marker["project_path"]
            chapters = _load_chapters(sorted((project / "草稿").glob("CH*.md")))
            with patch("scripts.novel_automation.server_batch_intake._machine_check", return_value=({"result": "PASS"}, chapters, [])), \
                 patch("scripts.novel_automation.server_batch_intake.collect_project_requirements", return_value={"blocking_reasons": ["PROJECT_REQUIREMENTS_PARSE_ERROR"]}), \
                 patch("scripts.novel_automation.server_batch_intake.run_resilient_isolated_review") as reviewer:
                result = review_and_publish(source_repo=repo, runner_root=runner, project_id="BOOK-1")
                self.assertEqual(result["status"], "REVISION_REQUIRED")
                self.assertIn("PROJECT_REQUIREMENTS_PARSE_ERROR", result["machine_check"]["reasons"])
                reviewer.assert_not_called()

    def test_human_review_package_rejects_wrong_actual_char_count(self):
        with tempfile.TemporaryDirectory() as td:
            project=Path(td)/"Book"
            formal=project/"正文"
            formal.mkdir(parents=True)
            rows=[]
            for number in range(1,6):
                chapter=f"CH{number:03d}"
                (formal/f"{chapter}_测试.md").write_text(
                    f"# 第{number}章 测试\n\n这一章有明确事件推进和人物变化。\n",
                    encoding="utf-8",
                )
                rows.append({
                    "chapter":chapter,
                    "title":f"测试{number}",
                    "summary":f"{chapter}发生一个明确事件并推动人物状态继续变化。",
                    "actual_char_count":999,
                })
            briefing={
                "previous_story_summary":"此前剧情已经建立人物关系和当前冲突，为这五章提供足够清晰的上下文。",
                    "previous_story_summary_scope":"ALL_PRIOR_FORMAL_CHAPTERS",
                    "previous_story_summary_through_chapter":"NONE",
                "current_five_chapters":rows,
                "next_five_plan":"后续五章承接当前结果继续推动主线，并安排新的外部压力和阶段兑现。",
            }
            with self.assertRaises(BatchIntakeError) as ctx:
                _validate_human_review_briefing(
                    briefing=briefing, project_root=project, batch_range="CH001_CH005",
                )
            self.assertIn("HUMAN_APPROVAL_CHAPTER_CHAR_COUNT_MISMATCH",str(ctx.exception))

    def test_machine_check_blocks_four_of_five_comma_title_templates(self):
        with tempfile.TemporaryDirectory() as td:
            project=Path(td)/"Book"
            draft=project/"草稿"
            draft.mkdir(parents=True)
            titles=[
                "冷清街，没人来",
                "武士照，客人来了",
                "下雨了，摊子乱了",
                "二十个孩子，等着拍",
                "王子躲起来了",
            ]
            paths=[]
            for number,title in enumerate(titles,start=31):
                p=draft/f"CH{number:03d}_{title}.md"
                p.write_text(f"# 第{number}章 {title}\n\n正文事件推进。\n",encoding="utf-8")
                paths.append(p)
            with patch(
                "scripts.novel_automation.server_batch_intake.scan_ai_texture",
                return_value={"result":"PASS","hard_findings":[]},
            ):
                _,_,reasons=_machine_check(
                    project_root=project,draft_paths=paths,approved_until=30,
                )
            self.assertTrue(
                any(code.startswith("TITLE_DIRECTORY_COMMA_TEMPLATE_CONCENTRATION") for code in reasons),
                reasons,
            )

    def test_expected_user_gates_report_blocked_not_internal_error(self):
        self.assertEqual(
            _classify_batch_error("QUALITY_REBASELINE_REQUIRED_BEFORE_NEW_BATCH"), "BLOCKED"
        )
        self.assertEqual(
            _classify_batch_error("HUMAN_BATCH_APPROVAL_REQUIRED:CH031_CH035"), "BLOCKED"
        )
        self.assertEqual(_classify_batch_error("GIT_FAILED:push:x"), "INTERNAL_ERROR")

    def test_human_briefing_accepts_exact_two_chapter_rechapter_tail(self):
        with tempfile.TemporaryDirectory() as td:
            project=Path(td)
            formal=project/"正文"
            formal.mkdir(parents=True)
            rows=[]
            for number in (26,27):
                chapter=f"CH{number:03d}"
                prose=formal/f"{chapter}_测试.md"
                prose.write_text(f"# {chapter} 测试\n\n这是一段完整但由重切分形成的尾批正文。\n", encoding="utf-8")
                rows.append({
                    "chapter":chapter,
                    "title":f"{chapter} 测试",
                    "summary":"这一章有明确事件、选择和结果，并承接上一章继续推进主线。",
                    "actual_char_count":len("这是一段完整但由重切分形成的尾批正文。"),
                })
            _validate_human_review_briefing(
                briefing={
                    "previous_story_summary":"前情摘要足够完整，能够说明人物状态、主线进度以及当前未解决的问题。",
                    "previous_story_summary_scope":"ALL_PRIOR_FORMAL_CHAPTERS",
                    "previous_story_summary_through_chapter":"CH025",
                    "current_five_chapters":rows,
                    "next_five_plan":"后续将从新的章节编号继续推进主线，并恢复正常每五章一批的生产节奏。",
                },
                project_root=project,
                batch_range="CH026_CH027",
            )

    def test_expected_range_is_exact_five(self):
        self.assertEqual(_expected_chapters(30),["CH031","CH032","CH033","CH034","CH035"])

    def test_current_five_chapter_batch_uses_five_chapter_isolated_profile(self):
        chapters=[ChapterInput(number=i, chapter=f"CH{i:03d}", path=Path(f"CH{i:03d}.md"), text="x", raw_sha256="a"*64) for i in range(31,36)]
        self.assertEqual(_review_profile(chapters, True), "FOUR_X_FIVE_CHAPTER")

    def test_rechaptered_two_chapter_tail_uses_current_local_review_profile(self):
        chapters=[ChapterInput(number=i, chapter=f"CH{i:03d}", path=Path(f"CH{i:03d}.md"), text="x", raw_sha256="a"*64) for i in range(26,28)]
        self.assertEqual(_review_profile(chapters, True), "FOUR_X_FIVE_CHAPTER")

    def test_cross_window_review_profile_is_distinct(self):
        chapters=[ChapterInput(number=i, chapter=f"CH{i:03d}", path=Path(f"CH{i:03d}.md"), text="x", raw_sha256="a"*64) for i in range(1,21)]
        self.assertEqual(
            _review_profile(chapters, True, "CROSS_WINDOW_CH001_CH020_TWENTY_CHAPTER_BOUNDARY"),
            "FOUR_X_CROSS_WINDOW",
        )

    def test_cross_window_triggers_at_twenty_and_story_stage_end(self):
        with tempfile.TemporaryDirectory() as td:
            project=Path(td)
            (project/"L2_故事阶段").mkdir()
            (project/"L2_故事阶段/STAGE.json").write_text(
                json.dumps({"chapter_range":{"from":11,"to":20}},ensure_ascii=False),
                encoding="utf-8",
            )
            state={"current_story_stage_ref":"L2_故事阶段/STAGE.json"}
            self.assertEqual(
                _cross_window_triggers(project,state,20),
                ["TWENTY_CHAPTER_BOUNDARY","STORY_STAGE_END"],
            )

    def test_validate_package_accepts_exact_five_direct_upload(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker)
            package,_,drafts,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertEqual(reasons,[])
            self.assertEqual(len(package["chapters"]),5); self.assertEqual(len(drafts),5)

    def test_modified_tracked_project_file_preserves_porcelain_status_columns(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo, _, _ = self.make_repo(root)
            marker = prepare_workspace(source_repo=repo, runner_root=root / "runner", project_id="BOOK-1")
            workspace = Path(marker["workspace"])
            self.write_batch(workspace, marker)
            project = workspace / marker["project_path"]
            # Make an allowed tracked planning file the first status row.
            tracked = project / "00_PLANNING.md"
            tracked.write_text("before", encoding="utf-8")
            git(workspace, "add", str(tracked))
            git(workspace, "commit", "-m", "planning fixture")
            tracked.write_text("after", encoding="utf-8")
            _, _, _, reasons = validate_package(workspace=workspace, marker=marker)
            self.assertFalse(any(r.startswith("UNRELATED_WORKSPACE_CHANGE:") for r in reasons), reasons)

    def test_undeclared_failed_candidate_cannot_be_committed_with_approved_batch(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker)
            extra=workspace/marker["project_path"]/"草稿/failed-unreviewed.md"
            extra.write_text("This was never declared or reviewed.",encoding="utf-8")
            _,_,_,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertIn("UNDECLARED_CANDIDATE_FILE_MAY_NOT_ENTER_APPROVED_GIT:草稿/failed-unreviewed.md",reasons)

    def test_title_scan_retry_recomputes_verdict_and_rejects_other_ranges(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo, _, _ = self.make_repo(root)
            marker = prepare_workspace(source_repo=repo, runner_root=root / "runner", project_id="BOOK-1")
            workspace = Path(marker["workspace"])
            self.write_batch(workspace, marker)
            project = workspace / marker["project_path"]
            paths = sorted((project / "草稿").glob("CH*.md"))
            scan_path = project / "audits/TITLE_DIRECTORY_RHYTHM_CH031_CH035.json"
            with patch("scripts.novel_automation.server_batch_intake.scan_ai_texture",
                       return_value={"result": "PASS", "hard_findings": []}):
                _, _, first_reasons = _machine_check(
                    project_root=project, draft_paths=paths, approved_until=30)
                self.assertTrue(any(x.startswith("TITLE_DIRECTORY_STRUCTURE_CONCENTRATION")
                                    for x in first_reasons), first_reasons)
                scan_path.write_text(json.dumps({"blocking_reasons": []}))
                _, _, _, package_reasons = validate_package(workspace=workspace, marker=marker)
                self.assertEqual(package_reasons, [])
                _, _, retry_reasons = _machine_check(
                    project_root=project, draft_paths=paths, approved_until=30)
                self.assertEqual(retry_reasons, first_reasons)
                self.assertEqual(json.loads(scan_path.read_text())["blocking_reasons"], first_reasons)
            other = project / "audits/TITLE_DIRECTORY_RHYTHM_CH001_CH005.json"
            other.write_text("{}")
            _, _, _, reasons = validate_package(workspace=workspace, marker=marker)
            self.assertIn("AUTHOR_MAY_NOT_PREWRITE_SERVER_AUTHORITY:audits/" + other.name, reasons)

    def test_native_derived_index_binds_blobs_and_rejects_tampered_prose(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo, project, _ = self.make_repo(root, approved=0)
            state = {"project_id": "BOOK-1", "execution_owner": "antigravity", "formal_until": 5}
            for number in range(1, 6):
                chapter = f"CH{number:03d}"
                prose = project / "正文" / f"{chapter}_测试.md"
                prose.write_text("# 测试\n\n" + "正文" * 1300)
                bundle = project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
                bundle.parent.mkdir(parents=True)
                bundle.write_text(json.dumps({
                    "result": "PASS", "formal_ref": prose.relative_to(project).as_posix(),
                    "formal_utf8_sha256": hashlib.sha256(prose.read_bytes()).hexdigest(),
                }))
            with patch("scripts.novel_automation.agy_batch_evidence.validate_formal_batches", return_value=[]), \
                 patch("scripts.novel_automation.agy_calibration_archive.archive_runtime_calibration"), \
                 patch("scripts.novel_automation.server_batch_intake.subprocess.run",
                       return_value=Mock(returncode=0, stdout="", stderr="")) as numeric:
                _refresh_native_derived_authorities(
                    source_repo=repo, workspace=repo, project_root=project, state=state)
                index_path = project / "工程元数据/EVIDENCE_INDEX.json"
                index_bytes = index_path.read_bytes()
                index = json.loads(index_bytes)
                continuity = json.loads((project / "工程元数据/CONTINUITY_STATE.json").read_text())
                self.assertEqual(index["formal_until"], 5)
                self.assertEqual(len(index["chapters"]), 5)
                self.assertEqual(continuity["formal_until"], 5)
                self.assertEqual(continuity["continuity_inputs"]["evidence_index_sha256"],
                                 hashlib.sha256(index_bytes).hexdigest())
                self.assertIn("--write-manifest", numeric.call_args.args[0])
                first = project / index["chapters"][0]["formal_path"]
                first.write_text(first.read_text() + "未审核变更")
                with self.assertRaisesRegex(BatchIntakeError, "NATIVE_INDEX_FORMAL_BUNDLE_MISMATCH"):
                    _refresh_native_derived_authorities(
                        source_repo=repo, workspace=repo, project_root=project, state=state)
                self.assertEqual(index_path.read_bytes(), index_bytes)

    def test_native_derived_authorities_cannot_turn_failed_review_into_pass(self):
        with tempfile.TemporaryDirectory() as td:
            project = Path(td)
            with patch("scripts.novel_automation.agy_batch_evidence.validate_formal_batches",
                       return_value=["INDEPENDENT_REVIEW_NOT_PASS"]), \
                 patch("scripts.novel_automation.server_batch_intake.subprocess.run") as numeric:
                with self.assertRaisesRegex(BatchIntakeError, "NATIVE_DERIVED_AUTHORITIES_EVIDENCE_INVALID"):
                    _refresh_native_derived_authorities(
                        source_repo=project, workspace=project, project_root=project,
                        state={"execution_owner": "antigravity", "formal_until": 5})
                numeric.assert_not_called()
                self.assertFalse((project / "工程元数据/EVIDENCE_INDEX.json").exists())

    def test_chinese_hanzi_minimum_is_independent_of_upstream_character_minimum(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker)
            project=workspace/marker["project_path"]
            package=json.loads((project/"工程元数据/AGY_BATCH_PACKAGE.json").read_text())
            row=package["chapters"][0]
            (project/row["draft_ref"]).write_text("# "+row["title"]+"\n\n"+"汉"*2499+"!"*1000,encoding="utf-8")
            _,_,_,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertIn("DRAFT_CHINESE_HANZI_BELOW_2500:CH031:2499",reasons)
            self.assertFalse(any(reason.startswith("DRAFT_BODY_BELOW_2000_MINIMUM:CH031") for reason in reasons))

    def test_validate_package_rejects_less_than_five(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker,count=4)
            _,_,_,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertIn("AGY_BATCH_PACKAGE_MUST_HAVE_EXACTLY_FIVE_CHAPTERS",reasons)

    def test_validate_package_requires_each_author_self_check_pass(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker)
            package_path=workspace/marker["project_path"]/"工程元数据/AGY_BATCH_PACKAGE.json"
            package=json.loads(package_path.read_text(encoding="utf-8"))
            package["chapters"][2]["author_self_check"]["result"]="FAIL"
            package_path.write_text(json.dumps(package,ensure_ascii=False,indent=2),encoding="utf-8")
            _,_,_,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertIn("AUTHOR_SELF_CHECK_PASS_REQUIRED:CH033",reasons)

    def test_web_may_not_modify_formal_authority_before_review(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker)
            project=workspace/marker["project_path"]
            (project/"正文/CH001_旧正文.md").write_text("# 第1章\n\n被网页提前写入。\n",encoding="utf-8")
            _,_,_,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertTrue(any(x.startswith("AUTHOR_MAY_NOT_PREWRITE_SERVER_AUTHORITY:正文/") for x in reasons))

    def test_review_blocks_when_origin_main_moves_after_prepare(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,project,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            (project/"outside.txt").write_text("advance",encoding="utf-8")
            git(repo,"add","-A"); git(repo,"commit","-m","advance"); git(repo,"push","origin","main")
            result=review_and_publish(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            self.assertEqual(result["status"],"BLOCKED")
            self.assertIn("BASE_MAIN_MOVED_REPREPARE_BATCH",result["machine_check"]["reasons"])

    def test_pass_review_waits_for_human_approval_without_git_push(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,base=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker)
            def state_after(project_root, state, number):
                out=dict(state)
                out.update({"formal_until":number,"draft_until":number,"server_approved_until":number,
                            "next_chapter":f"CH{number+1:03d}"})
                return out
            evidence={"ref":"audits/ISOLATED_AGY_REVIEW_CH031_CH035.json",
                      "sha256":"a"*64,"result":"PASS","executor":"agy-test"}
            def machine_check(project_root, draft_paths, approved_until):
                chapters=_load_chapters(draft_paths)
                return {"result":"PASS"},chapters,[]
            with patch("scripts.novel_automation.server_batch_intake._machine_check",side_effect=machine_check),                  patch("scripts.novel_automation.server_batch_intake.collect_project_requirements",return_value={}),                  patch("scripts.novel_automation.server_batch_intake.run_resilient_isolated_review",return_value=([],evidence)),                  patch("scripts.novel_automation.server_batch_intake._state_after_chapter",side_effect=state_after):
                result=review_and_publish(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            self.assertEqual(result["status"],"PASS_AWAITING_HUMAN_APPROVAL",msg=json.dumps(result,ensure_ascii=False,indent=2))
            self.assertFalse(result["origin_main_verified"])
            self.assertIsNone(result["approved_commit"])
            self.assertEqual(len(result["chapter_results"]),5)
            self.assertTrue(all(row["result"]=="PASS" for row in result["chapter_results"]))
            self.assertEqual(
                [row["chapter"] for row in result["chapter_results"]],
                ["CH031","CH032","CH033","CH034","CH035"],
            )
            remote=git(repo,"rev-parse","origin/main")
            self.assertEqual(remote,base)
            names=git(repo,"ls-tree","-r","--name-only",remote,"--","novels/测试书/正文").splitlines()
            self.assertFalse(any(Path(name).name.startswith("CH031_") for name in names))
            pending_state=json.loads((workspace/"novels/测试书/工程元数据/PROJECT_STATE.json").read_text(encoding="utf-8"))
            self.assertEqual(pending_state["server_approved_until"],35)
            self.assertEqual(pending_state["human_batch_gate"]["status"],"AWAITING_HUMAN_APPROVAL")
            self.assertFalse(pending_state["human_batch_gate"]["full_text_required"])
            self.assertTrue(pending_state["human_batch_gate"]["actual_char_count_required_per_chapter"])
            self.assertFalse(result["continuation_allowed"])
            with self.assertRaises(BatchIntakeError) as ctx:
                prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            self.assertIn("HUMAN_BATCH_APPROVAL_REQUIRED",str(ctx.exception))

    def test_explicit_human_approval_unblocks_next_prepare(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,_=self.make_repo(root)
            marker0=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker0["workspace"]); self.write_batch(workspace,marker0)

            def state_after(project_root, state, number):
                out=dict(state)
                out.update({"formal_until":number,"draft_until":number,
                            "server_approved_until":number,"next_chapter":f"CH{number+1:03d}"})
                return out
            evidence={"ref":"audits/ISOLATED_AGY_REVIEW_CH031_CH035.json",
                      "sha256":"a"*64,"result":"PASS","executor":"agy-test"}
            def machine_check(project_root, draft_paths, approved_until):
                chapters=_load_chapters(draft_paths)
                return {"result":"PASS"},chapters,[]

            with patch("scripts.novel_automation.server_batch_intake._machine_check",side_effect=machine_check),                  patch("scripts.novel_automation.server_batch_intake.collect_project_requirements",return_value={}),                  patch("scripts.novel_automation.server_batch_intake.run_resilient_isolated_review",return_value=([],evidence)),                  patch("scripts.novel_automation.server_batch_intake._state_after_chapter",side_effect=state_after):
                result=review_and_publish(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")

            project_root=workspace/"novels/测试书"
            chapter_rows=[]
            for ch in ["CH031","CH032","CH033","CH034","CH035"]:
                prose=next((project_root/"正文").glob(f"{ch}_*.md"))
                lines=prose.read_text(encoding="utf-8").splitlines()
                actual=len("".join("".join(lines[1:]).split()))
                chapter_rows.append({
                    "chapter":ch,
                    "title":prose.stem.split("_",1)[1],
                    "summary":f"{ch}推进了一个独立事件，人物采取行动并产生明确结果，同时给下一章留下连续推动。",
                    "actual_char_count":actual,
                })
            request={
                "schema_version":"1.0","workflow_version":"4.2.0","project_id":"BOOK-1",
                "batch_range":"CH031_CH035",
                "displayed_chapter_sha256":result["chapter_sha256"],
                "briefing":{
                    "previous_story_summary":"此前主线已经建立主要人物关系、核心目标和当前未解决冲突，为本批事件推进提供清晰前提。",
                    "previous_story_summary_scope":"ALL_PRIOR_FORMAL_CHAPTERS",
                    "previous_story_summary_through_chapter":"CH030",
                    "current_five_chapters":chapter_rows,
                    "next_five_plan":"后五章将承接当前结果，引入新的外部压力并推进主线，安排至少一次实质兑现，同时避免重复同一解决结构。"},
                "user_confirmation":{
                    "result":"APPROVED","explicit":True,
                    "review_package_displayed_before_confirmation":True,
                    "confirmation_text":"用户明确确认已看过前情、五章逐章简介与实际字数、后续规划，同意提交并继续。",
                    "confirmed_at":"2026-09-25T10:00:00+08:00"}}
            request_path=_human_approval_request_path(root/"runner","BOOK-1")
            request_path.parent.mkdir(parents=True,exist_ok=True)
            request_path.write_text(json.dumps(request,ensure_ascii=False,indent=2),encoding="utf-8")

            remote_before=git(repo,"rev-parse","origin/main")
            self.assertEqual(remote_before,marker0["base_main_commit"])
            approval=approve_human_gate(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            self.assertEqual(approval["status"],"HUMAN_APPROVED_AND_PUSHED")
            self.assertTrue(approval["continuation_allowed"])
            self.assertTrue(approval["origin_main_verified"])
            remote_after=git(repo,"rev-parse","origin/main")
            self.assertEqual(remote_after,approval["approved_batch_commit"])
            self.assertNotEqual(remote_after,remote_before)
            names=git(repo,"ls-tree","-r","--name-only",remote_after,"--","novels/测试书/正文").splitlines()
            for ch in ["CH031","CH032","CH033","CH034","CH035"]:
                self.assertTrue(any(Path(name).name.startswith(ch+"_") for name in names))
            next_marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            self.assertEqual(next_marker["expected_chapters"],["CH036","CH037","CH038","CH039","CH040"])

    def test_validate_package_blocks_candidate_below_2000_body_chars(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker)
            project=workspace/marker["project_path"]
            short=next((project/"草稿").glob("CH031_*.md"))
            title=short.stem.split("_",1)[1]
            short.write_text("# CH031｜"+title+"\n\n"+"甲"*1581+"\n",encoding="utf-8")
            _,_,_,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertIn("DRAFT_BODY_BELOW_2000_MINIMUM:CH031:1581",reasons)


    def test_validate_package_allows_exactly_2000_body_chars_to_reach_quality_gates(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker)
            project=workspace/marker["project_path"]
            exact=next((project/"草稿").glob("CH031_*.md"))
            title=exact.stem.split("_",1)[1]
            exact.write_text("# CH031｜"+title+"\n\n"+"甲"*2000+"\n",encoding="utf-8")
            _,_,_,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertFalse(
                any(code.startswith("DRAFT_BODY_BELOW_2000_MINIMUM:CH031") for code in reasons),
                reasons,
            )


    def test_human_briefing_requires_cumulative_previous_story_scope(self):
        with tempfile.TemporaryDirectory() as td:
            project=Path(td)
            formal=project/"正文"
            formal.mkdir(parents=True)
            rows=[]
            for number in range(31,36):
                chapter=f"CH{number:03d}"
                prose=formal/f"{chapter}_测试.md"
                prose.write_text(f"# {chapter} 测试\n\n这一章有明确事件推进和人物变化。\n",encoding="utf-8")
                rows.append({
                    "chapter":chapter,
                    "title":f"{chapter} 测试",
                    "summary":"这一章发生明确事件并推动人物状态变化，同时留下后续推进。",
                    "actual_char_count":len("这一章有明确事件推进和人物变化。"),
                })
            briefing={
                "previous_story_summary":"这里只错误地总结了上一批五章，没有声明累计覆盖范围。",
                "current_five_chapters":rows,
                "next_five_plan":"后续继续推进主线，并安排新的冲突、选择和阶段兑现。",
            }
            with self.assertRaises(BatchIntakeError) as ctx:
                _validate_human_review_briefing(
                    briefing=briefing,project_root=project,batch_range="CH031_CH035",
                )
            self.assertIn("HUMAN_APPROVAL_PREVIOUS_SUMMARY_SCOPE_INVALID",str(ctx.exception))


    def test_human_briefing_rejects_wrong_cumulative_through_chapter(self):
        with tempfile.TemporaryDirectory() as td:
            project=Path(td)
            formal=project/"正文"
            formal.mkdir(parents=True)
            rows=[]
            for number in range(31,36):
                chapter=f"CH{number:03d}"
                prose=formal/f"{chapter}_测试.md"
                prose.write_text(f"# {chapter} 测试\n\n这一章有明确事件推进和人物变化。\n",encoding="utf-8")
                rows.append({
                    "chapter":chapter,
                    "title":f"{chapter} 测试",
                    "summary":"这一章发生明确事件并推动人物状态变化，同时留下后续推进。",
                    "actual_char_count":len("这一章有明确事件推进和人物变化。"),
                })
            briefing={
                "previous_story_summary":"累计前情自称覆盖全部历史，但覆盖终点故意写错。",
                "previous_story_summary_scope":"ALL_PRIOR_FORMAL_CHAPTERS",
                "previous_story_summary_through_chapter":"CH025",
                "current_five_chapters":rows,
                "next_five_plan":"后续继续推进主线，并安排新的冲突、选择和阶段兑现。",
            }
            with self.assertRaises(BatchIntakeError) as ctx:
                _validate_human_review_briefing(
                    briefing=briefing,project_root=project,batch_range="CH031_CH035",
                )
            self.assertIn("HUMAN_APPROVAL_PREVIOUS_SUMMARY_COVERAGE_INVALID",str(ctx.exception))


    def test_delegated_confirmation_requires_exact_owner_authority(self):
        from scripts.novel_automation.server_batch_intake import _validate_confirmation_actor
        with tempfile.TemporaryDirectory() as td:
            project=Path(td)
            confirmation={"actor":"CODEX_OWNER_DELEGATE"}
            with self.assertRaisesRegex(BatchIntakeError,"AUTHORITY_REF_INVALID"):
                _validate_confirmation_actor(confirmation,project)
            canonical=Path(__file__).resolve().parents[2]/"migration/OWNER_OPERATOR_DELEGATION.json"
            authority=project/"工程元数据/OWNER_OPERATOR_DELEGATION.json"
            authority.parent.mkdir()
            authority.write_bytes(canonical.read_bytes())
            confirmation.update(delegation_authority_ref=authority.relative_to(project).as_posix(),
                                delegation_authority_sha256=hashlib.sha256(authority.read_bytes()).hexdigest())
            _validate_confirmation_actor(confirmation,project)
            authority.write_text("{}")
            with self.assertRaisesRegex(BatchIntakeError,"AUTHORITY_BINDING_INVALID"):
                _validate_confirmation_actor(confirmation,project)

    def test_confirmation_rejects_undeclared_actor(self):
        from scripts.novel_automation.server_batch_intake import _validate_confirmation_actor
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(BatchIntakeError,"ACTOR_INVALID"):
                _validate_confirmation_actor({"actor":"AGY_AUTHOR"},Path(td))


if __name__=="__main__":
    unittest.main()
