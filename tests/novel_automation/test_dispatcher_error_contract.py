from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.git_backend import BranchSnapshot, GitBackendError
from scripts.novel_automation.novel_dispatcher import run_dispatch_cycle
from scripts.novel_automation.project_identity import expected_production_branch


class StaleBranchBackend:
    def fetch(self) -> None:
        return None

    def list_candidate_branches(self) -> list[str]:
        return ["novel/example"]

    def candidate_project_id(self, branch: str) -> str | None:
        return "example-001"

    def prepare_worktree(self, *, branch: str, project_id: str) -> BranchSnapshot:
        return BranchSnapshot(branch, "branch-sha", Path("/tmp/example"))

    def assert_branch_contains_latest_main(self, *, snapshot: BranchSnapshot) -> str:
        raise GitBackendError("PRODUCTION_BRANCH_NOT_SYNCED_WITH_MAIN:novel/example:main:branch")




class ResourceGuardBackend(StaleBranchBackend):
    def assert_branch_contains_latest_main(self, *, snapshot: BranchSnapshot) -> str:
        raise GitBackendError("WORKTREE_DISK_GUARD:free_gib=4.50:required=5.00")


class DirtyCacheBackend(StaleBranchBackend):
    def assert_branch_contains_latest_main(self, *, snapshot: BranchSnapshot) -> str:
        raise GitBackendError("WORKTREE_QUOTA_DIRTY_PRESERVED:/tmp/example")


class CleanedDuplicateBackend(StaleBranchBackend):
    def assert_branch_contains_latest_main(self, *, snapshot: BranchSnapshot) -> str:
        raise GitBackendError("PROJECT_WORKTREE_DUPLICATES_CLEANED_RETRY_REQUIRED:novel/example:1:/tmp/example")

class DispatcherErrorContractTests(unittest.TestCase):
    def test_confirmed_title_branch_keeps_full_width_punctuation(self) -> None:
        title = "首辅绝嗣？我一胎三宝堵他满门"
        self.assertEqual(expected_production_branch(title), "novel/" + title)

    def test_resource_guard_is_structured_retryable_block(self) -> None:
        with tempfile.TemporaryDirectory(prefix="dispatcher-resource-guard-") as tmp:
            result = run_dispatch_cycle(
                backend=ResourceGuardBackend(), runner_root=Path(tmp), mode="FULL"
            )[0]
        self.assertEqual(result.status, "BLOCKED")
        self.assertEqual(result.stage, "git")
        self.assertTrue(result.retryable)
        self.assertIn("WORKTREE_DISK_GUARD", result.error_message or "")

    def test_cleaned_project_duplicate_stops_run_and_is_retryable(self) -> None:
        with tempfile.TemporaryDirectory(prefix="dispatcher-cleaned-project-duplicate-") as tmp:
            result = run_dispatch_cycle(
                backend=CleanedDuplicateBackend(), runner_root=Path(tmp), mode="FULL"
            )[0]
        self.assertEqual(result.status, "BLOCKED")
        self.assertEqual(result.stage, "git")
        self.assertTrue(result.retryable)
        self.assertIn("PROJECT_WORKTREE_DUPLICATES_CLEANED_RETRY_REQUIRED", result.error_message or "")

    def test_dirty_duplicate_is_preserved_as_non_retryable_block(self) -> None:
        with tempfile.TemporaryDirectory(prefix="dispatcher-dirty-cache-") as tmp:
            result = run_dispatch_cycle(
                backend=DirtyCacheBackend(), runner_root=Path(tmp), mode="FULL"
            )[0]
        self.assertEqual(result.status, "BLOCKED")
        self.assertEqual(result.stage, "git")
        self.assertFalse(result.retryable)
        self.assertIn("WORKTREE_QUOTA_DIRTY_PRESERVED", result.error_message or "")

    def test_stale_project_branch_is_structured_blocked_not_unknown_failure(self) -> None:
        # Never reuse a fixed /tmp path: a prior run by another Unix user can leave
        # ownership behind and turn a pure error-contract test into a permissions test.
        with tempfile.TemporaryDirectory(prefix="dispatcher-error-contract-") as tmp:
            results = run_dispatch_cycle(
                backend=StaleBranchBackend(), runner_root=Path(tmp), mode="FULL"
            )
        self.assertEqual(len(results), 1)
        result = results[0]
        self.assertEqual(result.project_id, "example-001")
        self.assertEqual(result.status, "BLOCKED")
        self.assertEqual(result.stage, "git")
        self.assertTrue(result.error_message)
        self.assertTrue(result.retryable)


if __name__ == "__main__":
    unittest.main()
