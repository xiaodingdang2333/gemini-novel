from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.sync_novel_title import sync_novel_title


class SyncNovelTitleTests(unittest.TestCase):
    def test_sync_novel_title_renames_dir_branch_and_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-b", "main"], cwd=str(root), check=True, stdout=subprocess.DEVNULL)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=str(root), check=True)
            subprocess.run(["git", "config", "user.email", "test@test.com"], cwd=str(root), check=True)

            # Create mock structure
            old_novel_dir = root / "novels/新书立项_20261003"
            (old_novel_dir / "工程元数据").mkdir(parents=True)
            (root / "workflow").mkdir(parents=True)

            (old_novel_dir / "00_PROJECT.json").write_text(json.dumps({
                "project_id": "TEST-01",
                "title": "新书立项_20261003",
                "title_status": "PROVISIONAL"
            }))
            (old_novel_dir / "00_作品总控.md").write_text("# 新书立项\n\n作品总控")
            (old_novel_dir / "工程元数据/PROJECT_LAYOUT.json").write_text(json.dumps({
                "project_root": "novels/新书立项_20261003"
            }))
            (old_novel_dir / "工程元数据/PROJECT_STATE.json").write_text(json.dumps({
                "project_id": "TEST-01",
                "title": "新书立项_20261003",
                "branch": None
            }))
            (old_novel_dir / "工程元数据/PROJECT_BOOTSTRAP_RECEIPT.json").write_text(json.dumps({
                "project_id": "TEST-01",
                "project_path": "novels/新书立项_20261003"
            }))

            (root / "CURRENT.json").write_text(json.dumps({
                "system": {
                    "active_project_id": "TEST-01",
                    "active_project_path": "novels/新书立项_20261003"
                },
                "current_task": {
                    "project_id": "TEST-01",
                    "project_path": "novels/新书立项_20261003",
                    "selected_title": "新书立项_20261003"
                }
            }))

            (root / "workflow/PROJECT_REGISTRY.json").write_text(json.dumps({
                "projects": [
                    {
                        "project_id": "TEST-01",
                        "title": "新书立项_20261003",
                        "project_path": "novels/新书立项_20261003",
                        "project_status": "ACTIVE_PLANNING"
                    }
                ]
            }))

            subprocess.run(["git", "add", "."], cwd=str(root), check=True)
            subprocess.run(["git", "commit", "-m", "init"], cwd=str(root), check=True, stdout=subprocess.DEVNULL)

            # Run sync
            result = sync_novel_title(root=root, title="弃婚后我带飞全京城女眷", project_id="TEST-01")

            self.assertEqual(result["title"], "弃婚后我带飞全京城女眷")
            self.assertEqual(result["project_path"], "novels/弃婚后我带飞全京城女眷")
            self.assertEqual(result["production_branch"], "novel/弃婚后我带飞全京城女眷")

            # Verify files on disk
            new_novel_dir = root / "novels/弃婚后我带飞全京城女眷"
            self.assertTrue(new_novel_dir.is_dir())
            self.assertFalse(old_novel_dir.exists())

            current = json.loads((root / "CURRENT.json").read_text())
            self.assertEqual(current["system"]["active_project_path"], "novels/弃婚后我带飞全京城女眷")
            self.assertEqual(current["current_task"]["selected_title"], "弃婚后我带飞全京城女眷")

            registry = json.loads((root / "workflow/PROJECT_REGISTRY.json").read_text())
            self.assertEqual(registry["projects"][0]["title"], "弃婚后我带飞全京城女眷")
            self.assertEqual(registry["projects"][0]["project_path"], "novels/弃婚后我带飞全京城女眷")
            self.assertEqual(registry["projects"][0]["production_branch"], "novel/弃婚后我带飞全京城女眷")

            # Verify git branch created
            branches = subprocess.run(["git", "branch"], cwd=str(root), capture_output=True, text=True, check=True).stdout
            self.assertIn("novel/弃婚后我带飞全京城女眷", branches)


if __name__ == "__main__":
    unittest.main()
