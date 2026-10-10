from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_quality_runtime.validate_release_record import validate_release_record
from scripts.novel_automation.server_batch_intake import (
    BatchIntakeError, prepare_workspace, validate_package,
)
from tests.novel_automation.test_server_batch_intake import ServerBatchIntakeTests, git


class Workflow421Tests(unittest.TestCase):
    def test_release_record_required(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "VERSION.json").write_text(json.dumps({
                "canonical_workflow_version": "4.2.1",
                "release_record_ref": "workflow/releases/4.2.1/CHANGELOG.md",
            }), encoding="utf-8")
            self.assertEqual(validate_release_record(root)["result"], "BLOCKED")
            record = root / "workflow/releases/4.2.1/CHANGELOG.md"
            record.parent.mkdir(parents=True)
            record.write_text("# 小说生产流程 4.2.1\\n4.2.0", encoding="utf-8")
            self.assertEqual(validate_release_record(root)["result"], "BLOCKED")
        root = Path(__file__).resolve().parents[2]
        self.assertEqual(validate_release_record(root)["result"], "PASS")

    def test_new_quality_version_and_contract_are_mandatory(self):
        helper = ServerBatchIntakeTests()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);repo,_,_=helper.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            self.assertEqual(marker["quality_version"],"4.2.1")
            workspace=Path(marker["workspace"]);helper.write_batch(workspace,marker)
            project=workspace/marker["project_path"]
            package_path=project/"工程元数据/AGY_BATCH_PACKAGE.json"
            package=json.loads(package_path.read_text())
            package.pop("quality_version")
            package_path.write_text(json.dumps(package,ensure_ascii=False),encoding="utf-8")
            *_,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertIn("WEB_BATCH_421_QUALITY_VERSION_REQUIRED",reasons)
            package["quality_version"]="4.2.1"
            package["chapters"][0].pop("reader_contract")
            package_path.write_text(json.dumps(package,ensure_ascii=False),encoding="utf-8")
            *_,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertIn("READER_CONTRACT_421_REQUIRED:CH031",reasons)

    def test_repeated_contract_claims_fail(self):
        helper=ServerBatchIntakeTests()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);repo,_,_=helper.make_repo(root)
            marker=prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")
            workspace=Path(marker["workspace"]);helper.write_batch(workspace,marker)
            package_path=workspace/marker["project_path"]/"工程元数据/AGY_BATCH_PACKAGE.json"
            package=json.loads(package_path.read_text())
            for row in package["chapters"][:3]:
                row["reader_contract"]["material_event"]="相同的打靶训练反复举行，毫无差别的过程。"
            package_path.write_text(json.dumps(package,ensure_ascii=False),encoding="utf-8")
            *_,reasons=validate_package(workspace=workspace,marker=marker)
            self.assertIn("READER_CONTRACT_REPEATED_CLAIM:material_event",reasons)

    def test_user_paused_production_does_not_prepare(self):
        helper=ServerBatchIntakeTests()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);repo,project,_=helper.make_repo(root)
            path=project/"工程元数据/PROJECT_STATE.json"
            state=json.loads(path.read_text())
            state["production_pause"]={"status":"PAUSED_BY_USER"}
            path.write_text(json.dumps(state),encoding="utf-8")
            git(repo,"add","-A");git(repo,"commit","-m","pause");git(repo,"push","origin","main")
            with self.assertRaisesRegex(BatchIntakeError,"PRODUCTION_PAUSED_BY_USER_EXPLICIT_RESUME_REQUIRED"):
                prepare_workspace(source_repo=repo,runner_root=root/"runner",project_id="BOOK-1")


if __name__ == "__main__":
    unittest.main()
