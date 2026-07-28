from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.git_backend import GitBackendError, assert_safe_branch_name
from scripts.novel_automation.locking import LockBusyError, exclusive_lock, safe_project_lock_name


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
