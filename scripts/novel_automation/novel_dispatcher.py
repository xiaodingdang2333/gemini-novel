from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .discovery import continuous_draft_range, discover_chapter_files, discover_projects
from .git_backend import GitBackend, GitBackendError, assert_safe_branch_name
from .locking import LockBusyError, exclusive_lock, safe_project_lock_name
from .production_control_plane_activation import validate_production_control_plane_activation
from .project_identity import (
    ProjectIdentityError, identity_from_manifest, load_json, registry_identities,
    status_for_identity_error, validate_three_way_binding, validate_unique_bindings,
)
from .promotion import apply_successful_promotion
from .promotion_finalize import finalize_promoted_project, rollback_project_on_error
from .promotion_preflight import (
    PromotionPreflightError,
    preflight_promotion_closure_inputs,
    preflight_successful_promotion,
)
from .quality_extensions import attach_quality_extension_to_status, run_quality_extensions
from .receipts import same_fingerprint, write_receipts
from .status import build_status
from .validate_and_promote_project import validate_project
from .workflow_400_cycle import decide_cycle, effective_workflow_version, is_four_zero


@dataclass(frozen=True)
class DispatchResult:
    project_id: str
    branch: str
    status: str
    output_commit: str | None
    detail: str | None = None
    source_commit: str | None = None
    fingerprint: str | None = None
    first_blocked_chapter: str | None = None
    blocking_reasons: tuple[str, ...] = ()
    main_commit: str | None = None
    error_type: str | None = None
    error_message: str | None = None
    stage: str | None = None
    retryable: bool | None = None
    git_command_summary: str | None = None


ALLOWED_DISPATCH_MODES = {"DRY_RUN", "BLOCKED_ONLY", "FULL"}


def _with_quality_block(status: dict[str, Any], quality: Any) -> dict[str, Any]:
    if status.get("status") == "IDLE":
        return attach_quality_extension_to_status(status, quality.payload)
    first = quality.payload.get("range")
    first_chapter = first.split("_", 1)[0] if isinstance(first, str) and first.startswith("CH") else status.get("first_blocked_chapter")
    blocked = build_status(
        project_id=status["project_id"], project_path=status["project_path"], branch=status["branch"],
        workflow_version=status["workflow_version"], validation_profile=status.get("validation_profile"),
        formal_until_before=int(status["formal_until_before"]), formal_until_after=int(status["formal_until_before"]),
        status="BLOCKED", input_commit=status.get("input_commit"), discovered_range=status.get("discovered_range"),
        processed_range=None, first_blocked_chapter=first_chapter, blocking_reasons=quality.blocking_reasons,
        chapter_results=(), validation_results=status.get("validation_results", ()),
        batch_first_blocked_chapter=first_chapter, batch_blocking_reasons=quality.blocking_reasons,
        needs_owner_action=False, retryable=True, project_state_sha256=status.get("project_state_sha256"),
    )
    return attach_quality_extension_to_status(blocked, quality.payload)


def _blocked_only_status(status: dict[str, Any]) -> dict[str, Any]:
    if status.get("status") != "PASS":
        return status
    reasons = [*status.get("blocking_reasons", []), "PROMOTION_DISABLED_BY_MODE"]
    blocked = build_status(
        project_id=status["project_id"], project_path=status["project_path"], branch=status["branch"],
        workflow_version=status["workflow_version"], validation_profile=status.get("validation_profile"),
        formal_until_before=int(status["formal_until_before"]), formal_until_after=int(status["formal_until_before"]),
        status="BLOCKED", input_commit=status.get("input_commit"), discovered_range=status.get("discovered_range"),
        processed_range=status.get("processed_range"), first_blocked_chapter=status.get("first_blocked_chapter"),
        blocking_reasons=reasons, chapter_results=status.get("chapter_results", []),
        validation_results=status.get("validation_results"), batch_first_blocked_chapter=status.get("batch_first_blocked_chapter"),
        batch_blocking_reasons=status.get("batch_blocking_reasons", []), needs_owner_action=False, retryable=False,
        project_state_sha256=status.get("project_state_sha256"),
    )
    quality = status.get("quality_extension_results")
    return attach_quality_extension_to_status(blocked, quality) if isinstance(quality, dict) else blocked


