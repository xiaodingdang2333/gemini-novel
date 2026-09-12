from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from .project_identity import ProjectIdentityError

POLICY_REF = "workflow/current/PRODUCTION_CONTROL_PLANE_ACTIVATION_POLICY.json"
RECEIPT_REF = "工程元数据/PRODUCTION_CONTROL_PLANE_ACTIVATION.json"
PRODUCTION_ARTIFACT_DIRS = ("草稿", "章节合同", "章节授权", "章节审查")
NON_PRODUCTION_PLACEHOLDER_BASENAMES = {".gitkeep", "说明.md"}
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def _git(repo_root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo_root), "-c", "core.quotePath=false", *args],
        check=check,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )


def _parse_time(value: object) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def _load_json(path: Path, code: str) -> dict[str, Any]:
    if not path.is_file():
        raise ProjectIdentityError(f"{code}:{path.as_posix()}")
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ProjectIdentityError(f"{code}:{path.as_posix()}:{exc.msg}") from exc
    if not isinstance(value, dict):
        raise ProjectIdentityError(f"{code}:{path.as_posix()}:JSON_OBJECT_REQUIRED")
    return value


def _registry_row(registry: dict[str, Any], project_id: str) -> dict[str, Any]:
    rows = [row for row in registry.get("projects", []) if isinstance(row, dict) and row.get("project_id") == project_id]
    if len(rows) != 1:
        raise ProjectIdentityError(f"PRODUCTION_CONTROL_PLANE_REGISTRY_COUNT_INVALID:{project_id}:{len(rows)}")
    return rows[0]


def _require_active_binding(row: dict[str, Any], *, project_id: str, branch: str, title: str) -> None:
    expected = {
        "title_status": "CONFIRMED",
        "project_status": "ACTIVE_PRODUCTION",
        "branch_role": "PRODUCTION",
        "production_branch": branch,
        "title": title,
    }
    mismatches = {key: {"expected": value, "actual": row.get(key)} for key, value in expected.items() if row.get(key) != value}
    if mismatches:
        raise ProjectIdentityError(
            "PRODUCTION_CONTROL_PLANE_REGISTRY_BINDING_INVALID:"
            + json.dumps({"project_id": project_id, "mismatches": mismatches}, ensure_ascii=False, sort_keys=True)
        )


def _assert_ancestor(repo_root: Path, ancestor: str, descendant: str, code: str) -> None:
    result = _git(repo_root, "merge-base", "--is-ancestor", ancestor, descendant, check=False)
    if result.returncode != 0:
        raise ProjectIdentityError(f"{code}:{ancestor}:{descendant}")


def _first_added_commit(repo_root: Path, pathspec: str) -> str | None:
    """Return the first commit that adds a real production artifact under pathspec.

    Repository bootstrap may create layout placeholders such as `.gitkeep` or `说明.md`
    before P7 activation. Those files are layout metadata, not chapter-production
    artifacts, and therefore must not participate in activation ordering checks.
    """
    result = _git(repo_root, "log", "--reverse", "--format=%H", "--diff-filter=A", "--", pathspec)
    for line in result.stdout.splitlines():
        sha = line.strip()
        if not HEX40.fullmatch(sha):
            continue
        added_paths = [
            path.strip()
            for path in _git(
                repo_root,
                "diff-tree",
                "--root",
                "--no-commit-id",
                "--name-only",
                "--diff-filter=A",
                "-r",
                sha,
                "--",
                pathspec,
            ).stdout.splitlines()
            if path.strip()
        ]
        real_paths = [
            path
            for path in added_paths
            if Path(path).name not in NON_PRODUCTION_PLACEHOLDER_BASENAMES
        ]
        if real_paths:
            return sha
    return None


