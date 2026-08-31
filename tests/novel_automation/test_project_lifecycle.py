from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.project_identity import ProjectIdentityError
from scripts.novel_automation.project_lifecycle import activate, archive


class ProjectLifecycleTransactionTests(unittest.TestCase):
    def _git(self, root: Path, *args: str) -> str:
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

    def _fixture(self, root: Path) -> tuple[Path, str, str]:
        remote, repo = root / "remote.git", root / "repo"
        subprocess.check_call(["git", "init", "--bare", "-q", str(remote)])
        subprocess.check_call(["git", "clone", "-q", str(remote), str(repo)])
        self._git(repo, "config", "user.email", "test@example.com"); self._git(repo, "config", "user.name", "test")
        self._git(repo, "checkout", "-b", "main")
        project_path, branch = "novels/Book", "novel/Book"
        registry = {"projects": [{"project_id": "book-1", "project_path": project_path, "title": "Temp",
            "title_status": "PROVISIONAL_NOT_PUBLICATION_TITLE", "project_status": "PROVISIONAL_RESEARCH",
            "production_branch": None, "branch_role": "PROVISIONAL_NON_PRODUCTION"}]}
        (repo / "workflow").mkdir(); (repo / "workflow/PROJECT_REGISTRY.json").write_text(json.dumps(registry))
        self._git(repo, "add", "."); self._git(repo, "commit", "-m", "provisional"); self._git(repo, "push", "-u", "origin", "main")
        self._git(repo, "checkout", "-b", branch)
        meta = repo / project_path / "工程元数据"; meta.mkdir(parents=True)
        identity = {"project_id": "book-1", "project_path": project_path, "title": "Book",
            "project_status": "ACTIVE_PRODUCTION", "branch_role": "PRODUCTION", "production_branch": branch}
        (meta / "AUTOMATION_MANIFEST.json").write_text(json.dumps(identity))
        (meta / "PROJECT_STATE.json").write_text(json.dumps({**identity, "branch": branch, "phase": "P7_CHAPTER_PRODUCTION"}))
        (meta / "PUBLICATION_PACKAGE.json").write_text("{}")
        (meta / "MASTER_PLAN_LOCK.json").write_text("{}")
        self._git(repo, "add", "."); self._git(repo, "commit", "-m", "production artifacts"); self._git(repo, "push", "-u", "origin", branch)
        self._git(repo, "checkout", "main")
        return repo, branch, self._git(repo, "rev-parse", "origin/main")

    def test_recoverable_activation_retry_and_archive_keep_immutable_receipts(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo, branch, base_sha = self._fixture(Path(td))
            with patch("scripts.novel_automation.project_lifecycle._sync_branch", side_effect=ProjectIdentityError("SYNC_RACE")):
                with self.assertRaisesRegex(ProjectIdentityError, "RECOVERABLE_SYNC_REQUIRED:book-1:novel/Book"):
                    activate(root=repo, project_id="book-1", production_branch=branch, reason="owner activation",
                             expected_main_sha=base_sha, push=True)
            activation_sha = self._git(repo, "rev-parse", "origin/main")
            self.assertEqual(activate(root=repo, project_id="book-1", production_branch=branch,
                                      reason="owner activation", expected_main_sha=base_sha, push=True), "ALREADY_ACTIVE")
            activation_receipts = list((repo / "workflow/project_lifecycle_receipts/book-1").glob("ACTIVATE_*.json"))
            self.assertEqual(len(activation_receipts), 1)
            activation_payload = json.loads(activation_receipts[0].read_text())
            archive(root=repo, project_id="book-1", reason="owner archive",
                    expected_main_sha=activation_sha, push=True)
            receipts = list((repo / "workflow/project_lifecycle_receipts/book-1").glob("*.json"))
            self.assertEqual(len(receipts), 2)
            self.assertEqual(json.loads(activation_receipts[0].read_text()), activation_payload)
            self.assertEqual(len(list((repo / "workflow/project_lifecycle_receipts/book-1").glob("ARCHIVE_*.json"))), 1)

    def test_remote_novel_advance_during_sync_is_not_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); repo, branch, base_sha = self._fixture(root)
            original_run = __import__("scripts.novel_automation.project_lifecycle", fromlist=["_run"])._run
            raced_sha: list[str] = []

            def racing_run(command_root: Path, *args: str, **kwargs):
                if args[:2] == ("push", "origin") and args[-1] == f"HEAD:{branch}" and not raced_sha:
                    racer = root / "racer"
                    subprocess.check_call(["git", "clone", "-q", str(root / "remote.git"), str(racer)])
                    self._git(racer, "config", "user.email", "racer@example.com")
                    self._git(racer, "config", "user.name", "racer")
                    self._git(racer, "checkout", branch)
                    (racer / "race.txt").write_text("remote advanced\n")
                    self._git(racer, "add", "race.txt"); self._git(racer, "commit", "-m", "remote race")
                    self._git(racer, "push", "origin", branch)
                    raced_sha.append(self._git(racer, "rev-parse", "HEAD"))
                return original_run(command_root, *args, **kwargs)

            with patch("scripts.novel_automation.project_lifecycle._run", side_effect=racing_run):
                with self.assertRaisesRegex(ProjectIdentityError, "RECOVERABLE_SYNC_REQUIRED:book-1:novel/Book"):
                    activate(root=repo, project_id="book-1", production_branch=branch, reason="owner activation",
                             expected_main_sha=base_sha, push=True)
            self.assertEqual(len(raced_sha), 1)
            self._git(repo, "fetch", "origin")
            self.assertEqual(self._git(repo, "rev-parse", f"origin/{branch}"), raced_sha[0])


if __name__ == "__main__":
    unittest.main()
