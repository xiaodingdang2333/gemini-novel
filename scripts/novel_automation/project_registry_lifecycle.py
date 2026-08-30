from __future__ import annotations

import argparse
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .project_identity import ProjectIdentityError, registry_identities, validate_unique_bindings

REGISTRY_PATH = "workflow/PROJECT_REGISTRY.json"
RECEIPT_ROOT = "workflow/project_lifecycle_receipts"
ACTIVE_REQUIRED_REFS = ("publication_profile_ref", "master_plan_lock_ref", "manifest_ref", "production_branch")
RETIREMENT_TYPES = {"ARCHIVE", "DEACTIVATE"}


@dataclass(frozen=True)
class RegistryTransition:
    project_id: str
    transition_type: str
    receipt_ref: str


def _rows(registry: dict[str, Any]) -> dict[str, dict[str, Any]]:
    projects = registry.get("projects")
    if not isinstance(projects, list):
        raise ProjectIdentityError("REGISTRY_PROJECTS_LIST_REQUIRED")
    result: dict[str, dict[str, Any]] = {}
    for row in projects:
        if not isinstance(row, dict):
            raise ProjectIdentityError("REGISTRY_PROJECT_OBJECT_REQUIRED")
        project_id = row.get("project_id")
        if not isinstance(project_id, str) or not project_id:
            raise ProjectIdentityError("REGISTRY_PROJECT_ID_REQUIRED")
        if project_id in result:
            raise ProjectIdentityError(f"REGISTRY_PROJECT_ID_DUPLICATE:{project_id}")
        result[project_id] = row
    return result


def validate_registry_snapshot(registry: dict[str, Any]) -> None:
    rows = _rows(registry)
    validate_unique_bindings(registry_identities(registry))
    active_branches: dict[str, str] = {}
    for project_id, row in rows.items():
        if row.get("project_status") != "ACTIVE_PRODUCTION":
            continue
        required = {
            "title_status": "CONFIRMED", "branch_role": "PRODUCTION",
        }
        for field, expected in required.items():
            if row.get(field) != expected:
                raise ProjectIdentityError(f"ACTIVE_PROJECT_FIELD_INVALID:{project_id}:{field}:{row.get(field)}")
        # Legacy active rows predate the ref bundle. New ACTIVATE transactions below
        # require all refs; once present, transition comparison makes them monotonic.
        if row.get("lifecycle_transition_receipt_ref"):
            for field in ACTIVE_REQUIRED_REFS:
                if not isinstance(row.get(field), str) or not row[field].strip():
                    raise ProjectIdentityError(f"ACTIVE_PROJECT_REQUIRED_REF_MISSING:{project_id}:{field}")
        branch = row["production_branch"]
        previous = active_branches.get(branch)
        if previous and previous != project_id:
            raise ProjectIdentityError(f"ACTIVE_PRODUCTION_BRANCH_DUPLICATE:{branch}:{previous}:{project_id}")
        active_branches[branch] = project_id


def _receipt_for(candidate_root: Path, row: dict[str, Any], project_id: str) -> tuple[str, dict[str, Any]]:
    ref = row.get("lifecycle_transition_receipt_ref")
    if not isinstance(ref, str) or not ref.startswith(RECEIPT_ROOT + "/"):
        raise ProjectIdentityError(f"LIFECYCLE_TRANSITION_RECEIPT_REQUIRED:{project_id}")
    path = candidate_root / ref
    try:
        receipt = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProjectIdentityError(f"LIFECYCLE_TRANSITION_RECEIPT_INVALID:{project_id}:{ref}") from exc
    if not isinstance(receipt, dict):
        raise ProjectIdentityError(f"LIFECYCLE_TRANSITION_RECEIPT_INVALID:{project_id}:{ref}")
    return ref, receipt


