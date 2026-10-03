from __future__ import annotations

import argparse
import hashlib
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
RECEIPT_IDENTITY_FIELDS = (
    "schema_version", "transition_type", "project_id", "from_status", "to_status",
    "expected_main_sha", "reason", "production_branch",
)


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


def lifecycle_transaction_id(receipt: dict[str, Any]) -> str:
    identity = {field: receipt.get(field) for field in RECEIPT_IDENTITY_FIELDS}
    encoded = json.dumps(identity, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:24]


def lifecycle_receipt_ref(receipt: dict[str, Any]) -> str:
    project_id = receipt.get("project_id")
    transition_type = receipt.get("transition_type")
    transaction_id = lifecycle_transaction_id(receipt)
    return f"{RECEIPT_ROOT}/{project_id}/{transition_type}_{transaction_id}.json"


def validate_registry_transition(*, base: dict[str, Any], candidate: dict[str, Any], candidate_root: Path,
                                 expected_base_main_sha: str | None = None) -> list[RegistryTransition]:
    """Compare snapshots. Valid JSON cannot hide a lifecycle rollback."""
    validate_registry_snapshot(candidate)
    repairs: list[RegistryTransition] = []
    try:
        validate_registry_snapshot(base)
    except ProjectIdentityError as exc:
        if str(exc) != "INVALID_NON_PRODUCTION_BRANCH_ROLE:None":
            raise
        base, repairs = _repair_missing_provisional_roles(
            base, candidate, candidate_root, expected_base_main_sha,
        )
        validate_registry_snapshot(base)
    before, after = _rows(base), _rows(candidate)
    transitions: list[RegistryTransition] = list(repairs)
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
                _validate_receipt(
                    retirement_receipt[1], project_id, old_status, new_status, expected_base_main_sha,
                    receipt_ref=retirement_receipt[0], transition_types=RETIREMENT_TYPES,
                    production_branch=old.get("production_branch"),
                )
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
                _validate_receipt(
                    receipt, project_id, old_status, new_status, expected_base_main_sha,
                    receipt_ref=ref, transition_types=RETIREMENT_TYPES,
                    production_branch=old.get("production_branch"),
                )
                transitions.append(RegistryTransition(project_id, str(transition_type), ref))
        elif ((old_status == "PROVISIONAL_RESEARCH" and new_status == "ACTIVE_PLANNING")
              or (old_status == new_status == "ACTIVE_PLANNING"
                  and not old.get("lifecycle_transition_receipt_ref")
                  and new.get("lifecycle_transition_receipt_ref"))):
            # Planning admission never grants production rights or changes identity.
            for field in set(old) | set(new):
                if field not in {"project_status", "lifecycle_transition_receipt_ref"} and old.get(field) != new.get(field):
                    raise ProjectIdentityError(f"PLANNING_ADMISSION_SCOPE_INVALID:{project_id}:{field}")
            ref, receipt = _receipt_for(candidate_root, new, project_id)
            planning_type = "ADMIT_PLANNING" if old_status != new_status else "REPAIR_PLANNING_ADMISSION"
            _validate_receipt(
                receipt, project_id, old_status, new_status, expected_base_main_sha,
                receipt_ref=ref, transition_types={planning_type},
            )
            authority_path = candidate_root / "migration/OWNER_OPERATOR_DELEGATION.json"
            if (receipt.get("actor") != "CODEX_OWNER_DELEGATE" or receipt.get("explicit") is not True
                    or not authority_path.is_file()
                    or receipt.get("delegation_authority_sha256") != hashlib.sha256(authority_path.read_bytes()).hexdigest()):
                raise ProjectIdentityError(f"PLANNING_ADMISSION_AUTHORITY_INVALID:{project_id}")
            transitions.append(RegistryTransition(project_id, planning_type, ref))
        elif old_status in {"PROVISIONAL_RESEARCH", "ACTIVE_PLANNING"} and new_status == "ACTIVE_PRODUCTION":
            ref, receipt = _receipt_for(candidate_root, new, project_id)
            if receipt.get("transition_type") != "ACTIVATE":
                raise ProjectIdentityError(f"ACTIVATION_TRANSACTION_REQUIRED:{project_id}")
            _validate_receipt(
                receipt, project_id, old_status, new_status, expected_base_main_sha,
                receipt_ref=ref, transition_types={"ACTIVATE"},
                production_branch=new.get("production_branch"),
            )
            transitions.append(RegistryTransition(project_id, "ACTIVATE", ref))
        elif changed:
            raise ProjectIdentityError(f"UNSUPPORTED_LIFECYCLE_TRANSITION:{project_id}:{old_status}:{new_status}")
    return transitions


