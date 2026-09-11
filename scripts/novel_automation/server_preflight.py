from __future__ import annotations

import os
import shlex
import subprocess
from pathlib import Path
from typing import Mapping

from .server_git_backend import SubprocessGitBackend

DISPATCHER_UNIT_CONTRACT = "novel-dispatcher-unit-v1"


def _git_output(repo: Path, *args: str) -> str | None:
    completed = subprocess.run(
        ["git", *args], cwd=repo, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    return completed.stdout.strip() if completed.returncode == 0 else None


def validate_server_preflight(env: Mapping[str, str] | None = None) -> list[str]:
    values = env or os.environ
    reasons: list[str] = []

    if values.get("NOVEL_DISPATCHER_UNIT_CONTRACT", "").strip() != DISPATCHER_UNIT_CONTRACT:
        reasons.append("SERVER_RUNTIME_OUTDATED:DISPATCHER_UNIT_CONTRACT")

    source_value = values.get("NOVEL_SOURCE_REPO", "/home/admin/chatgpt-novel-production-system").strip()
    source_repo = Path(source_value)
    if not (source_repo / ".git").exists():
        reasons.append("SERVER_SOURCE_REPO_INVALID")
    else:
        head = _git_output(source_repo, "rev-parse", "HEAD")
        remote = _git_output(source_repo, "rev-parse", "origin/main")
        dirty = _git_output(source_repo, "status", "--porcelain")
        # The runtime checkout may legitimately retain a legacy local branch name
        # after that feature branch has been merged/deleted remotely.  Requiring the
        # literal branch name "main" turns an otherwise byte-identical checkout into
        # a permanent dispatcher outage.  Exact HEAD equality with origin/main plus
        # a clean worktree is the stronger authority check: the executed source is
        # canonical regardless of the local ref label.
        if head is None or remote is None or head != remote:
            reasons.append("SERVER_SOURCE_REPO_NOT_AT_ORIGIN_MAIN")
        if dirty:
            reasons.append("SERVER_SOURCE_REPO_DIRTY")
        if remote is not None:
            try:
                backend = SubprocessGitBackend(source_repo=source_repo, runner_root=source_repo / ".preflight-state")
                backend.list_candidate_branches()
            except Exception as exc:
                reasons.append(f"REGISTRY_CONTROL_PLANE_PREFLIGHT_FAILED:{exc}")

    # 4.0 ordinary machine checkpoints must not depend on Codex availability.
    # Isolated-review command, executable, calibration, breaker and timeout are checked
    # by the isolated-review runtime itself only when a ten-chapter review is actually due.
    return list(dict.fromkeys(reasons))