def _validate_activation_paths(repo_root: Path, activation_commit: str, project_path: str, project_id: str) -> list[str]:
    parent_row = _git(repo_root, "rev-list", "--parents", "-n", "1", activation_commit).stdout.strip().split()
    if len(parent_row) != 2:
        raise ProjectIdentityError(f"PRODUCTION_CONTROL_PLANE_ACTIVATION_COMMIT_NOT_SINGLE_PARENT:{activation_commit}")

    changed = [
        line.strip()
        for line in _git(repo_root, "diff-tree", "--no-commit-id", "--name-only", "-r", activation_commit).stdout.splitlines()
        if line.strip()
    ]
    if "workflow/PROJECT_REGISTRY.json" not in changed:
        raise ProjectIdentityError(f"PRODUCTION_CONTROL_PLANE_ACTIVATION_REGISTRY_CHANGE_MISSING:{activation_commit}")

    allowed = {
        "CURRENT.json",
        "workflow/PROJECT_REGISTRY.json",
        "workflow/current/EFFECTIVE_RULESET.json",
        f"{project_path}/00_PROJECT.json",
        f"{project_path}/工程元数据/AUTOMATION_MANIFEST.json",
        f"{project_path}/工程元数据/PROJECT_STATE.json",
        f"{project_path}/状态卡/PROJECT_STATUS_CARD.json",
    }
    forbidden_prefixes = tuple(f"{project_path}/{name}/" for name in ("草稿", "正文", "章节合同", "章节授权", "章节审查"))
    forbidden = [path for path in changed if path.startswith(forbidden_prefixes)]
    if forbidden:
        raise ProjectIdentityError(
            "PRODUCTION_CONTROL_PLANE_ACTIVATION_CONTAINS_PRODUCTION_ARTIFACTS:"
            + json.dumps(forbidden, ensure_ascii=False)
        )
    lifecycle_receipt_prefix = f"workflow/project_lifecycle_receipts/{project_id}/"
    activation_receipt_re = re.compile(r"^ACTIVATE_[0-9a-f]{24}\.json$")
    unexpected = [
        path
        for path in changed
        if path not in allowed
        and not (
            path.startswith(lifecycle_receipt_prefix)
            and activation_receipt_re.fullmatch(path[len(lifecycle_receipt_prefix):])
        )
    ]
    if unexpected:
        raise ProjectIdentityError(
            "PRODUCTION_CONTROL_PLANE_ACTIVATION_NOT_CONTROL_ONLY:"
            + json.dumps(unexpected, ensure_ascii=False)
        )
    return changed


