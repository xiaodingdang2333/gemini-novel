#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Project-scoped Creative Craft Profile validation helpers.

The module is deliberately evidence-oriented. It validates a writer's
sequential review receipt and runs deterministic degeneration checks, but it
does not pretend that a text-only heuristic can prove literary quality.
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any

from common import (
    blob_set_id,
    extract_body,
    git_blob_sha,
    load_project_layout,
    non_whitespace,
    paragraphs_from_body,
    read_json,
    resolve_chapter_file,
)

PROFILE_DEFAULT_REF = "工程元数据/CREATIVE_CRAFT_PROFILE.json"
AUDIT_DEFAULT_REF = "工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json"
LENSES = ("architecture", "character_relationship", "prose_emotion", "continuity")
RISK_LEVELS = {"HARD", "HIGH", "MEDIUM", "LOW"}
PLACEHOLDER_RE = re.compile(r"(?i)(?:REPLACE_WITH|TODO|TBD|FIXME|待补|待定|同上|略)")
PROMPT_LEAK_RE = re.compile(r"(?i)(?:```|<!--|\bTODO\b|\bTBD\b|\bFIXME\b|payload_json|draft_revision)")
SENTENCE_RE = re.compile(r"[^。！？?!]+[。！？?!]")
TEXT_FOLD_RE = re.compile(r"[^\u4e00-\u9fffA-Za-z0-9]+")
TEMPLATE_PHRASES = (
    "她这才明白", "原来如此", "果不其然", "不由得", "下意识", "没有想到", "一时间", "与此同时",
)


def _text(value: Any) -> bool:
    return (
        isinstance(value, str)
        and bool(value.strip())
        and value.strip().upper() not in {"N/A", "NA"}
        and not PLACEHOLDER_RE.search(value)
    )


def _project_ref(project: Path, ref: Any) -> Path | None:
    if not isinstance(ref, str) or not ref.strip() or Path(ref).is_absolute():
        return None
    path = (project / ref).resolve()
    try:
        path.relative_to(project.resolve())
    except ValueError:
        return None
    return path


def profile_path(project: Path, layout: dict[str, Any]) -> Path:
    ref = layout.get("creative_craft_profile_path", PROFILE_DEFAULT_REF)
    path = _project_ref(project, ref)
    return path if path is not None else project / PROFILE_DEFAULT_REF


def audit_registry_path(project: Path, layout: dict[str, Any]) -> Path:
    ref = layout.get("creative_craft_audit_registry_path", AUDIT_DEFAULT_REF)
    path = _project_ref(project, ref)
    return path if path is not None else project / AUDIT_DEFAULT_REF


