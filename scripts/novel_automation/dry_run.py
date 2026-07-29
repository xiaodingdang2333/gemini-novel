from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

from .discovery import discover_projects
from .novel_dispatcher import _load_registry, _registry_identity_for
from .project_identity import (
    ProjectIdentityError,
    identity_from_manifest,
    load_json,
    validate_three_way_binding,
)
from .semantic_review import UnavailableSemanticReviewer
from .server_git_backend import SubprocessGitBackend
from .status import build_status
from .validate_and_promote_project import validate_project


def dry_run_checked_out_repository(*, repo_root: Path, branch: str, input_commit: str | None) -> list[dict[str, Any]]:
    """Validate checked-out projects without receipts, promotion, or Git writes."""
    repo_root = repo_root.resolve()
    registry = _load_registry(repo_root)
    results: list[dict[str, Any]] = []
    for project in discover_projects(repo_root):
        if project.identity.production_branch != branch:
            continue
        state_path = project.root / "工程元数据" / "PROJECT_STATE.json"
        state = load_json(state_path)
        try:
            registry_identity = _registry_identity_for(registry, project.identity.project_id)
            validate_three_way_binding(
                registry_identity=registry_identity,
                manifest_identity=identity_from_manifest(project.manifest),
                project_state=state,
                current_branch=branch,
            )
            status = validate_project(
                project_root=project.root,
                manifest=project.manifest,
                project_state=state,
                branch=branch,
                input_commit=input_commit,
                reviewer=UnavailableSemanticReviewer(),
            )
        except ProjectIdentityError as exc:
            formal_until = int(state.get("formal_until", 0))
            status = build_status(
                project_id=project.identity.project_id,
                project_path=project.identity.project_path,
                branch=branch,
                input_commit=input_commit,
                workflow_version=project.manifest["workflow_version"],
                validation_profile=project.manifest.get("validation_profile"),
                formal_until_before=formal_until,
                formal_until_after=formal_until,
                status="BLOCKED",
                blocking_reasons=(str(exc),),
                retryable=False,
            )
        results.append({
            "mode": "DRY_RUN",
            "project_id": project.identity.project_id,
            "project_path": project.identity.project_path,
            "branch": branch,
            "formal_until": int(state.get("formal_until", 0)),
            "status": status,
            "would_write_receipt": True,
            "would_promote": status.get("status") == "PASS",
        })
    return results


def _git_head(repo_root: Path) -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo_root, text=True).strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only unified novel dispatcher dry-run")
    parser.add_argument("--worktree", type=Path, help="already checked-out repository worktree")
    parser.add_argument("--branch", help="canonical production branch represented by --worktree")
    parser.add_argument("--input-commit")
    parser.add_argument("--source-repo", type=Path, default=Path("/home/admin/chatgpt-novel-production-system"))
    parser.add_argument("--runner-root", type=Path, default=Path("/home/admin/chatgpt-novel-production-system-runner"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--list-candidates", action="store_true")
    args = parser.parse_args()
    if args.list_candidates:
        backend = SubprocessGitBackend(source_repo=args.source_repo, runner_root=args.runner_root)
        print(json.dumps({"mode": "DRY_RUN", "candidates": backend.list_candidate_branches()}, ensure_ascii=False, indent=2))
        return 0
    if not args.worktree or not args.branch:
        parser.error("--worktree and --branch are required unless --list-candidates is used")
    input_commit = args.input_commit or _git_head(args.worktree)
    payload = dry_run_checked_out_repository(repo_root=args.worktree, branch=args.branch, input_commit=input_commit)
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 1 if any(row["status"].get("status") == "INTERNAL_ERROR" for row in payload) else 0


if __name__ == "__main__":
    raise SystemExit(main())