def validate_production_control_plane_activation(
    *,
    repo_root: Path,
    project_root: Path,
    registry: dict[str, Any],
    project_id: str,
    project_path: str,
    production_branch: str,
) -> dict[str, Any]:
    """Validate the future-only P6->P7 control-plane activation invariant.

    Projects confirmed before the policy effective time are deliberately grandfathered.
    For later projects, Git history must prove that main knew the production binding before
    any chapter-production artifact was first committed.
    """
    policy = _load_json(repo_root / POLICY_REF, "PRODUCTION_CONTROL_PLANE_POLICY_MISSING_OR_INVALID")
    if policy.get("status") != "CANONICAL_ACTIVE":
        raise ProjectIdentityError("PRODUCTION_CONTROL_PLANE_POLICY_NOT_ACTIVE")

    effective_at = _parse_time(policy.get("gate_effective_at"))
    if effective_at is None:
        raise ProjectIdentityError("PRODUCTION_CONTROL_PLANE_POLICY_EFFECTIVE_AT_INVALID")

    brief_path = project_root / "工程元数据/PROJECT_BRIEF.json"
    if not brief_path.is_file():
        return {"required": False, "result": "NOT_APPLICABLE_NO_PROJECT_BRIEF"}
    brief = _load_json(brief_path, "PRODUCTION_CONTROL_PLANE_PROJECT_BRIEF_INVALID")
    confirmed_at = _parse_time(brief.get("confirmed_at"))
    if confirmed_at is None or confirmed_at < effective_at:
        return {
            "required": False,
            "result": "GRANDFATHERED",
            "confirmed_at": brief.get("confirmed_at"),
            "gate_effective_at": policy.get("gate_effective_at"),
        }

    current_row = _registry_row(registry, project_id)
    title = str(current_row.get("title") or "").strip()
    if not title:
        raise ProjectIdentityError(f"PRODUCTION_CONTROL_PLANE_CONFIRMED_TITLE_MISSING:{project_id}")
    _require_active_binding(current_row, project_id=project_id, branch=production_branch, title=title)

    receipt = _load_json(project_root / RECEIPT_REF, "PRODUCTION_CONTROL_PLANE_ACTIVATION_RECEIPT_MISSING_OR_INVALID")
    expected_receipt = {
        "schema_version": "1.0",
        "project_id": project_id,
        "project_path": project_path,
        "status": "PASS",
        "registry_ref": "workflow/PROJECT_REGISTRY.json",
        "production_branch": production_branch,
        "confirmed_title": title,
        "control_plane_only": True,
    }
    receipt_mismatch = {
        key: {"expected": value, "actual": receipt.get(key)}
        for key, value in expected_receipt.items()
        if receipt.get(key) != value
    }
    if receipt_mismatch:
        raise ProjectIdentityError(
            "PRODUCTION_CONTROL_PLANE_ACTIVATION_RECEIPT_MISMATCH:"
            + json.dumps(receipt_mismatch, ensure_ascii=False, sort_keys=True)
        )

    activation_commit = str(receipt.get("activation_main_commit") or "").strip().lower()
    if not HEX40.fullmatch(activation_commit):
        raise ProjectIdentityError(f"PRODUCTION_CONTROL_PLANE_ACTIVATION_COMMIT_INVALID:{activation_commit}")
    if _git(repo_root, "cat-file", "-e", f"{activation_commit}^{{commit}}", check=False).returncode != 0:
        raise ProjectIdentityError(f"PRODUCTION_CONTROL_PLANE_ACTIVATION_COMMIT_MISSING:{activation_commit}")

    _assert_ancestor(repo_root, activation_commit, "origin/main", "PRODUCTION_CONTROL_PLANE_MAIN_ANCESTRY_INVALID")
    _assert_ancestor(repo_root, activation_commit, "HEAD", "PRODUCTION_CONTROL_PLANE_BRANCH_ANCESTRY_INVALID")
    changed_paths = _validate_activation_paths(repo_root, activation_commit, project_path, project_id)

    show = _git(repo_root, "show", f"{activation_commit}:workflow/PROJECT_REGISTRY.json").stdout
    try:
        activation_registry = json.loads(show)
    except json.JSONDecodeError as exc:
        raise ProjectIdentityError("PRODUCTION_CONTROL_PLANE_ACTIVATION_REGISTRY_INVALID_JSON") from exc
    activation_row = _registry_row(activation_registry, project_id)
    _require_active_binding(activation_row, project_id=project_id, branch=production_branch, title=title)

    first_artifacts: dict[str, str] = {}
    for directory in PRODUCTION_ARTIFACT_DIRS:
        first = _first_added_commit(repo_root, f"{project_path}/{directory}")
        if first is None:
            continue
        first_artifacts[directory] = first
        if first == activation_commit:
            raise ProjectIdentityError(
                f"PRODUCTION_CONTROL_PLANE_ACTIVATION_NOT_BEFORE_FIRST_ARTIFACT:{directory}:{first}"
            )
        _assert_ancestor(
            repo_root,
            activation_commit,
            first,
            f"PRODUCTION_CONTROL_PLANE_ACTIVATION_AFTER_FIRST_ARTIFACT:{directory}",
        )

    return {
        "required": True,
        "result": "PASS",
        "gate_effective_at": policy.get("gate_effective_at"),
        "confirmed_at": brief.get("confirmed_at"),
        "activation_main_commit": activation_commit,
        "production_branch": production_branch,
        "changed_paths": changed_paths,
        "first_production_artifact_commits": first_artifacts,
    }
