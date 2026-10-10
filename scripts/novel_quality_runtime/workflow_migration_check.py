from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

try:
    from .workflow_common import active_project_record, compatible_project_workflow_versions, load_version, read_json
except ImportError:
    from workflow_common import active_project_record, compatible_project_workflow_versions, load_version, read_json

POLICY_REF = Path("workflow/current/WORKFLOW_MIGRATION_POLICY.json")
LAYOUT_STANDARD_REF = Path("workflow/current/PROJECT_LAYOUT_STANDARD.json")


def _receipt_ref(from_version: str, to_version: str) -> str:
    safe_from = re.sub(r"[^0-9A-Za-z]+", "_", from_version).strip("_")
    safe_to = re.sub(r"[^0-9A-Za-z]+", "_", to_version).strip("_")
    return f"audits/WORKFLOW_MIGRATION_{safe_from}_TO_{safe_to}.json"


def _catalog_has_path(policy: dict[str, Any], from_version: str, to_version: str) -> bool:
    for row in policy.get("migration_catalog") or []:
        if isinstance(row, dict) and row.get("from") == from_version and row.get("to") == to_version:
            return True
    return False




def historical_normalized_snapshot_bindings(root: Path, project_path: str, project_id: str) -> list[dict[str, str | bool]]:
    project = root / project_path
    rows: list[dict[str, str | bool]] = []
    transaction_dir = project / "提交事务"
    if not transaction_dir.is_dir():
        return rows
    for transaction_path in sorted(transaction_dir.glob("COMMIT_CH*_R1.json")):
        transaction = read_json(transaction_path)
        note = str(transaction.get("migration_note") or "")
        after_ref = str(transaction.get("state_after_ref") or "")
        if not note.startswith("Compatibility transaction generated") or not after_ref.endswith("_AFTER_MIGRATION.json"):
            continue
        after_path = project / after_ref
        if not after_path.is_file():
            raise RuntimeError(f"HISTORICAL_NORMALIZED_SNAPSHOT_MISSING:{after_ref}")
        snapshot = read_json(after_path)
        chapter = str(transaction.get("chapter") or "")
        if not all([
            snapshot.get("migration_normalized_after") is True,
            snapshot.get("project_id") == project_id,
            snapshot.get("chapter") == chapter,
        ]):
            raise RuntimeError(f"HISTORICAL_NORMALIZED_SNAPSHOT_IDENTITY_INVALID:{chapter}:{after_ref}")
        rows.append({
            "chapter": chapter,
            "transaction_ref": transaction_path.relative_to(project).as_posix(),
            "transaction_sha256": hashlib.sha256(transaction_path.read_bytes()).hexdigest(),
            "historical_state_after_sha256": str(transaction.get("state_after_sha256") or ""),
            "normalized_state_after_ref": after_ref,
            "normalized_state_after_sha256": hashlib.sha256(after_path.read_bytes()).hexdigest(),
            "migration_normalized_after": True,
        })
    return rows




def _prior_snapshot_attestation_ok(
    root: Path, project_path: str, project_id: str, expected: list[dict[str, str | bool]]
) -> bool:
    if not expected:
        return True
    audits = root / project_path / "audits"
    for receipt_path in sorted(audits.glob("WORKFLOW_MIGRATION_*_TO_*.json")):
        try:
            receipt = read_json(receipt_path)
        except Exception:
            continue
        if (
            receipt.get("result") == "PASS"
            and receipt.get("project_id") == project_id
            and receipt.get("historical_normalized_snapshot_bindings") == expected
        ):
            return True
    return False


def _valid_receipt(
    receipt: dict[str, Any],
    *,
    project_id: str,
    from_version: str,
    to_version: str,
    layout_standard_id: str,
    expected_snapshot_bindings: list[dict[str, str | bool]] | None = None,
) -> bool:
    checks = [
        receipt.get("schema_version") == "1.0",
        receipt.get("project_id") == project_id,
        receipt.get("from_workflow_version") == from_version,
        receipt.get("to_workflow_version") == to_version,
        receipt.get("project_workflow_version_preserved") is True,
        receipt.get("layout_standard_id_after") == layout_standard_id,
        receipt.get("result") == "PASS",
    ]
    if expected_snapshot_bindings:
        checks.append(receipt.get("historical_normalized_snapshot_bindings") == expected_snapshot_bindings)
    return all(checks)


