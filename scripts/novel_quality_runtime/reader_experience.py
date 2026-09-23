from __future__ import annotations

import re
from pathlib import Path
from typing import Any

READER_EXPERIENCE_VERSION = "4.1.0"
PAYOFF_ROLES = {
    "SETUP", "PRESSURE", "CLUE", "MISDIRECTION",
    "PARTIAL_PAYOFF", "CORE_PAYOFF", "AFTERMATH", "NEXT_EXPECTATION",
}
DESCRIPTIVE_PAYOFF_ROLE_FUNCTION_TOKENS = {
    "SETUP", "PRESSURE", "CLUE", "MISDIRECTION", "PAYOFF", "EXPECTATION",
    "PROGRESS", "DISCOVERY", "METHOD", "COST", "SUCCESS", "CLOSURE",
    "CONFIRMATION", "REVEAL", "INFORMATION", "OPENING", "VALIDATION",
    "CHOICE", "CONFLICT", "MILESTONE", "RULE", "BUILD", "RETURN",
    "CONDITION", "SURPRISE", "COMPARISON", "HINT", "REFRAME",
    "CONSOLIDATION", "EXPLANATION", "BOUNDARY", "RECONCILIATION",
    "VARIATION", "GATE", "LOCK", "REASON", "TEMPTATION", "BACKLASH",
    "CROSSLINK", "RECLAMATION", "CHECK", "BORROWING", "DIAGNOSIS",
    "EXPOSURE", "CALIBRATION", "COUNTERARGUMENT", "ALIGNMENT", "SIGNAL",
    "COLLISION",
}
_DESCRIPTIVE_PAYOFF_ROLE_RE = re.compile(r"^[A-Z][A-Z0-9]*(?:_[A-Z0-9]+){0,7}$")


def valid_stage_payoff_role(value: object) -> bool:
    if value in PAYOFF_ROLES:
        return True
    if not isinstance(value, str) or len(value) > 80 or not _DESCRIPTIVE_PAYOFF_ROLE_RE.fullmatch(value):
        return False
    return bool(set(value.split("_")) & DESCRIPTIVE_PAYOFF_ROLE_FUNCTION_TOKENS)
EXPECTATION_MODES = {
    "MYSTERY_INFORMATION_GAP", "GROWTH_PAYOFF", "REVENGE_REVERSAL", "RELATIONSHIP_CHANGE",
    "SURVIVAL_PRESSURE", "IDENTITY_REVEAL", "CAREER_PROGRESS", "DISCOVERY_EXPLORATION", "OTHER",
}


def _version_tuple(value: object) -> tuple[int, int, int] | None:
    try:
        parts = [int(x) for x in str(value).split(".")]
    except ValueError:
        return None
    return tuple(parts) if len(parts) == 3 else None


def stage_requires_reader_experience(stage: dict[str, Any]) -> bool:
    version = _version_tuple(stage.get("workflow_version"))
    return bool(version and version >= (4, 1, 0))


def reader_experience_ref(stage: dict[str, Any]) -> str:
    return f"L2_读者体验/{stage.get('stage_id', '')}.json"


def _nonempty(value: object) -> bool:
    return value is not None and value != "" and value != [] and value != {}


