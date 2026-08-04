from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def _canonical_sha256(payload: Any) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _draft_binding(project_root: Path, row: dict[str, Any]) -> dict[str, Any] | None:
    draft_ref = row.get("draft_path")
    if not isinstance(draft_ref, str) or not draft_ref.strip():
        return None
    root = project_root.resolve()
    draft = (root / draft_ref).resolve()
    if draft != root and root not in draft.parents:
        return {
            "draft_ref": draft_ref,
            "status": "UNSAFE_PATH",
        }
    if not draft.is_file():
        return {
            "draft_ref": draft_ref,
            "status": "MISSING",
        }
    try:
        raw = draft.read_bytes()
        text = raw.decode("utf-8-sig")
    except OSError:
        return {
            "draft_ref": draft_ref,
            "status": "UNREADABLE",
        }
    except UnicodeDecodeError:
        return {
            "draft_ref": draft_ref,
            "status": "NOT_UTF8",
            "raw_sha256": hashlib.sha256(raw).hexdigest(),
            "byte_count": len(raw),
        }
    return {
        "draft_ref": draft_ref,
        "status": "BOUND",
        "raw_sha256": hashlib.sha256(raw).hexdigest(),
        "byte_count": len(raw),
        "line_count": len(text.splitlines()),
    }


def _evidence_binding(project_root: Path, status_payload: dict[str, Any]) -> dict[str, Any]:
    source_rows = list(status_payload.get("validation_results") or status_payload.get("chapter_results") or [])
    chapter_bindings: dict[str, dict[str, Any]] = {}
    for row in source_rows:
        chapter = row.get("chapter")
        binding = _draft_binding(project_root, row)
        if isinstance(chapter, str) and binding is not None and binding.get("status") == "BOUND":
            chapter_bindings[chapter] = binding

    ordered = dict(sorted(chapter_bindings.items()))
    chapter_sha256 = {chapter: row["raw_sha256"] for chapter, row in ordered.items()}
    batch_sha256 = _canonical_sha256(chapter_sha256) if chapter_sha256 else None
    quality = status_payload.get("quality_extension_results")
    quality = quality if isinstance(quality, dict) else {}
    requirements = quality.get("project_requirements")
    requirements = requirements if isinstance(requirements, dict) else {}
    config = quality.get("config")
    config = config if isinstance(config, dict) else {}
    requirements_sha256 = requirements.get("requirements_sha256")

    chapters = []
    for chapter in ordered:
        if chapter.startswith("CH") and chapter[2:].isdigit():
            chapters.append(int(chapter[2:]))
    formal_before = int(status_payload.get("formal_until_before", 0) or 0)
    interval = int(config.get("web_session_handoff_interval", 0) or 0)
    handoffs: list[dict[str, Any]] = []
    if interval > 0 and chapters and batch_sha256:
        end = max(chapters)
        for boundary in range(interval, end + 1, interval):
            if formal_before < boundary <= end:
                handoffs.append({
                    "path": f"检查点/WEB_SESSION_HANDOFF_CH{boundary:03d}.json",
                    "through_chapter": f"CH{boundary:03d}",
                    "candidate_batch_sha256": batch_sha256,
                    "requirements_sha256": requirements_sha256,
                    "required_status": "READY_FOR_NEW_WEB_SESSION",
                })

    range_name = None
    if ordered:
        keys = list(ordered)
        range_name = keys[0] if len(keys) == 1 else f"{keys[0]}_{keys[-1]}"
    compliance = None
    if requirements.get("enabled") and not requirements.get("is_empty") and range_name:
        compliance = {
            "path": f"audits/PROJECT_REQUIREMENTS_COMPLIANCE_{range_name}.json",
            "range": range_name,
            "requirements_sha256": requirements_sha256,
            "chapter_sha256": chapter_sha256,
            "required_result": "PASS",
        }

    blockers = list(status_payload.get("batch_blocking_reasons") or status_payload.get("blocking_reasons") or [])
    evidence_codes = (
        "SEMANTIC_REVIEW_",
        "PROJECT_REQUIREMENTS_COMPLIANCE_",
        "WEB_SESSION_HANDOFF_",
        "QUALITY_EXTENSION_CHAPTER_SHA_MISMATCH",
        "ISOLATED_REVIEW_",
    )
    repair_required = any(any(str(reason).startswith(prefix) for prefix in evidence_codes) for reason in blockers)
    return {
        "schema_version": "1.0",
        "source": "SERVER_DETERMINISTIC_CURRENT_DRAFT_BYTES",
        "repair_required": repair_required,
        "chapter_bindings": ordered,
        "chapter_sha256": chapter_sha256,
        "candidate_batch_sha256": batch_sha256,
        "requirements_sha256": requirements_sha256,
        "expected_project_requirements_compliance": compliance,
        "expected_web_session_handoffs": handoffs,
        "repair_order": [
            "chapter_review_receipts",
            "project_requirements_compliance",
            "web_session_handoff",
            "isolated_review",
        ],
        "rule": "Bind web evidence only after the final candidate draft bytes are committed; any later draft change invalidates downstream evidence.",
    }


