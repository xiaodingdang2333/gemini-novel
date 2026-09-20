from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .semantic_review import SemanticReviewResult
from .semantic_evidence import validate_four_zero_fact_delta, validate_legacy_fact_delta
from .validation_plan import ValidationPlanError, resolve_chapter_artifact

GIT_REVIEW_RECEIPT = "GIT_REVIEW_RECEIPT"
REVIEWER_TYPE = "WEB_CHATGPT_CHAPTER_REVIEW"
SERVER_REVIEWER_TYPE = "SERVER_CODEX_CHAPTER_REVIEW"
REQUIRED_DIMENSIONS = (
    "native_language_quality",
    "continuity",
    "character_consistency",
    "pacing_and_paid_hook",
    "creative_craft",
    "source_contamination",
    "originality_risk",
    "chinese_readability",
    "platform_readability",
)
BORDERLINE_APPROVABLE_DIMENSIONS = {
    "originality_risk": "ORIGINALITY_BORDERLINE",
    "source_contamination": "SOURCE_CONTAMINATION_BORDERLINE",
}
SPECIAL_OWNER_APPROVAL_SCOPES = {
    "LENGTH_EXCEPTION",
    "RETROSPECTIVE_IMPORT",
    "ORIGINALITY_BORDERLINE",
    "SOURCE_CONTAMINATION_BORDERLINE",
    "PUBLISHED_FORMAL_EDIT",
    "GATE_OVERRIDE",
}
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_SESSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{15,127}$")
_PLACEHOLDER_MARKER_RE = re.compile(
    r"^(?:todo|tbd|placeholder|待补(?:充)?|无问题|全部通过|同上|模板)\s*(?:[:：,，。.!！]|$)",
    re.IGNORECASE,
)


def raw_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _invalid_result(
    *,
    reasons: list[str],
    receipt_path: Path | None = None,
    receipt_sha256: str | None = None,
    draft_sha256: str | None = None,
    dimensions: dict[str, dict[str, Any]] | None = None,
    receipt_schema_version: str | None = None,
    owner_approval_status: str | None = None,
    owner_approval_scopes: tuple[str, ...] = (),
) -> SemanticReviewResult:
    return SemanticReviewResult(
        status="BLOCKED",
        review_mode=GIT_REVIEW_RECEIPT,
        executor=REVIEWER_TYPE,
        dimensions=dimensions or {},
        receipt_schema_version=receipt_schema_version,
        required_revisions=tuple(dict.fromkeys(reasons)),
        receipt_path=str(receipt_path) if receipt_path else None,
        receipt_sha256=receipt_sha256,
        draft_sha256=draft_sha256,
        owner_approval_status=owner_approval_status,
        owner_approval_scopes=owner_approval_scopes,
    )


def _parse_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    parsed = parsed.astimezone(timezone.utc)
    if parsed > datetime.now(timezone.utc):
        return None
    return parsed


def _is_placeholder_message(message: str) -> bool:
    """Reject placeholder markers without banning ordinary words used inside real evidence.

    The old substring regex rejected any finding containing Chinese words such as
    ``模板`` or ``待补`` even when they appeared in a substantive sentence like
    ``没有复制外部作品的事件模板``. Placeholder detection is now marker-oriented:
    generic evidence such as ``全部通过，没有问题`` or ``模板：待补`` still fails
    closed, while chapter-specific analysis may discuss templates or missing-item
    concepts in normal prose.
    """
    return bool(_PLACEHOLDER_MARKER_RE.match(message.strip()))


def _finding_messages(value: Any, *, require_nonempty: bool = True) -> list[str] | None:
    if not isinstance(value, list) or (require_nonempty and not value):
        return None
    messages: list[str] = []
    for finding in value:
        if isinstance(finding, str):
            message = finding.strip()
        elif isinstance(finding, dict):
            if set(finding) - {"code", "severity", "message"}:
                return None
            if not all(isinstance(finding.get(key), str) for key in ("code", "severity", "message")):
                return None
            if not finding["code"].strip() or not finding["severity"].strip():
                return None
            message = finding["message"].strip()
        else:
            return None
        if len(message) < 8 or _is_placeholder_message(message):
            return None
        messages.append(message)
    return messages