def validate_reader_experience_payload(
    payload: dict[str, Any], *, stage: dict[str, Any], project_id: str | None = None
) -> list[str]:
    errors: list[str] = []
    if payload.get("schema_version") != "1.0": errors.append("READER_EXPERIENCE_SCHEMA_INVALID")
    version = _version_tuple(payload.get("workflow_version"))
    if not version or version < (4, 1, 0): errors.append("READER_EXPERIENCE_WORKFLOW_VERSION_INVALID")
    if project_id and payload.get("project_id") != project_id: errors.append("READER_EXPERIENCE_PROJECT_MISMATCH")
    if payload.get("stage_id") != stage.get("stage_id"): errors.append("READER_EXPERIENCE_STAGE_MISMATCH")
    if payload.get("volume_id") != stage.get("volume_id"): errors.append("READER_EXPERIENCE_VOLUME_MISMATCH")
    if payload.get("chapter_range") != stage.get("chapter_range"): errors.append("READER_EXPERIENCE_RANGE_MISMATCH")
    core = payload.get("core_expectation")
    if not isinstance(core, dict) or any(not _nonempty(core.get(k)) for k in ("reader_question", "why_keep_reading")):
        errors.append("READER_EXPERIENCE_CORE_EXPECTATION_INVALID")
    if payload.get("expectation_mode") not in EXPECTATION_MODES:
        errors.append("READER_EXPERIENCE_MODE_INVALID")
    signals = payload.get("progression_signals")
    if not isinstance(signals, list) or len(signals) < 2 or any(not _nonempty(x) for x in signals):
        errors.append("READER_EXPERIENCE_PROGRESSION_SIGNALS_INVALID")
    arc = payload.get("emotional_arc")
    if not isinstance(arc, dict) or any(not _nonempty(arc.get(k)) for k in ("start", "pressure", "intended_payoff")):
        errors.append("READER_EXPERIENCE_EMOTIONAL_ARC_INVALID")
    payoff = payload.get("stage_payoff")
    if not isinstance(payoff, dict) or any(not _nonempty(payoff.get(k)) for k in ("resolved", "reader_reward", "intentionally_left_open")):
        errors.append("READER_EXPERIENCE_STAGE_PAYOFF_INVALID")
    if not _nonempty(payload.get("next_expectation")):
        errors.append("READER_EXPERIENCE_NEXT_EXPECTATION_INVALID")
    reaction = payload.get("reaction_design")
    if not isinstance(reaction, dict) or reaction.get("mode") not in {"NOT_APPLICABLE", "MULTI_CHARACTER_DIFFERENTIATION"} or not _nonempty(reaction.get("notes")):
        errors.append("READER_EXPERIENCE_REACTION_DESIGN_INVALID")
    anti = payload.get("anti_formula")
    if not isinstance(anti, dict) or not _nonempty(anti.get("structural_difference_from_recent_stages")):
        errors.append("READER_EXPERIENCE_ANTI_FORMULA_INVALID")
    else:
        avoid = anti.get("forced_trope_avoidance")
        if not isinstance(avoid, list) or len(avoid) < 2 or any(not _nonempty(x) for x in avoid):
            errors.append("READER_EXPERIENCE_ANTI_FORMULA_INVALID")
    if payload.get("status") != "READER_EXPERIENCE_LOCKED":
        errors.append("READER_EXPERIENCE_STATUS_INVALID")
    return list(dict.fromkeys(errors))


def validate_stage_reader_experience_file(
    project: Path, *, stage: dict[str, Any], project_id: str | None = None
) -> tuple[str | None, list[str]]:
    if not stage_requires_reader_experience(stage):
        return None, []
    ref = reader_experience_ref(stage)
    path = project / ref
    if not path.is_file():
        return ref, ["READER_EXPERIENCE_CARD_MISSING"]
    import json
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return ref, ["READER_EXPERIENCE_CARD_INVALID_JSON"]
    if not isinstance(payload, dict):
        return ref, ["READER_EXPERIENCE_CARD_NOT_OBJECT"]
    return ref, validate_reader_experience_payload(payload, stage=stage, project_id=project_id)


def validate_chapter_reader_experience_binding(
    contract: dict[str, Any], *, stage: dict[str, Any], project: Path, project_id: str | None = None
) -> list[str]:
    ref, errors = validate_stage_reader_experience_file(project, stage=stage, project_id=project_id)
    if errors or ref is None:
        return errors
    if contract.get("reader_experience_ref") != ref:
        errors.append("CHAPTER_READER_EXPERIENCE_REF_MISMATCH")
    if not valid_stage_payoff_role(contract.get("stage_payoff_role")):
        errors.append("CHAPTER_STAGE_PAYOFF_ROLE_INVALID")
    target = str(contract.get("reader_state_change_target") or "").strip()
    if len(target) < 6 or target in {"推进剧情", "制造悬念", "同上", "略"}:
        errors.append("CHAPTER_READER_STATE_CHANGE_TARGET_INVALID")
    return list(dict.fromkeys(errors))
