#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail-closed source-contamination evidence validation.

This module is intentionally conservative. It can deterministically detect
reused protected names, stale evidence and declared/automatic anchor overlap.
It cannot prove literary originality by itself, so every source comparison also
requires an evidence-bearing human semantic review bound to the current blobs.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from common import (
    blob_set_id,
    extract_body,
    git_blob_sha,
    load_project_layout,
    read_json,
    repo_root_from_script,
    resolve_chapter_file,
)

BASELINE_DEFAULT_REF = "工程元数据/SOURCE_CONTAMINATION_BASELINE.json"
REGISTRY_DEFAULT_REF = "工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json"
RANGE_GATE = "SOURCE_CONTAMINATION_RANGE_REVIEW_V1"
DISTINCTIVENESS = {"HIGH", "MEDIUM", "LOW"}
FOLD_RE = re.compile(r"[^\u4e00-\u9fffA-Za-z0-9]+")
SENTENCE_RE = re.compile(r"[^。！？?!]+[。！？?!]")
PLACEHOLDER_RE = re.compile(r"(?i)(?:REPLACE_WITH|TODO|TBD|FIXME|待补|待定|同上|略)")
ALLOWED_SOURCE_CONTENT_ACCESS = {
    "PUBLIC_DOMAIN",
    "OPEN_LICENSE",
    "OFFICIAL_DOWNLOAD",
    "USER_AUTHORIZED_MATERIAL",
}
SOURCE_RECORD_ROLES = {"USED_CREATIVE_SOURCE", "EXTERNAL_COLLISION_WATCHLIST"}
COLLISION_WATCHLIST_STATUSES = {"NO_HIGH_RISK_SOURCE_FOUND", "WATCHLIST_ADDED"}


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and not PLACEHOLDER_RE.search(value)


def _fold(value: str) -> str:
    return FOLD_RE.sub("", value).lower()


def _sha(payload: Any) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _project_ref(project: Path, ref: Any) -> Path | None:
    if not isinstance(ref, str) or not ref.strip() or Path(ref).is_absolute():
        return None
    path = (project / ref).resolve()
    try:
        path.relative_to(project.resolve())
    except ValueError:
        return None
    return path


def _root_ref(root: Path, ref: Any) -> Path | None:
    if not isinstance(ref, str) or not ref.strip() or Path(ref).is_absolute():
        return None
    path = (root / ref).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        return None
    return path


def baseline_path(project: Path, layout: dict[str, Any]) -> Path:
    ref = layout.get("source_contamination_baseline_path", BASELINE_DEFAULT_REF)
    return _project_ref(project, ref) or project / BASELINE_DEFAULT_REF


def registry_path(project: Path, layout: dict[str, Any]) -> Path:
    ref = layout.get("source_contamination_audit_registry_path", REGISTRY_DEFAULT_REF)
    return _project_ref(project, ref) or project / REGISTRY_DEFAULT_REF


def load_source_contamination_layout(project: Path) -> dict[str, Any]:
    """Load the canonical layout or a narrow read-only adapter for legacy books.

    The adapter exists only so an old project can receive a truthful source-risk
    diagnosis before its broader 2.2-LTS migration.  It never makes that project
    eligible for READY promotion or upload; those workflows still require the
    canonical PROJECT_LAYOUT manifest.
    """
    try:
        return load_project_layout(project)
    except FileNotFoundError:
        formal = project / "formal"
        if not formal.is_dir() or not any(re.match(r"^CH\d{3}_.*\.md$", path.name) for path in formal.glob("*.md")):
            raise
        return {
            "formal_dir": "formal",
            "chapter_filename_patterns": [r"^CH(?P<num>\d{3})_.*\.md$"],
            "chapter_title_detection": {
                "remove_first_nonblank_line_when_matches": [r"^#\s*第(?:\d+|[一二三四五六七八九十百千]+)章"],
            },
            "quality_gate_registry_path": "工程元数据/QUALITY_GATE_REGISTRY.json",
            "source_contamination_layout_mode": "LEGACY_READ_ONLY_ADAPTER",
        }


def _project_display_ref(project: Path, path: Path) -> str:
    try:
        return str(path.relative_to(project))
    except ValueError:
        return str(path)


