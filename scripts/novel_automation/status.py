from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Iterable
from pathlib import Path

RUNNER_VERSION = "unified-novel-dispatcher-0.2.0"
ALLOWED_STATUSES = {"IDLE", "WAITING", "PASS", "MACHINE_CHECKED", "BLOCKED", "NEEDS_OWNER", "INTERNAL_ERROR"}


def canonical_fingerprint(payload: dict[str, Any]) -> str:
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_status(
    *,
    project_id: str,
    project_path: str,
    branch: str,
    workflow_version: str,
    validation_profile: str | None,
    formal_until_before: int,
    formal_until_after: int,
    status: str,
    input_commit: str | None = None,
    output_commit: str | None = None,
    discovered_range: str | None = None,
    processed_range: str | None = None,
    first_blocked_chapter: str | None = None,
    blocking_reasons: Iterable[str] = (),
    chapter_results: Iterable[dict[str, Any]] = (),
    validation_results: Iterable[dict[str, Any]] | None = None,
    batch_first_blocked_chapter: str | None = None,
    batch_blocking_reasons: Iterable[str] = (),
    needs_owner_action: bool = False,
    retryable: bool = True,
    started_at: str | None = None,
    finished_at: str | None = None,
    project_state_sha256: str | None = None,
) -> dict[str, Any]:
    if status not in ALLOWED_STATUSES:
        raise ValueError(f"INVALID_AUTOMATION_STATUS:{status}")
    reasons = list(blocking_reasons)
    chapters = list(chapter_results)
    validated = list(validation_results) if validation_results is not None else list(chapters)
    batch_reasons = list(batch_blocking_reasons)
    checked_at = datetime.now(timezone.utc).isoformat()
    fingerprint_input = {
        "project_id": project_id,
        "project_path": project_path,
        "branch": branch,
        "workflow_version": workflow_version,
        "validation_profile": validation_profile,
        "formal_until_before": formal_until_before,
        "formal_until_after": formal_until_after,
        "status": status,
        "input_commit": input_commit,
        "discovered_range": discovered_range,
        "processed_range": processed_range,
        "first_blocked_chapter": first_blocked_chapter,
        "blocking_reasons": reasons,
        "chapter_results": chapters,
        "validation_results": validated,
        "batch_first_blocked_chapter": batch_first_blocked_chapter,
        "batch_blocking_reasons": batch_reasons,
        "runner_version": RUNNER_VERSION,
        "output_commit_protocol": "TWO_PHASE_GIT_RESULT",
        "project_state_sha256": project_state_sha256,
    }
    return {
        "schema_version": "1.1",
        "project_id": project_id,
        "project_path": project_path,
        "branch": branch,
        "input_commit": input_commit,
        "source_commit": input_commit,
        "output_commit": output_commit,
        "output_commit_protocol": "TWO_PHASE_GIT_RESULT",
        "workflow_version": workflow_version,
        "validation_profile": validation_profile,
        "formal_until_before": formal_until_before,
        "formal_until_after": formal_until_after,
        "discovered_range": discovered_range,
        "requested_range": discovered_range,
        "processed_range": processed_range,
        "promoted_range": processed_range if status == "PASS" else None,
        "status": status,
        "first_blocked_chapter": first_blocked_chapter,
        "blocking_reasons": reasons,
        "batch_first_blocked_chapter": batch_first_blocked_chapter,
        "batch_blocking_reasons": batch_reasons,
        "chapter_results": chapters,
        "validation_results": validated,
        "fingerprint": canonical_fingerprint(fingerprint_input),
        "started_at": started_at,
        "finished_at": finished_at,
        "checked_at": checked_at,
        "needs_owner_action": needs_owner_action,
        "retryable": retryable,
        "project_state_sha256": project_state_sha256,
        "runner_version": RUNNER_VERSION,
    }


def materially_equal_status(left: dict[str, Any], right: dict[str, Any]) -> bool:
    """Return True when writing another receipt commit would be redundant."""
    return bool(left.get("fingerprint")) and left.get("fingerprint") == right.get("fingerprint")


def _title_only_formal_evidence_compatible(
    *, project_root: Path, chapter: str, prose: Path, evidence: dict[str, Any]
) -> bool:
    """Allow immutable formal evidence to survive a proven title-only rename.

    The body must remain byte-identical. Only the markdown heading/title and
    corresponding filename may change, and the audit must bind both full-file
    hashes plus before/after body hashes.
    """
    audits = project_root / "audits"
    if not audits.is_dir():
        return False
    current_ref = prose.relative_to(project_root).as_posix()
    current_raw = prose.read_bytes()
    current_sha = hashlib.sha256(current_raw).hexdigest()
    newline = current_raw.find(b"\n")
    current_body_sha = hashlib.sha256(current_raw[newline + 1:] if newline >= 0 else b"").hexdigest()
    for audit_path in sorted(audits.glob("CHAPTER_TITLE_ONLY_REVISION_*.json"), reverse=True):
        try:
            payload = json.loads(audit_path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            continue
        rows = payload.get("chapters")
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict) or row.get("chapter") != chapter:
                continue
            if row.get("scope") != "FORMAL_AND_DRAFT_TITLE_ONLY" or row.get("body_unchanged") is not True:
                continue
            old_sha = str(row.get("old_full_sha256") or "")
            new_sha = str(row.get("new_full_sha256") or "")
            body_before = str(row.get("body_sha256_before") or "")
            body_after = str(row.get("body_sha256_after") or "")
            if not all(len(value) == 64 for value in (old_sha, new_sha, body_before, body_after)):
                continue
            if body_before != body_after or current_body_sha != body_after or current_sha != new_sha:
                continue
            old_title = row.get("old_title")
            new_title = row.get("new_title")
            if not isinstance(old_title, str) or not isinstance(new_title, str) or not old_title or not new_title:
                continue
            expected_old_ref = (prose.parent.relative_to(project_root) / f"{chapter}_{old_title}.md").as_posix()
            expected_new_ref = (prose.parent.relative_to(project_root) / f"{chapter}_{new_title}.md").as_posix()
            if current_ref != expected_new_ref:
                continue
            if evidence.get("formal_utf8_sha256") != old_sha or evidence.get("formal_ref") != expected_old_ref:
                continue
            return True
    return False


