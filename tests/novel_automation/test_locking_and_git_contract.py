from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.git_backend import GitBackendError, assert_safe_branch_name
from scripts.novel_automation.locking import LockBusyError, exclusive_lock, safe_project_lock_name
from scripts.novel_automation.server_git_backend import SubprocessGitBackend


class GitContractTests(unittest.TestCase):
    def test_main_is_never_a_production_branch(self) -> None:
        with self.assertRaises(GitBackendError):
            assert_safe_branch_name("main")

    def test_valid_production_branch(self) -> None:
        assert_safe_branch_name("novel/example-book")

    def test_invalid_production_branch_names_are_rejected(self) -> None:
        for branch in ("refs/heads/novel/book", "../novel/book", "novel/book:", "novel/book lock"):
            with self.subTest(branch=branch):
                with self.assertRaises(GitBackendError):
                    assert_safe_branch_name(branch)

    def test_server_git_commands_disable_path_quoting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            backend = SubprocessGitBackend(source_repo=root, runner_root=root / "runner")
            completed = subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")
            with patch("scripts.novel_automation.server_git_backend.subprocess.run", return_value=completed) as run:
                backend._git("ls-tree", "-r", "--name-only", "origin/novel/example")
            command = run.call_args.args[0]
            self.assertEqual(command[:3], ["git", "-c", "core.quotePath=false"])


class LockingTests(unittest.TestCase):
    def test_second_nonblocking_lock_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dispatcher.lock"
            with exclusive_lock(path):
                with self.assertRaises(LockBusyError):
                    with exclusive_lock(path):
                        pass

    def test_project_id_is_sanitized_for_lock_path(self) -> None:
        self.assertEqual(safe_project_lock_name("book/a:b"), "book_a_b.lock")


if __name__ == "__main__":
    unittest.main()
