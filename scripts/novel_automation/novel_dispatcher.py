from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .discovery import discover_projects
from .git_backend import GitBackend, assert_safe_branch_name
from .locking import LockBusyError, exclusive_lock, safe_project_lock_name
from .project_identity import (
    ProjectIdentityError,
    identity_from_manifest,
    load_json,
    registry_identities,
    status_for_identity_error,
    validate_three_way_binding,
    validate_unique_bindings,
)
from .promotion import apply_successful_promotion
from .receipts import same_fingerprint, write_receipts
from .static_policy import assert_no_forbidden_validation_scripts
from .status import build_status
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


def _registry_identity_for(registry: dict[str, Any], project_id: str):
    identities = registry_identities(registry)
    validate_unique_bindings(identities)
    matches = [row for row in identities if row.project_id == project_id and row.branch_role == "PRODUCTION"]
    if len(matches) != 1:
        raise ProjectIdentityError(f"REGISTRY_PRODUCTION_BINDING_REQUIRED:{project_id}:{len(matches)}")
    return matches[0]


def dispatch_checked_out_repository(
    *,
    repo_root: Path,
    branch: str,
    input_commit: str,
    reviewer: Any = None,
) -> list[dict[str, Any]]:
    """Process the single project canonically bound to this production branch."""
    assert_safe_branch_name(branch)
    assert_no_forbidden_validation_scripts(repo_root)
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
                reviewer=reviewer,
            )
        except ProjectIdentityError as exc:
            mapped = status_for_identity_error(exc)
            status = build_status(
                project_id=project.identity.project_id,
                project_path=project.identity.project_path,
                branch=branch,
                input_commit=input_commit,
                workflow_version=project.manifest["workflow_version"],
                validation_profile=project.manifest.get("validation_profile"),
                formal_until_before=int(state.get("formal_until", 0)),
                formal_until_after=int(state.get("formal_until", 0)),
                status=mapped["status"],
                blocking_reasons=mapped["blocking_reasons"],
                needs_owner_action=mapped["needs_owner_action"],
                retryable=False,
            )
        receipt_dir = project.root / project.manifest["receipt_directory"]
        status_path = receipt_dir / "AUTOMATION_STATUS.json"
        if same_fingerprint(status_path, status["fingerprint"]):
            results.append({"project_id": project.identity.project_id, "status": "UNCHANGED", "payload": status})
            continue
        # IDLE is a read-only observation: there is no validation result or
        # receipt to persist, and committing it would create a self-induced
        # input change on every dispatcher cycle.
        if status["status"] == "IDLE":
            results.append({
                "project_id": project.identity.project_id,
                "status": "IDLE",
                "payload": status,
                "detail": "NO_MATERIAL_CHANGE",
            })
            continue
        if status["status"] == "PASS":
            apply_successful_promotion(
                project_root=project.root,
                manifest=project.manifest,
                project_state_path=state_path,
                status_payload=status,
            )
        failure = status if status["status"] in {"BLOCKED", "NEEDS_OWNER", "INTERNAL_ERROR"} else None
        run = status if status["status"] == "PASS" else None
        write_receipts(receipt_dir=receipt_dir, status_payload=status, run_payload=run, failure_payload=failure)
        results.append({"project_id": project.identity.project_id, "status": status["status"], "payload": status})
    if len(results) > 1:
        raise ProjectIdentityError(f"MULTIPLE_PROJECTS_BOUND_TO_BRANCH:{branch}")
    return results


def run_dispatch_cycle(
    *,
    backend: GitBackend,
    runner_root: Path,
    reviewer: Any = None,
) -> list[DispatchResult]:
    """Fetch and process candidate branches independently."""
    output: list[DispatchResult] = []
    lock_root = runner_root / "locks"
    with exclusive_lock(lock_root / "dispatcher.lock"):
        backend.fetch()
        for branch in backend.list_candidate_branches():
            try:
                assert_safe_branch_name(branch)
                snapshot = backend.prepare_worktree(branch=branch, project_id=branch)
                projects = [p for p in discover_projects(snapshot.worktree) if p.identity.production_branch == branch]
                if not projects:
                    output.append(DispatchResult("UNKNOWN", branch, "IDLE", None, "NO_BOUND_PROJECT"))
                    continue
                if len(projects) != 1:
                    raise ProjectIdentityError(f"MULTIPLE_PROJECTS_BOUND_TO_BRANCH:{branch}")
                project = projects[0]
                lock_path = lock_root / safe_project_lock_name(project.identity.project_id)
                try:
                    with exclusive_lock(lock_path):
                        rows = dispatch_checked_out_repository(
                            repo_root=snapshot.worktree,
                            branch=branch,
                            input_commit=backend.business_source_commit(snapshot=snapshot),
                            reviewer=reviewer,
                        )
                        material = [row for row in rows if row["status"] not in {"UNCHANGED", "IDLE"}]
                        output_commit = None
                        if material:
                            expected = backend.current_remote_commit(branch)
                            output_commit = backend.commit_and_push(
                                snapshot=snapshot,
                                message=f"automation({project.identity.project_id}): validate and promote chapters",
                                expected_remote_commit=expected,
                            )
                        status = rows[0]["status"] if rows else "IDLE"
                        output.append(DispatchResult(project.identity.project_id, branch, status, output_commit))
                except LockBusyError as exc:
                    output.append(DispatchResult(project.identity.project_id, branch, "WAITING", None, str(exc)))
            except Exception as exc:
                output.append(DispatchResult("UNKNOWN", branch, "INTERNAL_ERROR", None, str(exc)))
    return output