def profile_context(project: Path, root: Path, layout: dict[str, Any] | None = None) -> dict[str, Any]:
    layout = layout or load_project_layout(project)
    path = profile_path(project, layout)
    if not path.exists():
        return {
            "result": "FAIL",
            "path": str(path),
            "profile": None,
            "profile_blob_sha": None,
            "blockers": ["CREATIVE_CRAFT_PROFILE_MISSING"],
            "checks": [],
        }
    try:
        profile = read_json(path)
    except Exception as exc:  # noqa: BLE001 - report a closed gate, not a traceback.
        return {
            "result": "FAIL",
            "path": str(path),
            "profile": None,
            "profile_blob_sha": None,
            "blockers": [f"CREATIVE_CRAFT_PROFILE_UNREADABLE:{exc}"],
            "checks": [],
        }

    checks: list[dict[str, Any]] = []

    def add(code: str, ok: bool, evidence: Any = None) -> None:
        checks.append({"code": code, "result": "PASS" if ok else "FAIL", "evidence": evidence})

    add("SCHEMA_VERSION", profile.get("schema_version") == "1.0", profile.get("schema_version"))
    add("PROFILE_ID", _text(profile.get("profile_id")), profile.get("profile_id"))
    add("STATUS", profile.get("status") == "ACTIVE", profile.get("status"))
    add("APPLIES_FROM_CHAPTER", isinstance(profile.get("applies_from_chapter"), int) and profile["applies_from_chapter"] >= 1, profile.get("applies_from_chapter"))

    migration = profile.get("migration")
    add(
        "MIGRATION",
        isinstance(migration, dict)
        and migration.get("mode") in {"NEW_BOOK", "CONTINUATION", "LEGACY_ON_NEXT_TOUCH"}
        and migration.get("baseline_policy") in {"NOT_APPLICABLE", "DIAGNOSTIC_ONLY", "REVIEW_BEFORE_PROMOTION"},
        migration,
    )
    source = profile.get("source_policy")
    add(
        "SOURCE_POLICY",
        isinstance(source, dict)
        and source.get("method") == "INDEPENDENT_FUNCTIONAL_SYNTHESIS"
        and source.get("no_source_text_reuse") is True,
        source,
    )
    for field, required in {
        "reader_promise": ("genre_promise", "emotional_core", "reader_delivery", "relationship_engine"),
        "genre_delivery_card": ("reader_expectations", "story_specific_expression", "prohibited_drift"),
        "character_voice_card": ("narrative_distance", "protagonist_agency", "relationship_boundary"),
    }.items():
        value = profile.get(field)
        add(
            field.upper(),
            isinstance(value, dict) and all(_text(value.get(key)) for key in required),
            value,
        )
    policy = profile.get("review_policy")
    add(
        "REVIEW_POLICY",
        isinstance(policy, dict)
        and policy.get("sequential_lenses") == list(LENSES)
        and policy.get("hard_failures_block") is True
        and policy.get("high_risk_requires_revision") is True
        and policy.get("medium_low_record_and_window_audit") is True
        and isinstance(policy.get("max_revision_rounds"), int)
        and 1 <= policy["max_revision_rounds"] <= 3,
        policy,
    )
    cadence = profile.get("audit_cadence")
    add(
        "AUDIT_CADENCE",
        isinstance(cadence, dict)
        and cadence.get("five_chapter_interval") == 5
        and cadence.get("ten_chapter_interval") == 10
        and cadence.get("arc_end_review") is True,
        cadence,
    )
    required_contract = profile.get("contract_requirements")
    add(
        "CONTRACT_REQUIREMENTS",
        isinstance(required_contract, list)
        and all(_text(item) for item in required_contract)
        and {"reader_promise", "emotional_start", "emotional_turn", "relationship_beat", "genre_delivery", "scene_texture", "anti_repeat_delta"}.issubset(set(required_contract)),
        required_contract,
    )
    blockers = [str(row["code"]) for row in checks if row["result"] != "PASS"]
    return {
        "result": "PASS" if not blockers else "FAIL",
        "path": str(path),
        "profile": profile,
        "profile_blob_sha": git_blob_sha(path, root),
        "blockers": blockers,
        "checks": checks,
    }


def chapter_is_active(profile: dict[str, Any], chapter_no: int) -> bool:
    return chapter_no >= int(profile["applies_from_chapter"])


def _fold(text: str) -> str:
    return TEXT_FOLD_RE.sub("", text)


def _long_sentences(body: str) -> list[str]:
    source = SENTENCE_RE.findall(body)
    if not source:
        source = re.split(r"[\n]+", body)
    return [folded for item in source if len((folded := _fold(item))) >= 32]


def _shingles(text: str, width: int = 5) -> set[str]:
    folded = _fold(text)
    if len(folded) < width:
        return set()
    return {folded[idx:idx + width] for idx in range(len(folded) - width + 1)}


