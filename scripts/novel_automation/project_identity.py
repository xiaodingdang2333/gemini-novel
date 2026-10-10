from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

BATCH_BRANCH_PATTERNS = (
    re.compile(r"-ch\d{3}(?:-ch\d{3})?$", re.IGNORECASE),
    re.compile(r"-(?:batch|volume|fix|rewrite|finalize|review|qa)(?:-|$)", re.IGNORECASE),
)
DATE_ONLY_BRANCH_PATTERN = re.compile(r"^novel/\d{4}(?:-?\d{2}){1,2}$")
RESERVED_PRODUCTION_SEGMENTS = {"agent", "feat", "feature", "fix", "release", "hotfix"}

ALLOWED_BRANCH_ROLES = {"PRODUCTION", "NON_PRODUCTION", "ARCHIVED_NON_PRODUCTION"}
PROJECT_STATUSES = {"ACTIVE_PRODUCTION", "INACTIVE_ARCHIVED_IN_MAIN"}
NON_PRODUCTION_REGISTRY_STATUSES = {"PROVISIONAL_RESEARCH", "ACTIVE_PLANNING"}
NON_PRODUCTION_REGISTRY_ROLES = {"PROVISIONAL_NON_PRODUCTION", "NON_PRODUCTION"}


@dataclass(frozen=True)
class ProjectIdentity:
    project_id: str
    project_path: str
    production_branch: str | None
    branch_role: str = "PRODUCTION"
    title: str | None = None
    project_status: str = "ACTIVE_PRODUCTION"


class ProjectIdentityError(ValueError):
    """Raised when project identity or branch ownership is ambiguous."""


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as exc:
        raise ProjectIdentityError(f"MISSING_FILE:{path}") from exc
    except json.JSONDecodeError as exc:
        raise ProjectIdentityError(f"INVALID_JSON:{path}:{exc.msg}") from exc
    if not isinstance(value, dict):
        raise ProjectIdentityError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def is_batch_style_branch(branch: str) -> bool:
    return any(pattern.search(branch) for pattern in BATCH_BRANCH_PATTERNS)


def is_forbidden_production_branch(branch: str) -> bool:
    """Reject temporary, batch, and date-only names from production routing."""
    if not branch.startswith("novel/"):
        return True
    suffix = branch.removeprefix("novel/")
    return (
        not suffix
        or suffix.split("/", 1)[0].casefold() in RESERVED_PRODUCTION_SEGMENTS
        or DATE_ONLY_BRANCH_PATTERN.fullmatch(branch) is not None
        or is_batch_style_branch(branch)
    )


def _safe_title_slug(title: str) -> str:
    """Return the confirmed title unchanged, subject only to Git ref safety.

    The production policy names the branch from the confirmed book title. In
    particular, punctuation such as a full-width question mark is part of that
    identity and must not be silently slugified away.
    """
    normalized = unicodedata.normalize("NFC", title).strip()
    if not normalized:
        raise ProjectIdentityError("CONFIRMED_BOOK_TITLE_MISSING")
    if len(normalized) > 15:
        raise ProjectIdentityError(f"BOOK_TITLE_EXCEEDS_PLATFORM_MAXIMUM:{normalized}:{len(normalized)}>15")
    if "/" in normalized or normalized in {".", ".."}:
        raise ProjectIdentityError(f"INVALID_CONFIRMED_BOOK_TITLE_FOR_BRANCH:{title}")
    if normalized.isascii():
        parts: list[str] = []
        separator_pending = False
        for char in normalized:
            if char.isalnum() or char == "_":
                if separator_pending and parts:
                    parts.append("-")
                parts.append(char)
                separator_pending = False
            else:
                separator_pending = True
        normalized = "".join(parts).strip("-")
    if any(char in normalized for char in "~^:*?[\\") or any(ord(char) < 32 for char in normalized):
        raise ProjectIdentityError(f"INVALID_CONFIRMED_BOOK_TITLE_FOR_BRANCH:{title}")
    if normalized.endswith(".") or normalized.endswith(".lock"):
        raise ProjectIdentityError(f"INVALID_CONFIRMED_BOOK_TITLE_FOR_BRANCH:{title}")
    return normalized