def _promotion_preflight_blocked_status(status: dict[str, Any], exc: PromotionPreflightError) -> dict[str, Any]:
    """Persist promotion dry-run failures as ordinary project blockers.

    Preflight is part of the project quality contract, not a dispatcher crash.
    Keeping it in AUTOMATION_STATUS makes the exact failure visible without
    requiring journal access and prevents unrelated branch noise from obscuring
    the current project's blocker.
    """
    rows = list(status.get("validation_results") or status.get("chapter_results") or [])
    first = str(rows[0].get("chapter")) if rows else status.get("first_blocked_chapter")
    reason = str(exc)
    blocked = build_status(
        project_id=status["project_id"], project_path=status["project_path"], branch=status["branch"],
        workflow_version=status["workflow_version"], validation_profile=status.get("validation_profile"),
        formal_until_before=int(status["formal_until_before"]), formal_until_after=int(status["formal_until_before"]),
        status="BLOCKED", input_commit=status.get("input_commit"), discovered_range=status.get("discovered_range"),
        processed_range=None, first_blocked_chapter=first, blocking_reasons=(reason,),
        chapter_results=(), validation_results=rows, batch_first_blocked_chapter=first,
        batch_blocking_reasons=(reason,), needs_owner_action=False, retryable=True,
        project_state_sha256=status.get("project_state_sha256"),
    )
    quality = status.get("quality_extension_results")
    return attach_quality_extension_to_status(blocked, quality) if isinstance(quality, dict) else blocked


def _load_registry(repo_root: Path) -> dict[str, Any]:
    path = repo_root / "automation/PROJECT_REGISTRY.json"
    if not path.is_file():
        path = repo_root / "workflow/PROJECT_REGISTRY.json"
    return load_json(path)


def _registry_identity_for(registry: dict[str, Any], project_id: str):
    identities = registry_identities(registry)
    validate_unique_bindings(identities)
    matches = [row for row in identities if row.project_id == project_id and row.branch_role == "PRODUCTION"]
    if len(matches) != 1:
        raise ProjectIdentityError(f"REGISTRY_PRODUCTION_BINDING_REQUIRED:{project_id}:{len(matches)}")
    return matches[0]