def _valid_integrity_receipt(receipt: dict[str, Any], *, project_id: str, formal_until: int) -> bool:
    validator = str(receipt.get("validator") or "")
    blocked = receipt.get("blocked_chapters")
    return all([
        receipt.get("schema_version") == "1.0",
        receipt.get("project_id") == project_id,
        int(receipt.get("formal_until", -1) or -1) == formal_until,
        validator.endswith("validate_any_project_integrity.py"),
        receipt.get("result") == "PASS",
        blocked == [] or blocked is None,
    ])


def assess_record(
    root: Path,
    record: dict[str, Any],
    *,
    current_version: str,
    compatible_versions: set[str],
    policy: dict[str, Any],
    layout_standard: dict[str, Any],
) -> dict[str, Any]:
    project_id = str(record.get("project_id") or "")
    project_path = str(record.get("project_path") or "")
    state_ref = str(record.get("project_state_ref") or "")
    layout_ref = str(record.get("project_layout_ref") or "")
    if not all([project_id, project_path, state_ref, layout_ref]):
        return {"result": "BLOCKED", "code": "MIGRATION_AUTHORITY_REF_MISSING", "project_id": project_id}

    state_path = root / state_ref
    layout_path = root / layout_ref
    if not state_path.is_file() or not layout_path.is_file():
        return {
            "result": "BLOCKED",
            "code": "MIGRATION_AUTHORITY_FILE_MISSING",
            "project_id": project_id,
            "state_ref": state_ref,
            "layout_ref": layout_ref,
        }

    state = read_json(state_path)
    layout = read_json(layout_path)
    project_version = str(state.get("workflow_version") or record.get("workflow_version") or "")
    if project_version not in compatible_versions:
        return {
            "result": "BLOCKED",
            "code": "PROJECT_WORKFLOW_VERSION_INCOMPATIBLE",
            "project_id": project_id,
            "project_workflow_version": project_version,
            "compatible_versions": sorted(compatible_versions),
        }

    # 4.2.1 is a prospective QUALITY patch. A novel already explicitly
    # migrated to 4.2.0 must not be retroactively subjected to old
    # integrity-receipt rebuilds or re-approval of frozen prose.
    # This bypass is narrowly restricted to a matching verified migration
    # identity; missing/bad migrations still follow the normal rules.
    if current_version == "4.2.1" and project_version != current_version:
        migrated_path = root / project_path / "工程元数据/WORKFLOW_4_2_0_MIGRATION.json"
        if migrated_path.is_file():
            try:
                migrated = read_json(migrated_path)
            except (OSError, ValueError, json.JSONDecodeError):
                migrated = {}
            if (migrated.get("result") == "PASS"
                    and migrated.get("workflow_version") == "4.2.0"
                    and migrated.get("project_id") == project_id
                    and state.get("formal_until", 0) >= migrated.get("approved_formal_until", 0)):
                return {
                    "result": "PASS",
                    "mode": "COMPATIBLE_421_FORWARD_ONLY_NO_RETROACTIVE_PROJECT_MUTATION",
                    "project_id": project_id,
                    "project_path": project_path,
                    "project_workflow_version": project_version,
                    "target_workflow_version": current_version,
                    "historical_migration_evidence_ref": "工程元数据/WORKFLOW_4_2_0_MIGRATION.json",
                    "project_workflow_version_preserved": True,
                }

    standard_id = str(layout_standard.get("standard_id") or "")
    integrity_ref = str((layout_standard.get("authority") or {}).get("integrity_receipt") or "audits/EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY.json")
    formal_until = int(state.get("formal_until", 0) or 0)
    actions: list[str] = []

    if layout.get("layout_standard_id") != standard_id:
        actions.append("REFRESH_PROJECT_LAYOUT_STANDARD_ID")
    if formal_until > 0:
        integrity_path = root / project_path / integrity_ref
        integrity_ok = False
        if integrity_path.is_file():
            try:
                integrity_ok = _valid_integrity_receipt(
                    read_json(integrity_path),
                    project_id=project_id,
                    formal_until=formal_until,
                )
            except Exception:
                integrity_ok = False
        if not integrity_ok:
            actions.append("GENERATE_EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY")
        index_path = root / project_path / "工程元数据/EVIDENCE_INDEX.json"
        continuity_path = root / project_path / "工程元数据/CONTINUITY_STATE.json"
        index_ok = False
        if index_path.is_file() and continuity_path.is_file():
            try:
                index = read_json(index_path)
                continuity = read_json(continuity_path)
                index_ok = (
                    int(index.get("formal_until", -1)) == formal_until
                    and len(index.get("chapters") or []) == formal_until
                    and int(continuity.get("formal_until", -1)) == formal_until
                    and (continuity.get("continuity_inputs") or {}).get("evidence_index_sha256")
                    == __import__("hashlib").sha256(index_path.read_bytes()).hexdigest()
                )
            except Exception:
                index_ok = False
        if not index_ok:
            actions.append("REBUILD_LEGACY_EVIDENCE_INDEX")

    if project_version == current_version:
        if actions:
            return {
                "result": "BLOCKED",
                "code": "CURRENT_PROJECT_MISSING_CURRENT_REQUIREMENT",
                "project_id": project_id,
                "project_path": project_path,
                "project_workflow_version": project_version,
                "target_workflow_version": current_version,
                "required_actions": actions,
            }
        return {
            "result": "PASS",
            "mode": "CURRENT_PROJECT",
            "project_id": project_id,
            "project_path": project_path,
            "project_workflow_version": project_version,
            "target_workflow_version": current_version,
        }

    expected_snapshot_bindings = historical_normalized_snapshot_bindings(root, project_path, project_id)
    snapshot_attested = _prior_snapshot_attestation_ok(root, project_path, project_id, expected_snapshot_bindings)

    # PATCH version difference alone is not a migration obligation.
    # Receipt creation is evidence for a real project-local obligation, never
    # the trigger that creates one.
    real_actions = [
        action for action in actions
        if action != "WRITE_WORKFLOW_MIGRATION_RECEIPT"
    ]

    if not real_actions and snapshot_attested:
        return {
            "result": "PASS",
            "mode": "COMPATIBLE_PATCH_NO_PROJECT_MUTATION",
            "project_id": project_id,
            "project_path": project_path,
            "project_workflow_version": project_version,
            "target_workflow_version": current_version,
            "project_workflow_version_preserved": True,
            "snapshot_attestation_reused": bool(expected_snapshot_bindings),
        }

    actions = real_actions

    if not _catalog_has_path(policy, project_version, current_version):
        return {
            "result": "BLOCKED",
            "code": "NO_WORKFLOW_MIGRATION_PATH",
            "project_id": project_id,
            "from_workflow_version": project_version,
            "to_workflow_version": current_version,
        }

    receipt_ref = _receipt_ref(project_version, current_version)
    receipt_path = root / project_path / receipt_ref
    receipt_ok = False
    if receipt_path.is_file():
        try:
            receipt_ok = _valid_receipt(
                read_json(receipt_path),
                project_id=project_id,
                from_version=project_version,
                to_version=current_version,
                layout_standard_id=standard_id,
                expected_snapshot_bindings=expected_snapshot_bindings,
            )
        except Exception:
            receipt_ok = False
    if not receipt_ok:
        actions.append("WRITE_WORKFLOW_MIGRATION_RECEIPT")

    if actions:
        return {
            "result": "MIGRATION_REQUIRED",
            "code": "COMPATIBLE_PATCH_MIGRATION_REQUIRED",
            "project_id": project_id,
            "project_path": project_path,
            "from_workflow_version": project_version,
            "to_workflow_version": current_version,
            "project_workflow_version_preserved": True,
            "required_actions": actions,
            "migration_receipt_ref": receipt_ref,
            "integrity_receipt_ref": integrity_ref if formal_until > 0 else None,
            "layout_standard_id_target": standard_id,
        }

    return {
        "result": "PASS",
        "mode": "COMPATIBLE_PATCH_MIGRATED",
        "project_id": project_id,
        "project_path": project_path,
        "project_workflow_version": project_version,
        "target_workflow_version": current_version,
        "migration_receipt_ref": receipt_ref,
        "project_workflow_version_preserved": True,
    }


def assess_active_project(root: Path) -> dict[str, Any]:
    root = root.resolve()
    version = load_version(root)
    current_version = str(version["canonical_workflow_version"])
    compatible_versions = set(compatible_project_workflow_versions(version))
    policy = read_json(root / POLICY_REF)
    if policy.get("workflow_version") != current_version or policy.get("status") != "CANONICAL_ACTIVE":
        return {"result": "BLOCKED", "code": "WORKFLOW_MIGRATION_POLICY_INVALID"}
    layout_standard = read_json(root / LAYOUT_STANDARD_REF)
    current, _, active = active_project_record(root)
    result = assess_record(
        root,
        active,
        current_version=current_version,
        compatible_versions=compatible_versions,
        policy=policy,
        layout_standard=layout_standard,
    )
    result["active_project_id"] = (current.get("system") or {}).get("active_project_id")
    result["workflow_version"] = current_version
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default=".")
    args = parser.parse_args()
    result = assess_active_project(Path(args.root))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result.get("result") == "PASS":
        return 0
    if result.get("result") == "MIGRATION_REQUIRED":
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