def validate_registry_transition(*, base: dict[str, Any], candidate: dict[str, Any], candidate_root: Path,
                                 expected_base_main_sha: str | None = None) -> list[RegistryTransition]:
    """Compare snapshots. Valid JSON cannot hide a lifecycle rollback."""
    validate_registry_snapshot(base)
    validate_registry_snapshot(candidate)
    before, after = _rows(base), _rows(candidate)
    transitions: list[RegistryTransition] = []
    for project_id, old in before.items():
        if project_id not in after:
            raise ProjectIdentityError(f"REGISTERED_PROJECT_REMOVAL_FORBIDDEN:{project_id}")
        new = after[project_id]
        old_status, new_status = old.get("project_status"), new.get("project_status")
        lifecycle_fields = ("project_status", "production_branch", "branch_role", "title_status")
        changed = any(old.get(field) != new.get(field) for field in lifecycle_fields)
        if old_status == "ACTIVE_PRODUCTION":
            retirement_receipt: tuple[str, dict[str, Any]] | None = None
            if changed and new_status == "INACTIVE_ARCHIVED_IN_MAIN":
                retirement_receipt = _receipt_for(candidate_root, new, project_id)
                if retirement_receipt[1].get("transition_type") not in RETIREMENT_TYPES:
                    raise ProjectIdentityError(f"ACTIVE_PROJECT_ROLLBACK_FORBIDDEN:{project_id}:{old_status}:{new_status}")
                _validate_receipt(retirement_receipt[1], project_id, old_status, new_status, expected_base_main_sha)
            if retirement_receipt is None:
                for field in ACTIVE_REQUIRED_REFS:
                    if old.get(field) and not new.get(field):
                        raise ProjectIdentityError(f"ACTIVE_PROJECT_REQUIRED_REF_REMOVED:{project_id}:{field}")
            if old.get("production_branch") != new.get("production_branch"):
                if new_status == "ACTIVE_PRODUCTION":
                    raise ProjectIdentityError(f"PRODUCTION_BRANCH_BINDING_IMMUTABLE:{project_id}")
            if changed:
                ref, receipt = retirement_receipt or _receipt_for(candidate_root, new, project_id)
                transition_type = receipt.get("transition_type")
                if transition_type not in RETIREMENT_TYPES:
                    raise ProjectIdentityError(f"ACTIVE_PROJECT_ROLLBACK_FORBIDDEN:{project_id}:{old_status}:{new_status}")
                _validate_receipt(receipt, project_id, old_status, new_status, expected_base_main_sha)
                transitions.append(RegistryTransition(project_id, str(transition_type), ref))
        elif old_status in {"PROVISIONAL_RESEARCH", "ACTIVE_PLANNING"} and new_status == "ACTIVE_PRODUCTION":
            ref, receipt = _receipt_for(candidate_root, new, project_id)
            if receipt.get("transition_type") != "ACTIVATE":
                raise ProjectIdentityError(f"ACTIVATION_TRANSACTION_REQUIRED:{project_id}")
            _validate_receipt(receipt, project_id, old_status, new_status, expected_base_main_sha)
            transitions.append(RegistryTransition(project_id, "ACTIVATE", ref))
        elif changed:
            raise ProjectIdentityError(f"UNSUPPORTED_LIFECYCLE_TRANSITION:{project_id}:{old_status}:{new_status}")
    return transitions


def _validate_receipt(receipt: dict[str, Any], project_id: str, from_status: Any, to_status: Any,
                      expected_base_main_sha: str | None) -> None:
    expected = {"schema_version": "1.0", "project_id": project_id, "from_status": from_status,
                "to_status": to_status, "result": "COMMITTED"}
    for field, value in expected.items():
        if receipt.get(field) != value:
            raise ProjectIdentityError(f"LIFECYCLE_TRANSITION_RECEIPT_MISMATCH:{project_id}:{field}")
    reason = receipt.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise ProjectIdentityError(f"LIFECYCLE_TRANSITION_REASON_REQUIRED:{project_id}")
    if expected_base_main_sha and receipt.get("expected_main_sha") != expected_base_main_sha:
        raise ProjectIdentityError(f"LIFECYCLE_EXPECTED_MAIN_SHA_MISMATCH:{project_id}")


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(root), *args], text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, check=False)
    if result.returncode:
        raise SystemExit(f"GIT_COMMAND_FAILED:{' '.join(args)}:{result.stderr.strip()}")
    return result.stdout


def validate_refs(root: Path, base_ref: str, candidate_ref: str, candidate_branch: str | None) -> None:
    base_sha = _git(root, "rev-parse", base_ref).strip()
    base = json.loads(_git(root, "show", f"{base_ref}:{REGISTRY_PATH}"))
    candidate = json.loads(_git(root, "show", f"{candidate_ref}:{REGISTRY_PATH}"))
    changed = _git(root, "diff", "--name-only", base_ref, candidate_ref, "--", REGISTRY_PATH).strip()
    if changed and candidate_branch and candidate_branch.startswith("novel/"):
        raise ProjectIdentityError(f"PROJECT_REGISTRY_MAIN_OWNERSHIP_VIOLATION:{candidate_branch}")
    # Materialize receipt files from candidate ref into a narrow temporary view is
    # unnecessary in CI: candidate_ref is checked out. Refuse a mismatched checkout.
    candidate_sha = _git(root, "rev-parse", candidate_ref).strip()
    head_sha = _git(root, "rev-parse", "HEAD").strip()
    if candidate_sha != head_sha:
        raise ProjectIdentityError("LIFECYCLE_VALIDATOR_CANDIDATE_MUST_BE_CHECKED_OUT")
    validate_registry_transition(base=base, candidate=candidate, candidate_root=root,
                                 expected_base_main_sha=base_sha)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-ref", required=True)
    parser.add_argument("--candidate-ref", default="HEAD")
    parser.add_argument("--candidate-branch")
    args = parser.parse_args()
    try:
        validate_refs(Path.cwd(), args.base_ref, args.candidate_ref, args.candidate_branch)
    except (ProjectIdentityError, json.JSONDecodeError) as exc:
        print(str(exc))
        return 1
    print("PROJECT_REGISTRY_LIFECYCLE_INTEGRITY:PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
