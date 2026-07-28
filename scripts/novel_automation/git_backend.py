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

    def prepare_worktree(self, *, branch: str, project_id: str) -> BranchSnapshot:
        ...

    def current_remote_commit(self, branch: str) -> str:
        ...

    def commit_and_push(self, *, snapshot: BranchSnapshot, message: str, expected_remote_commit: str) -> str | None:
        """Return output commit, or None when there is no material change.

        Implementations must use ff-only synchronization, must never force-push, and
        must fail when the remote branch advanced beyond expected_remote_commit.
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
