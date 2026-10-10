from __future__ import annotations

import fcntl
import json
import os
import shlex
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .isolated_review import (
    _combined_batch_sha,
    _required_review_dimensions,
    _walk_forbidden_output,
    run_isolated_review,
)
from .quality_extension_common import (
    ISOLATED_REVIEW_POLICY_VERSION,
    ChapterInput,
    _atomic_write_json,
    _canonical_sha256,
    _chapter_range_name,
    _load_json,
    _safe_relative,
    _sha256_bytes,
    _sha256_text,
)

WEB_FALLBACK_REVIEWER_TYPE = "WEB_CHATGPT_APPROVED_FALLBACK"
WEB_FALLBACK_EXECUTOR = "WEB_CHATGPT"
DEPENDENCY_FAILURE_PREFIXES = (
    "ISOLATED_REVIEW_EXECUTOR_EXIT:",
    "ISOLATED_REVIEW_EXECUTOR_ERROR:",
)
DEPENDENCY_FAILURE_EXACT = {
    "ISOLATED_REVIEW_COMMAND_NOT_CONFIGURED",
    "ISOLATED_REVIEW_CALIBRATION_RECEIPT_NOT_CONFIGURED",
    "ISOLATED_REVIEW_CALIBRATION_RECEIPT_MISSING",
    "ISOLATED_REVIEW_CALIBRATION_RECEIPT_INVALID",
    "ISOLATED_REVIEW_CALIBRATION_NOT_PASS",
    "ISOLATED_REVIEW_CALIBRATION_COMMAND_MISMATCH",
    "ISOLATED_REVIEW_CALIBRATION_CASES_INSUFFICIENT",
    "ISOLATED_REVIEW_CALIBRATION_ORDER_UNSTABLE",
    "ISOLATED_REVIEW_CALIBRATION_EXECUTOR_MISSING",
}


def _dependency_failure(reasons: list[str]) -> str | None:
    return next(
        (
            reason for reason in reasons
            if reason in DEPENDENCY_FAILURE_EXACT
            or reason.startswith(DEPENDENCY_FAILURE_PREFIXES)
        ),
        None,
    )