def _list_of_strings(value: Any) -> bool:
    return isinstance(value, list) and all(_nonempty(item) for item in value)


def _anchor_rows(value: Any) -> tuple[list[dict[str, Any]], list[str]]:
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    if not isinstance(value, list):
        return rows, ["ANCHOR_LIST_INVALID"]
    seen: set[str] = set()
    for row in value:
        if not isinstance(row, dict):
            errors.append("ANCHOR_NOT_OBJECT")
            continue
        anchor_id = row.get("id")
        tags = row.get("semantic_tags")
        level = row.get("distinctiveness")
        if not _nonempty(anchor_id) or anchor_id in seen:
            errors.append("ANCHOR_ID_INVALID_OR_DUPLICATE")
            continue
        seen.add(anchor_id)
        if not _nonempty(row.get("summary")):
            errors.append(f"ANCHOR_SUMMARY_MISSING:{anchor_id}")
        if not _list_of_strings(tags) or len(tags) < 2:
            errors.append(f"ANCHOR_TAGS_INVALID:{anchor_id}")
        if level not in DISTINCTIVENESS:
            errors.append(f"ANCHOR_DISTINCTIVENESS_INVALID:{anchor_id}")
        rows.append(row)
    return rows, errors


def _source_records(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    rows = payload.get("source_records")
    errors: list[str] = []
    valid: list[dict[str, Any]] = []
    if not isinstance(rows, list) or not rows:
        return valid, ["SOURCE_RECORDS_MISSING"]
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            errors.append("SOURCE_RECORD_NOT_OBJECT")
            continue
        source_id = row.get("source_id")
        if not _nonempty(source_id) or source_id in seen:
            errors.append("SOURCE_ID_INVALID_OR_DUPLICATE")
            continue
        seen.add(source_id)
        if row.get("record_role") not in SOURCE_RECORD_ROLES:
            errors.append(f"SOURCE_RECORD_ROLE_INVALID:{source_id}")
        for field in ("title", "author"):
            if not _nonempty(row.get(field)):
                errors.append(f"SOURCE_{field.upper()}_MISSING:{source_id}")
        if not _nonempty(row.get("source_public_ref")):
            errors.append(f"SOURCE_PUBLIC_REF_MISSING:{source_id}")
        names = row.get("protected_proper_names")
        if not isinstance(names, list):
            errors.append(f"SOURCE_PROTECTED_NAMES_INVALID:{source_id}")
        else:
            for item in names:
                if not isinstance(item, dict) or not _nonempty(item.get("value")) or item.get("distinctiveness") not in DISTINCTIVENESS:
                    errors.append(f"SOURCE_PROTECTED_NAME_ROW_INVALID:{source_id}")
        for field in ("protected_relationship_anchors", "protected_opening_event_anchors"):
            _, anchor_errors = _anchor_rows(row.get(field))
            errors.extend(f"SOURCE_{field.upper()}:{source_id}:{error}" for error in anchor_errors)
        if not _list_of_strings(row.get("protected_mechanism_tags")):
            errors.append(f"SOURCE_MECHANISM_TAGS_INVALID:{source_id}")
        if not _list_of_strings(row.get("allowed_functional_takeaways")):
            errors.append(f"SOURCE_FUNCTIONAL_TAKEAWAYS_INVALID:{source_id}")
        if not _list_of_strings(row.get("excluded_surface")):
            errors.append(f"SOURCE_EXCLUDED_SURFACE_INVALID:{source_id}")
        content_ref = row.get("source_content_ref")
        if content_ref is not None:
            if not _nonempty(content_ref):
                errors.append(f"SOURCE_CONTENT_REF_INVALID:{source_id}")
            if row.get("source_content_access_basis") not in ALLOWED_SOURCE_CONTENT_ACCESS:
                errors.append(f"SOURCE_CONTENT_ACCESS_BASIS_INVALID:{source_id}")
        valid.append(row)
    return valid, errors


def _project_surface(payload: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    surface = payload.get("project_surface")
    errors: list[str] = []
    if not isinstance(surface, dict):
        return {}, ["PROJECT_SURFACE_MISSING"]
    if not _list_of_strings(surface.get("proper_names")):
        errors.append("PROJECT_PROPER_NAMES_INVALID")
    for field in ("relationship_anchors", "opening_event_anchors"):
        _, anchor_errors = _anchor_rows(surface.get(field))
        errors.extend(f"PROJECT_{field.upper()}:{error}" for error in anchor_errors)
    if not _list_of_strings(surface.get("mechanism_tags")):
        errors.append("PROJECT_MECHANISM_TAGS_INVALID")
    return surface, errors


def _collision_discovery_errors(scope: Any, source_records: list[dict[str, Any]]) -> list[str]:
    if not isinstance(scope, dict):
        return ["COLLISION_DISCOVERY_SCOPE_INVALID"]
    discovery = scope.get("collision_discovery")
    if not isinstance(discovery, dict):
        return ["COLLISION_DISCOVERY_MISSING"]
    errors: list[str] = []
    if discovery.get("status") != "PASS":
        errors.append("COLLISION_DISCOVERY_NOT_PASS")
    if not _list_of_strings(discovery.get("search_terms")):
        errors.append("COLLISION_DISCOVERY_SEARCH_TERMS_INVALID")
    if not _list_of_strings(discovery.get("metadata_source_refs")):
        errors.append("COLLISION_DISCOVERY_METADATA_REFS_INVALID")
    watchlist_status = discovery.get("watchlist_status")
    if watchlist_status not in COLLISION_WATCHLIST_STATUSES:
        errors.append("COLLISION_DISCOVERY_WATCHLIST_STATUS_INVALID")
    watchlist_count = sum(row.get("record_role") == "EXTERNAL_COLLISION_WATCHLIST" for row in source_records)
    if watchlist_status == "WATCHLIST_ADDED" and watchlist_count < 1:
        errors.append("COLLISION_DISCOVERY_WATCHLIST_RECORD_MISSING")
    if watchlist_status == "NO_HIGH_RISK_SOURCE_FOUND" and watchlist_count:
        errors.append("COLLISION_DISCOVERY_WATCHLIST_STATUS_CONFLICT")
    if not any(row.get("record_role") == "USED_CREATIVE_SOURCE" for row in source_records):
        errors.append("USED_CREATIVE_SOURCE_RECORD_MISSING")
    return errors


def _anchor_matches(source: list[dict[str, Any]], project: list[dict[str, Any]]) -> set[str]:
    matches: set[str] = set()
    for source_anchor in source:
        source_tags = {_fold(str(item)) for item in source_anchor.get("semantic_tags", [])}
        for project_anchor in project:
            project_tags = {_fold(str(item)) for item in project_anchor.get("semantic_tags", [])}
            # One genre word is too weak. Two action/relationship tags indicate a bearing overlap.
            if len(source_tags & project_tags) >= 2:
                matches.add(str(source_anchor["id"]))
    return matches


def _review_map(value: Any, source_ids: set[str], prefix: str) -> tuple[dict[str, dict[str, Any]], list[str]]:
    errors: list[str] = []
    if not isinstance(value, list):
        return {}, [f"{prefix}_SOURCE_REVIEWS_INVALID"]
    rows: dict[str, dict[str, Any]] = {}
    for row in value:
        if not isinstance(row, dict) or not _nonempty(row.get("source_id")):
            errors.append(f"{prefix}_SOURCE_REVIEW_INVALID")
            continue
        source_id = str(row["source_id"])
        if source_id in rows:
            errors.append(f"{prefix}_SOURCE_REVIEW_DUPLICATE:{source_id}")
        rows[source_id] = row
    missing = source_ids - set(rows)
    extra = set(rows) - source_ids
    errors.extend(f"{prefix}_SOURCE_REVIEW_MISSING:{source_id}" for source_id in sorted(missing))
    errors.extend(f"{prefix}_SOURCE_REVIEW_UNKNOWN:{source_id}" for source_id in sorted(extra))
    return rows, errors


def _review_lists_valid(review: dict[str, Any], source_id: str, prefix: str) -> list[str]:
    errors: list[str] = []
    for key in (
        "acknowledged_proper_name_overlap",
        "acknowledged_relationship_anchor_ids",
        "acknowledged_opening_event_anchor_ids",
        "acknowledged_mechanism_tags",
    ):
        value = review.get(key)
        if not isinstance(value, list) or not all(_nonempty(item) for item in value):
            errors.append(f"{prefix}_REVIEW_LIST_INVALID:{source_id}:{key}")
    evidence = review.get("comparison_evidence")
    if not isinstance(evidence, dict) or not all(
        _nonempty(evidence.get(key))
        for key in ("names", "relationship", "opening_chain", "mechanism", "independent_difference")
    ):
        errors.append(f"{prefix}_REVIEW_EVIDENCE_INCOMPLETE:{source_id}")
    if review.get("verdict") not in {"PASS", "REVISE", "FAIL"}:
        errors.append(f"{prefix}_REVIEW_VERDICT_INVALID:{source_id}")
    if prefix == "RANGE":
        range_evidence = review.get("current_range_evidence")
        if not isinstance(range_evidence, dict) or not all(
            _nonempty(range_evidence.get(key))
            for key in ("observed_current_range", "event_chain", "relationship", "mechanism", "independent_difference")
        ):
            errors.append(f"{prefix}_REVIEW_CURRENT_RANGE_EVIDENCE_INCOMPLETE:{source_id}")
    return errors


def _review_source(
    source: dict[str, Any],
    project_surface: dict[str, Any],
    review: dict[str, Any],
    *,
    prefix: str,
) -> tuple[dict[str, Any], list[str]]:
    source_id = str(source["source_id"])
    errors = _review_lists_valid(review, source_id, prefix)
    source_names = {
        _fold(str(item["value"]))
        for item in source.get("protected_proper_names", [])
        if isinstance(item, dict) and item.get("distinctiveness") == "HIGH" and _nonempty(item.get("value"))
    }
    project_names = {_fold(str(item)) for item in project_surface.get("proper_names", []) if _nonempty(item)}
    name_overlap = sorted(source_names & project_names)

    source_rel, _ = _anchor_rows(source.get("protected_relationship_anchors"))
    source_open, _ = _anchor_rows(source.get("protected_opening_event_anchors"))
    project_rel, _ = _anchor_rows(project_surface.get("relationship_anchors"))
    project_open, _ = _anchor_rows(project_surface.get("opening_event_anchors"))
    auto_rel = _anchor_matches(source_rel, project_rel)
    auto_open = _anchor_matches(source_open, project_open)
    source_mechanisms = {_fold(str(item)) for item in source.get("protected_mechanism_tags", [])}
    project_mechanisms = {_fold(str(item)) for item in project_surface.get("mechanism_tags", [])}
    auto_mechanisms = source_mechanisms & project_mechanisms

    acknowledged_names = {_fold(str(item)) for item in review.get("acknowledged_proper_name_overlap", [])}
    acknowledged_rel = {str(item) for item in review.get("acknowledged_relationship_anchor_ids", [])}
    acknowledged_open = {str(item) for item in review.get("acknowledged_opening_event_anchor_ids", [])}
    acknowledged_mechanisms = {_fold(str(item)) for item in review.get("acknowledged_mechanism_tags", [])}

    if not set(name_overlap).issubset(acknowledged_names):
        errors.append(f"{prefix}_REVIEW_OMITS_NAME_MATCH:{source_id}")
    if not auto_rel.issubset(acknowledged_rel):
        errors.append(f"{prefix}_REVIEW_OMITS_RELATION_MATCH:{source_id}")
    if not auto_open.issubset(acknowledged_open):
        errors.append(f"{prefix}_REVIEW_OMITS_OPENING_MATCH:{source_id}")
    if not auto_mechanisms.issubset(acknowledged_mechanisms):
        errors.append(f"{prefix}_REVIEW_OMITS_MECHANISM_MATCH:{source_id}")

    rel_levels = {str(item["id"]): str(item.get("distinctiveness")) for item in source_rel}
    open_levels = {str(item["id"]): str(item.get("distinctiveness")) for item in source_open}
    high_rel = {item for item in auto_rel if rel_levels.get(item) == "HIGH"}
    high_open = {item for item in auto_open if open_levels.get(item) == "HIGH"}
    risk_codes: list[str] = []
    if name_overlap:
        risk_codes.append("SOURCE_PROPER_NAME_REUSE")
    if len(high_open) >= 3:
        risk_codes.append("SOURCE_OPENING_EVENT_CHAIN_REUSE")
    if len(high_open) >= 2 and high_rel:
        risk_codes.append("SOURCE_RELATION_AND_OPENING_CHAIN_REUSE")
    if auto_mechanisms and (len(high_open) >= 2 or high_rel):
        risk_codes.append("SOURCE_MECHANISM_CHAIN_REUSE")
    if review.get("verdict") != "PASS":
        risk_codes.append("SOURCE_SEMANTIC_REVIEW_NOT_PASS")
    errors.extend(f"{prefix}_HARD:{source_id}:{code}" for code in risk_codes)
    return {
        "source_id": source_id,
        "title": source.get("title"),
        "author": source.get("author"),
        "automatic_matches": {
            "proper_names": name_overlap,
            "relationship_anchor_ids": sorted(auto_rel),
            "opening_event_anchor_ids": sorted(auto_open),
            "mechanism_tags": sorted(auto_mechanisms),
        },
        "high_distinctiveness_matches": {
            "relationship_anchor_ids": sorted(high_rel),
            "opening_event_anchor_ids": sorted(high_open),
        },
        "verdict": review.get("verdict"),
        "risk_codes": risk_codes,
    }, errors


def _project_surface_paths(project: Path, layout: dict[str, Any], include_formal: bool) -> list[Path]:
    """Return canonical generation surfaces only; archives and legacy paths are excluded."""
    paths: set[Path] = set()
    for name in (
        "00_PROJECT.json", "00_作品总控.md", "01_世界观索引.md", "02_人物状态库.md",
        "03_时间线.md", "04_伏笔与谜题库.md", "05_物品流转表.md", "06_人物认知权限.md",
        "07_章节功能与合同协议.md", "全书总纲.md", "CHAPTER_LENGTH_CONTRACT.md",
    ):
        candidate = project / name
        if candidate.is_file():
            paths.add(candidate)
    for name in (
        "L0_永久圣经", "L1_卷层", "L2_线路层", "L3_章层", "L4_热状态",
        "大纲", "设定", "章节合同",
    ):
        directory = project / name
        if directory.is_dir():
            paths.update(
                candidate for candidate in directory.rglob("*")
                if candidate.is_file() and candidate.suffix.lower() in {".md", ".json", ".txt"}
            )
    if include_formal:
        formal = project / str(layout.get("formal_dir", "正文"))
        if formal.is_dir():
            paths.update(candidate for candidate in formal.glob("*.md") if candidate.is_file())
    return sorted(paths)
def _name_hits(paths: list[Path], project: Path, protected_names: dict[str, str]) -> list[dict[str, str]]:
    hits: list[dict[str, str]] = []
    for path in paths:
        try:
            folded = _fold(path.read_text(encoding="utf-8"))
        except UnicodeDecodeError:
            continue
        for token, original in protected_names.items():
            if token and token in folded:
                hits.append({"path": str(path.relative_to(project)), "name": original})
    return hits


def _source_content_matches(
    root: Path,
    source_records: list[dict[str, Any]],
    bodies: list[tuple[str, str]],
) -> list[dict[str, Any]]:
    """Detect only clear long exact-sentence reuse in explicitly supplied text.

    Packets are optional. No raw source is required for the rest of the gate.
    This deliberately reports metadata only, not copied content.
    """
    matches: list[dict[str, Any]] = []
    for source in source_records:
        path = _root_ref(root, source.get("source_content_ref"))
        if path is None or not path.is_file():
            continue
        try:
            source_text = _fold(path.read_text(encoding="utf-8"))
        except UnicodeDecodeError:
            continue
        if len(source_text) < 24:
            continue
        for chapter, body in bodies:
            for sentence in SENTENCE_RE.findall(body):
                normalized = _fold(sentence)
                if len(normalized) >= 24 and normalized in source_text:
                    matches.append({
                        "source_id": source["source_id"],
                        "chapter": chapter,
                        "match_length": len(normalized),
                        "source_ref": str(path.relative_to(root)),
                    })
                    break
    return matches


def baseline_context(project: Path, root: Path, layout: dict[str, Any] | None = None) -> dict[str, Any]:
    layout = layout or load_source_contamination_layout(project)
    layout_mode = layout.get("source_contamination_layout_mode", "CANONICAL_PROJECT_LAYOUT")
    path = baseline_path(project, layout)
    if not path.is_file():
        return {
            "result": "FAIL", "path": _project_display_ref(project, path), "baseline": None, "baseline_blob_sha": None,
            "source_records": [], "blockers": ["SOURCE_CONTAMINATION_BASELINE_MISSING"], "checks": [], "layout_mode": layout_mode,
        }
    try:
        baseline = read_json(path)
    except Exception as exc:  # noqa: BLE001
        return {
            "result": "FAIL", "path": _project_display_ref(project, path), "baseline": None, "baseline_blob_sha": None,
            "source_records": [], "blockers": [f"SOURCE_CONTAMINATION_BASELINE_UNREADABLE:{exc}"], "checks": [], "layout_mode": layout_mode,
        }

    checks: list[dict[str, Any]] = []
    blockers: list[str] = []

    def add(code: str, ok: bool, evidence: Any = None) -> None:
        checks.append({"code": code, "result": "PASS" if ok else "FAIL", "evidence": evidence})
        if not ok:
            blockers.append(code)

    add("BASELINE_SCHEMA", baseline.get("schema_version") == "1.0" and baseline.get("gate") == "SOURCE_CONTAMINATION_BASELINE_V1", {"schema_version": baseline.get("schema_version"), "gate": baseline.get("gate")})
    add("BASELINE_STATUS", baseline.get("status") == "ACTIVE", baseline.get("status"))
    add("BASELINE_PROJECT_ID", _nonempty(baseline.get("project_id")), baseline.get("project_id"))
    add("BASELINE_PROJECT_TITLE", _nonempty(baseline.get("project_title")), baseline.get("project_title"))
    scope = baseline.get("source_scope")
    add(
        "BASELINE_SOURCE_SCOPE",
        isinstance(scope, dict)
        and _nonempty(scope.get("market_kb_snapshot_id"))
        and _nonempty(scope.get("market_sample_set_id"))
        and scope.get("writer_context_policy") == "FUNCTIONAL_SYNTHESIS_ONLY_PROTECTED_SURFACE_EXCLUDED",
        scope,
    )
    source_records, source_errors = _source_records(baseline)
    blockers.extend(source_errors)
    checks.append({"code": "SOURCE_RECORDS", "result": "PASS" if not source_errors else "FAIL", "evidence": {"count": len(source_records), "errors": source_errors}})
    collision_errors = _collision_discovery_errors(scope, source_records)
    blockers.extend(collision_errors)
    checks.append({"code": "COLLISION_DISCOVERY", "result": "PASS" if not collision_errors else "FAIL", "evidence": {"errors": collision_errors}})
    surface, surface_errors = _project_surface(baseline)
    blockers.extend(surface_errors)
    checks.append({"code": "PROJECT_SURFACE", "result": "PASS" if not surface_errors else "FAIL", "evidence": {"errors": surface_errors}})

    source_ids = {str(row["source_id"]) for row in source_records}
    reviews, review_errors = _review_map(baseline.get("source_reviews"), source_ids, "BASELINE")
    blockers.extend(review_errors)
    comparison_rows: list[dict[str, Any]] = []
    if not source_errors and not surface_errors:
        for source in source_records:
            review = reviews.get(str(source["source_id"]))
            if review is None:
                continue
            row, errors = _review_source(source, surface, review, prefix="BASELINE")
            comparison_rows.append(row)
            blockers.extend(errors)

    protected_names = {
        _fold(str(item["value"])): str(item["value"])
        for source in source_records
        for item in source.get("protected_proper_names", [])
        if isinstance(item, dict) and item.get("distinctiveness") == "HIGH" and _nonempty(item.get("value"))
    }
    hits = _name_hits(_project_surface_paths(project, layout, include_formal=True), project, protected_names)
    if hits:
        blockers.append("SOURCE_PROTECTED_NAME_FOUND_IN_PROJECT_SURFACE")
    checks.append({"code": "PROJECT_SURFACE_NAME_SCAN", "result": "PASS" if not hits else "FAIL", "evidence": hits})

    return {
        "gate": "SOURCE_CONTAMINATION_BASELINE_VALIDATOR_V1",
        "result": "PASS" if not blockers else "FAIL",
        "path": _project_display_ref(project, path),
        "baseline": baseline,
        "baseline_blob_sha": git_blob_sha(path, root),
        "layout_mode": layout_mode,
        "source_scope_fingerprint": _sha(source_records),
        "source_records": source_records,
        "checks": checks,
        "comparisons": comparison_rows,
        "protected_name_hits": hits,
        "blockers": sorted(set(blockers)),
    }


def _range_rows(
    project: Path,
    root: Path,
    layout: dict[str, Any],
    from_chapter: int,
    to_chapter: int,
) -> tuple[list[dict[str, str]], list[tuple[str, str]], list[tuple[str, str]]]:
    rows: list[dict[str, str]] = []
    bodies: list[tuple[str, str]] = []
    full_texts: list[tuple[str, str]] = []
    for number in range(from_chapter, to_chapter + 1):
        path = resolve_chapter_file(project, layout, number)
        raw_text = path.read_text(encoding="utf-8")
        extracted = extract_body(raw_text, layout)
        chapter = f"CH{number:03d}"
        rows.append({"chapter": chapter, "blob_sha": git_blob_sha(path, root)})
        bodies.append((chapter, str(extracted["body"])))
        # Names in a chapter title can be just as source-specific as names in body text.
        full_texts.append((chapter, raw_text))
    return rows, bodies, full_texts


def validate_range(project: Path, root: Path, from_chapter: int, to_chapter: int) -> dict[str, Any]:
    layout = load_source_contamination_layout(project)
    baseline = baseline_context(project, root, layout)
    blockers = list(baseline.get("blockers", []))
    try:
        expected_rows, bodies, full_texts = _range_rows(project, root, layout, from_chapter, to_chapter)
    except Exception as exc:  # noqa: BLE001
        return {
            "gate": "SOURCE_CONTAMINATION_RANGE_VALIDATOR_V1", "project": project.name,
            "result": "FAIL", "input_scope": {"from_chapter": from_chapter, "to_chapter": to_chapter},
            "blocking_reasons": [*blockers, f"SOURCE_CONTAMINATION_FORMAL_RANGE_UNREADABLE:{exc}"],
        }

    registry_file = registry_path(project, layout)
    registry: dict[str, Any] = {}
    if not registry_file.is_file():
        blockers.append("SOURCE_CONTAMINATION_AUDIT_REGISTRY_MISSING")
    else:
        try:
            registry = read_json(registry_file)
        except Exception:
            blockers.append("SOURCE_CONTAMINATION_AUDIT_REGISTRY_UNREADABLE")
    review_entry: dict[str, Any] | None = None
    if registry:
        if registry.get("schema_version") != "1.0" or registry.get("gate") != "SOURCE_CONTAMINATION_AUDIT_REGISTRY_V1":
            blockers.append("SOURCE_CONTAMINATION_AUDIT_REGISTRY_SCHEMA_INVALID")
        baseline_ref = str(baseline.get("path") or "")
        if registry.get("baseline_ref") != baseline_ref or registry.get("baseline_blob_sha") != baseline.get("baseline_blob_sha"):
            blockers.append("SOURCE_CONTAMINATION_AUDIT_REGISTRY_BASELINE_STALE")
        entries = registry.get("range_reviews")
        if not isinstance(entries, list):
            blockers.append("SOURCE_CONTAMINATION_RANGE_REVIEWS_INVALID")
        else:
            matching_entries = [
                item for item in entries
                if isinstance(item, dict) and item.get("from_chapter") == from_chapter and item.get("to_chapter") == to_chapter
            ]
            if not matching_entries:
                blockers.append("SOURCE_CONTAMINATION_RANGE_REVIEW_MISSING")
            elif len(matching_entries) > 1:
                blockers.append("SOURCE_CONTAMINATION_RANGE_REVIEW_DUPLICATE_SCOPE")
            else:
                review_entry = matching_entries[0]

    review_path: Path | None = None
    review_payload: dict[str, Any] = {}
    comparison_rows: list[dict[str, Any]] = []
    direct_text_matches: list[dict[str, Any]] = []
    if review_entry is not None:
        if blob_set_id(review_entry.get("chapter_blob_set") or []) != blob_set_id(expected_rows):
            blockers.append("SOURCE_CONTAMINATION_RANGE_REGISTRY_STALE_BLOB_SET")
        if review_entry.get("result") != "PASS":
            blockers.append("SOURCE_CONTAMINATION_RANGE_REGISTRY_NOT_PASS")
        review_path = _project_ref(project, review_entry.get("review_ref"))
        if review_path is None or not review_path.is_file():
            blockers.append("SOURCE_CONTAMINATION_RANGE_REVIEW_FILE_MISSING")
        else:
            try:
                review_payload = read_json(review_path)
            except Exception:
                blockers.append("SOURCE_CONTAMINATION_RANGE_REVIEW_UNREADABLE")

    if review_payload:
        if review_payload.get("schema_version") != "1.0" or review_payload.get("gate") != RANGE_GATE:
            blockers.append("SOURCE_CONTAMINATION_RANGE_REVIEW_SCHEMA_INVALID")
        if review_payload.get("project") != project.name:
            blockers.append("SOURCE_CONTAMINATION_RANGE_REVIEW_PROJECT_MISMATCH")
        if review_payload.get("baseline_ref") != baseline.get("path") or review_payload.get("baseline_blob_sha") != baseline.get("baseline_blob_sha"):
            blockers.append("SOURCE_CONTAMINATION_RANGE_REVIEW_BASELINE_STALE")
        if review_payload.get("from_chapter") != from_chapter or review_payload.get("to_chapter") != to_chapter:
            blockers.append("SOURCE_CONTAMINATION_RANGE_REVIEW_SCOPE_MISMATCH")
        if blob_set_id(review_payload.get("chapter_blob_set") or []) != blob_set_id(expected_rows):
            blockers.append("SOURCE_CONTAMINATION_RANGE_REVIEW_STALE_BLOB_SET")
        if review_payload.get("result") != "PASS" or review_payload.get("evidence_complete") is not True:
            blockers.append("SOURCE_CONTAMINATION_RANGE_REVIEW_NOT_PASS")

        sources = baseline.get("source_records", [])
        source_ids = {str(row["source_id"]) for row in sources}
        reviews, review_errors = _review_map(review_payload.get("source_reviews"), source_ids, "RANGE")
        blockers.extend(review_errors)
        surface = (baseline.get("baseline") or {}).get("project_surface") or {}
        for source in sources:
            review = reviews.get(str(source["source_id"]))
            if review is None:
                continue
            row, errors = _review_source(source, surface, review, prefix="RANGE")
            comparison_rows.append(row)
            blockers.extend(errors)
        direct_text_matches = _source_content_matches(root, sources, bodies)
        if direct_text_matches:
            blockers.append("SOURCE_DIRECT_TEXT_REUSE")

    protected_names = {
        _fold(str(item["value"])): str(item["value"])
        for source in baseline.get("source_records", [])
        for item in source.get("protected_proper_names", [])
        if isinstance(item, dict) and item.get("distinctiveness") == "HIGH" and _nonempty(item.get("value"))
    }
    name_hits: list[dict[str, str]] = []
    for chapter, full_text in full_texts:
        folded = _fold(full_text)
        for token, original in protected_names.items():
            if token and token in folded:
                name_hits.append({"chapter": chapter, "name": original})
    if name_hits:
        blockers.append("SOURCE_PROTECTED_NAME_FOUND_IN_FORMAL_TEXT")

    return {
        "gate": "SOURCE_CONTAMINATION_RANGE_VALIDATOR_V1",
        "project": project.name,
        "input_scope": {"from_chapter": from_chapter, "to_chapter": to_chapter},
        "baseline_ref": baseline.get("path"),
        "baseline_blob_sha": baseline.get("baseline_blob_sha"),
        "layout_mode": layout.get("source_contamination_layout_mode", "CANONICAL_PROJECT_LAYOUT"),
        "audit_registry_ref": _project_display_ref(project, registry_file),
        "range_review_ref": str(review_path.relative_to(project)) if review_path and review_path.exists() else None,
        "chapter_blob_set": expected_rows,
        "comparisons": comparison_rows,
        "protected_name_hits": name_hits,
        "direct_text_matches": direct_text_matches,
        "blocking_reasons": sorted(set(blockers)),
        "result": "PASS" if not blockers else "FAIL",
    }


def script_root() -> Path:
    return repo_root_from_script(__file__)
