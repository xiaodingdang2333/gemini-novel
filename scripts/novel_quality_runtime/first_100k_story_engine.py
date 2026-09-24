from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

POLICY_REF = "workflow/current/FIRST_100K_STORY_ENGINE_POLICY.json"
ARTIFACT_REF = "工程元数据/FIRST_100K_STORY_ENGINE.json"
EFFECTIVE_AT = datetime.fromisoformat("2026-09-21T00:00:00+08:00")
EXPECTED_BANDS = [
    "0-20000",
    "20000-40000",
    "40000-60000",
    "60000-80000",
    "80000-100000",
]
ENGINE_FIELDS = [
    "core_loop",
    "external_pressure_source",
    "escalation_rule",
    "character_cost_rule",
    "event_over_explanation_rule",
]
BAND_FIELDS = [
    "dominant_event_chain",
    "story_state_change",
    "new_pressure",
    "payoff_or_reversal",
    "reader_pull",
]
SUFFICIENCY_TRUE_FIELDS = [
    "can_generate_conflict_without_exposition_only_chapters",
    "external_actor_can_initiate_events",
    "protagonist_choices_create_costs",
    "relationship_or_goal_changes_recur",
    "first_100k_has_multiple_payoffs_not_only_setup",
]


def _parse_time(value: object) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def gate_required(*, brief: dict[str, Any] | None, master_lock: dict[str, Any] | None, static: dict[str, Any] | None = None) -> bool:
    lock = master_lock or {}
    if str(lock.get("first_100k_story_engine_ref") or "").strip():
        return True
    if (static or {}).get("first_100k_story_engine_required") is True:
        return True
    confirmed = _parse_time((brief or {}).get("confirmed_at"))
    return bool(confirmed is not None and confirmed >= EFFECTIVE_AT)


def validate_payload(payload: dict[str, Any], *, project_id: str, project_workflow_version: str) -> list[str]:
    errors: list[str] = []
    if payload.get("schema_version") != "1.0":
        errors.append("SCHEMA_VERSION")
    if payload.get("project_id") != project_id:
        errors.append("PROJECT_ID")
    if payload.get("workflow_version") != project_workflow_version:
        errors.append("WORKFLOW_VERSION")
    if payload.get("status") != "PASS":
        errors.append("STATUS")
    if payload.get("planning_horizon_words") != 100000:
        errors.append("PLANNING_HORIZON_WORDS")
    if payload.get("scope_rule") != "FIRST_100K_ONLY_NOT_TOTAL_BOOK_TARGET":
        errors.append("SCOPE_RULE")

    engine = payload.get("story_engine")
    if not isinstance(engine, dict):
        errors.append("STORY_ENGINE")
    else:
        for field in ENGINE_FIELDS:
            if len(str(engine.get(field) or "").strip()) < 12:
                errors.append(f"STORY_ENGINE_{field.upper()}")

    bands = payload.get("story_bands")
    if not isinstance(bands, list) or len(bands) != 5:
        errors.append("STORY_BANDS_COUNT")
    else:
        actual_bands = [str(row.get("band") or "") if isinstance(row, dict) else "" for row in bands]
        if actual_bands != EXPECTED_BANDS:
            errors.append("STORY_BANDS_ORDER")
        for index, row in enumerate(bands):
            if not isinstance(row, dict):
                errors.append(f"STORY_BAND_{index + 1}_OBJECT")
                continue
            chain = row.get("dominant_event_chain")
            if not isinstance(chain, list) or len(chain) < 2 or any(len(str(item).strip()) < 8 for item in chain):
                errors.append(f"STORY_BAND_{index + 1}_EVENT_CHAIN")
            for field in BAND_FIELDS[1:]:
                if len(str(row.get(field) or "").strip()) < 12:
                    errors.append(f"STORY_BAND_{index + 1}_{field.upper()}")

    density = payload.get("event_density")
    if not isinstance(density, dict):
        errors.append("EVENT_DENSITY")
    else:
        if density.get("every_chapter_must_change_story_state") is not True:
            errors.append("EVERY_CHAPTER_STATE_CHANGE")
        if density.get("max_consecutive_analysis_or_experiment_dominant_chapters") != 1:
            errors.append("MAX_CONSECUTIVE_ANALYSIS_OR_EXPERIMENT")
        if density.get("pure_rule_proof_chapter_forbidden") is not True:
            errors.append("PURE_RULE_PROOF_FORBIDDEN")
        if density.get("setting_or_rule_proof_must_ride_on_story_event") is not True:
            errors.append("RULE_PROOF_EVENT_BOUND")
        try:
            min_external = int(density.get("five_chapter_window_min_irreversible_or_external_event", 0) or 0)
        except (TypeError, ValueError):
            min_external = 0
        if min_external < 1:
            errors.append("FIVE_CHAPTER_IRREVERSIBLE_OR_EXTERNAL_EVENT")
        if project_workflow_version == "4.2.0":
            if density.get("five_chapter_batch_requires_material_progress_and_payoff_not_setup_only") is not True:
                errors.append("FIVE_CHAPTER_BATCH_MATERIAL_PROGRESS_AND_PAYOFF")
        elif density.get("ten_chapter_window_requires_multiple_payoffs_not_setup_only") is not True:
            errors.append("TEN_CHAPTER_MULTIPLE_PAYOFFS")

    test = payload.get("engine_sufficiency_test")
    if not isinstance(test, dict) or test.get("result") != "PASS":
        errors.append("ENGINE_SUFFICIENCY_RESULT")
    else:
        for field in SUFFICIENCY_TRUE_FIELDS:
            if test.get(field) is not True:
                errors.append(f"ENGINE_SUFFICIENCY_{field.upper()}")

    # Explicitly reject attempts to turn this artifact back into a full-book size gate.
    forbidden_total_fields = {
        "planned_total_word_count",
        "planned_total_word_count_range",
        "planned_total_volumes",
        "planned_total_chapters",
        "minimum_word_count",
        "required_total_word_count",
    }
    if forbidden_total_fields.intersection(payload):
        errors.append("TOTAL_SIZE_GATE_FIELDS_FORBIDDEN")
    return errors


def load_and_validate(
    *,
    root: Path,
    project: Path,
    project_id: str,
    project_workflow_version: str,
    brief: dict[str, Any] | None,
    master_lock: dict[str, Any] | None,
    static: dict[str, Any] | None = None,
) -> tuple[str | None, list[str]]:
    if project_workflow_version not in {"4.0.0", "4.1.0", "4.2.0"} and not gate_required(brief=brief, master_lock=master_lock, static=static):
        return None, []

    lock = master_lock or {}
    ref = str(lock.get("first_100k_story_engine_ref") or ARTIFACT_REF)
    path = project / ref
    if not path.is_file():
        return ref, ["FIRST_100K_STORY_ENGINE_MISSING"]
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return ref, ["FIRST_100K_STORY_ENGINE_INVALID_JSON"]
    return ref, validate_payload(
        payload,
        project_id=project_id,
        project_workflow_version=project_workflow_version,
    )