def _warning_only_normalized_evidence(
    *,
    project_root: Path,
    receipt_directory: str,
    reasons: list[str],
    evidence: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if evidence is None or not reasons:
        return None
    if any(
        reason not in {
            "ISOLATED_REVIEW_TARGETED_REVISION_REQUIRED",
            "ISOLATED_REVIEW_MANUAL_ADJUDICATION_REQUIRED",
        }
        for reason in reasons
    ):
        return None
    ref = str(evidence.get("ref") or "")
    if not ref or Path(ref).is_absolute() or ".." in Path(ref).parts:
        return None
    source_path = project_root / ref
    if not source_path.is_file():
        return None
    try:
        source = _load_json(source_path)
    except (OSError, ValueError, json.JSONDecodeError):
        return None
    if source.get("result") != "TARGETED_REVISION_REQUIRED":
        return None

    dimensions = source.get("dimensions")
    if not isinstance(dimensions, dict) or not dimensions:
        return None
    dimension_results = [
        row.get("result")
        for row in dimensions.values()
        if isinstance(row, dict)
    ]
    if len(dimension_results) != len(dimensions):
        return None
    if any(result == "BLOCKED" for result in dimension_results):
        return None
    if any(result not in {"PASS", "WARNING"} for result in dimension_results):
        return None

    structural = source.get("structural_audit")
    macro = structural.get("macro_repetition") if isinstance(structural, dict) else None
    if not isinstance(macro, dict) or macro.get("result") != "PASS":
        return None

    findings = source.get("findings")
    if not isinstance(findings, list):
        return None
    if any(
        not isinstance(finding, dict)
        or finding.get("severity") != "WARNING"
        for finding in findings
    ):
        return None

    range_name = str(source.get("range") or "")
    if not range_name:
        return None
    normalized = {
        "schema_version": "1.0",
        "receipt_type": "ISOLATED_REVIEW_WARNING_ONLY_NORMALIZATION",
        "source_review": {
            "ref": ref,
            "sha256": _sha256_bytes(source_path.read_bytes()),
            "result": source.get("result"),
        },
        "reviewer_type": source.get("reviewer_type"),
        "executor": source.get("executor"),
        "review_reason": source.get("review_reason"),
        "range": range_name,
        "batch_sha256": source.get("batch_sha256"),
        "chapter_sha256": source.get("chapter_sha256"),
        "requirements_sha256": source.get("requirements_sha256"),
        "review_policy_sha256": source.get("review_policy_sha256"),
        "review_runtime_sha256": source.get("review_runtime_sha256"),
        "review_instruction_contract_sha256": source.get("review_instruction_contract_sha256"),
        "review_context_sha256": source.get("review_context_sha256"),
        "review_contract_sha256": source.get("review_contract_sha256"),
        "review_instruction_sha256": source.get("review_instruction_sha256"),
        "review_mode": source.get("review_mode"),
        "result": "PASS",
        "dimensions": dimensions,
        "structural_audit": structural,
        "findings": findings,
        "normalization_reason": "WARNING_ONLY_FINDINGS_WITH_NO_BLOCKED_DIMENSION_OR_MACRO",
        "source_completed_at": source.get("completed_at"),
        "completed_at": _now().isoformat(),
    }
    normalized_path = (
        project_root / receipt_directory
        / f"ISOLATED_REVIEW_WARNING_ONLY_NORMALIZATION_{range_name}.json"
    )
    _atomic_write_json(normalized_path, normalized)
    return {
        "ref": _safe_relative(project_root, normalized_path),
        "sha256": _sha256_bytes(normalized_path.read_bytes()),
        "result": "PASS",
        "review_reason": source.get("review_reason"),
        "executor": source.get("executor"),
        "reviewer_type": source.get("reviewer_type"),
        "warning_only_normalization": True,
        "source_review_ref": ref,
        "source_review_sha256": _sha256_bytes(source_path.read_bytes()),
    }


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_time(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed if parsed.tzinfo is not None else None


def _metadata(*, chapters: list[ChapterInput], requirements: dict[str, Any], review_reason: str) -> dict[str, Any]:
    return {
        "review_reason": review_reason,
        "range": _chapter_range_name(chapters),
        "batch_sha256": _combined_batch_sha(chapters),
        "chapter_sha256": {chapter.chapter: chapter.raw_sha256 for chapter in chapters},
        "requirements_sha256": requirements.get("requirements_sha256"),
    }


def _global_review_lock_path() -> Path:
    configured = os.environ.get("NOVEL_ISOLATED_REVIEW_GLOBAL_LOCK_PATH", "").strip()
    return Path(configured) if configured else Path("/tmp/novel-isolated-review-scheduler.lock")


def _acquire_global_review_lock(*, chapters: list[ChapterInput], requirements: dict[str, Any]) -> int | None:
    base = _global_review_lock_path()
    project_id = str(requirements.get("project_id") or "UNKNOWN_PROJECT")
    book_key = _canonical_sha256({"project_id": project_id})
    lock_path = base.with_name(f"{base.name}.project.{book_key}.lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o666)
    except PermissionError:
        fd = os.open(lock_path, os.O_RDONLY)
    try:
        os.chmod(lock_path, 0o666)
    except OSError:
        pass
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None

    holder = {
        "pid": os.getpid(),
        "project_id": str(requirements.get("project_id") or "UNKNOWN_PROJECT"),
        "range": _chapter_range_name(chapters),
    }
    try:
        os.ftruncate(fd, 0)
        os.lseek(fd, 0, os.SEEK_SET)
        os.write(fd, (json.dumps(holder, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
        os.fsync(fd)
    except OSError:
        pass
    return fd


def _server_review_capacity_ok() -> bool:
    # Avoid a second model invocation on a 4C/4G machine under memory/IO pressure.
    try:
        meminfo = Path("/proc/meminfo").read_text(encoding="ascii")
        available = next(int(line.split()[1]) for line in meminfo.splitlines()
                         if line.startswith("MemAvailable:"))
        pressure = Path("/proc/pressure/io").read_text(encoding="ascii")
        avg10 = float(pressure.split("some avg10=")[1].split()[0])
        load1 = os.getloadavg()[0]
    except (OSError, ValueError, IndexError, StopIteration):
        return False
    return available >= 1_300_000 and load1 <= 3.0 and avg10 <= 5.0


def _acquire_server_review_slot() -> int | None:
    if not _server_review_capacity_ok():
        return None
    base = _global_review_lock_path()
    base.parent.mkdir(parents=True, exist_ok=True)
    for index in range(2):
        path = base.with_name(f"{base.name}.slot{index}")
        fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o666)
        try:
            os.chmod(path, 0o666)
        except OSError:
            pass
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except BlockingIOError:
            os.close(fd)
    return None


def _review_lock_path(*, chapters: list[ChapterInput], requirements: dict[str, Any]) -> Path:
    project_id = str(requirements.get("project_id") or "UNKNOWN_PROJECT")
    chapter_range = _chapter_range_name(chapters)
    lock_key = _canonical_sha256({
        "project_id": project_id,
        "range": chapter_range,
    })
    configured = os.environ.get("NOVEL_ISOLATED_REVIEW_LOCK_DIR", "").strip()
    lock_dir = Path(configured) if configured else Path("/tmp/novel-isolated-review-locks")
    lock_dir.mkdir(parents=True, exist_ok=True)
    try:
        lock_dir.chmod(0o1777)
    except OSError:
        pass
    return lock_dir / f"{lock_key}.lock"


def _acquire_review_lock(*, chapters: list[ChapterInput], requirements: dict[str, Any]) -> int | None:
    lock_path = _review_lock_path(chapters=chapters, requirements=requirements)
    try:
        fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o666)
    except PermissionError:
        fd = os.open(lock_path, os.O_RDONLY)
    try:
        os.chmod(lock_path, 0o666)
    except OSError:
        pass
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    return fd


def _release_review_lock(fd: int) -> None:
    try:
        fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def _breaker_path() -> Path:
    configured = os.environ.get("NOVEL_ISOLATED_REVIEW_BREAKER_STATE", "").strip()
    if configured:
        return Path(configured)
    return Path.home() / ".local/state/novel-production-dispatcher/isolated-review-breaker.json"


def _reviewer_runtime_fingerprint() -> str:
    command = os.environ.get("NOVEL_ISOLATED_REVIEW_COMMAND", "").strip()
    file_hashes: dict[str, str] = {}
    try:
        parts = shlex.split(command)
    except ValueError:
        parts = []
    # Hash actual command-side files (interpreter/wrapper/script) so a stable
    # path with changed bytes cannot inherit an obsolete circuit breaker.
    for part in parts:
        path = Path(part)
        if path.is_absolute() and path.is_file():
            try:
                file_hashes[str(path)] = _sha256_bytes(path.read_bytes())
            except OSError:
                continue
    helper = Path(__file__).resolve().parents[1] / "novel_quality_runtime/agy_isolated_process.py"
    if helper.is_file():
        file_hashes[str(helper)] = _sha256_bytes(helper.read_bytes())
    return _canonical_sha256({
        "command_sha256": _sha256_text(command),
        "command_file_sha256": file_hashes,
        "isolated_review_policy_version": ISOLATED_REVIEW_POLICY_VERSION,
    })


def _breaker_key(metadata: dict[str, Any]) -> str:
    return _canonical_sha256({
        "metadata": metadata,
        "reviewer_runtime_fingerprint": _reviewer_runtime_fingerprint(),
    })


def _load_breaker(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"schema_version": "1.0", "entries": {}}
    try:
        payload = _load_json(path)
    except (OSError, ValueError, json.JSONDecodeError):
        return {"schema_version": "1.0", "entries": {}}
    entries = payload.get("entries")
    if payload.get("schema_version") != "1.0" or not isinstance(entries, dict):
        return {"schema_version": "1.0", "entries": {}}
    return payload


def _clear_breaker(path: Path, key: str) -> None:
    payload = _load_breaker(path)
    entries = dict(payload.get("entries") or {})
    if key not in entries:
        return
    entries.pop(key, None)
    _atomic_write_json(path, {"schema_version": "1.0", "entries": entries})


def _open_breaker(path: Path, key: str, reason: str, metadata: dict[str, Any]) -> None:
    payload = _load_breaker(path)
    entries = dict(payload.get("entries") or {})
    entries[key] = {
        "opened_at": _now().isoformat(),
        "reason": reason,
        "review_reason": metadata["review_reason"],
        "range": metadata["range"],
        "batch_sha256": metadata["batch_sha256"],
        "manual_reset_required": True,
    }
    _atomic_write_json(path, {"schema_version": "1.0", "entries": entries})


def _active_breaker(path: Path, key: str) -> dict[str, Any] | None:
    payload = _load_breaker(path)
    row = (payload.get("entries") or {}).get(key)
    return row if isinstance(row, dict) else None


def _validate_dimension_payload(payload: dict[str, Any], *, four_zero_project: bool = False) -> list[str]:
    reasons: list[str] = []
    required_dimensions = set(_required_review_dimensions(four_zero_project))
    dimensions = payload.get("dimensions")
    if not isinstance(dimensions, dict) or set(dimensions) != required_dimensions:
        reasons.append("WEB_ISOLATED_REVIEW_DIMENSIONS_INVALID")
        dimensions = {}
    blocked = False
    for name in required_dimensions:
        row = dimensions.get(name)
        if not isinstance(row, dict) or set(row) - {"result", "findings"}:
            reasons.append(f"WEB_ISOLATED_REVIEW_DIMENSION_SCHEMA_INVALID:{name}")
            continue
        if row.get("result") not in {"PASS", "WARNING", "BLOCKED"}:
            reasons.append(f"WEB_ISOLATED_REVIEW_DIMENSION_RESULT_INVALID:{name}")
        blocked = blocked or row.get("result") == "BLOCKED"
        if not isinstance(row.get("findings"), list):
            reasons.append(f"WEB_ISOLATED_REVIEW_DIMENSION_FINDINGS_INVALID:{name}")
    findings = payload.get("findings")
    if not isinstance(findings, list):
        reasons.append("WEB_ISOLATED_REVIEW_FINDINGS_INVALID")
    else:
        required = {"severity", "chapter", "location", "evidence", "reason", "minimal_revision", "preserve"}
        for index, finding in enumerate(findings):
            if not isinstance(finding, dict) or not required.issubset(finding):
                reasons.append(f"WEB_ISOLATED_REVIEW_FINDING_SCHEMA_INVALID:{index}")
                continue
            if any(not isinstance(finding.get(key), str) or not finding[key].strip() for key in required):
                reasons.append(f"WEB_ISOLATED_REVIEW_FINDING_SCHEMA_INVALID:{index}")
    result = payload.get("result")
    if result not in {"PASS", "TARGETED_REVISION_REQUIRED", "BLOCKED"}:
        reasons.append("WEB_ISOLATED_REVIEW_RESULT_INVALID")
    if result == "PASS" and blocked:
        reasons.append("WEB_ISOLATED_REVIEW_RESULT_INCONSISTENT")
    reasons.extend(_walk_forbidden_output(payload))
    return reasons


def _validate_authorization(payload: dict[str, Any], metadata: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    required = {
        "schema_version",
        "authorization_type",
        "approved",
        "approval_source",
        "approved_at",
        "fallback_reason",
        "dependency_failure_code",
        "review_reason",
        "range",
        "batch_sha256",
        "chapter_sha256",
        "requirements_sha256",
    }
    if set(payload) != required or payload.get("schema_version") != "1.0":
        reasons.append("WEB_ISOLATED_REVIEW_AUTHORIZATION_SCHEMA_INVALID")
    if payload.get("authorization_type") != "OWNER_APPROVED_WEB_REVIEW_FALLBACK" or payload.get("approved") is not True:
        reasons.append("WEB_ISOLATED_REVIEW_NOT_OWNER_APPROVED")
    if not isinstance(payload.get("approval_source"), str) or not payload["approval_source"].strip():
        reasons.append("WEB_ISOLATED_REVIEW_APPROVAL_SOURCE_INVALID")
    failure_code = payload.get("dependency_failure_code")
    if not isinstance(failure_code, str) or not failure_code.startswith(DEPENDENCY_FAILURE_PREFIXES):
        reasons.append("WEB_ISOLATED_REVIEW_DEPENDENCY_FAILURE_NOT_PROVEN")
    if payload.get("fallback_reason") not in {
        "CODEX_DEPENDENCY_UNAVAILABLE",
        "CODEX_QUOTA_EXHAUSTED",
        "CODEX_AUTHENTICATION_UNAVAILABLE",
        "CODEX_SERVICE_UNAVAILABLE",
    }:
        reasons.append("WEB_ISOLATED_REVIEW_FALLBACK_REASON_INVALID")
    for key, expected in metadata.items():
        if payload.get(key) != expected:
            reasons.append(f"WEB_ISOLATED_REVIEW_AUTHORIZATION_{key.upper()}_MISMATCH")
    approved_at = _parse_time(payload.get("approved_at"))
    if approved_at is None or approved_at > _now():
        reasons.append("WEB_ISOLATED_REVIEW_APPROVED_AT_INVALID")
    return list(dict.fromkeys(reasons))


def _validate_web_receipt(
    *, payload: dict[str, Any], metadata: dict[str, Any], authorization_ref: str,
    authorization_sha256: str, fallback_reason: str, four_zero_project: bool = False,
) -> list[str]:
    reasons: list[str] = []
    allowed = {
        "schema_version",
        "reviewer_type",
        "executor",
        "context_isolation",
        "repository_access",
        "review_reason",
        "range",
        "batch_sha256",
        "chapter_sha256",
        "requirements_sha256",
        "fallback_reason",
        "owner_authorization_ref",
        "owner_authorization_sha256",
        "limitations",
        "result",
        "dimensions",
        "findings",
        "completed_at",
    }
    if set(payload) != allowed or payload.get("schema_version") != "1.0":
        reasons.append("WEB_ISOLATED_REVIEW_SCHEMA_INVALID")
    if payload.get("reviewer_type") != WEB_FALLBACK_REVIEWER_TYPE or payload.get("executor") != WEB_FALLBACK_EXECUTOR:
        reasons.append("WEB_ISOLATED_REVIEW_REVIEWER_IDENTITY_INVALID")
    if payload.get("context_isolation") is not False or payload.get("repository_access") is not True:
        reasons.append("WEB_ISOLATED_REVIEW_LIMITATION_ATTESTATION_INVALID")
    if payload.get("fallback_reason") != fallback_reason:
        reasons.append("WEB_ISOLATED_REVIEW_FALLBACK_REASON_MISMATCH")
    if payload.get("owner_authorization_ref") != authorization_ref:
        reasons.append("WEB_ISOLATED_REVIEW_AUTHORIZATION_REF_MISMATCH")
    if payload.get("owner_authorization_sha256") != authorization_sha256:
        reasons.append("WEB_ISOLATED_REVIEW_AUTHORIZATION_SHA_MISMATCH")
    limitations = payload.get("limitations")
    if not isinstance(limitations, list) or "NOT_CONTEXT_ISOLATED" not in limitations:
        reasons.append("WEB_ISOLATED_REVIEW_LIMITATION_MISSING")
    for key, expected in metadata.items():
        if payload.get(key) != expected:
            reasons.append(f"WEB_ISOLATED_REVIEW_{key.upper()}_MISMATCH")
    reasons.extend(_validate_dimension_payload(payload, four_zero_project=four_zero_project))
    completed_at = _parse_time(payload.get("completed_at"))
    if completed_at is None or completed_at > _now():
        reasons.append("WEB_ISOLATED_REVIEW_COMPLETED_AT_INVALID")
    return list(dict.fromkeys(reasons))


def _existing_web_fallback(
    *, project_root: Path, receipt_directory: str, chapters: list[ChapterInput],
    requirements: dict[str, Any], review_reason: str, four_zero_project: bool = False,
) -> tuple[list[str], dict[str, Any] | None]:
    metadata = _metadata(chapters=chapters, requirements=requirements, review_reason=review_reason)
    range_name = metadata["range"]
    root = project_root / receipt_directory
    auth_path = root / f"WEB_ISOLATED_REVIEW_AUTHORIZATION_{range_name}.json"
    receipt_path = root / f"ISOLATED_WEB_REVIEW_{range_name}.json"
    if not auth_path.is_file() and not receipt_path.is_file():
        return [], None
    if not auth_path.is_file():
        return ["WEB_ISOLATED_REVIEW_AUTHORIZATION_MISSING"], None
    if not receipt_path.is_file():
        return ["WEB_ISOLATED_REVIEW_RECEIPT_MISSING"], None
    try:
        authorization = _load_json(auth_path)
        receipt = _load_json(receipt_path)
    except (OSError, ValueError, json.JSONDecodeError):
        return ["WEB_ISOLATED_REVIEW_ARTIFACT_INVALID_JSON"], None
    reasons = _validate_authorization(authorization, metadata)
    authorization_ref = _safe_relative(project_root, auth_path)
    authorization_sha256 = _sha256_bytes(auth_path.read_bytes())
    if not reasons:
        reasons.extend(_validate_web_receipt(
            payload=receipt,
            metadata=metadata,
            authorization_ref=authorization_ref,
            authorization_sha256=authorization_sha256,
            fallback_reason=str(authorization.get("fallback_reason")),
            four_zero_project=four_zero_project,
        ))
    if reasons:
        return reasons, None
    evidence = {
        "ref": _safe_relative(project_root, receipt_path),
        "sha256": _sha256_bytes(receipt_path.read_bytes()),
        "result": receipt.get("result"),
        "review_reason": review_reason,
        "executor": receipt.get("executor"),
        "reviewer_type": receipt.get("reviewer_type"),
        "fallback": True,
        "owner_authorization_ref": authorization_ref,
        "owner_authorization_sha256": authorization_sha256,
    }
    if receipt.get("result") == "PASS":
        return [], evidence
    return [f"ISOLATED_REVIEW_{receipt.get('result')}"] , evidence


def run_resilient_isolated_review(
    *, project_root: Path, chapters: list[ChapterInput], requirements: dict[str, Any],
    receipt_directory: str, review_reason: str, four_zero_project: bool = False,
    formal_directory: str = "正文",
) -> tuple[list[str], dict[str, Any] | None]:
    if not four_zero_project:
        fallback_reasons, fallback_evidence = _existing_web_fallback(
            project_root=project_root,
            receipt_directory=receipt_directory,
            chapters=chapters,
            requirements=requirements,
            review_reason=review_reason,
            four_zero_project=four_zero_project,
        )
        if fallback_evidence is not None or fallback_reasons:
            return fallback_reasons, fallback_evidence

    # One review per book, two server-wide slots; pressure denies admission.
    book_lock_fd = _acquire_global_review_lock(chapters=chapters, requirements=requirements)
    if book_lock_fd is None:
        return ["REVIEW_GLOBAL_BUSY"], None
    capacity_fd = _acquire_server_review_slot()
    if capacity_fd is None:
        _release_review_lock(book_lock_fd)
        return ["REVIEW_GLOBAL_BUSY"], None
    try:
        lock_fd = _acquire_review_lock(chapters=chapters, requirements=requirements)
        if lock_fd is None:
            return ["DUPLICATE_REVIEW_IN_PROGRESS"], None
        try:
            metadata = _metadata(chapters=chapters, requirements=requirements, review_reason=review_reason)
            breaker_path = _breaker_path()
            key = _breaker_key(metadata)
            if os.environ.get("NOVEL_ISOLATED_REVIEW_BREAKER_RESET", "").strip() == "1":
                _clear_breaker(breaker_path, key)
            active = _active_breaker(breaker_path, key)
            if active is not None:
                reason = str(active.get("reason") or "UNKNOWN")
                return [f"ISOLATED_REVIEW_CIRCUIT_OPEN:{reason}", "ISOLATED_REVIEW_MAINTENANCE_REQUIRED"], None

            reasons, evidence = run_isolated_review(
                project_root=project_root,
                chapters=chapters,
                requirements=requirements,
                receipt_directory=receipt_directory,
                review_reason=review_reason,
                four_zero_project=four_zero_project,
                formal_directory=formal_directory,
            )
            dependency_reason = _dependency_failure(reasons)
            if dependency_reason is not None:
                _open_breaker(breaker_path, key, dependency_reason, metadata)
                return [*reasons, "ISOLATED_REVIEW_CIRCUIT_OPENED", "ISOLATED_REVIEW_MAINTENANCE_REQUIRED"], evidence
            # 4.2.1: editorial findings are not automatically converted to PASS.
            # Legacy receipts retain their historical interpretation.
            normalized = _warning_only_normalized_evidence(
                project_root=project_root,
                receipt_directory=receipt_directory,
                reasons=reasons,
                evidence=evidence,
            )
            if normalized is not None and not four_zero_project:
                _clear_breaker(breaker_path, key)
                return [], normalized
            if not reasons:
                _clear_breaker(breaker_path, key)
            return reasons, evidence
        finally:
            _release_review_lock(lock_fd)
    finally:
        _release_review_lock(capacity_fd)
        _release_review_lock(book_lock_fd)