def expected_production_branch(title: str) -> str:
    branch = f"novel/{_safe_title_slug(title)}"
    if is_forbidden_production_branch(branch):
        raise ProjectIdentityError(f"FORBIDDEN_PRODUCTION_BRANCH_NAME:{branch}")
    return branch


def identity_from_manifest(manifest: dict[str, Any]) -> ProjectIdentity:
    missing = [
        key
        for key in ("project_id", "project_path")
        if not isinstance(manifest.get(key), str) or not manifest[key].strip()
    ]
    if missing:
        raise ProjectIdentityError("MANIFEST_IDENTITY_FIELDS_MISSING:" + ",".join(missing))

    project_status = manifest.get("project_status", "ACTIVE_PRODUCTION")
    if project_status not in PROJECT_STATUSES:
        raise ProjectIdentityError(f"INVALID_PROJECT_STATUS:{project_status}")

    role = manifest.get(
        "branch_role",
        "ARCHIVED_NON_PRODUCTION" if project_status == "INACTIVE_ARCHIVED_IN_MAIN" else "PRODUCTION",
    )
    if role not in ALLOWED_BRANCH_ROLES:
        raise ProjectIdentityError(f"INVALID_BRANCH_ROLE:{role}")

    branch = manifest.get("production_branch")
    if project_status == "ACTIVE_PRODUCTION" and (
        not isinstance(branch, str) or not branch.strip()
    ):
        raise ProjectIdentityError("ACTIVE_PROJECT_PRODUCTION_BRANCH_REQUIRED")
    if project_status == "INACTIVE_ARCHIVED_IN_MAIN" and branch not in (None, ""):
        raise ProjectIdentityError("INACTIVE_PROJECT_MUST_NOT_HAVE_PRODUCTION_BRANCH")
    if role == "PRODUCTION" and isinstance(branch, str) and is_forbidden_production_branch(branch):
        raise ProjectIdentityError(f"FORBIDDEN_PRODUCTION_BRANCH_NAME:{branch}")

    title = manifest.get("title")
    if title is not None and (not isinstance(title, str) or not title.strip()):
        raise ProjectIdentityError("INVALID_BOOK_TITLE")

    return ProjectIdentity(
        project_id=manifest["project_id"],
        project_path=manifest["project_path"].rstrip("/"),
        production_branch=branch or None,
        branch_role=role,
        title=title.strip() if isinstance(title, str) else None,
        project_status=project_status,
    )


def registry_identities(registry: dict[str, Any]) -> list[ProjectIdentity]:
    projects = registry.get("projects")
    if not isinstance(projects, list):
        raise ProjectIdentityError("REGISTRY_PROJECTS_LIST_REQUIRED")

    identities: list[ProjectIdentity] = []
    for item in projects:
        if not isinstance(item, dict):
            raise ProjectIdentityError("REGISTRY_PROJECT_OBJECT_REQUIRED")

        project_status = item.get("project_status")
        if project_status in NON_PRODUCTION_REGISTRY_STATUSES:
            branch = item.get("production_branch")
            if branch not in (None, ""):
                raise ProjectIdentityError(
                    f"NON_PRODUCTION_PROJECT_MUST_NOT_HAVE_PRODUCTION_BRANCH:{item.get('project_id')}"
                )
            role = item.get("branch_role")
            if role not in NON_PRODUCTION_REGISTRY_ROLES:
                raise ProjectIdentityError(f"INVALID_NON_PRODUCTION_BRANCH_ROLE:{role}")
            continue

        if "production_branch" not in item and project_status != "INACTIVE_ARCHIVED_IN_MAIN":
            continue
        identities.append(identity_from_manifest(item))
    return identities


