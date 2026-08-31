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

    command = values.get("NOVEL_ISOLATED_REVIEW_COMMAND", "").strip()
    if not command:
        reasons.append("ISOLATED_REVIEW_COMMAND_NOT_CONFIGURED")
    else:
        try:
            parts = shlex.split(command)
        except ValueError:
            parts = []
        if not parts:
            reasons.append("ISOLATED_REVIEW_COMMAND_INVALID")
        else:
            executable = Path(parts[0])
            if executable.is_absolute() and not executable.is_file():
                reasons.append("ISOLATED_REVIEW_EXECUTABLE_MISSING")
            for part in parts[1:]:
                candidate = Path(part)
                if candidate.is_absolute() and candidate.suffix == ".py" and not candidate.is_file():
                    reasons.append("ISOLATED_REVIEW_SCRIPT_MISSING")
                    break

    codex_value = values.get("NOVEL_CODEX_BIN", "").strip()
    if not codex_value:
        reasons.append("NOVEL_CODEX_BIN_NOT_CONFIGURED")
    else:
        codex = Path(codex_value)
        if not codex.is_file() or not os.access(codex, os.X_OK):
            reasons.append("NOVEL_CODEX_BIN_NOT_EXECUTABLE")

    calibration_value = values.get("NOVEL_ISOLATED_REVIEW_CALIBRATION_RECEIPT", "").strip()
    if not calibration_value:
        reasons.append("ISOLATED_REVIEW_CALIBRATION_RECEIPT_NOT_CONFIGURED")
    elif not Path(calibration_value).is_file():
        reasons.append("ISOLATED_REVIEW_CALIBRATION_RECEIPT_MISSING")

    breaker_value = values.get("NOVEL_ISOLATED_REVIEW_BREAKER_STATE", "").strip()
    if not breaker_value:
        reasons.append("ISOLATED_REVIEW_BREAKER_STATE_NOT_CONFIGURED")
    else:
        breaker_parent = Path(breaker_value).parent
        if not breaker_parent.exists():
            reasons.append("ISOLATED_REVIEW_BREAKER_PARENT_MISSING")

    timeout_value = values.get("NOVEL_ISOLATED_REVIEW_TIMEOUT_SECONDS", "900").strip()
    try:
        timeout = int(timeout_value)
        if timeout < 60:
            raise ValueError
    except ValueError:
        reasons.append("ISOLATED_REVIEW_TIMEOUT_INVALID")

    return list(dict.fromkeys(reasons))
