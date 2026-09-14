from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.git_backend import GitBackendError
from scripts.novel_automation.server_git_backend import SubprocessGitBackend


def git(repo: Path, *args: str) -> str:
    cp = subprocess.run(
        ["git", *args], cwd=repo, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
    )
    return cp.stdout.strip()


class ServerGitBackendWorkspaceQuotaTests(unittest.TestCase):
    def make_repo(self, root: Path) -> Path:
        repo = root / "source"
        repo.mkdir()
        git(repo, "init", "-q")
        git(repo, "config", "user.name", "test")
        git(repo, "config", "user.email", "test@example.invalid")
        (repo / "tracked.txt").write_text("base\n", encoding="utf-8")
        git(repo, "add", "tracked.txt")
        git(repo, "commit", "-qm", "base")
        return repo

    def add_worktree(self, repo: Path, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        git(repo, "worktree", "add", "--detach", str(path), "HEAD")

    def test_clean_duplicate_worktree_is_removed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="workspace-quota-") as td:
            root = Path(td)
            repo = self.make_repo(root)
            runner = root / "runner"
            expected = runner / "worktrees" / "expected"
            duplicate = runner / "worktrees" / "duplicate"
            self.add_worktree(repo, expected)
            self.add_worktree(repo, duplicate)

            backend = SubprocessGitBackend(source_repo=repo, runner_root=runner)
            backend._reconcile_worktree_quota(expected_worktree=expected)

            self.assertTrue(expected.exists())
            self.assertFalse(duplicate.exists())
            self.assertEqual(backend._registered_runner_worktrees(), [expected.resolve()])

    def test_dirty_duplicate_worktree_is_preserved_and_blocks(self) -> None:
        with tempfile.TemporaryDirectory(prefix="workspace-quota-dirty-") as td:
            root = Path(td)
            repo = self.make_repo(root)
            runner = root / "runner"
            expected = runner / "worktrees" / "expected"
            duplicate = runner / "worktrees" / "duplicate"
            self.add_worktree(repo, expected)
            self.add_worktree(repo, duplicate)
            (duplicate / "tracked.txt").write_text("dirty\n", encoding="utf-8")

            backend = SubprocessGitBackend(source_repo=repo, runner_root=runner)
            with self.assertRaisesRegex(GitBackendError, "WORKTREE_QUOTA_DIRTY_PRESERVED"):
                backend._reconcile_worktree_quota(expected_worktree=expected)

            self.assertTrue(duplicate.exists())
            self.assertIn("M tracked.txt", git(duplicate, "status", "--short"))

    def test_new_worktree_disk_guard_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="workspace-quota-disk-") as td:
            root = Path(td)
            repo = self.make_repo(root)
            runner = root / "runner"
            with patch.dict(os.environ, {"NOVEL_MIN_FREE_GIB_FOR_WORKTREE": "999999"}, clear=False):
                backend = SubprocessGitBackend(source_repo=repo, runner_root=runner)
            with self.assertRaisesRegex(GitBackendError, "WORKTREE_DISK_GUARD"):
                backend._assert_new_worktree_capacity()

    def test_runner_size_quota_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="workspace-quota-size-") as td:
            root = Path(td)
            repo = self.make_repo(root)
            runner = root / "runner"
            runner.mkdir()
            (runner / "unexpected.bin").write_bytes(b"x")
            backend = SubprocessGitBackend(source_repo=repo, runner_root=runner)
            backend.max_runner_mib = 0
            with self.assertRaisesRegex(GitBackendError, "RUNNER_QUOTA_EXCEEDED"):
                backend._assert_new_worktree_capacity()


if __name__ == "__main__":
    unittest.main()
