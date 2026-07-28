from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .discovery import discover_projects
from .git_backend import GitBackend, assert_safe_branch_name
from .locking import LockBusyError, exclusive_lock, safe_project_lock_name
from .project_identity import load_json, validate_identity_consistency
from .receipts import same_fingerprint, write_receipts
from .static_policy import assert_no_forbidden_validation_scripts
from .validate_and_promote_project import validate_project


@dataclass(frozen=True)
class DispatchResult:
    project_id: str
    branch: str
    status: str
    output_commit: str | None
    detail: str | None = None


def _load_registry(repo_root: Path) -> dict[str, Any]:
    path = repo_root / "automation" / "PROJECT_REGISTRY.json"
    if not path.is_file():
        path = repo_root / "workflow" / "PROJECT_REGISTRY.json"
    return load_json(path)


def _registry_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    projects = payload.get("projects", [])
    if isinstance(projects, dict):
        return [dict({"project_id": key}, **value) for key, value in projects.items()]
    return [row for row in projects if isinstance(row, dict)]


def dispatch_checked_out_repository(
    *,
    repo_root: Path,
    branch: str,
    input_commit: str,
    reviewer: Any = None,
) -> list[dict[str, Any]]:
    """Process all standard manifests visible in one checked-out production branch."""
    assert_safe_branch_name(branch)
    assert_no_forbidden_validation_scripts(repo_root)
    registry_rows = _registry_rows(_load_registry(repo_root))
    results: list[dict[str, Any]] = []
    for project in discover_projects(repo_root):
        state_path = project.root / "工程元数据" / "PROJECT_STATE.json"
        state = load_json(state_path)
        validate_identity_consistency(
            registry_rows=registry_rows,
            manifest=project.manifest,
            project_state=state,
            current_branch=branch,
        )
        status = validate_project(
            project_root=project.root,
            manifest=project.manifest,
            project_state=state,
            branch=branch,
            input_commit=input_commit,
            reviewer=reviewer,
        )
        receipt_dir = project.root / project.manifest["receipt_directory"]
        status_path = receipt_dir / "AUTOMATION_STATUS.json"
        if same_fingerprint(status_path, status["fingerprint"]):
            results.append({"project_id": project.identity.project_id, "status": "UNCHANGED", "payload": status})
            continue
        failure = status if status["status"] in {"BLOCKED", "NEEDS_OWNER", "INTERNAL_ERROR"} else None
        run = status if status["status"] == "PASS" else None
        write_receipts(receipt_dir=receipt_dir, status_payload=status, run_payload=run, failure_payload=failure)
        results.append({"project_id": project.identity.project_id, "status": status["status"], "payload": status})
    return results


def run_dispatch_cycle(
    *,
    backend: GitBackend,
    runner_root: Path,
    reviewer: Any = None,
) -> list[DispatchResult]:
    """Fetch and process candidate branches independently.

    The concrete server backend is intentionally injected. This keeps repository
    logic testable and leaves credentials, worktree paths and systemd ownership to
    the deployment layer.
    """
    output: list[DispatchResult] = []
    lock_root = runner_root / "locks"
    with exclusive_lock(lock_root / "dispatcher.lock"):
        backend.fetch()
        for branch in backend.list_candidate_branches():
            try:
                assert_safe_branch_name(branch)
                snapshot = backend.prepare_worktree(branch=branch, project_id=branch)
                repo_root = snapshot.worktree
                projects = discover_projects(repo_root)
                for project in projects:
                    lock_path = lock_root / safe_project_lock_name(project.identity.project_id)
                    try:
                        with exclusive_lock(lock_path):
                            rows = dispatch_checked_out_repository(
                                repo_root=repo_root,
                                branch=branch,
                                input_commit=snapshot.commit,
                                reviewer=reviewer,
                            )
                            material = [row for row in rows if row["status"] != "UNCHANGED"]
                            output_commit = None
                            if material:
                                expected = backend.current_remote_commit(branch)
                                output_commit = backend.commit_and_push(
                                    snapshot=snapshot,
                                    message=f"automation({project.identity.project_id}): update novel receipts",
                                    expected_remote_commit=expected,
                                )
                            status = rows[0]["status"] if rows else "IDLE"
                            output.append(DispatchResult(project.identity.project_id, branch, status, output_commit))
                    except LockBusyError as exc:
                        output.append(DispatchResult(project.identity.project_id, branch, "WAITING", None, str(exc)))
            except Exception as exc:
                output.append(DispatchResult("UNKNOWN", branch, "INTERNAL_ERROR", None, str(exc)))
    return output
