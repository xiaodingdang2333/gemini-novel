from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .semantic_review import SemanticReviewResult
from .validation_plan import ValidationPlanError, resolve_chapter_artifact

GIT_REVIEW_RECEIPT = "GIT_REVIEW_RECEIPT"
REVIEWER_TYPE = "WEB_CHATGPT_OWNER_SUPERVISED"
REQUIRED_DIMENSIONS = (
    "native_language_quality",
    "continuity",
    "character_consistency",
    "pacing_and_paid_hook",
    "originality_risk",
)
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_CHAPTER_RE = re.compile(r"^CH[0-9]{3}$")


def raw_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _invalid_result(*, reasons: list[str], receipt_path: Path | None = None,
                    receipt_sha256: str | None = None, draft_sha256: str | None = None,
                    dimensions: dict[str, dict[str, Any]] | None = None) -> SemanticReviewResult:
    return SemanticReviewResult(
        status="BLOCKED", review_mode=GIT_REVIEW_RECEIPT,
        executor=REVIEWER_TYPE, dimensions=dimensions or {},
        required_revisions=tuple(dict.fromkeys(reasons)),
        receipt_path=str(receipt_path) if receipt_path else None,
        receipt_sha256=receipt_sha256, draft_sha256=draft_sha256,
    )


def _timestamp_valid(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    if parsed.tzinfo is None:
        return False
    return parsed.astimezone(timezone.utc) <= datetime.now(timezone.utc)


def _findings_valid(value: Any) -> bool:
    if not isinstance(value, list):
        return False
    for finding in value:
        if isinstance(finding, str):
            continue
        if not isinstance(finding, dict):
            return False
<<<<<<< HEAD
        if set(finding) - {"code", "severity", "message"}:
            return False
=======
>>>>>>> origin/feat/unified-novel-production-dispatcher
        if not all(isinstance(finding.get(key), str) for key in ("code", "severity", "message")):
            return False
    return True


def load_and_validate_receipt(
    *, project_root: Path, manifest: dict[str, Any], chapter: str, draft_path: Path,
    required_dimensions: tuple[str, ...], receipt_path: Path | None = None,
) -> SemanticReviewResult:
    """Validate an owner-supervised Git receipt against the current draft bytes."""
    try:
        path = receipt_path or resolve_chapter_artifact(
            project_root, chapter, manifest.get("artifact_layout"), "review_receipt", strict_unique=True,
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
    except (OSError, UnicodeDecodeError):
        return _invalid_result(reasons=["SEMANTIC_REVIEW_RECEIPT_INVALID_JSON"], receipt_path=path)
    except json.JSONDecodeError:
        return _invalid_result(reasons=["SEMANTIC_REVIEW_RECEIPT_INVALID_JSON"], receipt_path=path, receipt_sha256=receipt_sha)
    try:
        current_draft_sha = raw_sha256(draft_path)
    except OSError:
        return _invalid_result(reasons=["SEMANTIC_REVIEW_DRAFT_SHA_MISMATCH"], receipt_path=path, receipt_sha256=receipt_sha)
    if not isinstance(payload, dict):
        return _invalid_result(reasons=["SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID"], receipt_path=path, receipt_sha256=receipt_sha, draft_sha256=current_draft_sha)
    reasons: list[str] = []
    allowed_fields = {
        "schema_version", "project_id", "chapter", "draft_sha256", "reviewer_type",
        "review_result", "reviewed_at", "dimensions", "findings", "owner_approved",
    }
    if set(payload) - allowed_fields:
        reasons.append("SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID")
    if payload.get("schema_version") != "1.0":
        reasons.append("SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID")
    if payload.get("project_id") != manifest.get("project_id"):
        reasons.append("SEMANTIC_REVIEW_PROJECT_MISMATCH")
    if payload.get("chapter") != chapter:
        reasons.append("SEMANTIC_REVIEW_CHAPTER_MISMATCH")
    declared_sha = payload.get("draft_sha256")
    if not isinstance(declared_sha, str) or not _SHA256_RE.fullmatch(declared_sha):
        reasons.append("SEMANTIC_REVIEW_DRAFT_SHA_INVALID")
    elif declared_sha != current_draft_sha:
        reasons.append("SEMANTIC_REVIEW_DRAFT_SHA_MISMATCH")
    if payload.get("reviewer_type") != REVIEWER_TYPE:
        reasons.append("SEMANTIC_REVIEW_REVIEWER_TYPE_INVALID")
    if not _timestamp_valid(payload.get("reviewed_at")):
        reasons.append("SEMANTIC_REVIEW_REVIEWED_AT_INVALID")
    if payload.get("owner_approved") is not True:
        reasons.append("SEMANTIC_REVIEW_OWNER_NOT_APPROVED")
    if not _findings_valid(payload.get("findings")):
        reasons.append("SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID")
    dimensions = payload.get("dimensions")
    if not isinstance(dimensions, dict):
        reasons.append("SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID")
        dimensions = {}
    for name in required_dimensions:
        entry = dimensions.get(name)
        if not isinstance(entry, dict):
            reasons.append("SEMANTIC_REVIEW_REQUIRED_DIMENSION_MISSING")
            continue
        if set(entry) - {"result", "findings"} or entry.get("result") not in {"PASS", "BLOCKED"} or not _findings_valid(entry.get("findings")):
            reasons.append("SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID")
    top_result = payload.get("review_result")
    if top_result not in {"PASS", "BLOCKED"}:
        reasons.append("SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID")
    dim_results = [dimensions.get(name, {}).get("result") for name in required_dimensions]
    if any(result == "BLOCKED" for result in dim_results):
        if top_result != "BLOCKED":
            reasons.append("SEMANTIC_REVIEW_RESULT_INCONSISTENT")
        reasons.append("SEMANTIC_REVIEW_DIMENSION_BLOCKED")
    elif all(result == "PASS" for result in dim_results) and top_result != "PASS":
        reasons.append("SEMANTIC_REVIEW_RESULT_INCONSISTENT")
    if reasons:
        return _invalid_result(reasons=reasons, receipt_path=path, receipt_sha256=receipt_sha, draft_sha256=current_draft_sha, dimensions=dimensions)
    return SemanticReviewResult(
        status="PASS", review_mode=GIT_REVIEW_RECEIPT, executor=REVIEWER_TYPE,
        dimensions=dimensions, receipt_path=str(path.relative_to(project_root).as_posix()),
        receipt_sha256=receipt_sha, draft_sha256=current_draft_sha,
    )