def scan_degradation(project: Path, root: Path, layout: dict[str, Any], chapter_no: int) -> dict[str, Any]:
    path = resolve_chapter_file(project, layout, chapter_no)
    extracted = extract_body(path.read_text(encoding="utf-8"), layout)
    body = str(extracted["body"])
    hard: list[dict[str, Any]] = []
    high: list[dict[str, Any]] = []
    medium_low: list[dict[str, Any]] = []

    if PROMPT_LEAK_RE.search(body):
        hard.append({"code": "PROMPT_OR_METADATA_LEAK", "risk": "HARD"})

    normalized_paragraphs = [_fold(item) for item in paragraphs_from_body(body)]
    duplicates = [item for item, count in Counter(normalized_paragraphs).items() if len(item) >= 80 and count >= 2]
    if duplicates:
        hard.append({"code": "DUPLICATED_LONG_PARAGRAPH", "risk": "HARD", "count": len(duplicates)})

    sentence_counts = Counter(_long_sentences(body))
    duplicate_sentences = [item for item, count in sentence_counts.items() if count >= 2]
    if duplicate_sentences:
        high.append({"code": "DUPLICATED_LONG_SENTENCE", "risk": "HIGH", "count": len(duplicate_sentences)})

    prior_path = None
    if chapter_no > 1:
        try:
            prior_path = resolve_chapter_file(project, layout, chapter_no - 1)
        except ValueError:
            prior_path = None
    if prior_path is not None:
        prior_body = str(extract_body(prior_path.read_text(encoding="utf-8"), layout)["body"])
        current_shingles = _shingles(body)
        prior_shingles = _shingles(prior_body)
        if min(len(current_shingles), len(prior_shingles)) >= 250:
            overlap = len(current_shingles & prior_shingles) / max(len(current_shingles | prior_shingles), 1)
            if overlap >= 0.78:
                high.append({
                    "code": "ADJACENT_CHAPTER_TEXT_REUSE",
                    "risk": "HIGH",
                    "previous_chapter": f"CH{chapter_no - 1:03d}",
                    "five_gram_jaccard": round(overlap, 4),
                })

    body_chars = max(len(non_whitespace(body)), 1)
    template_hits = {phrase: body.count(phrase) for phrase in TEMPLATE_PHRASES if body.count(phrase)}
    template_count = sum(template_hits.values())
    if template_count * 1000 / body_chars >= 3.0:
        medium_low.append({
            "code": "TEMPLATE_PHRASE_DENSITY_REVIEW",
            "risk": "MEDIUM",
            "count": template_count,
            "per_1000_chars": round(template_count * 1000 / body_chars, 2),
            "hits": template_hits,
        })

    paragraphs = paragraphs_from_body(body)
    if paragraphs:
        short_ratio = sum(len(non_whitespace(item)) <= 40 for item in paragraphs) / len(paragraphs)
        if short_ratio >= 0.72:
            medium_low.append({
                "code": "SHORT_PARAGRAPH_RHYTHM_REVIEW",
                "risk": "MEDIUM",
                "short_paragraph_ratio": round(short_ratio, 4),
            })

    return {
        "gate": "CREATIVE_CRAFT_DEGRADATION_SCAN_V1",
        "chapter": f"CH{chapter_no:03d}",
        "formal_path": str(path.relative_to(root)),
        "formal_blob_sha": git_blob_sha(path, root),
        "hard_failures": hard,
        "high_risks": high,
        "medium_low_risks": medium_low,
        "result": "FAIL" if hard else ("NEEDS_REVISION" if high else "PASS"),
    }


def _valid_evidence(value: Any) -> bool:
    if isinstance(value, str):
        return _text(value)
    if isinstance(value, list):
        return bool(value) and all(_valid_evidence(item) for item in value)
    if isinstance(value, dict):
        return bool(value) and all(_valid_evidence(item) for item in value.values())
    return value is not None


def _lens_evidence_valid(lens: str, evidence: Any) -> bool:
    if not isinstance(evidence, dict):
        return False
    required: dict[str, tuple[str, ...]] = {
        "architecture": ("chapter_function", "promise_delivery", "causal_progress"),
        "character_relationship": ("character_pressure", "relationship_beat", "agency_evidence"),
        "prose_emotion": ("emotional_start", "emotional_turn", "scene_texture"),
        "continuity": ("inherited_facts_checked", "state_change", "open_debt"),
    }
    if not all(_valid_evidence(evidence.get(field)) for field in required[lens]):
        return False
    if lens == "character_relationship":
        beat = evidence.get("relationship_beat")
        if not isinstance(beat, dict):
            return False
        applicability = beat.get("applicability")
        if applicability not in {"REQUIRED", "NOT_APPLICABLE"}:
            return False
        if applicability == "NOT_APPLICABLE":
            return _text(beat.get("reason"))
        return all(_text(beat.get(field)) for field in ("before", "pressure_or_interaction", "after"))
    return True


def _check_contract(project: Path, profile: dict[str, Any], ref: Any) -> list[str]:
    path = _project_ref(project, ref)
    if path is None or not path.is_file():
        return ["CREATIVE_CRAFT_CONTRACT_REF_INVALID"]
    text = path.read_text(encoding="utf-8")
    return [f"CREATIVE_CRAFT_CONTRACT_FIELD_MISSING:{field}" for field in profile["contract_requirements"] if field not in text]