def dispatch_checked_out_repository(*, repo_root: Path, branch: str, input_commit: str, reviewer: Any = None, allow_promotion: bool = True) -> list[dict[str, Any]]:
    assert_safe_branch_name(branch)
    registry = _load_registry(repo_root)
    results: list[dict[str, Any]] = []
    for project in discover_projects(repo_root):
        if project.identity.production_branch != branch:
            continue
        state_path = project.root / "工程元数据/PROJECT_STATE.json"
        state = load_json(state_path)
        try:
            registry_identity = _registry_identity_for(registry, project.identity.project_id)
            validate_three_way_binding(
                registry_identity=registry_identity, manifest_identity=identity_from_manifest(project.manifest),
                project_state=state, current_branch=branch,
            )
            validate_production_control_plane_activation(
                repo_root=repo_root,
                project_root=project.root,
                registry=registry,
                project_id=project.identity.project_id,
                project_path=project.identity.project_path,
                production_branch=branch,
            )
            formal_until = int(state.get("formal_until", 0))
            discovered = discover_chapter_files(project.root / project.manifest["draft_directory"])
            candidate_rows = continuous_draft_range(formal_until=formal_until, draft_chapters=discovered)
            status = validate_project(
                project_root=project.root, manifest=project.manifest, project_state=state,
                branch=branch, input_commit=input_commit, reviewer=reviewer,
            )
            decision = None
            cycle_error = None
            if status.get("status") == "PASS" and is_four_zero(project.manifest, state):
                numbers = [row.number for row in candidate_rows]
                try:
                    decision = decide_cycle(formal_until=formal_until, candidate_numbers=numbers)
                except ValueError as exc:
                    cycle_error = str(exc)
                    status = build_status(
                        project_id=status["project_id"], project_path=status["project_path"], branch=status["branch"],
                        workflow_version=status["workflow_version"], validation_profile=status.get("validation_profile"),
                        formal_until_before=formal_until, formal_until_after=formal_until, status="BLOCKED",
                        input_commit=status.get("input_commit"), discovered_range=status.get("discovered_range"),
                        processed_range=None, first_blocked_chapter=None, blocking_reasons=(cycle_error,),
                        chapter_results=(), validation_results=status.get("validation_results", []),
                        batch_first_blocked_chapter=None, batch_blocking_reasons=(cycle_error,),
                        needs_owner_action=False, retryable=True,
                        project_state_sha256=status.get("project_state_sha256"),
                    )

            if (
                cycle_error is None
                and status.get("status") == "PASS"
                and decision is not None
                and decision.codex_review_due
            ):
                try:
                    preflight_promotion_closure_inputs(
                        repo_root=repo_root,
                        project_root=project.root,
                        manifest=project.manifest,
                        project_state_path=state_path,
                        status_payload=status,
                    )
                except PromotionPreflightError as exc:
                    status = _promotion_preflight_blocked_status(status, exc)

            if cycle_error is None:
                execute_isolated_review = status.get("status") == "PASS"
                if decision is not None:
                    execute_isolated_review = execute_isolated_review and decision.codex_review_due
                quality = run_quality_extensions(
                    project_root=project.root, manifest=project.manifest, project_state=state,
                    candidate_paths=[row.path for row in candidate_rows],
                    execute_isolated_review=execute_isolated_review,
                )
                status = _with_quality_block(status, quality) if quality.status != "PASS" else attach_quality_extension_to_status(status, quality.payload)

            if status.get("status") == "PASS" and decision is not None and not decision.promotion_allowed:
                status = build_status(
                    project_id=status["project_id"], project_path=status["project_path"], branch=status["branch"],
                    workflow_version=status["workflow_version"], validation_profile=status.get("validation_profile"),
                    formal_until_before=formal_until, formal_until_after=formal_until, status="MACHINE_CHECKED",
                    input_commit=status.get("input_commit"), discovered_range=status.get("discovered_range"),
                    processed_range=status.get("processed_range"), first_blocked_chapter=None, blocking_reasons=(),
                    chapter_results=status.get("chapter_results", []), validation_results=status.get("validation_results", []),
                    batch_first_blocked_chapter=None, batch_blocking_reasons=(), needs_owner_action=False, retryable=True,
                    project_state_sha256=status.get("project_state_sha256"),
                )
                status["machine_checkpoint_kind"] = decision.checkpoint_kind
                status["machine_checkpoint_due"] = decision.machine_checkpoint_due
                status["server_codex_due"] = decision.codex_review_due
                status["formal_promotion_deferred"] = True
            if not allow_promotion:
                status = _blocked_only_status(status)
        except ProjectIdentityError as exc:
            mapped = status_for_identity_error(exc)
            status = build_status(
                project_id=project.identity.project_id, project_path=project.identity.project_path, branch=branch,
                input_commit=input_commit,
                workflow_version=effective_workflow_version(project.manifest, state) or str(project.manifest["workflow_version"]),
                validation_profile=project.manifest.get("validation_profile"),
                formal_until_before=int(state.get("formal_until", 0)), formal_until_after=int(state.get("formal_until", 0)),
                status=mapped["status"], blocking_reasons=mapped["blocking_reasons"],
                needs_owner_action=mapped["needs_owner_action"], retryable=False,
            )
        receipt_dir = project.root / project.manifest["receipt_directory"]
        status_path = receipt_dir / "AUTOMATION_STATUS.json"
        if same_fingerprint(status_path, status["fingerprint"]):
            results.append({"project_id": project.identity.project_id, "status": "UNCHANGED", "payload": status})
            continue
        if status["status"] == "IDLE":
            results.append({"project_id": project.identity.project_id, "status": "IDLE", "payload": status, "detail": "NO_MATERIAL_CHANGE"})
            continue
        if status["status"] == "MACHINE_CHECKED":
            write_receipts(
                receipt_dir=receipt_dir,
                status_payload=status,
                run_payload=status,
                failure_payload=None,
            )
        elif status["status"] == "PASS":
            try:
                preflight_successful_promotion(
                    repo_root=repo_root,
                    project_root=project.root,
                    manifest=project.manifest,
                    project_state_path=state_path,
                    status_payload=status,
                )
            except PromotionPreflightError as exc:
                status = _promotion_preflight_blocked_status(status, exc)
                if same_fingerprint(status_path, status["fingerprint"]):
                    results.append({"project_id": project.identity.project_id, "status": "UNCHANGED", "payload": status})
                    continue
                write_receipts(
                    receipt_dir=receipt_dir,
                    status_payload=status,
                    run_payload=None,
                    failure_payload=status,
                )
            else:
                with rollback_project_on_error(project.root):
                    apply_successful_promotion(
                        project_root=project.root,
                        manifest=project.manifest,
                        project_state_path=state_path,
                        status_payload=status,
                    )
                    finalize_promoted_project(
                        repo_root=repo_root,
                        project_root=project.root,
                        manifest=project.manifest,
                        project_state_path=state_path,
                        status_payload=status,
                    )
                    write_receipts(
                        receipt_dir=receipt_dir,
                        status_payload=status,
                        run_payload=status,
                        failure_payload=None,
                    )
        else:
            failure = status if status["status"] in {"BLOCKED", "NEEDS_OWNER", "INTERNAL_ERROR"} else None
            write_receipts(
                receipt_dir=receipt_dir,
                status_payload=status,
                run_payload=None,
                failure_payload=failure,
            )
        results.append({"project_id": project.identity.project_id, "status": status["status"], "payload": status})
    if len(results) > 1:
        raise ProjectIdentityError(f"MULTIPLE_PROJECTS_BOUND_TO_BRANCH:{branch}")
    return results


