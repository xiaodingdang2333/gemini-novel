from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .project_identity import ProjectIdentityError, expected_production_branch
from .project_registry_lifecycle import (
    REGISTRY_PATH, lifecycle_receipt_ref, lifecycle_transaction_id, validate_lifecycle_receipt,
    validate_registry_transition,
)


def _run(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(["git", "-C", str(root), *args], text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, check=False)
    if check and result.returncode:
        raise ProjectIdentityError(f"GIT_COMMAND_FAILED:{' '.join(args)}:{result.stderr.strip()}")
    return result


def _show_json(root: Path, ref: str, path: str) -> dict[str, Any]:
    result = _run(root, "show", f"{ref}:{path}")
    try:
        value = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ProjectIdentityError(f"INVALID_JSON:{ref}:{path}") from exc
    if not isinstance(value, dict):
        raise ProjectIdentityError(f"JSON_OBJECT_REQUIRED:{ref}:{path}")
    return value


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_immutable_receipt(path: Path, receipt: dict[str, Any]) -> None:
    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ProjectIdentityError(f"IMMUTABLE_LIFECYCLE_RECEIPT_INVALID:{path}") from exc
        if not isinstance(existing, dict) or any(existing.get(field) != receipt.get(field) for field in receipt if field != "created_at"):
            raise ProjectIdentityError(f"IMMUTABLE_LIFECYCLE_RECEIPT_CONFLICT:{path}")
        return
    _write_json(path, receipt)


def _rebuild_effective_ruleset(root: Path) -> str | None:
    """Keep the registry blob binding current in repositories that define it."""
    manifest = root / "workflow/current/EFFECTIVE_RULESET.json"
    rebuild = root / "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"
    if not manifest.is_file() or not rebuild.is_file():
        return None
    completed = subprocess.run(
        [sys.executable, str(rebuild), "--root", str(root)], cwd=root, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if completed.returncode:
        raise ProjectIdentityError(f"EFFECTIVE_RULESET_REBUILD_FAILED:{completed.stderr.strip()}")
    return "workflow/current/EFFECTIVE_RULESET.json"


def activate(*, root: Path, project_id: str, production_branch: str, reason: str,
             expected_main_sha: str, remote: str = "origin", push: bool = False) -> str:
    """Create the only supported provisional -> active main transaction.

    With --push it uses an ordinary non-forced push after an expected-SHA check,
    then merges the new main into production. A sync race leaves main ACTIVE and
    raises RECOVERABLE_SYNC_REQUIRED; retrying the command performs only the sync.
    """
    if not reason.strip():
        raise ProjectIdentityError("LIFECYCLE_TRANSITION_REASON_REQUIRED")
    _run(root, "fetch", remote)
    main_ref = f"{remote}/main"
    main_sha = _run(root, "rev-parse", main_ref).stdout.strip()
    branch_ref = f"{remote}/{production_branch}"
    if _run(root, "rev-parse", "--verify", branch_ref, check=False).returncode:
        raise ProjectIdentityError(f"PRODUCTION_BRANCH_MISSING:{production_branch}")
    registry = _show_json(root, main_ref, REGISTRY_PATH)
    rows = [row for row in registry.get("projects", []) if isinstance(row, dict) and row.get("project_id") == project_id]
    if len(rows) != 1:
        raise ProjectIdentityError(f"REGISTRY_PROJECT_COUNT_INVALID:{project_id}:{len(rows)}")
    row = rows[0]
    if row.get("project_status") == "ACTIVE_PRODUCTION":
        if row.get("production_branch") != production_branch:
            raise ProjectIdentityError(f"PRODUCTION_BRANCH_BINDING_IMMUTABLE:{project_id}")
        receipt_ref = row.get("lifecycle_transition_receipt_ref")
        if not isinstance(receipt_ref, str):
            raise ProjectIdentityError(f"ACTIVATION_TRANSACTION_REQUIRED:{project_id}")
        receipt = _show_json(root, main_ref, receipt_ref)
        validate_lifecycle_receipt(
            receipt, project_id, receipt.get("from_status"), "ACTIVE_PRODUCTION", None,
            receipt_ref=receipt_ref, transition_types={"ACTIVATE"}, production_branch=production_branch,
        )
        if push:
            try:
                _sync_branch(root, remote, production_branch)
            except ProjectIdentityError as exc:
                raise ProjectIdentityError(
                    f"RECOVERABLE_SYNC_REQUIRED:{project_id}:{production_branch}:{main_sha}:{exc}"
                ) from exc
        return "ALREADY_ACTIVE"
    if main_sha != expected_main_sha:
        raise ProjectIdentityError(f"MAIN_ADVANCED_RETRY_REQUIRED:{expected_main_sha}:{main_sha}")
    if row.get("project_status") not in {"PROVISIONAL_RESEARCH", "ACTIVE_PLANNING"}:
        raise ProjectIdentityError(f"ACTIVATION_NOT_ALLOWED:{project_id}:{row.get('project_status')}")
    manifest_ref = f"{row['project_path']}/工程元数据/AUTOMATION_MANIFEST.json"
    state_ref = f"{row['project_path']}/工程元数据/PROJECT_STATE.json"
    manifest = _show_json(root, branch_ref, manifest_ref)
    state = _show_json(root, branch_ref, state_ref)
    title = str(manifest.get("title") or state.get("title") or "").strip()
    if manifest.get("project_id") != project_id or state.get("project_id") != project_id:
        raise ProjectIdentityError(f"PROJECT_ID_MISMATCH:{project_id}")
    if manifest.get("production_branch") != production_branch or state.get("production_branch") != production_branch or state.get("branch") != production_branch:
        raise ProjectIdentityError(f"PRODUCTION_BRANCH_MISMATCH:{project_id}:{production_branch}")
    if expected_production_branch(title) != production_branch:
        raise ProjectIdentityError(f"BOOK_TITLE_PRODUCTION_BRANCH_REQUIRED:{project_id}")
    refs = {
        "publication_profile_ref": f"{row['project_path']}/工程元数据/PUBLICATION_PACKAGE.json",
        "master_plan_lock_ref": f"{row['project_path']}/工程元数据/MASTER_PLAN_LOCK.json",
        "manifest_ref": manifest_ref,
    }
    for name, ref in refs.items():
        if _run(root, "cat-file", "-e", f"{branch_ref}:{ref}", check=False).returncode:
            raise ProjectIdentityError(f"ACTIVATION_REQUIRED_ARTIFACT_MISSING:{project_id}:{name}:{ref}")
    # P6/P7 is asserted by locked publication/master-plan artifacts plus branch state.
    if state.get("phase") != "P7_CHAPTER_PRODUCTION":
        raise ProjectIdentityError(f"ACTIVATION_PHASE_INVALID:{project_id}:{state.get('phase')}")
    base = json.loads(json.dumps(registry))
    row.update({"title": title, "title_status": "CONFIRMED", "project_status": "ACTIVE_PRODUCTION",
                "production_branch": production_branch, "branch_role": "PRODUCTION", **refs})
    receipt = {"schema_version": "1.0", "transition_type": "ACTIVATE", "project_id": project_id,
               "from_status": "PROVISIONAL_RESEARCH",
               "to_status": "ACTIVE_PRODUCTION", "expected_main_sha": main_sha, "reason": reason.strip(),
               "result": "COMMITTED", "production_branch": production_branch,
               "created_at": datetime.now(timezone.utc).isoformat()}
    # Preserve ACTIVE_PLANNING as the audited source status.
    old_row = next(item for item in base["projects"] if item.get("project_id") == project_id)
    receipt["from_status"] = old_row.get("project_status")
    receipt["transaction_id"] = lifecycle_transaction_id(receipt)
    receipt_ref = lifecycle_receipt_ref(receipt)
    row["lifecycle_transition_receipt_ref"] = receipt_ref
    _write_json(root / REGISTRY_PATH, registry)
    _write_immutable_receipt(root / receipt_ref, receipt)
    validate_registry_transition(base=base, candidate=registry, candidate_root=root, expected_base_main_sha=main_sha)
    ruleset_ref = _rebuild_effective_ruleset(root)
    _run(root, "add", "--", REGISTRY_PATH, receipt_ref, *([ruleset_ref] if ruleset_ref else []))
    _run(root, "commit", "-m", f"lifecycle({project_id}): activate production")
    commit = _run(root, "rev-parse", "HEAD").stdout.strip()
    if not push:
        return commit
    if _run(root, "rev-parse", main_ref).stdout.strip() != main_sha:
        raise ProjectIdentityError(f"MAIN_ADVANCED_RETRY_REQUIRED:{main_sha}")
    _run(root, "push", remote, "HEAD:main")
    try:
        _sync_branch(root, remote, production_branch)
    except ProjectIdentityError as exc:
        raise ProjectIdentityError(f"RECOVERABLE_SYNC_REQUIRED:{project_id}:{production_branch}:{commit}:{exc}") from exc
    return commit


def _sync_branch(root: Path, remote: str, branch: str) -> None:
    _run(root, "fetch", remote)
    worktree = root.parent / f".lifecycle-sync-{branch.replace('/', '_')}"
    if worktree.exists():
        raise ProjectIdentityError(f"LIFECYCLE_SYNC_WORKTREE_EXISTS:{worktree}")
    try:
        _run(root, "worktree", "add", "--detach", str(worktree), f"{remote}/{branch}")
        _run(worktree, "merge", "--no-edit", f"{remote}/main")
        _run(worktree, "push", remote, f"HEAD:{branch}")
    finally:
        if worktree.exists():
            _run(root, "worktree", "remove", "--force", str(worktree), check=False)


def archive(*, root: Path, project_id: str, reason: str, expected_main_sha: str,
            remote: str = "origin", push: bool = False) -> str:
    if not reason.strip():
        raise ProjectIdentityError("LIFECYCLE_TRANSITION_REASON_REQUIRED")
    _run(root, "fetch", remote)
    main_ref = f"{remote}/main"
    main_sha = _run(root, "rev-parse", main_ref).stdout.strip()
    if main_sha != expected_main_sha:
        raise ProjectIdentityError(f"MAIN_ADVANCED_RETRY_REQUIRED:{expected_main_sha}:{main_sha}")
    registry = _show_json(root, main_ref, REGISTRY_PATH)
    base = json.loads(json.dumps(registry))
    rows = [row for row in registry.get("projects", []) if isinstance(row, dict) and row.get("project_id") == project_id]
    if len(rows) != 1:
        raise ProjectIdentityError(f"REGISTRY_PROJECT_COUNT_INVALID:{project_id}:{len(rows)}")
    row = rows[0]
    if row.get("project_status") == "INACTIVE_ARCHIVED_IN_MAIN":
        return "ALREADY_ARCHIVED"
    if row.get("project_status") != "ACTIVE_PRODUCTION":
        raise ProjectIdentityError(f"ARCHIVE_NOT_ALLOWED:{project_id}:{row.get('project_status')}")
    retired_branch = row.get("production_branch")
    receipt = {"schema_version": "1.0", "transition_type": "ARCHIVE", "project_id": project_id,
               "from_status": "ACTIVE_PRODUCTION", "to_status": "INACTIVE_ARCHIVED_IN_MAIN",
               "expected_main_sha": main_sha, "reason": reason.strip(), "result": "COMMITTED",
               "production_branch": retired_branch,
               "created_at": datetime.now(timezone.utc).isoformat()}
    receipt["transaction_id"] = lifecycle_transaction_id(receipt)
    receipt_ref = lifecycle_receipt_ref(receipt)
    row.update({"project_status": "INACTIVE_ARCHIVED_IN_MAIN", "production_branch": None,
                "branch_role": "ARCHIVED_NON_PRODUCTION", "lifecycle_transition_receipt_ref": receipt_ref})
    _write_json(root / REGISTRY_PATH, registry); _write_immutable_receipt(root / receipt_ref, receipt)
    validate_registry_transition(base=base, candidate=registry, candidate_root=root, expected_base_main_sha=main_sha)
    ruleset_ref = _rebuild_effective_ruleset(root)
    _run(root, "add", "--", REGISTRY_PATH, receipt_ref, *([ruleset_ref] if ruleset_ref else []))
    _run(root, "commit", "-m", f"lifecycle({project_id}): archive production")
    commit = _run(root, "rev-parse", "HEAD").stdout.strip()
    if push:
        if _run(root, "rev-parse", main_ref).stdout.strip() != main_sha:
            raise ProjectIdentityError(f"MAIN_ADVANCED_RETRY_REQUIRED:{main_sha}")
        _run(root, "push", remote, "HEAD:main")
    return commit


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    activate_parser = sub.add_parser("activate")
    activate_parser.add_argument("--project-id", required=True)
    activate_parser.add_argument("--production-branch", required=True)
    activate_parser.add_argument("--reason", required=True)
    activate_parser.add_argument("--expected-main-sha", required=True)
    activate_parser.add_argument("--push", action="store_true")
    archive_parser = sub.add_parser("archive")
    archive_parser.add_argument("--project-id", required=True)
    archive_parser.add_argument("--reason", required=True)
    archive_parser.add_argument("--expected-main-sha", required=True)
    archive_parser.add_argument("--push", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "activate":
            result = activate(root=Path.cwd(), project_id=args.project_id, production_branch=args.production_branch,
                              reason=args.reason, expected_main_sha=args.expected_main_sha, push=args.push)
        else:
            result = archive(root=Path.cwd(), project_id=args.project_id, reason=args.reason,
                             expected_main_sha=args.expected_main_sha, push=args.push)
    except ProjectIdentityError as exc:
        print(str(exc))
        return 1
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