def validate_unique_bindings(identities: Iterable[ProjectIdentity]) -> None:
    by_id: dict[str, ProjectIdentity] = {}
    by_path: dict[str, ProjectIdentity] = {}
    by_branch: dict[str, ProjectIdentity] = {}

    for identity in identities:
        if identity.branch_role != "PRODUCTION":
            continue

        previous = by_id.get(identity.project_id)
        if previous and previous != identity:
            raise ProjectIdentityError(
                f"MULTIPLE_PRODUCTION_BRANCHES_FOR_PROJECT:{identity.project_id}:"
                f"{previous.production_branch}:{identity.production_branch}"
            )
        by_id[identity.project_id] = identity

        previous = by_path.get(identity.project_path)
        if previous and previous.project_id != identity.project_id:
            raise ProjectIdentityError(
                f"MULTIPLE_PROJECTS_FOR_PATH:{identity.project_path}:"
                f"{previous.project_id}:{identity.project_id}"
            )
        if previous and previous.production_branch != identity.production_branch:
            raise ProjectIdentityError(
                f"MULTIPLE_PRODUCTION_BRANCHES_FOR_PATH:{identity.project_path}:"
                f"{previous.production_branch}:{identity.production_branch}"
            )
        by_path[identity.project_path] = identity

        previous = by_branch.get(identity.production_branch)
        if previous and previous.project_id != identity.project_id:
            raise ProjectIdentityError(
                f"PRODUCTION_BRANCH_BOUND_TO_MULTIPLE_PROJECTS:{identity.production_branch}:"
                f"{previous.project_id}:{identity.project_id}"
            )
        by_branch[identity.production_branch] = identity


def validate_three_way_binding(
    *,
    registry_identity: ProjectIdentity,
    manifest_identity: ProjectIdentity,
    project_state: dict[str, Any],
    current_branch: str,
) -> None:
    state_branch = project_state.get("branch")
    if registry_identity.project_status == "INACTIVE_ARCHIVED_IN_MAIN":
        if state_branch not in (None, ""):
            raise ProjectIdentityError("INACTIVE_PROJECT_STATE_MUST_NOT_HAVE_BRANCH")
        if manifest_identity.project_status != registry_identity.project_status:
            raise ProjectIdentityError("PROJECT_STATUS_MISMATCH:manifest")
        if manifest_identity.production_branch is not None:
            raise ProjectIdentityError("INACTIVE_MANIFEST_MUST_NOT_HAVE_PRODUCTION_BRANCH")
        return
    if not isinstance(state_branch, str) or not state_branch:
        raise ProjectIdentityError("PROJECT_STATE_BRANCH_MISSING")

    expected = registry_identity
    if expected.title:
        expected_title_branch = expected_production_branch(expected.title)
        if expected.production_branch != expected_title_branch:
            raise ProjectIdentityError(
                f"BOOK_TITLE_PRODUCTION_BRANCH_REQUIRED:{expected.project_id}:"
                f"{expected_title_branch}:{expected.production_branch}"
            )

    candidates = {
        "registry": expected,
        "manifest": manifest_identity,
    }
    for source, identity in candidates.items():
        if identity.project_id != expected.project_id:
            raise ProjectIdentityError(f"PROJECT_ID_MISMATCH:{source}")
        if identity.project_path != expected.project_path:
            raise ProjectIdentityError(f"PROJECT_PATH_MISMATCH:{source}")
        if identity.production_branch != expected.production_branch:
            raise ProjectIdentityError(f"PRODUCTION_BRANCH_MISMATCH:{source}")
        if source == "manifest" and identity.title and identity.title != expected.title:
            raise ProjectIdentityError(f"BOOK_TITLE_MISMATCH:{source}:{expected.title}:{identity.title}")

    for source, branch in (("state", state_branch), ("current", current_branch)):
        if branch != expected.production_branch:
            raise ProjectIdentityError(
                f"PRODUCTION_BRANCH_MISMATCH:{source}:{expected.production_branch}:{branch}"
            )


def status_for_identity_error(error: ProjectIdentityError) -> dict[str, Any]:
    reason = str(error).split(":", 1)[0]
    needs_owner = reason in {
        "MULTIPLE_PRODUCTION_BRANCHES_FOR_PROJECT",
        "MULTIPLE_PRODUCTION_BRANCHES_FOR_PATH",
        "PRODUCTION_BRANCH_BOUND_TO_MULTIPLE_PROJECTS",
        "PROJECT_ID_MISMATCH",
        "PROJECT_PATH_MISMATCH",
        "PRODUCTION_BRANCH_MISMATCH",
        "BOOK_TITLE_PRODUCTION_BRANCH_REQUIRED",
        "BOOK_TITLE_MISMATCH",
        "REGISTRY_CONFIRMED_BOOK_TITLE_REQUIRED",
    }
    return {
        "status": "NEEDS_OWNER" if needs_owner else "BLOCKED",
        "blocking_reasons": [str(error)],
        "needs_owner_action": needs_owner,
    }
