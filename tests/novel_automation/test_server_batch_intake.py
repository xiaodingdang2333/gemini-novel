from __future__ import annotations
import json
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from scripts.novel_automation.quality_extension_common import ChapterInput, _load_chapters
from scripts.novel_automation.isolated_review import _review_profile
from scripts.novel_automation.server_batch_intake import (
    _expected_chapters, prepare_workspace, review_and_publish, validate_package,
)

def git(repo: Path, *args: str) -> str:
    cp=subprocess.run(["git","-C",str(repo),*args],text=True,capture_output=True,check=True)
    return cp.stdout.strip()

class ServerBatchIntakeTests(unittest.TestCase):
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
            body="# "+ch+"｜"+title+"\n\n"+(title+"带来不同的现场冲突，人物采取行动并让关系、风险和外部局势产生实质变化。")*20+"\n"
            (project/ref).write_text(body,encoding="utf-8")
            delta={k:[] for k in [
                "facts_added","debts_opened","debts_resolved","character_state_changes",
                "relationship_state_changes","knowledge_changes","tasks_opened","tasks_resolved",
                "foreshadowing_opened","foreshadowing_resolved","promises_opened",
                "promises_resolved","causal_links_added"]}
            delta["facts_added"]=[f"{ch}产生一个新事实"]
            rows.append({
                "chapter":ch,"draft_ref":ref,"title":title,
                "web_self_check":{"result":"PASS","completed_before_advance":True},
                "fact_delta":delta,
            })
        package={"schema_version":"1.0","workflow_version":"4.2.0","project_id":"BOOK-1",
                 "base_main_commit":marker["base_main_commit"],
                 "base_approved_until":marker["base_approved_until"],
                 "chapters":rows,"created_at":"2026-09-24T10:00:00Z"}
        (project/"工程元数据/WEB_BATCH_PACKAGE.json").write_text(
            json.dumps(package,ensure_ascii=False,indent=2),encoding="utf-8")

    def test_expected_range_is_exact_five(self):
        self.assertEqual(_expected_chapters(30),["CH031","CH032","CH033","CH034","CH035"])

    def test_current_five_chapter_batch_uses_five_chapter_isolated_profile(self):
        chapters=[ChapterInput(number=i, chapter=f"CH{i:03d}", path=Path(f"CH{i:03d}.md"), text="x", raw_sha256="a"*64) for i in range(31,36)]
        self.assertEqual(_review_profile(chapters, True), "FOUR_X_FIVE_CHAPTER")

    def test_validate_package_accepts_exact_five_direct_upload(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker)
            package,_,drafts,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertEqual(reasons,[])
            self.assertEqual(len(package["chapters"]),5); self.assertEqual(len(drafts),5)

    def test_validate_package_rejects_less_than_five(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker,count=4)
            _,_,_,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertIn("WEB_BATCH_PACKAGE_MUST_HAVE_EXACTLY_FIVE_CHAPTERS",reasons)

    def test_validate_package_requires_each_web_self_check_pass(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker)
            package_path=workspace/marker["project_path"]/"工程元数据/WEB_BATCH_PACKAGE.json"
            package=json.loads(package_path.read_text(encoding="utf-8"))
            package["chapters"][2]["web_self_check"]["result"]="FAIL"
            package_path.write_text(json.dumps(package,ensure_ascii=False,indent=2),encoding="utf-8")
            _,_,_,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertIn("WEB_SELF_CHECK_PASS_REQUIRED:CH033",reasons)

    def test_web_may_not_modify_formal_authority_before_review(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker)
            project=workspace/marker["project_path"]
            (project/"正文/CH001_旧正文.md").write_text("# 第1章\n\n被网页提前写入。\n",encoding="utf-8")
            _,_,_,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertTrue(any(x.startswith("WEB_MAY_NOT_PREWRITE_SERVER_AUTHORITY:正文/") for x in reasons))

    def test_review_blocks_when_origin_main_moves_after_prepare(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,project,_=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            (project/"outside.txt").write_text("advance",encoding="utf-8")
            git(repo,"add","-A"); git(repo,"commit","-m","advance"); git(repo,"push","origin","main")
            result=review_and_publish(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            self.assertEqual(result["status"],"BLOCKED")
            self.assertIn("BASE_MAIN_MOVED_REPREPARE_BATCH",result["machine_check"]["reasons"])

    def test_pass_review_commits_pushes_and_verifies_exact_formal_blobs(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); repo,_,base=self.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]); self.write_batch(workspace,marker)
            def state_after(project_root, state, number):
                out=dict(state)
                out.update({"formal_until":number,"draft_until":number,"server_approved_until":number,
                            "next_chapter":f"CH{number+1:03d}"})
                return out
            evidence={"ref":"audits/ISOLATED_CODEX_REVIEW_CH031_CH035.json",
                      "sha256":"a"*64,"result":"PASS","executor":"codex-test"}
            def machine_check(project_root, draft_paths, approved_until):
                chapters=_load_chapters(draft_paths)
                return {"result":"PASS"},chapters,[]
            with patch("scripts.novel_automation.server_batch_intake._machine_check",side_effect=machine_check),                  patch("scripts.novel_automation.server_batch_intake.collect_project_requirements",return_value={}),                  patch("scripts.novel_automation.server_batch_intake.run_resilient_isolated_review",return_value=([],evidence)),                  patch("scripts.novel_automation.server_batch_intake._state_after_chapter",side_effect=state_after):
                result=review_and_publish(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            self.assertEqual(result["status"],"PASS_AND_PUSHED",msg=json.dumps(result,ensure_ascii=False,indent=2))
            self.assertTrue(result["origin_main_verified"])
            self.assertEqual(len(result["chapter_results"]),5)
            self.assertTrue(all(row["result"]=="PASS" for row in result["chapter_results"]))
            self.assertEqual(
                [row["chapter"] for row in result["chapter_results"]],
                ["CH031","CH032","CH033","CH034","CH035"],
            )
            self.assertNotEqual(result["approved_commit"],base)
            remote=git(repo,"rev-parse","origin/main")
            self.assertEqual(remote,result["approved_commit"])
            for ch in ["CH031","CH032","CH033","CH034","CH035"]:
                names=git(repo,"ls-tree","-r","--name-only",remote,"--","novels/测试书/正文").splitlines()
                self.assertTrue(any(Path(name).name.startswith(ch+"_") for name in names))
                evidence_names=git(repo,"-c","core.quotePath=false","ls-tree","-r","--name-only",remote,"--",f"novels/测试书/evidence/{ch}").splitlines()
                self.assertTrue(any(Path(name).name=="SERVER_CHAPTER_REVIEW_RESULT.json" for name in evidence_names))
            state=json.loads((repo/"novels/测试书/工程元数据/PROJECT_STATE.json").read_text(encoding="utf-8"))
            self.assertEqual(state["server_approved_until"],35)
            self.assertEqual(state["codex_review_status"],"PASSED_CH031_CH035_NEXT_DUE_CH040")

if __name__=="__main__":
    unittest.main()