def title_only_formal_sha_compatible(
    *,
    project_root: Path,
    chapter: str,
    prose: Path,
    prior_full_sha256: str,
    prior_formal_ref: str | None = None,
) -> bool:
    """Accept an old full-file SHA only when a signed-by-repository audit proves title-only change."""
    audits = project_root / "audits"
    if not audits.is_dir() or len(prior_full_sha256) != 64:
        return False
    current_ref = prose.relative_to(project_root).as_posix()
    current_raw = prose.read_bytes()
    current_sha = hashlib.sha256(current_raw).hexdigest()
    newline = current_raw.find(b"\n")
    current_body_sha = hashlib.sha256(current_raw[newline + 1:] if newline >= 0 else b"").hexdigest()
    for audit_path in sorted(audits.glob("CHAPTER_TITLE_ONLY_REVISION_*.json"), reverse=True):
        try:
            payload = json.loads(audit_path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            continue
        rows = payload.get("chapters")
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict) or row.get("chapter") != chapter:
                continue
            if row.get("scope") != "FORMAL_AND_DRAFT_TITLE_ONLY" or row.get("body_unchanged") is not True:
                continue
            old_sha = str(row.get("old_full_sha256") or "")
            new_sha = str(row.get("new_full_sha256") or "")
            body_before = str(row.get("body_sha256_before") or "")
            body_after = str(row.get("body_sha256_after") or "")
            old_title = row.get("old_title")
            new_title = row.get("new_title")
            if not all(len(value) == 64 for value in (old_sha, new_sha, body_before, body_after)):
                continue
            if (
                not isinstance(old_title, str) or not old_title
                or not isinstance(new_title, str) or not new_title
            ):
                continue
            base = prose.parent.relative_to(project_root)
            expected_old_ref = (base / f"{chapter}_{old_title}.md").as_posix()
            expected_new_ref = (base / f"{chapter}_{new_title}.md").as_posix()
            if (
                prior_full_sha256 == old_sha
                and (prior_formal_ref is None or prior_formal_ref == expected_old_ref)
                and current_sha == new_sha
                and current_ref == expected_new_ref
                and body_before == body_after
                and current_body_sha == body_after
            ):
                return True
    return False


def validate_formal_state_consistency(*, project_root: Path, manifest: dict[str, Any], project_state: dict[str, Any]) -> tuple[str, ...]:
    """Recompute the formal boundary without inventing legacy evidence.

    A declared retrospective import explicitly preserves historical formal
    prose without requiring the current workflow's per-chapter evidence bundle
    to be fabricated retroactively. Current-workflow chapters remain subject to
    the normal exact evidence gates.
    """
    try:
        boundary = int(project_state.get("formal_until", -1))
    except (TypeError, ValueError):
        return ("FORMAL_UNTIL_INVALID",)
    if boundary < 0:
        return ("FORMAL_UNTIL_INVALID",)
    formal_root = project_root / str(manifest.get("formal_directory", "正文"))
    errors: list[str] = []
    for number in range(1, boundary + 1):
        chapter = f"CH{number:03d}"
        matches = sorted(formal_root.glob(f"{chapter}_*.md"))
        if len(matches) != 1:
            errors.append(f"FORMAL_CHAPTER_FILE_INVALID:{chapter}")
            continue
        prose = matches[0]
        retrospective = manifest.get("retrospective_import") or {}
        if retrospective.get("enabled") is True and number <= int(retrospective.get("through_chapter", 0)):
            continue
        evidence_path = project_root / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
        if not evidence_path.is_file():
            errors.append(f"FORMAL_EVIDENCE_MISSING:{chapter}")
            continue
        try:
            evidence = json.loads(evidence_path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            errors.append(f"FORMAL_EVIDENCE_INVALID:{chapter}")
            continue
        actual = hashlib.sha256(prose.read_bytes()).hexdigest()
        current_ref = prose.relative_to(project_root).as_posix()
        title_only_compatible = False
        if evidence.get("chapter") == chapter and (
            evidence.get("formal_utf8_sha256") != actual or evidence.get("formal_ref") != current_ref
        ):
            title_only_compatible = _title_only_formal_evidence_compatible(
                project_root=project_root, chapter=chapter, prose=prose, evidence=evidence
            )
        if evidence.get("chapter") != chapter or (evidence.get("formal_utf8_sha256") != actual and not title_only_compatible):
            errors.append(f"FORMAL_EVIDENCE_SHA_MISMATCH:{chapter}")
        if evidence.get("formal_ref") != current_ref and not title_only_compatible:
            errors.append(f"FORMAL_EVIDENCE_REF_MISMATCH:{chapter}")
        if str(evidence.get("schema_version") or "") == "3.1":
            semantic_pass = (evidence.get("semantic_review") or {}).get("result") == "PASS"
            quality_pass = (evidence.get("quality_extension") or {}).get("result") == "PASS"
            if not (semantic_pass and quality_pass):
                errors.append(f"FORMAL_EVIDENCE_NOT_PASS:{chapter}")
        elif (evidence.get("final_decision") or {}).get("result") != "PASS":
            errors.append(f"FORMAL_EVIDENCE_NOT_PASS:{chapter}")
    return tuple(errors)
