from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class PublicationStateMigrationError(RuntimeError):
    pass


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args], text=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, check=False,
    )
    if result.returncode:
        raise PublicationStateMigrationError(
            f"GIT_COMMAND_FAILED:{' '.join(args)}:{result.stderr.strip()}"
        )
    return result.stdout.strip()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json_bytes(value: dict[str, Any]) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _migration_projection(state: dict[str, Any]) -> dict[str, Any]:
    """Return the immutable part of a state migration.

    PROJECT_STATE keeps advancing after promotion, so the migration receipt may
    record the full state-after hash for audit, but runtime integrity must bind
    only the fields introduced by this transaction.
    """
    return {
        "project_id": state.get("project_id"),
        "publication_safety_default_migration_ref": state.get(
            "publication_safety_default_migration_ref"
        ),
        "publication_upload_status": state.get("publication_upload_status"),
        "auto_upload_to_drafts": state.get("auto_upload_to_drafts"),
    }


def _projection_sha(state: dict[str, Any]) -> str:
    payload = json.dumps(
        _migration_projection(state), ensure_ascii=False, sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return _sha(payload)


def _read_object(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PublicationStateMigrationError(f"INVALID_JSON:{path}") from exc
    if not isinstance(value, dict):
        raise PublicationStateMigrationError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _replace(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _registry_project(root: Path, project_id: str) -> dict[str, Any]:
    registry = _read_object(root / "workflow/PROJECT_REGISTRY.json")
    rows = [
        row for row in registry.get("projects", [])
        if isinstance(row, dict) and row.get("project_id") == project_id
    ]
    if len(rows) != 1:
        raise PublicationStateMigrationError(
            f"REGISTRY_PROJECT_COUNT_INVALID:{project_id}:{len(rows)}"
        )
    return rows[0]


def _dirty_paths(root: Path) -> set[str]:
    output = _git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    paths: set[str] = set()
    for entry in output.split("\0"):
        if entry:
            paths.add(entry[3:])
    return paths


def migrate(
    *, root: Path, project_id: str, expected_branch_sha: str,
    expected_state_sha256: str, reason: str, receipt_id: str,
) -> dict[str, Any]:
    root = root.resolve()
    if not reason.strip():
        raise PublicationStateMigrationError("MIGRATION_REASON_REQUIRED")
    if not receipt_id or any(char not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for char in receipt_id):
        raise PublicationStateMigrationError("RECEIPT_ID_INVALID")
    head = _git(root, "rev-parse", "HEAD")
    if head != expected_branch_sha:
        raise PublicationStateMigrationError(
            f"BRANCH_ADVANCED_RETRY_REQUIRED:{expected_branch_sha}:{head}"
        )

    row = _registry_project(root, project_id)
    branch = str(row.get("production_branch") or "")
    if row.get("project_status") != "ACTIVE_PRODUCTION" or not branch:
        raise PublicationStateMigrationError(f"PROJECT_NOT_ACTIVE_PRODUCTION:{project_id}")
    current_branch = _git(root, "branch", "--show-current")
    if current_branch != branch:
        raise PublicationStateMigrationError(
            f"WRONG_PRODUCTION_BRANCH:{branch}:{current_branch or 'DETACHED'}"
        )
    remote_sha = _git(root, "rev-parse", f"origin/{branch}")
    if remote_sha != expected_branch_sha:
        raise PublicationStateMigrationError(
            f"REMOTE_BRANCH_ADVANCED_RETRY_REQUIRED:{expected_branch_sha}:{remote_sha}"
        )

    state_ref = str(row.get("project_state_ref") or "")
    expected_ref = f"{row['project_path']}/工程元数据/PROJECT_STATE.json"
    if state_ref != expected_ref:
        raise PublicationStateMigrationError(f"PROJECT_STATE_REF_INVALID:{state_ref}")
    state_path = root / state_ref
    before_bytes = state_path.read_bytes()
    before_sha = _sha(before_bytes)
    if before_sha != expected_state_sha256:
        raise PublicationStateMigrationError(
            f"PROJECT_STATE_CHANGED_RETRY_REQUIRED:{expected_state_sha256}:{before_sha}"
        )
    state = _read_object(state_path)
    if state.get("project_id") != project_id:
        raise PublicationStateMigrationError("PROJECT_STATE_ID_MISMATCH")

    receipt_ref = f"{row['project_path']}/audits/PROJECT_STATE_PUBLICATION_DEFAULT_MIGRATION_{receipt_id}.json"
    receipt_path = root / receipt_ref
    existing_ref = state.get("publication_safety_default_migration_ref")
    dirty_paths = _dirty_paths(root)
    transaction_paths = {state_ref, receipt_ref}
    if dirty_paths and not (receipt_path.is_file() and dirty_paths.issubset(transaction_paths)):
        raise PublicationStateMigrationError("WORKTREE_NOT_CLEAN")
    if existing_ref is not None or receipt_path.exists():
        if existing_ref == receipt_ref and receipt_path.is_file():
            receipt = _read_object(receipt_path)
            if (
                receipt.get("result") == "PASS"
                and receipt.get("project_id") == project_id
                and receipt.get("state_after_projection_sha256") == _projection_sha(state)
                and state.get("publication_upload_status") == "MANUAL_UPLOAD_ONLY"
                and state.get("auto_upload_to_drafts") is False
            ):
                return {"result": "PASS", "mode": "ALREADY_APPLIED", "receipt_ref": receipt_ref}
        elif existing_ref is None and receipt_path.is_file():
            receipt = _read_object(receipt_path)
            updated_at = receipt.get("state_after_updated_at")
            if (
                receipt.get("result") == "PASS"
                and receipt.get("receipt_id") == receipt_id
                and receipt.get("project_id") == project_id
                and receipt.get("production_branch") == branch
                and receipt.get("expected_branch_sha") == expected_branch_sha
                and receipt.get("state_ref") == state_ref
                and receipt.get("state_before_sha256") == before_sha
                and isinstance(updated_at, str) and updated_at
            ):
                recovered = dict(state)
                recovered.update({
                    "publication_upload_status": "MANUAL_UPLOAD_ONLY",
                    "auto_upload_to_drafts": False,
                    "publication_safety_default_migration_ref": receipt_ref,
                    "updated_at": updated_at,
                })
                recovered_bytes = _json_bytes(recovered)
                if (
                    _sha(recovered_bytes) == receipt.get("state_after_sha256")
                    and _projection_sha(recovered) == receipt.get("state_after_projection_sha256")
                ):
                    _replace(state_path, recovered_bytes)
                    return {"result": "PASS", "mode": "RECOVERED", "receipt_ref": receipt_ref}
        raise PublicationStateMigrationError("IMMUTABLE_MIGRATION_RECEIPT_CONFLICT")
    if "publication_upload_status" in state or "auto_upload_to_drafts" in state:
        raise PublicationStateMigrationError("PROJECT_STATE_PUBLICATION_FIELDS_NOT_BOTH_MISSING")

    state_after_updated_at = datetime.now(timezone.utc).isoformat()
    after = dict(state)
    after.update({
        "publication_upload_status": "MANUAL_UPLOAD_ONLY",
        "auto_upload_to_drafts": False,
        "publication_safety_default_migration_ref": receipt_ref,
        "updated_at": state_after_updated_at,
    })
    after_bytes = _json_bytes(after)
    after_sha = _sha(after_bytes)
    receipt = {
        "schema_version": "1.0",
        "receipt_type": "PROJECT_STATE_PUBLICATION_SAFE_DEFAULT_MIGRATION",
        "receipt_id": receipt_id,
        "project_id": project_id,
        "project_path": row["project_path"],
        "production_branch": branch,
        "expected_branch_sha": expected_branch_sha,
        "state_ref": state_ref,
        "state_before_sha256": before_sha,
        "state_after_sha256": after_sha,
        "state_after_projection_sha256": _projection_sha(after),
        "state_after_updated_at": state_after_updated_at,
        "reason": reason.strip(),
        "before_fields": {"publication_upload_status": None, "auto_upload_to_drafts": None},
        "after_fields": {"publication_upload_status": "MANUAL_UPLOAD_ONLY", "auto_upload_to_drafts": False},
        "canonical_policy_ref": "workflow/current/LONG_BATCH_EXECUTION_POLICY.json",
        "story_or_review_artifacts_modified": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "result": "PASS",
    }
    receipt_bytes = _json_bytes(receipt)
    try:
        # Publish the immutable intent first. A crash before the state replace is
        # recoverable from the receipt; a crash after it leaves both sides bound.
        _replace(receipt_path, receipt_bytes)
        _replace(state_path, after_bytes)
    except Exception:
        _replace(state_path, before_bytes)
        if receipt_path.exists():
            receipt_path.unlink()
        raise
    return {
        "result": "PASS", "mode": "MIGRATED", "project_id": project_id,
        "state_before_sha256": before_sha, "state_after_sha256": after_sha,
        "receipt_ref": receipt_ref,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--expected-branch-sha", required=True)
    parser.add_argument("--expected-state-sha256", required=True)
    parser.add_argument("--reason", required=True)
    parser.add_argument("--receipt-id", required=True)
    args = parser.parse_args()
    try:
        result = migrate(
            root=Path(args.root), project_id=args.project_id,
            expected_branch_sha=args.expected_branch_sha,
            expected_state_sha256=args.expected_state_sha256,
            reason=args.reason, receipt_id=args.receipt_id,
        )
    except PublicationStateMigrationError as exc:
        print(json.dumps({"result": "BLOCKED", "code": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