def _repair_missing_provisional_roles(
    base: dict[str, Any], candidate: dict[str, Any], root: Path, expected_sha: str | None,
) -> tuple[dict[str, Any], list[RegistryTransition]]:
    """Admit an exact, authorized metadata repair without changing lifecycle state."""
    normalized = json.loads(json.dumps(base))
    after = _rows(candidate)
    repairs: list[RegistryTransition] = []
    digest = hashlib.sha256(json.dumps(base, ensure_ascii=False, sort_keys=True,
                                      separators=(",", ":")).encode()).hexdigest()
    for old in normalized["projects"]:
        if old.get("project_status") not in {"PROVISIONAL_RESEARCH", "ACTIVE_PLANNING"} or old.get("branch_role") is not None:
            continue
        project_id = old["project_id"]
        new = after.get(project_id, {})
        ref = str(new.get("registry_metadata_repair_receipt_ref") or "")
        expected_new = {**old, "branch_role": "PROVISIONAL_NON_PRODUCTION",
                        "registry_metadata_repair_receipt_ref": ref}
        if (new != expected_new or old.get("production_branch") not in (None, "")
                or not ref.startswith(RECEIPT_ROOT + "/") or ".." in Path(ref).parts):
            raise ProjectIdentityError(f"PROVISIONAL_METADATA_REPAIR_SCOPE_INVALID:{project_id}")
        try:
            receipt = json.loads((root / ref).read_text(encoding="utf-8"))
            authority_raw = (root / "migration/OWNER_OPERATOR_DELEGATION.json").read_bytes()
            authority = json.loads(authority_raw)
        except (OSError, ValueError) as exc:
            raise ProjectIdentityError(f"PROVISIONAL_METADATA_REPAIR_AUTHORITY_MISSING:{project_id}") from exc
        expected = {"schema_version": "1.0", "transition_type": "PROVISIONAL_METADATA_REPAIR",
                    "project_id": project_id, "expected_main_sha": expected_sha,
                    "base_registry_canonical_sha256": digest, "from_status": old["project_status"],
                    "to_status": old["project_status"], "field": "branch_role", "old_value": None,
                    "new_value": "PROVISIONAL_NON_PRODUCTION", "actor": "CODEX_OWNER_DELEGATE",
                    "explicit": True, "result": "COMMITTED",
                    "delegation_authority_sha256": hashlib.sha256(authority_raw).hexdigest()}
        if (not expected_sha or any(receipt.get(k) != v for k, v in expected.items())
                or not str(receipt.get("reason") or "").strip()
                or authority.get("status") != "OWNER_EXPLICITLY_AUTHORIZED"
                or authority.get("quality_gates_still_mandatory") is not True):
            raise ProjectIdentityError(f"PROVISIONAL_METADATA_REPAIR_RECEIPT_INVALID:{project_id}")
        old["branch_role"] = "PROVISIONAL_NON_PRODUCTION"
        repairs.append(RegistryTransition(project_id, "PROVISIONAL_METADATA_REPAIR", ref))
    if not repairs:
        raise ProjectIdentityError("PROVISIONAL_METADATA_REPAIR_REQUIRED")
    return normalized, repairs


def validate_lifecycle_receipt(receipt: dict[str, Any], project_id: str, from_status: Any, to_status: Any,
                               expected_base_main_sha: str | None, *, receipt_ref: str | None = None,
                               transition_types: set[str] | None = None,
                               production_branch: str | None = None) -> None:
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
    transition_type = receipt.get("transition_type")
    if transition_types is not None and transition_type not in transition_types:
        raise ProjectIdentityError(f"LIFECYCLE_TRANSITION_TYPE_MISMATCH:{project_id}:{transition_type}")
    if production_branch is not None and receipt.get("production_branch") != production_branch:
        raise ProjectIdentityError(f"LIFECYCLE_PRODUCTION_BRANCH_MISMATCH:{project_id}")
    transaction_id = lifecycle_transaction_id(receipt)
    if receipt.get("transaction_id") != transaction_id:
        raise ProjectIdentityError(f"LIFECYCLE_TRANSACTION_ID_MISMATCH:{project_id}")
    if receipt_ref is not None and receipt_ref != lifecycle_receipt_ref(receipt):
        raise ProjectIdentityError(f"LIFECYCLE_RECEIPT_REF_MISMATCH:{project_id}:{receipt_ref}")