def build_batch_validation_result(
    status_payload: dict[str, Any],
    *,
    project_root: Path | None = None,
) -> dict[str, Any]:
    source_rows = list(status_payload.get("validation_results") or status_payload.get("chapter_results") or [])
    rows: list[dict[str, Any]] = []
    for source in source_rows:
        row = dict(source)
        if project_root is not None:
            binding = _draft_binding(project_root, row)
            if binding is not None:
                row["draft_binding"] = binding
        rows.append(row)
    payload = {
        "schema_version": "1.1",
        "project_id": status_payload["project_id"],
        "branch": status_payload["branch"],
        "source_commit": status_payload.get("source_commit"),
        "fingerprint": status_payload.get("fingerprint"),
        "requested_range": status_payload.get("requested_range") or status_payload.get("discovered_range"),
        "promoted_range": status_payload.get("promoted_range"),
        "formal_until_before": status_payload["formal_until_before"],
        "formal_until_after": status_payload["formal_until_after"],
        "status": status_payload["status"],
        "first_blocked_chapter": (
            status_payload.get("batch_first_blocked_chapter")
            or status_payload.get("first_blocked_chapter")
        ),
        "blocking_reasons": (
            status_payload.get("batch_blocking_reasons")
            or status_payload.get("blocking_reasons")
            or []
        ),
        "chapter_results": rows,
        "checked_at": status_payload.get("checked_at"),
    }
    if project_root is not None:
        payload["evidence_binding"] = _evidence_binding(project_root, status_payload)
    return payload


def build_web_review_queue(
    status_payload: dict[str, Any],
    *,
    batch_size: int = 10,
    project_root: Path | None = None,
) -> dict[str, Any]:
    if batch_size < 1:
        raise ValueError("BATCH_SIZE_MUST_BE_POSITIVE")
    blocked = status_payload.get("batch_first_blocked_chapter") or status_payload.get("first_blocked_chapter")
    blockers = list(status_payload.get("batch_blocking_reasons") or status_payload.get("blocking_reasons") or [])
    evidence_prefixes = ("SEMANTIC_REVIEW_", "PROJECT_REQUIREMENTS_COMPLIANCE_", "WEB_SESSION_HANDOFF_", "QUALITY_EXTENSION_CHAPTER_SHA_MISMATCH", "ISOLATED_REVIEW_")
    evidence_repair = any(any(str(reason).startswith(prefix) for prefix in evidence_prefixes) for reason in blockers)
    if blocked:
        start = int(str(blocked)[2:])
        queue_status = "EVIDENCE_REBIND_REQUIRED" if evidence_repair else "BLOCKED_CHAPTER_REVIEW_REQUIRED"
    else:
        start = int(status_payload["formal_until_after"]) + 1
        queue_status = "READY_FOR_WEB_REVIEW"
    end = start + batch_size - 1
    payload = {
        "schema_version": "1.1",
        "project_id": status_payload["project_id"],
        "branch": status_payload["branch"],
        "status": queue_status,
        "review_range": f"CH{start:03d}-CH{end:03d}",
        "context_range": f"CH{max(1, start - 1):03d}-CH{end + 1:03d}",
        "batch_size": batch_size,
        "previous_batch_result": {
            "source_commit": status_payload.get("source_commit"),
            "fingerprint": status_payload.get("fingerprint"),
            "requested_range": status_payload.get("requested_range") or status_payload.get("discovered_range"),
            "promoted_range": status_payload.get("promoted_range"),
            "formal_until": status_payload["formal_until_after"],
            "first_blocked_chapter": blocked,
            "blocking_reasons": blockers,
        },
    }
    if project_root is not None:
        payload["evidence_binding"] = _evidence_binding(project_root, status_payload)
    return payload


def write_batch_artifacts(
    *,
    receipt_dir: Path,
    status_payload: dict[str, Any],
    batch_size: int = 10,
) -> list[Path]:
    batch_result_path = receipt_dir / "BATCH_VALIDATION_RESULT.json"
    queue_path = receipt_dir / "WEB_REVIEW_QUEUE.json"
    project_root = receipt_dir.parent
    _atomic_write_json(
        batch_result_path,
        build_batch_validation_result(status_payload, project_root=project_root),
    )
    _atomic_write_json(
        queue_path,
        build_web_review_queue(status_payload, batch_size=batch_size, project_root=project_root),
    )
    return [batch_result_path, queue_path]