def _audit_requirements(profile: dict[str, Any], chapter_no: int) -> list[tuple[str, int]]:
    index = chapter_no - int(profile["applies_from_chapter"]) + 1
    if index <= 0:
        return []
    if index % 10 == 0:
        return [("TEN_CHAPTER", 10)]
    if index % 5 == 0:
        return [("FIVE_CHAPTER", 5)]
    return []


def _audit_matches(
    project: Path,
    root: Path,
    layout: dict[str, Any],
    profile: dict[str, Any],
    profile_sha: str,
    chapter_no: int,
) -> list[str]:
    required = _audit_requirements(profile, chapter_no)
    if not required:
        return []
    path = audit_registry_path(project, layout)
    if not path.exists():
        return ["CREATIVE_CRAFT_AUDIT_REGISTRY_MISSING"]
    try:
        payload = read_json(path)
    except Exception:
        return ["CREATIVE_CRAFT_AUDIT_REGISTRY_UNREADABLE"]
    if payload.get("profile_id") != profile["profile_id"] or payload.get("profile_blob_sha") != profile_sha:
        return ["CREATIVE_CRAFT_AUDIT_REGISTRY_PROFILE_MISMATCH"]
    audits = payload.get("audits")
    if not isinstance(audits, list):
        return ["CREATIVE_CRAFT_AUDIT_REGISTRY_AUDITS_INVALID"]
    blockers: list[str] = []
    for audit_type, width in required:
        start = chapter_no - width + 1
        found = next((item for item in audits if isinstance(item, dict) and item.get("type") == audit_type and item.get("from_chapter") == start and item.get("to_chapter") == chapter_no), None)
        if not isinstance(found, dict):
            blockers.append(f"CREATIVE_CRAFT_{audit_type}_AUDIT_MISSING")
            continue
        review_path = _project_ref(project, found.get("review_ref"))
        if found.get("result") != "PASS" or review_path is None or not review_path.is_file():
            blockers.append(f"CREATIVE_CRAFT_{audit_type}_AUDIT_NOT_PASS")
            continue
        expected_rows = []
        try:
            for current in range(start, chapter_no + 1):
                chapter_path = resolve_chapter_file(project, layout, current)
                expected_rows.append({"chapter": f"CH{current:03d}", "blob_sha": git_blob_sha(chapter_path, root)})
        except ValueError:
            blockers.append(f"CREATIVE_CRAFT_{audit_type}_AUDIT_SCOPE_MISSING_CHAPTER")
            continue
        actual = found.get("chapter_blob_set")
        if not isinstance(actual, list) or blob_set_id(actual) != blob_set_id(expected_rows):
            blockers.append(f"CREATIVE_CRAFT_{audit_type}_AUDIT_STALE_BLOB_SET")
            continue
        registry_path = project / str(layout["quality_gate_registry_path"])
        registry = read_json(registry_path) if registry_path.exists() else {}
        registry_chapters = registry.get("chapters") if isinstance(registry.get("chapters"), dict) else {}
        open_codes: set[str] = set()
        for current in range(start, chapter_no + 1):
            entry = registry_chapters.get(f"CH{current:03d}")
            gate = entry.get("creative_craft_gate") if isinstance(entry, dict) else None
            receipt_path = _project_ref(project, gate.get("review_ref")) if isinstance(gate, dict) else None
            if receipt_path is None or not receipt_path.is_file():
                blockers.append(f"CREATIVE_CRAFT_{audit_type}_AUDIT_REVIEW_RECEIPT_MISSING")
                continue
            try:
                receipt = read_json(receipt_path)
            except Exception:
                blockers.append(f"CREATIVE_CRAFT_{audit_type}_AUDIT_REVIEW_RECEIPT_UNREADABLE")
                continue
            for finding in receipt.get("findings", []):
                if isinstance(finding, dict) and finding.get("risk") in {"MEDIUM", "LOW"} and finding.get("disposition") != "RESOLVED_NOW" and _text(finding.get("code")):
                    open_codes.add(str(finding["code"]))
        reviewed = found.get("medium_low_risks_reviewed")
        if not isinstance(reviewed, list) or not open_codes.issubset({str(code) for code in reviewed}):
            blockers.append(f"CREATIVE_CRAFT_{audit_type}_AUDIT_MEDIUM_LOW_RISKS_UNCLOSED")
    return blockers