def run_dispatch_cycle(*, backend: GitBackend, runner_root: Path, reviewer: Any = None, mode: str = "DRY_RUN") -> list[DispatchResult]:
    if mode not in ALLOWED_DISPATCH_MODES:
        raise ValueError(f"INVALID_DISPATCH_MODE:{mode}")
    if mode == "DRY_RUN":
        raise ValueError("DRY_RUN_REQUIRES_READ_ONLY_ENTRYPOINT")
    output: list[DispatchResult] = []
    lock_root = runner_root / "locks"
    with exclusive_lock(lock_root / "dispatcher.lock"):
        backend.fetch()
        for branch in backend.list_candidate_branches():
            project_id = backend.candidate_project_id(branch)
            try:
                assert_safe_branch_name(branch)
                snapshot = backend.prepare_worktree(branch=branch, project_id=branch)
                expected_main_commit = backend.assert_branch_contains_latest_main(snapshot=snapshot)
                projects = [p for p in discover_projects(snapshot.worktree) if p.identity.production_branch == branch]
                if not projects:
                    output.append(DispatchResult("UNKNOWN", branch, "IDLE", None, "NO_BOUND_PROJECT")); continue
                if len(projects) != 1:
                    raise ProjectIdentityError(f"MULTIPLE_PROJECTS_BOUND_TO_BRANCH:{branch}")
                project = projects[0]
                lock_path = lock_root / safe_project_lock_name(project.identity.project_id)
                try:
                    with exclusive_lock(lock_path):
                        rows = dispatch_checked_out_repository(
                            repo_root=snapshot.worktree, branch=branch,
                            input_commit=backend.business_source_commit(snapshot=snapshot), reviewer=reviewer,
                            allow_promotion=mode == "FULL",
                        )
                        material = [row for row in rows if row["status"] not in {"UNCHANGED", "IDLE"}]
                        output_commit = main_commit = None
                        if material:
                            expected = backend.current_remote_commit(branch)
                            output_commit = backend.commit_and_push(
                                snapshot=snapshot, message=f"automation({project.identity.project_id}): validate and promote chapters",
                                expected_remote_commit=expected,
                            )
                        status = rows[0]["status"] if rows else "IDLE"
                        payload = rows[0].get("payload", {}) if rows else {}
                        if status == "PASS" and output_commit:
                            main_commit = backend.fast_forward_main_from_snapshot(snapshot=snapshot, expected_main_commit=expected_main_commit)
                        output.append(DispatchResult(
                            project.identity.project_id, branch, status, output_commit,
                            source_commit=payload.get("source_commit"), fingerprint=payload.get("fingerprint"),
                            first_blocked_chapter=payload.get("first_blocked_chapter"),
                            blocking_reasons=tuple(payload.get("blocking_reasons", [])), main_commit=main_commit,
                        ))
                except LockBusyError as exc:
                    output.append(DispatchResult(project.identity.project_id, branch, "WAITING", None, str(exc)))
            except GitBackendError as exc:
                message = str(exc)
                blocked_prefixes = (
                    "PRODUCTION_BRANCH_NOT_SYNCED_WITH_MAIN:",
                    "WORKTREE_DISK_GUARD:",
                    "RUNNER_QUOTA_EXCEEDED:",
                    "RUNNER_QUOTA_EXCEEDED_AFTER_PREPARE:",
                    "WORKTREE_QUOTA_EXCEEDED:",
                    "WORKTREE_QUOTA_DUPLICATES_CLEANED_RETRY_REQUIRED:",
                    "WORKTREE_QUOTA_DIRTY_PRESERVED:",
                    "WORKTREE_QUOTA_IN_USE_PRESERVED:",
                    "WORKTREE_QUOTA_ORPHAN_PRESERVED:",
                    "PROJECT_WORKTREE_DUPLICATES_CLEANED_RETRY_REQUIRED:",
                    "PROJECT_WORKTREE_DUPLICATE_DIRTY_PRESERVED:",
                    "PROJECT_WORKTREE_DUPLICATE_IN_USE_PRESERVED:",
                    "PROJECT_WORKTREE_DUPLICATE_STATUS_FAILED_PRESERVED:",
                    "PROJECT_WORKTREE_DUPLICATE_REMOVE_FAILED_PRESERVED:",
                    "CACHED_WORKTREE_DIRTY_PRESERVED:",
                )
                status = "BLOCKED" if message.startswith(blocked_prefixes) else "INTERNAL_ERROR"
                retryable_prefixes = (
                    "PRODUCTION_BRANCH_NOT_SYNCED_WITH_MAIN:",
                    "WORKTREE_DISK_GUARD:",
                    "RUNNER_QUOTA_EXCEEDED:",
                    "RUNNER_QUOTA_EXCEEDED_AFTER_PREPARE:",
                    "WORKTREE_QUOTA_DUPLICATES_CLEANED_RETRY_REQUIRED:",
                    "PROJECT_WORKTREE_DUPLICATES_CLEANED_RETRY_REQUIRED:",
                )
                output.append(DispatchResult(
                    project_id or "UNKNOWN", branch, status, None, message,
                    error_type=type(exc).__name__, error_message=message, stage="git",
                    retryable=message.startswith(retryable_prefixes),
                    git_command_summary=message.split(":", 1)[0],
                ))
            except Exception as exc:
                message = str(exc)
                output.append(DispatchResult(
                    project_id or "UNKNOWN", branch, "INTERNAL_ERROR", None, message,
                    error_type=type(exc).__name__, error_message=message, stage="project_dispatch", retryable=False,
                ))
    return output
