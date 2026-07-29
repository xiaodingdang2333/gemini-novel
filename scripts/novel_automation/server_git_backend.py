from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .git_backend import BranchSnapshot, GitBackendError, assert_safe_branch_name
from .project_identity import is_batch_style_branch


class SubprocessGitBackend:
    RECEIPT_ONLY_NAMES = {
        "AUTOMATION_STATUS.json",
        "BATCH_VALIDATION_RESULT.json",
        "LAST_FAILURE.json",
        "LAST_RUN.json",
        "WEB_REVIEW_QUEUE.json",
    }

    def __init__(self, *, source_repo: Path, runner_root: Path, remote: str = "origin") -> None:
        self.source_repo = source_repo.resolve()
        self.runner_root = runner_root.resolve()
        self.remote = remote
        self.worktrees_root = self.runner_root / "worktrees"

    def _git(self, *args: str, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env.setdefault("GIT_TERMINAL_PROMPT", "0")
        result = subprocess.run(
            ["git", "-c", "core.quotePath=false", *args], cwd=str(cwd or self.source_repo), env=env,
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if check and result.returncode != 0:
            raise GitBackendError(f"GIT_COMMAND_FAILED:{' '.join(args)}:{result.stderr.strip()}")
        return result

    def fetch(self) -> None:
        self._git("fetch", "--prune", self.remote)

    def list_candidate_branches(self) -> list[str]:
        """Read the dispatcher control plane from the fetched origin/main tree.

        The systemd service intentionally cannot rewrite the source working tree, so
        reading workflow/PROJECT_REGISTRY.json from that checkout can leave the
        dispatcher permanently stale after a remote main update.  The fetched
        remote-tracking ref is the authoritative current control plane.
        """
        import json

        # Unit callers may exercise discovery against a plain temporary
        # directory. The real entrypoint fetches first, so a missing repository
        # still fails closed there as an infrastructure error.
        if not (self.source_repo / ".git").exists():
            return []

        registry_ref = f"{self.remote}/main:workflow/PROJECT_REGISTRY.json"
        shown = self._git("show", registry_ref, check=False)
        if shown.returncode != 0:
            raise GitBackendError(f"REGISTRY_READ_FAILED:{registry_ref}:{shown.stderr.strip()}")
        try:
            registry = json.loads(shown.stdout)
        except ValueError as exc:
            raise GitBackendError(f"REGISTRY_READ_FAILED:{registry_ref}:{exc}") from exc
        branches: list[str] = []
        for project in registry.get("projects", []):
            if not isinstance(project, dict) or project.get("project_status") != "ACTIVE_PRODUCTION":
                continue
            branch = project.get("production_branch")
            if not isinstance(branch, str) or not branch.strip() or is_batch_style_branch(branch):
                continue
            assert_safe_branch_name(branch)
            ref = f"{self.remote}/{branch}"
            if self._git("rev-parse", "--verify", ref, check=False).returncode == 0:
                branches.append(branch)
        return sorted(set(branches))

    def candidate_project_id(self, branch: str) -> str | None:
        """Resolve identity from the same fetched registry used for discovery."""
        import json

        shown = self._git("show", f"{self.remote}/main:workflow/PROJECT_REGISTRY.json", check=False)
        if shown.returncode != 0:
            return None
        try:
            registry = json.loads(shown.stdout)
        except ValueError:
            return None
        matches = [
            project for project in registry.get("projects", [])
            if isinstance(project, dict)
            and project.get("project_status") == "ACTIVE_PRODUCTION"
            and project.get("production_branch") == branch
        ]
        return matches[0].get("project_id") if len(matches) == 1 else None

    def _worktree_path(self, project_id: str) -> Path:
        safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in project_id)
        return self.worktrees_root / safe

    def prepare_worktree(self, *, branch: str, project_id: str) -> BranchSnapshot:
        assert_safe_branch_name(branch)
        self.worktrees_root.mkdir(parents=True, exist_ok=True)
        worktree = self._worktree_path(project_id)
        remote_ref = f"{self.remote}/{branch}"
        commit = self._git("rev-parse", remote_ref).stdout.strip()
        if (worktree / ".git").exists():
            self._git("fetch", self.remote, cwd=worktree)
            current_branch = self._git("branch", "--show-current", cwd=worktree).stdout.strip()
            if current_branch not in {"", branch}:
                raise GitBackendError(f"WORKTREE_BRANCH_MISMATCH:{worktree}:{current_branch}:{branch}")
            self._git("merge", "--ff-only", remote_ref, cwd=worktree)
        elif worktree.exists() and any(worktree.iterdir()):
            raise GitBackendError(f"WORKTREE_PATH_NOT_EMPTY:{worktree}")
        else:
            worktree.parent.mkdir(parents=True, exist_ok=True)
            self._git("worktree", "add", "--detach", str(worktree), remote_ref)
        actual = self._git("rev-parse", "HEAD", cwd=worktree).stdout.strip()
        return BranchSnapshot(branch=branch, commit=actual, worktree=worktree)

    def current_remote_commit(self, branch: str) -> str:
        assert_safe_branch_name(branch)
        self.fetch()
        return self._git("rev-parse", f"{self.remote}/{branch}").stdout.strip()

    def current_main_commit(self) -> str:
        self.fetch()
        return self._git("rev-parse", f"{self.remote}/main").stdout.strip()

    def assert_branch_contains_latest_main(self, *, snapshot: BranchSnapshot) -> str:
        main_commit = self.current_main_commit()
        result = self._git(
            "merge-base", "--is-ancestor", main_commit, snapshot.commit,
            cwd=snapshot.worktree, check=False,
        )
        if result.returncode == 1:
            raise GitBackendError(
                f"PRODUCTION_BRANCH_NOT_SYNCED_WITH_MAIN:{snapshot.branch}:{main_commit}:{snapshot.commit}"
            )
        if result.returncode != 0:
            raise GitBackendError(f"MAIN_ANCESTRY_CHECK_FAILED:{result.stderr.strip()}")
        return main_commit

    def business_source_commit(self, *, snapshot: BranchSnapshot) -> str:
        """Walk past commits that only contain automation receipt files."""
        commit = snapshot.commit
        while True:
            parent = self._git("rev-parse", f"{commit}^", check=False)
            if parent.returncode != 0:
                return commit
            changed = self._git("diff-tree", "--no-commit-id", "--name-only", "-r", commit).stdout.splitlines()
            if not changed or any(Path(path).name not in self.RECEIPT_ONLY_NAMES for path in changed):
                return commit
            commit = parent.stdout.strip()

    def commit_and_push(self, *, snapshot: BranchSnapshot, message: str, expected_remote_commit: str) -> str | None:
        worktree = snapshot.worktree
        status = self._git("status", "--porcelain", cwd=worktree).stdout
        if not status.strip():
            return None
        remote_now = self.current_remote_commit(snapshot.branch)
        if remote_now != expected_remote_commit or remote_now != snapshot.commit:
            raise GitBackendError(
                f"REMOTE_ADVANCED_RETRY_REQUIRED:{snapshot.branch}:{snapshot.commit}:{remote_now}"
            )
        self._git("add", "--", "novels", "automation", "workflow/PROJECT_REGISTRY.json", cwd=worktree)
        staged = self._git("diff", "--cached", "--quiet", cwd=worktree, check=False)
        if staged.returncode == 0:
            return None
        if staged.returncode != 1:
            raise GitBackendError(f"GIT_STAGED_DIFF_FAILED:{staged.stderr.strip()}")
        self._git("commit", "-m", message, cwd=worktree)
        output_commit = self._git("rev-parse", "HEAD", cwd=worktree).stdout.strip()
        self._git("push", self.remote, f"HEAD:{snapshot.branch}", cwd=worktree)
        return output_commit

    def fast_forward_main_from_snapshot(
        self,
        *,
        snapshot: BranchSnapshot,
        expected_main_commit: str,
    ) -> str:
        self.fetch()
        main_now = self._git("rev-parse", f"{self.remote}/main").stdout.strip()
        if main_now != expected_main_commit:
            raise GitBackendError(
                f"MAIN_ADVANCED_RETRY_REQUIRED:{expected_main_commit}:{main_now}:{snapshot.branch}"
            )
        head = self._git("rev-parse", "HEAD", cwd=snapshot.worktree).stdout.strip()
        ancestor = self._git(
            "merge-base", "--is-ancestor", main_now, head,
            cwd=snapshot.worktree, check=False,
        )
        if ancestor.returncode == 1:
            raise GitBackendError(
                f"MAIN_FAST_FORWARD_REQUIRED_BUT_DIVERGED:{snapshot.branch}:{main_now}:{head}"
            )
        if ancestor.returncode != 0:
            raise GitBackendError(f"MAIN_FAST_FORWARD_CHECK_FAILED:{ancestor.stderr.strip()}")
        self._git("push", self.remote, "HEAD:main", cwd=snapshot.worktree)
        return head
