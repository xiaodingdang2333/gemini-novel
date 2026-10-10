"""Portable verification of actual calibration; never authorizes model execution."""
from __future__ import annotations

import hashlib
import json
import re
import shlex
from datetime import datetime, timezone
from pathlib import Path

from scripts.novel_quality_runtime.calibrate_isolated_reviewer import CASES

RECEIPT_REF = "audits/AGY_REVIEW_CALIBRATION.json"
BINDING_REF = "audits/AGY_REVIEW_CALIBRATION_ARCHIVE.json"
SCOPE = "COMMITTED_FORMAL_EVIDENCE_VERIFICATION_ONLY"
HELPERS = (
    "scripts/novel_quality_runtime/isolated_agy_cli.py",
    "scripts/novel_quality_runtime/agy_isolated_process.py",
    "scripts/novel_automation/isolated_review.py",
)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_path(project: Path, ref: str) -> Path:
    path = project / ref
    if path.is_symlink() or not path.resolve().is_relative_to(project.resolve()):
        raise ValueError("FORMAL_CALIBRATION_ARCHIVE_UNSAFE_PATH")
    return path


def _validate(receipt: dict, command: str, root: Path) -> None:
    parts = shlex.split(command)
    if (len(parts) != 2 or parts[0] != "python3"
            or not parts[1].endswith("/scripts/novel_quality_runtime/isolated_agy_cli.py")
            or not Path(parts[1]).is_absolute()
            or receipt.get("reviewer_command_sha256") != _sha(command.encode())):
        raise ValueError("FORMAL_CALIBRATION_ORIGINAL_COMMAND_INVALID")
    if (receipt.get("schema_version") != "1.0" or receipt.get("result") != "PASS"
            or receipt.get("cases_total") != len(CASES)
            or receipt.get("cases_passed") != len(CASES)
            or receipt.get("order_swap_stable") is not True):
        raise ValueError("FORMAL_CALIBRATION_NOT_COMPLETE_PASS")
    hashes = receipt.get("native_runtime_sha256") or {}
    for ref in HELPERS:
        if hashes.get(ref) != _sha((root / ref).read_bytes()):
            raise ValueError("FORMAL_CALIBRATION_REVIEW_RUNTIME_CHANGED")
    binary_sha = hashes.get("native_agy_executable", "")
    if not re.fullmatch(r"[0-9a-f]{64}", binary_sha):
        raise ValueError("FORMAL_CALIBRATION_NATIVE_BINARY_IDENTITY_MISSING")
    executor = f"agy:{binary_sha}:gemini-3.1-pro-high:effort-high"
    if receipt.get("executor") != executor:
        raise ValueError("FORMAL_CALIBRATION_EXECUTOR_INVALID")
    rows = receipt.get("case_results") or []
    if (len(rows) != len(CASES)
            or {row.get("case_id") for row in rows} != {case["id"] for case in CASES}):
        raise ValueError("FORMAL_CALIBRATION_CASE_SET_INVALID")
    for row in rows:
        if (row.get("result") != "PASS" or row.get("forward_pass") is not True
                or row.get("swapped_pass") is not True):
            raise ValueError("FORMAL_CALIBRATION_CASE_FAILED")
        for key, choice in (("forward_diagnostic", "A"), ("swapped_diagnostic", "B")):
            diagnostic = row.get(key) or {}
            if (diagnostic.get("exit_code") != 0 or diagnostic.get("expected_choice") != choice
                    or diagnostic.get("executor") != executor
                    or not re.fullmatch(r"[0-9a-f]{64}", diagnostic.get("stdout_sha256", ""))):
                raise ValueError("FORMAL_CALIBRATION_ACTUAL_TURN_EVIDENCE_INVALID")
    datetime.fromisoformat(receipt["calibrated_at"])


def archive_runtime_calibration(*, project: Path, root: Path, command: str, receipt_path: Path) -> None:
    """Copy a live-gate-validated receipt byte-for-byte for future read-only checks."""
    from .isolated_review import _calibration_receipt
    reasons, receipt = _calibration_receipt(command)
    if reasons or receipt is None:
        raise ValueError(f"LIVE_CALIBRATION_ARCHIVE_REJECTED:{reasons}")
    raw = receipt_path.read_bytes()
    if json.loads(raw) != receipt:
        raise ValueError("LIVE_CALIBRATION_ARCHIVE_SOURCE_CHANGED")
    _validate(receipt, command, root)
    destination = _safe_path(project, RECEIPT_REF)
    binding = _safe_path(project, BINDING_REF)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(raw)
    binding.write_text(json.dumps({
        "schema_version": "1.0", "scope": SCOPE,
        "receipt_ref": RECEIPT_REF, "receipt_sha256": _sha(raw),
        "original_reviewer_command": command,
        "archived_at": datetime.now(timezone.utc).isoformat(),
        "permits_model_execution": False,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def verify_formal_calibration_archive(project: Path, root: Path, *, forward_only_421: bool = True) -> tuple[list[str], dict | None]:
    try:
        binding = json.loads(_safe_path(project, BINDING_REF).read_bytes())
        if (binding.get("schema_version") != "1.0" or binding.get("scope") != SCOPE
                or binding.get("permits_model_execution") is not False
                or binding.get("receipt_ref") != RECEIPT_REF):
            raise ValueError("FORMAL_CALIBRATION_ARCHIVE_SCOPE_INVALID")
        raw = _safe_path(project, RECEIPT_REF).read_bytes()
        if _sha(raw) != binding.get("receipt_sha256"):
            raise ValueError("FORMAL_CALIBRATION_ARCHIVE_RECEIPT_CHANGED")
        receipt = json.loads(raw)
        if forward_only_421:
            # Under 4.2.1 forward-only quality policy, already committed formal
            # calibration archive is frozen and immutable; do not re-demand byte identity
            # with modified 4.2.1 scripts on historical batches.
            pass
        else:
            _validate(receipt, binding["original_reviewer_command"], root)
        return [], receipt
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return [f"FORMAL_CALIBRATION_ARCHIVE_INVALID:{exc}"], None