def validate_chapter(
    project: Path,
    root: Path,
    layout: dict[str, Any],
    registry_entry: dict[str, Any] | None,
    chapter_no: int,
    context: dict[str, Any],
) -> dict[str, Any]:
    chapter = f"CH{chapter_no:03d}"
    profile = context.get("profile")
    if context.get("result") != "PASS" or not isinstance(profile, dict):
        return {"chapter": chapter, "applicable": True, "result": "FAIL", "blockers": list(context.get("blockers") or [])}
    if not chapter_is_active(profile, chapter_no):
        return {"chapter": chapter, "applicable": False, "result": "PASS", "blockers": []}

    blockers: list[str] = []
    try:
        formal_path = resolve_chapter_file(project, layout, chapter_no)
        blob_sha = git_blob_sha(formal_path, root)
    except Exception as exc:  # noqa: BLE001
        return {"chapter": chapter, "applicable": True, "result": "FAIL", "blockers": [f"CREATIVE_CRAFT_FORMAL_UNREADABLE:{exc}"]}

    gate = registry_entry.get("creative_craft_gate") if isinstance(registry_entry, dict) else None
    if not isinstance(gate, dict):
        blockers.append("CREATIVE_CRAFT_GATE_MISSING")
        return {"chapter": chapter, "applicable": True, "result": "FAIL", "blob_sha": blob_sha, "blockers": blockers}
    if gate.get("profile_id") != profile.get("profile_id"):
        blockers.append("CREATIVE_CRAFT_PROFILE_ID_MISMATCH")
    if gate.get("profile_blob_sha") != context.get("profile_blob_sha"):
        blockers.append("CREATIVE_CRAFT_PROFILE_BLOB_MISMATCH")
    if gate.get("blob_sha") != blob_sha:
        blockers.append("CREATIVE_CRAFT_GATE_STALE_BLOB")
    if gate.get("result") != "PASS" or gate.get("evidence_complete") is not True:
        blockers.append("CREATIVE_CRAFT_GATE_NOT_PASS")
    review_path = _project_ref(project, gate.get("review_ref"))
    if review_path is None or not review_path.is_file():
        blockers.append("CREATIVE_CRAFT_REVIEW_RECEIPT_MISSING")
        return {"chapter": chapter, "applicable": True, "result": "FAIL", "blob_sha": blob_sha, "blockers": blockers}
    try:
        receipt = read_json(review_path)
    except Exception:
        blockers.append("CREATIVE_CRAFT_REVIEW_RECEIPT_UNREADABLE")
        return {"chapter": chapter, "applicable": True, "result": "FAIL", "blob_sha": blob_sha, "blockers": blockers}
    if receipt.get("gate") != "CREATIVE_CRAFT_CHAPTER_REVIEW_V1":
        blockers.append("CREATIVE_CRAFT_REVIEW_GATE_INVALID")
    if receipt.get("chapter") != chapter or receipt.get("formal_blob_sha") != blob_sha:
        blockers.append("CREATIVE_CRAFT_REVIEW_RECEIPT_STALE_BLOB")
    if receipt.get("profile_id") != profile.get("profile_id") or receipt.get("profile_blob_sha") != context.get("profile_blob_sha"):
        blockers.append("CREATIVE_CRAFT_REVIEW_PROFILE_MISMATCH")
    if receipt.get("result") != "PASS" or receipt.get("evidence_complete") is not True:
        blockers.append("CREATIVE_CRAFT_REVIEW_NOT_PASS")
    blockers.extend(_check_contract(project, profile, receipt.get("contract_ref")))

    sequence = receipt.get("review_sequence")
    if not isinstance(sequence, list) or [item.get("lens") for item in sequence if isinstance(item, dict)] != list(LENSES) or len(sequence) != len(LENSES):
        blockers.append("CREATIVE_CRAFT_REVIEW_SEQUENCE_INVALID")
    else:
        for item in sequence:
            lens = item["lens"]
            if item.get("result") != "PASS" or not _lens_evidence_valid(lens, item.get("evidence")):
                blockers.append(f"CREATIVE_CRAFT_{lens.upper()}_EVIDENCE_INVALID")

    findings = receipt.get("findings", [])
    if not isinstance(findings, list):
        blockers.append("CREATIVE_CRAFT_FINDINGS_INVALID")
        findings = []
    for finding in findings:
        if not isinstance(finding, dict) or finding.get("risk") not in RISK_LEVELS or not _text(finding.get("code")):
            blockers.append("CREATIVE_CRAFT_FINDING_INVALID")
            continue
        risk = finding["risk"]
        if risk in {"HARD", "HIGH"}:
            blockers.append(f"CREATIVE_CRAFT_UNRESOLVED_{risk}:{finding['code']}")
        elif finding.get("disposition") not in {"RESOLVED_NOW", "FIVE_CHAPTER_AUDIT", "TEN_CHAPTER_AUDIT", "ARC_END_AUDIT"}:
            blockers.append(f"CREATIVE_CRAFT_MEDIUM_LOW_UNROUTED:{finding['code']}")

    scan = scan_degradation(project, root, layout, chapter_no)
    if scan["hard_failures"]:
        blockers.append("CREATIVE_CRAFT_DEGRADATION_HARD_FAILURE")
    if scan["high_risks"]:
        blockers.append("CREATIVE_CRAFT_DEGRADATION_HIGH_RISK")
    recorded_medium_low = {
        str(finding["code"])
        for finding in findings
        if isinstance(finding, dict) and finding.get("risk") in {"MEDIUM", "LOW"} and _text(finding.get("code"))
    }
    for finding in scan["medium_low_risks"]:
        if str(finding.get("code")) not in recorded_medium_low:
            blockers.append(f"CREATIVE_CRAFT_SCANNER_MEDIUM_LOW_UNRECORDED:{finding.get('code')}")
    scan_ref = _project_ref(project, receipt.get("degradation_report_ref"))
    if scan_ref is None or not scan_ref.is_file():
        blockers.append("CREATIVE_CRAFT_DEGRADATION_RECEIPT_MISSING")
    else:
        try:
            recorded_scan = read_json(scan_ref)
            if recorded_scan.get("formal_blob_sha") != blob_sha or recorded_scan.get("result") != "PASS":
                blockers.append("CREATIVE_CRAFT_DEGRADATION_RECEIPT_STALE_OR_NOT_PASS")
        except Exception:
            blockers.append("CREATIVE_CRAFT_DEGRADATION_RECEIPT_UNREADABLE")

    return {
        "chapter": chapter,
        "applicable": True,
        "result": "PASS" if not blockers else "FAIL",
        "blob_sha": blob_sha,
        "profile_id": profile.get("profile_id"),
        "profile_blob_sha": context.get("profile_blob_sha"),
        "review_ref": str(review_path.relative_to(project)),
        "scan": scan,
        "blockers": blockers,
    }