def _validate_review_execution(
    payload: Any, draft_bytes: bytes, *, allow_source_byte_count_mismatch: bool = False
) -> list[str]:
    reasons: list[str] = []
    if not isinstance(payload, dict):
        return ["SEMANTIC_REVIEW_EXECUTION_MISSING"]
    allowed = {
        "full_text_read", "started_at", "completed_at", "source_byte_count",
        "source_line_count", "review_session_id",
    }
    if set(payload) - allowed:
        reasons.append("SEMANTIC_REVIEW_EXECUTION_SCHEMA_INVALID")
    if payload.get("full_text_read") is not True:
        reasons.append("SEMANTIC_REVIEW_FULL_TEXT_NOT_ATTESTED")
    if payload.get("source_byte_count") != len(draft_bytes) and not allow_source_byte_count_mismatch:
        reasons.append("SEMANTIC_REVIEW_SOURCE_BYTE_COUNT_MISMATCH")
    try:
        line_count = len(draft_bytes.decode("utf-8-sig").splitlines())
    except UnicodeDecodeError:
        return ["SEMANTIC_REVIEW_DRAFT_NOT_UTF8"]
    if payload.get("source_line_count") != line_count:
        reasons.append("SEMANTIC_REVIEW_SOURCE_LINE_COUNT_MISMATCH")
    session_id = payload.get("review_session_id")
    if not isinstance(session_id, str) or not _SESSION_RE.fullmatch(session_id):
        reasons.append("SEMANTIC_REVIEW_SESSION_ID_INVALID")
    started = _parse_timestamp(payload.get("started_at"))
    completed = _parse_timestamp(payload.get("completed_at"))
    if started is None or completed is None or completed <= started:
        reasons.append("SEMANTIC_REVIEW_EXECUTION_TIME_INVALID")
    return reasons


def _validate_owner_approval(
    payload: Any,
    *,
    current_draft_sha256: str | None = None,
    required_scope: str | None = None,
) -> tuple[list[str], str | None, set[str]]:
    reasons: list[str] = []
    scopes: set[str] = set()
    if not isinstance(payload, dict):
        return ["SEMANTIC_REVIEW_OWNER_APPROVAL_SCHEMA_INVALID"], None, scopes
    allowed = {
        "status", "approved_by", "approved_at", "evidence_ref", "approval_scope",
        "content_sha256", "overridden_gates",
    }
    if set(payload) - allowed:
        return ["SEMANTIC_REVIEW_OWNER_APPROVAL_SCHEMA_INVALID"], None, scopes
    status = payload.get("status")
    if status == "NOT_REQUIRED":
        if set(payload) != {"status"}:
            reasons.append("SEMANTIC_REVIEW_OWNER_APPROVAL_SCHEMA_INVALID")
        return reasons, status, scopes
    if status != "APPROVED":
        reasons.append("SEMANTIC_REVIEW_OWNER_APPROVAL_STATUS_INVALID")
        return reasons, str(status) if status is not None else None, scopes
    if not all(isinstance(payload.get(key), str) and payload[key].strip()
               for key in ("approved_by", "approved_at", "evidence_ref")):
        reasons.append("SEMANTIC_REVIEW_OWNER_APPROVAL_EVIDENCE_MISSING")
    elif _parse_timestamp(payload.get("approved_at")) is None:
        reasons.append("SEMANTIC_REVIEW_OWNER_APPROVAL_TIME_INVALID")
    raw_scopes = payload.get("approval_scope")
    if not isinstance(raw_scopes, list) or not raw_scopes or any(
        not isinstance(scope, str) or scope not in SPECIAL_OWNER_APPROVAL_SCOPES for scope in raw_scopes
    ) or len(set(raw_scopes)) != len(raw_scopes):
        reasons.append("SEMANTIC_REVIEW_OWNER_APPROVAL_SCOPE_INVALID")
    else:
        scopes = set(raw_scopes)
    content_sha = payload.get("content_sha256")
    if not isinstance(content_sha, str) or not _SHA256_RE.fullmatch(content_sha):
        reasons.append("SEMANTIC_REVIEW_OWNER_APPROVAL_CONTENT_SHA_INVALID")
    elif current_draft_sha256 is not None and content_sha != current_draft_sha256:
        reasons.append("SEMANTIC_REVIEW_OWNER_APPROVAL_CONTENT_SHA_MISMATCH")
    if "GATE_OVERRIDE" in scopes:
        gates = payload.get("overridden_gates")
        if (
            not isinstance(gates, list) or not gates or len(set(gates)) != len(gates)
            or any(not isinstance(gate, str) or not gate.strip() for gate in gates)
        ):
            reasons.append("SEMANTIC_REVIEW_GATE_OVERRIDE_TARGETS_REQUIRED")
        if any(gate in {"continuity", "character_consistency", "native_language_quality", "creative_craft"}
               for gate in (gates if isinstance(gates, list) else ())):
            reasons.append("SEMANTIC_REVIEW_GATE_OVERRIDE_TARGET_FORBIDDEN")
    elif "overridden_gates" in payload:
        reasons.append("SEMANTIC_REVIEW_GATE_OVERRIDE_SCOPE_MISSING")
    if required_scope is not None and required_scope not in scopes:
        reasons.append(f"SEMANTIC_REVIEW_APPROVAL_SCOPE_REQUIRED:{required_scope}")
    return reasons, status, scopes


