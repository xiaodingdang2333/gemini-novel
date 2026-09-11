from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .quality_extension_common import (
    NON_DEGRADABLE_DIRECTIVES, PROJECT_REQUIREMENTS_POLICY_VERSION, ChapterInput,
    _canonical_sha256, _chapter_range_name, _load_json, _safe_relative, _sha256_bytes,
)


def _requirements_config(manifest: dict[str, Any]) -> dict[str, Any]:
    raw = manifest.get("project_requirements")
    if not isinstance(raw, dict) or raw.get("enabled") is not True:
        return {"enabled": False, "directory": "项目级要求"}
    config = dict(raw)
    config.setdefault("directory", "项目级要求")
    config.setdefault("applies_from_chapter", 1)
    return config


def collect_project_requirements(*, project_root: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    config = _requirements_config(manifest)
    if not config["enabled"]:
        return {
            "schema_version": "1.0", "policy_version": PROJECT_REQUIREMENTS_POLICY_VERSION,
            "status": "NOT_APPLICABLE", "enabled": False, "is_empty": True,
            "requirements_sha256": _canonical_sha256([]), "source_files": [],
            "blocking_reasons": [], "project_id": manifest.get("project_id"),
        }
    directory = project_root / str(config["directory"])
    _safe_relative(project_root, directory)
    if not directory.is_dir():
        return {
            "schema_version": "1.0", "policy_version": PROJECT_REQUIREMENTS_POLICY_VERSION,
            "status": "BLOCKED", "enabled": True, "is_empty": True,
            "requirements_sha256": _canonical_sha256([]), "source_files": [],
            "blocking_reasons": ["PROJECT_REQUIREMENTS_DIRECTORY_MISSING"],
            "project_id": manifest.get("project_id"),
        }

    source_files: list[dict[str, Any]] = []
    blocking: list[str] = []
    structured_overrides: dict[str, Any] = {}
    for path in sorted(directory.rglob("*")):
        if path.is_dir() or path.name == ".gitkeep":
            continue
        if path.is_symlink():
            blocking.append(f"PROJECT_REQUIREMENTS_SYMLINK_FORBIDDEN:{_safe_relative(project_root, path)}")
            continue
        if path.suffix.lower() not in {".md", ".txt", ".json"}:
            blocking.append(f"PROJECT_REQUIREMENTS_FILE_TYPE_FORBIDDEN:{_safe_relative(project_root, path)}")
            continue
        raw = path.read_bytes()
        if len(raw) > 1_000_000:
            blocking.append(f"PROJECT_REQUIREMENTS_FILE_TOO_LARGE:{_safe_relative(project_root, path)}")
            continue
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            blocking.append(f"PROJECT_REQUIREMENTS_NOT_UTF8:{_safe_relative(project_root, path)}")
            continue
        for directive in NON_DEGRADABLE_DIRECTIVES:
            if directive in text:
                blocking.append(f"NON_DEGRADABLE_OVERRIDE_FORBIDDEN:{directive}")
        if path.name == "PROJECT_REQUIREMENTS.json":
            try:
                payload = json.loads(text)
                if not isinstance(payload, dict) or payload.get("schema_version") != "1.0":
                    raise ValueError("schema")
                if payload.get("active", True) is not True:
                    blocking.append("PROJECT_REQUIREMENTS_ROOT_MUST_BE_ACTIVE_WHEN_PRESENT")
                overrides = payload.get("overrides", {})
                if overrides is not None and not isinstance(overrides, dict):
                    raise ValueError("overrides")
                structured_overrides = dict(overrides or {})
            except (json.JSONDecodeError, ValueError):
                blocking.append("PROJECT_REQUIREMENTS_ROOT_INVALID")
        source_files.append({
            "path": _safe_relative(project_root, path), "sha256": _sha256_bytes(raw), "byte_count": len(raw),
        })
    requirements_sha = _canonical_sha256(source_files)
    status = "BLOCKED" if blocking else "PASS"
    return {
        "schema_version": "1.0", "policy_version": PROJECT_REQUIREMENTS_POLICY_VERSION,
        "status": status, "enabled": True, "is_empty": not source_files,
        "requirements_sha256": requirements_sha, "source_files": source_files,
        "structured_overrides": structured_overrides, "blocking_reasons": sorted(set(blocking)),
        "priority": "PROJECT_CREATIVE_RULES_OVERRIDE_GENERIC_RULES_EXCEPT_NON_DEGRADABLE_BASELINE",
        "project_id": manifest.get("project_id"),
    }


def _validate_requirements_compliance(
    *, project_root: Path, requirements: dict[str, Any], chapters: list[ChapterInput],
    receipt_directory: str, semantic_review_executor: str | None = None,
) -> tuple[list[str], dict[str, Any] | None]:
    if not requirements.get("enabled") or requirements.get("is_empty"):
        return [], None
    range_name = _chapter_range_name(chapters)
    path = project_root / receipt_directory / f"PROJECT_REQUIREMENTS_COMPLIANCE_{range_name}.json"
    if not path.is_file():
        return ["PROJECT_REQUIREMENTS_COMPLIANCE_RECEIPT_MISSING"], None
    try:
        payload = _load_json(path)
    except (OSError, ValueError, json.JSONDecodeError):
        return ["PROJECT_REQUIREMENTS_COMPLIANCE_RECEIPT_INVALID"], None
    reasons: list[str] = []
    allowed = {"schema_version", "project_id", "range", "requirements_sha256", "chapter_sha256", "reviewed_by", "reviewed_at", "result", "findings"}
    if set(payload) - allowed or payload.get("schema_version") != "1.0":
        reasons.append("PROJECT_REQUIREMENTS_COMPLIANCE_RECEIPT_SCHEMA_INVALID")
    if payload.get("project_id") != requirements.get("project_id") and requirements.get("project_id") is not None:
        reasons.append("PROJECT_REQUIREMENTS_COMPLIANCE_PROJECT_MISMATCH")
    if payload.get("range") != range_name:
        reasons.append("PROJECT_REQUIREMENTS_COMPLIANCE_RANGE_MISMATCH")
    if payload.get("requirements_sha256") != requirements.get("requirements_sha256"):
        reasons.append("PROJECT_REQUIREMENTS_COMPLIANCE_REQUIREMENTS_SHA_MISMATCH")
    expected_chapters = {chapter.chapter: chapter.raw_sha256 for chapter in chapters}
    if payload.get("chapter_sha256") != expected_chapters:
        reasons.append("PROJECT_REQUIREMENTS_COMPLIANCE_CHAPTER_SHA_MISMATCH")
    manifest_path = project_root / "工程元数据/AUTOMATION_MANIFEST.json"
    local_manifest = _load_json(manifest_path) if manifest_path.is_file() else {}
    effective_executor = semantic_review_executor or local_manifest.get("semantic_review_executor")
    expected_reviewer = (
        "SERVER_CODEX_PROJECT_REQUIREMENTS_REVIEW"
        if effective_executor == "SERVER_CODEX"
        else "WEB_CHATGPT_PROJECT_REQUIREMENTS_REVIEW"
    )
    if payload.get("reviewed_by") != expected_reviewer:
        reasons.append("PROJECT_REQUIREMENTS_COMPLIANCE_REVIEWER_INVALID")
    if payload.get("result") != "PASS":
        reasons.append("PROJECT_REQUIREMENTS_COMPLIANCE_NOT_PASS")
    findings = payload.get("findings")
    if not isinstance(findings, list) or not findings or any(not isinstance(item, str) or len(item.strip()) < 8 for item in findings):
        reasons.append("PROJECT_REQUIREMENTS_COMPLIANCE_FINDINGS_REQUIRED")
    reviewed_at = payload.get("reviewed_at")
    try:
        parsed = datetime.fromisoformat(str(reviewed_at).replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed > datetime.now(timezone.utc):
            raise ValueError
    except (TypeError, ValueError):
        reasons.append("PROJECT_REQUIREMENTS_COMPLIANCE_TIME_INVALID")
    if reasons:
        return reasons, payload
    ref = _safe_relative(project_root, path)
    return [], {
        "ref": ref, "sha256": _sha256_bytes(path.read_bytes()),
        "requirements_sha256": requirements["requirements_sha256"], "chapter_sha256": expected_chapters,
    }