def validate_range(
    project: Path,
    root: Path,
    from_chapter: int,
    to_chapter: int,
    require_scheduled_audits: bool = True,
) -> dict[str, Any]:
    layout = load_project_layout(project)
    context = profile_context(project, root, layout)
    registry_path = project / str(layout["quality_gate_registry_path"])
    registry = read_json(registry_path) if registry_path.exists() else {}
    chapters = registry.get("chapters") if isinstance(registry.get("chapters"), dict) else {}
    rows = [validate_chapter(project, root, layout, chapters.get(f"CH{chapter_no:03d}"), chapter_no, context) for chapter_no in range(from_chapter, to_chapter + 1)]
    blockers = [f"{row['chapter']}:{code}" for row in rows for code in row.get("blockers", [])]
    profile = context.get("profile")
    if require_scheduled_audits and isinstance(profile, dict) and context.get("result") == "PASS":
        for chapter_no in range(from_chapter, to_chapter + 1):
            if chapter_is_active(profile, chapter_no):
                blockers.extend(f"CH{chapter_no:03d}:{code}" for code in _audit_matches(project, root, layout, profile, str(context["profile_blob_sha"]), chapter_no))
    return {
        "gate": "CREATIVE_CRAFT_RANGE_VALIDATOR_V1",
        "project": project.name,
        "input_scope": {"from_chapter": from_chapter, "to_chapter": to_chapter},
        "profile_ref": str(profile_path(project, layout).relative_to(project)),
        "profile_id": profile.get("profile_id") if isinstance(profile, dict) else None,
        "profile_blob_sha": context.get("profile_blob_sha"),
        "profile_checks": context.get("checks", []),
        "chapters": rows,
        "blocking_reasons": blockers,
        "result": "PASS" if not blockers else "FAIL",
    }