def load_and_validate_receipt(
    *,
    project_root: Path,
    manifest: dict[str, Any],
    chapter: str,
    draft_path: Path,
    required_dimensions: tuple[str, ...],
    receipt_path: Path | None = None,
    semantic_review_executor: str | None = None,
    accepted_prior_draft_sha256: str | None = None,
) -> SemanticReviewResult:
    """Fail-closed validation of a chapter-specific semantic review receipt."""
    try:
        path = receipt_path or resolve_chapter_artifact(
            project_root,
            chapter,
            manifest.get("artifact_layout"),
            "review_receipt",
            strict_unique=True,
        )
    except ValidationPlanError as exc:
        reason = "SEMANTIC_REVIEW_RECEIPT_PATH_UNSAFE" if "PATH" in str(exc) or "ESCAPES" in str(exc) else str(exc)
        return _invalid_result(reasons=[reason])
    if not path.is_file():
        return _invalid_result(reasons=["SEMANTIC_REVIEW_RECEIPT_MISSING"], receipt_path=path)
    try:
        receipt_bytes = path.read_bytes()
        receipt_sha = hashlib.sha256(receipt_bytes).hexdigest()
        payload = json.loads(receipt_bytes.decode("utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return _invalid_result(reasons=["SEMANTIC_REVIEW_RECEIPT_INVALID_JSON"], receipt_path=path)
    try:
        draft_bytes = draft_path.read_bytes()
        current_draft_sha = hashlib.sha256(draft_bytes).hexdigest()
    except OSError:
        return _invalid_result(
            reasons=["SEMANTIC_REVIEW_DRAFT_UNREADABLE"],
            receipt_path=path,
            receipt_sha256=receipt_sha,
        )
    if not isinstance(payload, dict):
        return _invalid_result(
            reasons=["SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID"],
            receipt_path=path,
            receipt_sha256=receipt_sha,
            draft_sha256=current_draft_sha,
        )

    reasons: list[str] = []
    allowed_fields = {
        "schema_version", "project_id", "chapter", "draft_sha256",
        "draft_byte_count", "reviewer_type", "review_result", "reviewed_at",
        "review_execution", "dimensions", "fact_delta", "findings", "owner_approval",
    }
    schema_version = payload.get("schema_version")
    if set(payload) - allowed_fields or schema_version not in {"2.0", "2.1", "2.2"}:
        reasons.append("SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID")
    if schema_version == "2.0" and "fact_delta" in payload:
        reasons.append("SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID")
    if payload.get("project_id") != manifest.get("project_id"):
        reasons.append("SEMANTIC_REVIEW_PROJECT_MISMATCH")
    if payload.get("chapter") != chapter:
        reasons.append("SEMANTIC_REVIEW_CHAPTER_MISMATCH")
    declared_sha = payload.get("draft_sha256")
    title_only_prior_binding = (
        isinstance(declared_sha, str)
        and _SHA256_RE.fullmatch(declared_sha) is not None
        and isinstance(accepted_prior_draft_sha256, str)
        and declared_sha == accepted_prior_draft_sha256
        and declared_sha != current_draft_sha
    )
    if not isinstance(declared_sha, str) or not _SHA256_RE.fullmatch(declared_sha):
        reasons.append("SEMANTIC_REVIEW_DRAFT_SHA_INVALID")
    elif declared_sha != current_draft_sha and not title_only_prior_binding:
        reasons.append("SEMANTIC_REVIEW_DRAFT_SHA_MISMATCH")
    if payload.get("draft_byte_count") != len(draft_bytes) and not title_only_prior_binding:
        reasons.append("SEMANTIC_REVIEW_DRAFT_BYTE_COUNT_MISMATCH")
    effective_executor = semantic_review_executor or manifest.get("semantic_review_executor")
    expected_reviewer_type = SERVER_REVIEWER_TYPE if effective_executor == "SERVER_CODEX" else REVIEWER_TYPE
    if payload.get("reviewer_type") != expected_reviewer_type:
        reasons.append("SEMANTIC_REVIEW_REVIEWER_TYPE_INVALID")

    reviewed_at = _parse_timestamp(payload.get("reviewed_at"))
    if reviewed_at is None:
        reasons.append("SEMANTIC_REVIEW_REVIEWED_AT_INVALID")
    execution = payload.get("review_execution") if isinstance(payload.get("review_execution"), dict) else {}
    if (
        title_only_prior_binding
        and execution
        and payload.get("draft_byte_count") != execution.get("source_byte_count")
    ):
        reasons.append("SEMANTIC_REVIEW_TITLE_ONLY_PRIOR_BYTE_COUNT_INCONSISTENT")
    reasons.extend(_validate_review_execution(
        payload.get("review_execution"),
        draft_bytes,
        allow_source_byte_count_mismatch=title_only_prior_binding,
    ))
    completed_at = _parse_timestamp(execution.get("completed_at"))
    if reviewed_at is not None and completed_at is not None and reviewed_at != completed_at:
        reasons.append("SEMANTIC_REVIEW_REVIEWED_AT_MISMATCH")

    approval_reasons, approval_status, approval_scopes = _validate_owner_approval(
        payload.get("owner_approval"),
        current_draft_sha256=declared_sha if title_only_prior_binding else current_draft_sha,
    )
    reasons.extend(approval_reasons)

    if _finding_messages(payload.get("findings")) is None:
        reasons.append("SEMANTIC_REVIEW_TOP_FINDINGS_REQUIRED")

    dimensions = payload.get("dimensions")
    if not isinstance(dimensions, dict):
        reasons.append("SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID")
        dimensions = {}
    all_dimension_messages: list[str] = []
    borderline_dimensions: list[str] = []
    for name in required_dimensions:
        entry = dimensions.get(name)
        if not isinstance(entry, dict):
            reasons.append(f"SEMANTIC_REVIEW_REQUIRED_DIMENSION_MISSING:{name}")
            continue
        messages = _finding_messages(entry.get("findings"))
        result = entry.get("result")
        if set(entry) - {"result", "findings"} or result not in {"PASS", "BORDERLINE", "BLOCKED"} or messages is None:
            reasons.append(f"SEMANTIC_REVIEW_DIMENSION_EVIDENCE_INVALID:{name}")
            continue
        if result == "BORDERLINE":
            if name not in BORDERLINE_APPROVABLE_DIMENSIONS:
                reasons.append(f"SEMANTIC_REVIEW_BORDERLINE_NOT_APPROVABLE:{name}")
            else:
                borderline_dimensions.append(name)
        all_dimension_messages.extend(messages)

    if schema_version in {"2.1", "2.2"}:
        if set(dimensions) != set(required_dimensions):
            reasons.append("SEMANTIC_REVIEW_DIMENSION_SCOPE_NOT_EXACT")
        if schema_version == "2.2":
            reasons.extend(validate_four_zero_fact_delta(payload.get("fact_delta")))
        else:
            reasons.extend(validate_legacy_fact_delta(payload.get("fact_delta")))

    normalized = [message.casefold() for message in all_dimension_messages]
    duplicate_count = Counter(normalized).most_common(1)[0][1] if normalized else 0
    if len(set(normalized)) < min(3, len(required_dimensions)) or duplicate_count > max(2, len(normalized) // 2):
        reasons.append("SEMANTIC_REVIEW_FINDINGS_SUSPICIOUSLY_REPETITIVE")

    top_result = payload.get("review_result")
    if top_result not in {"PASS", "PASS_WITH_OWNER_APPROVAL", "BLOCKED"}:
        reasons.append("SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID")
    dim_results = [dimensions.get(name, {}).get("result") for name in required_dimensions]
    if any(result == "BLOCKED" for result in dim_results):
        if top_result != "BLOCKED":
            reasons.append("SEMANTIC_REVIEW_RESULT_INCONSISTENT")
        reasons.append("SEMANTIC_REVIEW_DIMENSION_BLOCKED")
    elif borderline_dimensions:
        expected_scopes = {BORDERLINE_APPROVABLE_DIMENSIONS[name] for name in borderline_dimensions}
        if top_result != "PASS_WITH_OWNER_APPROVAL":
            reasons.append("SEMANTIC_REVIEW_BORDERLINE_RESULT_INCONSISTENT")
        if approval_status != "APPROVED":
            reasons.append("SEMANTIC_REVIEW_BORDERLINE_OWNER_APPROVAL_REQUIRED")
        if not expected_scopes.issubset(approval_scopes):
            reasons.append("SEMANTIC_REVIEW_BORDERLINE_APPROVAL_SCOPE_MISMATCH")
    elif all(result == "PASS" for result in dim_results):
        if top_result != "PASS":
            reasons.append("SEMANTIC_REVIEW_RESULT_INCONSISTENT")
    else:
        reasons.append("SEMANTIC_REVIEW_REQUIRED_DIMENSION_NOT_PASS")

    approval_scopes_tuple = tuple(sorted(approval_scopes))
    if reasons:
        return _invalid_result(
            reasons=reasons,
            receipt_path=path,
            receipt_sha256=receipt_sha,
            draft_sha256=current_draft_sha,
            dimensions=dimensions,
            receipt_schema_version=str(schema_version) if schema_version is not None else None,
            owner_approval_status=approval_status,
            owner_approval_scopes=approval_scopes_tuple,
        )
    return SemanticReviewResult(
        status="PASS",
        review_mode=GIT_REVIEW_RECEIPT,
        executor=expected_reviewer_type,
        dimensions=dimensions,
        receipt_schema_version=str(schema_version) if schema_version is not None else None,
        fact_delta=dict(payload["fact_delta"]) if schema_version in {"2.1", "2.2"} else None,
        receipt_path=str(path.relative_to(project_root).as_posix()),
        receipt_sha256=receipt_sha,
        draft_sha256=current_draft_sha,
        owner_approval_status=approval_status,
        owner_approval_scopes=approval_scopes_tuple,
        approved_borderline_dimensions=tuple(sorted(borderline_dimensions)),
    )