def _validate_receipt(receipt: dict[str, Any], project_id: str, from_status: Any, to_status: Any,
                      expected_base_main_sha: str | None, *, receipt_ref: str,
                      transition_types: set[str], production_branch: str | None = None) -> None:
    validate_lifecycle_receipt(
        receipt, project_id, from_status, to_status, expected_base_main_sha,
        receipt_ref=receipt_ref, transition_types=transition_types, production_branch=production_branch,
    )


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(root), *args], text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, check=False)
    if result.returncode:
        raise SystemExit(f"GIT_COMMAND_FAILED:{' '.join(args)}:{result.stderr.strip()}")
    return result.stdout


def validate_refs(root: Path, base_ref: str, candidate_ref: str, candidate_branch: str | None) -> None:
    base_sha = _git(root, "rev-parse", base_ref).strip()
    candidate = json.loads(_git(root, "show", f"{candidate_ref}:{REGISTRY_PATH}"))
    base_present = subprocess.run(["git", "-C", str(root), "cat-file", "-e", f"{base_ref}:{REGISTRY_PATH}"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    if not base_present:
        current = json.loads(_git(root, "show", f"{candidate_ref}:CURRENT.json"))
        if (candidate_branch != "main" or candidate.get("projects") != []
                or any((current.get("system") or {}).get(key) is not None for key in
                       ("active_project_id", "active_project_path", "project_state_ref"))
                or _git(root, "rev-parse", candidate_ref).strip() != _git(root, "rev-parse", "HEAD").strip()):
            raise ProjectIdentityError("REGISTRY_BOOTSTRAP_REQUIRES_EMPTY_MAIN_REPOSITORY")
        validate_registry_snapshot(candidate)
        return
    base = json.loads(_git(root, "show", f"{base_ref}:{REGISTRY_PATH}"))
    changed = _git(root, "diff", "--name-only", base_ref, candidate_ref, "--", REGISTRY_PATH).strip()
    if changed and candidate_branch and candidate_branch.startswith("novel/"):
        _validate_novel_registry_sync(root, candidate_ref, candidate_branch)
        validate_registry_snapshot(candidate)
        return
    # Materialize receipt files from candidate ref into a narrow temporary view is
    # unnecessary in CI: candidate_ref is checked out. Refuse a mismatched checkout.
    candidate_sha = _git(root, "rev-parse", candidate_ref).strip()
    head_sha = _git(root, "rev-parse", "HEAD").strip()
    if candidate_sha != head_sha:
        raise ProjectIdentityError("LIFECYCLE_VALIDATOR_CANDIDATE_MUST_BE_CHECKED_OUT")
    transitions = validate_registry_transition(base=base, candidate=candidate, candidate_root=root,
                                               expected_base_main_sha=base_sha)
    receipt_changes = _git(
        root, "diff", "--name-status", base_ref, candidate_ref, "--", RECEIPT_ROOT,
    ).splitlines()
    added: set[str] = set()
    for change in receipt_changes:
        status, _, path = change.partition("\t")
        if status != "A":
            raise ProjectIdentityError(f"IMMUTABLE_LIFECYCLE_RECEIPT_MUTATION:{path or change}")
        added.add(path)
    expected_added = {transition.receipt_ref for transition in transitions}
    if added != expected_added:
        raise ProjectIdentityError(
            f"LIFECYCLE_RECEIPT_CHANGESET_MISMATCH:added={','.join(sorted(added))}:expected={','.join(sorted(expected_added))}"
        )


def _validate_novel_registry_sync(root: Path, candidate_ref: str, candidate_branch: str) -> None:
    """Allow only registry blobs already present in incorporated main ancestry."""
    authoritative_main = "refs/remotes/origin/main"
    if _git(root, "rev-parse", "--verify", authoritative_main).strip() == "":
        raise ProjectIdentityError("AUTHORITATIVE_MAIN_REF_MISSING")
    candidate_blob = _git(root, "rev-parse", f"{candidate_ref}:{REGISTRY_PATH}").strip()
    common = _git(root, "rev-list", candidate_ref, authoritative_main, "--", REGISTRY_PATH).splitlines()
    for commit in common:
        if subprocess.run(
            ["git", "-C", str(root), "merge-base", "--is-ancestor", commit, candidate_ref],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
        ).returncode:
            continue
        if subprocess.run(
            ["git", "-C", str(root), "merge-base", "--is-ancestor", commit, authoritative_main],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
        ).returncode:
            continue
        blob = _git(root, "rev-parse", f"{commit}:{REGISTRY_PATH}").strip()
        if blob == candidate_blob:
            return
    raise ProjectIdentityError(f"PROJECT_REGISTRY_MAIN_OWNERSHIP_VIOLATION:{candidate_branch}")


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
