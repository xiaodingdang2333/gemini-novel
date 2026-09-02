from __future__ import annotations

import contextlib
import io
import json
import os
import sys
from pathlib import Path
from typing import Callable, TypeVar

from .dry_run import dry_run_checked_out_repository
from .novel_dispatcher import ALLOWED_DISPATCH_MODES, run_dispatch_cycle
from .semantic_review import CommandSemanticReviewer, UnavailableSemanticReviewer
from .server_git_backend import SubprocessGitBackend
from .server_preflight import validate_server_preflight


T = TypeVar("T")


def _reviewer_from_environment():
    command = os.environ.get("NOVEL_SEMANTIC_REVIEW_COMMAND", "").strip()
    if not command:
        return UnavailableSemanticReviewer()
    timeout = int(os.environ.get("NOVEL_SEMANTIC_REVIEW_TIMEOUT_SECONDS", "300"))
    return CommandSemanticReviewer(command, timeout_seconds=timeout)


def _call_with_stdout_quarantined(call: Callable[[], T]) -> T:
    """Keep server_entrypoint stdout reserved for its final JSON protocol.

    Promotion/post-validation helpers are allowed to emit human-readable output,
    but that output must never corrupt the machine-readable dispatcher response.
    Quarantined child stdout is mirrored to stderr so operators still retain the
    diagnostics in systemd/supervisor logs.
    """
    captured = io.StringIO()
    try:
        with contextlib.redirect_stdout(captured):
            return call()
    finally:
        leaked = captured.getvalue()
        if leaked:
            sys.stderr.write("[dispatcher-child-stdout]\n")
            sys.stderr.write(leaked)
            if not leaked.endswith("\n"):
                sys.stderr.write("\n")
            sys.stderr.flush()


def main() -> int:
    mode = os.environ.get("NOVEL_DISPATCH_MODE", "DRY_RUN").strip().upper()
    if mode not in ALLOWED_DISPATCH_MODES:
        print(json.dumps({"mode": mode, "error": "INVALID_DISPATCH_MODE"}, ensure_ascii=False))
        return 2
    source_repo = Path(os.environ.get("NOVEL_SOURCE_REPO", "/home/admin/chatgpt-novel-production-system"))
    runner_root = Path(os.environ.get(
        "NOVEL_RUNNER_ROOT",
        "/home/admin/.local/state/novel-production-dispatcher",
    ))
    if mode != "DRY_RUN":
        preflight = _call_with_stdout_quarantined(validate_server_preflight)
        if preflight:
            print(json.dumps({
                "mode": mode,
                "results": [{
                    "project_id": "DISPATCHER",
                    "branch": None,
                    "status": "INTERNAL_ERROR",
                    "output_commit": None,
                    "detail": ",".join(preflight),
                    "error_type": "ServerPreflightError",
                    "error_message": ",".join(preflight),
                    "stage": "server_preflight",
                    "retryable": True,
                }],
            }, ensure_ascii=False, indent=2))
            return 1
    backend = SubprocessGitBackend(source_repo=source_repo, runner_root=runner_root)
    reviewer = _reviewer_from_environment()
    allowed_raw = os.environ.get("NOVEL_ALLOWED_BRANCHES", "").strip()
    allowed_branches = {item.strip() for item in allowed_raw.split(",") if item.strip()} if allowed_raw else None
    if mode == "DRY_RUN":
        def run_dry() -> list[dict]:
            backend.fetch()
            results = []
            for branch in backend.list_candidate_branches():
                if allowed_branches is not None and branch not in allowed_branches:
                    continue
                snapshot = backend.prepare_worktree(branch=branch, project_id=branch)
                results.extend(dry_run_checked_out_repository(
                    repo_root=snapshot.worktree,
                    branch=branch,
                    input_commit=backend.business_source_commit(snapshot=snapshot),
                ))
            return results

        results = _call_with_stdout_quarantined(run_dry)
        payload = {"mode": "DRY_RUN", "results": results}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1 if any(row.get("status", {}).get("status") == "INTERNAL_ERROR" for row in results) else 0
    if allowed_branches is not None:
        original = backend.list_candidate_branches
        backend.list_candidate_branches = lambda: [b for b in original() if b in allowed_branches]  # type: ignore[method-assign]
    try:
        results = _call_with_stdout_quarantined(
            lambda: run_dispatch_cycle(backend=backend, runner_root=runner_root, reviewer=reviewer, mode=mode)
        )
    except Exception as exc:
        # Fetch, registry, lock, and dispatcher bootstrap failures are real
        # infrastructure failures. Keep the JSON contract useful to systemd
        # operators while retaining the non-zero exit code.
        message = str(exc)
        print(json.dumps({
            "mode": mode,
            "results": [{
                "project_id": "DISPATCHER",
                "branch": None,
                "status": "INTERNAL_ERROR",
                "output_commit": None,
                "detail": message,
                "error_type": type(exc).__name__,
                "error_message": message,
                "stage": "dispatcher_bootstrap",
                "retryable": True,
            }],
        }, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps({"mode": mode, "results": [result.__dict__ for result in results]}, ensure_ascii=False, indent=2))
    return 1 if any(result.status == "INTERNAL_ERROR" for result in results) else 0


if __name__ == "__main__":
    sys.exit(main())
