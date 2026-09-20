from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.git_backend import BranchSnapshot, GitBackendError, assert_safe_branch_name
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

    def _worktree_fixture(self, root: Path) -> tuple[Path, SubprocessGitBackend]:
        remote = root / "remote.git"
        source = root / "source"
        subprocess.check_call(["git", "init", "--bare", "-q", str(remote)])
        subprocess.check_call(["git", "clone", "-q", str(remote), str(source)])

        def git(*args: str) -> str:
            return subprocess.check_output(["git", *args], cwd=source, text=True).strip()

        git("config", "user.email", "fixture@example.test")
        git("config", "user.name", "Fixture")
        (source / "base.txt").write_text("base\n", encoding="utf-8")
        git("add", "base.txt")
        git("commit", "-qm", "base")
        git("branch", "-M", "main")
        git("push", "-u", "origin", "main")
        git("checkout", "-qb", "novel/book")
        (source / "branch.txt").write_text("first history\n", encoding="utf-8")
        git("add", "branch.txt")
        git("commit", "-qm", "first production history")
        git("push", "-u", "origin", "novel/book")
        git("checkout", "-q", "main")
        return source, SubprocessGitBackend(source_repo=source, runner_root=root / "runner")

    @staticmethod
    def _rewrite_production_branch(source: Path, text: str) -> str:
        def git(*args: str) -> str:
            return subprocess.check_output(["git", *args], cwd=source, text=True).strip()

        git("checkout", "-qB", "novel/book", "main")
        (source / "branch.txt").write_text(text + "\n", encoding="utf-8")
        git("add", "branch.txt")
        git("commit", "-qm", "replacement production history")
        git("push", "--force", "origin", "novel/book")
        replacement = git("rev-parse", "HEAD")
        git("checkout", "-q", "main")
        return replacement

    def test_promoted_commit_must_be_reachable_from_origin_main(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, backend = self._worktree_fixture(root)

            def git(*args: str) -> str:
                return subprocess.check_output(["git", *args], cwd=source, text=True).strip()

            promoted = git("rev-parse", "origin/novel/book")
            with self.assertRaisesRegex(GitBackendError, "PROMOTED_COMMIT_NOT_ON_MAIN"):
                backend.assert_promoted_commit_on_main(commit=promoted, branch="novel/book")

            git("checkout", "-q", "novel/book")
            git("push", "origin", "HEAD:main")
            git("checkout", "-q", "main")
            self.assertEqual(
                backend.assert_promoted_commit_on_main(commit=promoted, branch="novel/book"),
                promoted,
            )

    def test_prepare_worktree_rebuilds_clean_diverged_cache(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, backend = self._worktree_fixture(root)
            first = backend.prepare_worktree(branch="novel/book", project_id="novel/book")
            old_head = first.commit
            replacement = self._rewrite_production_branch(source, "replacement history")
            self.assertNotEqual(old_head, replacement)

            refreshed = backend.prepare_worktree(branch="novel/book", project_id="novel/book")

            self.assertEqual(refreshed.commit, replacement)
            self.assertEqual(
                subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=refreshed.worktree, text=True).strip(),
                replacement,
            )

    def test_prepare_worktree_preserves_dirty_diverged_cache(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, backend = self._worktree_fixture(root)
            first = backend.prepare_worktree(branch="novel/book", project_id="novel/book")
            dirty_file = first.worktree / "local-only.txt"
            dirty_file.write_text("preserve me\n", encoding="utf-8")
            self._rewrite_production_branch(source, "replacement history")

            with self.assertRaisesRegex(GitBackendError, "CACHED_WORKTREE_DIVERGED_DIRTY"):
                backend.prepare_worktree(branch="novel/book", project_id="novel/book")

            self.assertTrue(dirty_file.is_file())
            self.assertEqual(dirty_file.read_text(encoding="utf-8"), "preserve me\n")

    def test_business_source_commit_skips_dispatcher_receipt_only_commit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args: str) -> str:
                return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

            git("init", "-q")
            git("config", "user.email", "fixture@example.test")
            git("config", "user.name", "Fixture")
            (root / "草稿.md").write_text("business", encoding="utf-8")
            git("add", "草稿.md")
            git("commit", "-qm", "business input")
            source = git("rev-parse", "HEAD")

            receipt = root / "novels" / "Fixture" / "audits" / "LAST_FAILURE.json"
            receipt.parent.mkdir(parents=True)
            receipt.write_text("{}", encoding="utf-8")
            git("add", "novels/Fixture/audits/LAST_FAILURE.json")
            git("commit", "-qm", "automation(book-1): validate and promote chapters")
            head = git("rev-parse", "HEAD")

            backend = SubprocessGitBackend(source_repo=root, runner_root=root / "runner")
            self.assertEqual(
                backend.business_source_commit(snapshot=BranchSnapshot("novel/book", head, root)),
                source,
            )

    def test_business_source_commit_does_not_skip_user_receipt_edit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args: str) -> str:
                return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

            git("init", "-q")
            git("config", "user.email", "fixture@example.test")
            git("config", "user.name", "Fixture")
            (root / "草稿.md").write_text("business", encoding="utf-8")
            git("add", "草稿.md")
            git("commit", "-qm", "business input")

            receipt = root / "novels" / "Fixture" / "audits" / "LAST_FAILURE.json"
            receipt.parent.mkdir(parents=True)
            receipt.write_text("{}", encoding="utf-8")
            git("add", "novels/Fixture/audits/LAST_FAILURE.json")
            git("commit", "-qm", "manual receipt edit")
            head = git("rev-parse", "HEAD")

            backend = SubprocessGitBackend(source_repo=root, runner_root=root / "runner")
            self.assertEqual(
                backend.business_source_commit(snapshot=BranchSnapshot("novel/book", head, root)),
                head,
            )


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
