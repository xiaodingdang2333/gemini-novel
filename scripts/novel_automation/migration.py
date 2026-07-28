from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Iterable

from .project_identity import ProjectIdentity, ProjectIdentityError, is_batch_style_branch, validate_unique_bindings


@dataclass(frozen=True)
class MigrationSource:
    branch: str
    role: str
    content_sha256: dict[str, str]


@dataclass(frozen=True)
class ProjectMigrationPlan:
    project_id: str
    project_path: str
    production_branch: str
    sources: tuple[MigrationSource, ...]
    actions: tuple[str, ...]
    status: str


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def build_project_migration_plan(
    *,
    project_id: str,
    project_path: str,
    production_branch: str,
    branch_files: dict[str, dict[str, bytes]],
) -> ProjectMigrationPlan:
    if is_batch_style_branch(production_branch):
        raise ProjectIdentityError(f"BATCH_STYLE_PRODUCTION_BRANCH_FORBIDDEN:{production_branch}")
    sources: list[MigrationSource] = []
    pending_actions: list[str] = []
    seen_paths: dict[str, tuple[str, str]] = {}
    conflicts: list[str] = []
    for branch, files in sorted(branch_files.items()):
        role = "PRODUCTION" if branch == production_branch else "ARCHIVED_NON_PRODUCTION"
        hashes = {path: sha256_bytes(content) for path, content in sorted(files.items())}
        sources.append(MigrationSource(branch=branch, role=role, content_sha256=hashes))
        for path, digest in hashes.items():
            previous = seen_paths.get(path)
            if previous and previous[1] != digest:
                conflicts.append(f"CONTENT_CONFLICT:{path}:{previous[0]}:{branch}")
            else:
                seen_paths[path] = (branch, digest)
        if branch != production_branch:
            pending_actions.append(f"MIGRATE_UNIQUE_CONTENT:{branch}->{production_branch}")
            pending_actions.append(f"ARCHIVE_BRANCH:{branch}")
    if conflicts:
        actions = conflicts
        status = "NEEDS_OWNER"
    else:
        actions = pending_actions
        status = "READY"
    return ProjectMigrationPlan(
        project_id=project_id,
        project_path=project_path.rstrip("/"),
        production_branch=production_branch,
        sources=tuple(sources),
        actions=tuple(actions),
        status=status,
    )


def standard_status_for_drafts(*, formal_until: int, draft_chapters: Iterable[int]) -> tuple[str, tuple[str, ...]]:
    numbers = sorted(set(int(number) for number in draft_chapters))
    next_chapter = formal_until + 1
    future = [number for number in numbers if number >= next_chapter]
    if not future:
        return "IDLE", ()
    expected = list(range(next_chapter, max(future) + 1))
    if future != expected:
        return "BLOCKED", ("MISSING_CONTIGUOUS_CHAPTER",)
    return "WAITING", ()


def resolve_owner_selected_content(
    *,
    branch_files: dict[str, dict[str, bytes]],
    owner_selected_sources: dict[str, str],
) -> dict[str, bytes]:
    """Merge files, requiring an explicit owner choice for differing copies."""
    all_paths = sorted({path for files in branch_files.values() for path in files})
    resolved: dict[str, bytes] = {}
    for path in all_paths:
        candidates = [(branch, files[path]) for branch, files in branch_files.items() if path in files]
        unique = {content for _, content in candidates}
        if len(unique) == 1:
            resolved[path] = candidates[0][1]
            continue
        selected_branch = owner_selected_sources.get(path)
        if selected_branch is None:
            raise ProjectIdentityError(f"CONTENT_CONFLICT_OWNER_DECISION_REQUIRED:{path}")
        selected = dict(candidates).get(selected_branch)
        if selected is None:
            raise ProjectIdentityError(f"OWNER_SELECTED_SOURCE_MISSING:{path}:{selected_branch}")
        resolved[path] = selected
    return resolved


def merge_registry_projects(
    *,
    existing_registry: dict[str, Any],
    manifests: Iterable[dict[str, Any]],
) -> dict[str, Any]:
    existing_rows = existing_registry.get("projects", [])
    if not isinstance(existing_rows, list):
        raise ProjectIdentityError("REGISTRY_PROJECTS_LIST_REQUIRED")
    by_id: dict[str, dict[str, Any]] = {}
    for row in existing_rows:
        if not isinstance(row, dict) or not isinstance(row.get("project_id"), str):
            raise ProjectIdentityError("REGISTRY_PROJECT_OBJECT_REQUIRED")
        by_id[row["project_id"]] = dict(row)
    identities: list[ProjectIdentity] = []
    for manifest in manifests:
        identity = ProjectIdentity(
            project_id=str(manifest["project_id"]),
            project_path=str(manifest["project_path"]).rstrip("/"),
            production_branch=str(manifest["production_branch"]),
            branch_role=str(manifest.get("branch_role", "PRODUCTION")),
        )
        identities.append(identity)
        row = by_id.get(identity.project_id, {})
        row.update({
            "project_id": identity.project_id,
            "project_path": identity.project_path,
            "production_branch": identity.production_branch,
            "branch_role": identity.branch_role,
            "automation_manifest_ref": f"{identity.project_path}/工程元数据/AUTOMATION_MANIFEST.json",
            "automation_enabled": bool(manifest.get("enabled")),
        })
        by_id[identity.project_id] = row
    validate_unique_bindings(identities)
    result = dict(existing_registry)
    result["schema_version"] = "3.0"
    result["semantics"] = "UNIQUE_PROJECT_TO_PRODUCTION_BRANCH_REGISTRY"
    result["projects"] = [by_id[key] for key in sorted(by_id)]
    return result


def write_migration_plan(path: Path, plan: ProjectMigrationPlan) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(plan), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
