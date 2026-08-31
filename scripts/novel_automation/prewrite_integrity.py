from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from scripts.novel_quality_runtime.workflow_common import canonical_sha256
from scripts.novel_automation.historical_contract_hash import accepts_historical_contract_hash


_CURRENT_CONTRACT_MARKERS = {
    "contract_state",
    "contract_content_sha256",
    "chapter_id",
    "planned_chapter_id",
}


def _read_json_object(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(payload, dict):
        raise ValueError(f"PREWRITE_JSON_OBJECT_REQUIRED:{path}")
    return payload


def is_current_immutable_contract(contract: dict[str, Any]) -> bool:
    """Distinguish current immutable chapter contracts from legacy/task fixtures.

    Historical and generic task artifacts may be valid JSON objects without the
    immutable-contract fields. They remain governed by their compatibility path.
    Once any current-contract marker is present, validation is fail-closed.
    """
    return bool(_CURRENT_CONTRACT_MARKERS.intersection(contract))


def canonical_contract_sha256(contract: dict[str, Any]) -> str:
    payload = dict(contract)
    payload.pop("contract_content_sha256", None)
    return canonical_sha256(payload)


def stamp_contract_hash(contract: dict[str, Any]) -> dict[str, Any]:
    """Return a copy with the canonical derived content hash filled in.

    This function intentionally does not authorize writing. It only derives the
    immutable contract digest from the exact substantive contract payload.
    """
    stamped = dict(contract)
    stamped["contract_content_sha256"] = canonical_contract_sha256(stamped)
    return stamped


def bind_authorization_to_contract(
    authorization: dict[str, Any], contract: dict[str, Any]
) -> dict[str, Any]:
    """Return a copy whose contract binding is derived from the same canonical function."""
    bound = dict(authorization)
    bound["authorized_contract_sha256"] = canonical_contract_sha256(contract)
    return bound


def validate_prewrite_integrity(
    *,
    project_root: Path,
    chapter: str,
    contract_path: Path,
    authorization_path: Path,
) -> list[str]:
    """Validate current immutable contract and authorization integrity before quality review.

    Current 3.1.x immutable contracts are checked with the same canonical digest
    semantics later required by the formal chapter pipeline. Legacy/generic task
    artifacts that do not claim this contract model stay on their compatibility
    path rather than being retroactively rebound.
    """
    reasons: list[str] = []
    if not contract_path.is_file() or not authorization_path.is_file():
        return reasons
    try:
        contract = _read_json_object(contract_path)
        authorization = _read_json_object(authorization_path)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        return ["PREWRITE_INTEGRITY_JSON_INVALID"]

    if not is_current_immutable_contract(contract):
        return reasons

    actual_contract_sha = canonical_contract_sha256(contract)
    historical_compat = accepts_historical_contract_hash(
        project_root=project_root, chapter=chapter, contract=contract, authorization=authorization
    )
    if contract.get("contract_content_sha256") != actual_contract_sha and not historical_compat:
        reasons.append("IMMUTABLE_CONTRACT_HASH_MISMATCH")
    if contract.get("contract_state") != "IMMUTABLE":
        reasons.append("CONTRACT_NOT_IMMUTABLE")

    expected_ref = contract_path.relative_to(project_root).as_posix()
    if authorization.get("immutable_contract_ref") != expected_ref:
        reasons.append("AUTHORIZATION_CONTRACT_REF_MISMATCH")
    if authorization.get("authorized_contract_sha256") != actual_contract_sha and not historical_compat:
        reasons.append("AUTHORIZATION_CONTRACT_MISMATCH")
    if authorization.get("chapter") != chapter:
        reasons.append("AUTHORIZATION_CHAPTER_MISMATCH")
    if authorization.get("write_authorized") is not True or authorization.get("result") != "AUTHORIZED":
        reasons.append("AUTHORIZATION_RESULT_INVALID")

    state_ref = str(authorization.get("authorized_state_ref") or "")
    state_path = (project_root / state_ref).resolve() if state_ref else project_root / "__missing__"
    safe = bool(state_ref) and not Path(state_ref).is_absolute() and ".." not in Path(state_ref).parts
    safe = safe and project_root.resolve() in state_path.parents
    if not safe or not state_path.is_file():
        reasons.append("AUTHORIZATION_STATE_SNAPSHOT_MISMATCH")
    else:
        state_sha = hashlib.sha256(state_path.read_bytes()).hexdigest()
        if authorization.get("authorized_state_fingerprint") != state_sha:
            reasons.append("AUTHORIZATION_STATE_SNAPSHOT_MISMATCH")

    return list(dict.fromkeys(reasons))
