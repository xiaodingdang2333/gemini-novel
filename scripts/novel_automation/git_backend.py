from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


class GitBackendError(RuntimeError):
    pass


@dataclass(frozen=True)
class BranchSnapshot:
    branch: str
    commit: str
    worktree: Path


class GitBackend(Protocol):
    def fetch(self) -> None:
        ...

    def list_candidate_branches(self) -> list[str]:
        ...

    def candidate_project_id(self, branch: str) -> str | None:
        """Return the registry project bound to a candidate branch, when known."""
        ...

    def prepare_worktree(self, *, branch: str, project_id: str) -> BranchSnapshot:
        ...

    def current_remote_commit(self, branch: str) -> str:
        ...

    def current_main_commit(self) -> str:
        ...

    def assert_branch_contains_latest_main(self, *, snapshot: BranchSnapshot) -> str:
        """Return current origin/main SHA or raise when it is not an ancestor.

        This is a fail-closed write/promotion precondition. The production branch
        must be synchronized from the latest main before any new formal work can
        be promoted.
        """
        ...

    def commit_and_push(self, *, snapshot: BranchSnapshot, message: str, expected_remote_commit: str) -> str | None:
        """Return output commit, or None when there is no material change.

        Implementations must use ff-only synchronization, must never force-push, and
        must fail when the remote branch advanced beyond expected_remote_commit.
        """
        ...

    def fast_forward_main_from_snapshot(
        self,
        *,
        snapshot: BranchSnapshot,
        expected_main_commit: str,
    ) -> str:
        """Fast-forward origin/main to snapshot HEAD after successful promotion.

        Implementations must reject conflicts, non-fast-forward updates, stale main
        expectations, and every form of force-push.
        """
        ...

    def business_source_commit(self, *, snapshot: BranchSnapshot) -> str:
        """Return the latest commit containing business input changes."""
        ...


def assert_safe_branch_name(branch: str) -> None:
    if not branch or branch == "main" or branch.startswith("refs/"):
        raise GitBackendError(f"UNSAFE_PRODUCTION_BRANCH:{branch}")
    if ".." in branch or branch.endswith("/") or branch.startswith("/"):
        raise GitBackendError(f"INVALID_BRANCH_NAME:{branch}")
    checked = subprocess.run(
        ["git", "check-ref-format", "--branch", branch],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if checked.returncode != 0:
        raise GitBackendError(f"INVALID_BRANCH_NAME:{branch}")
