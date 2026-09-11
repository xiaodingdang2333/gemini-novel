from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from scripts.novel_quality_runtime.workflow_common import canonical_sha256

WORKFLOW_VERSION = "4.0.0"
LONG_TERM_MEMORY_REF = "工程元数据/长期记忆.json"
BATCH_WORKING_MEMORY_REF = "工程元数据/批次工作记忆.json"
REQUIRED_LONG_TERM_SECTIONS = (
    "facts", "character_states", "relationships", "knowledge_boundaries",
    "open_tasks", "open_debts", "foreshadowing", "promises", "causal_chains",
)


@dataclass(frozen=True)
class CycleDecision:
    candidate_end: int
    machine_checkpoint_due: bool
    codex_review_due: bool
    promotion_allowed: bool
    checkpoint_kind: str


def effective_workflow_version(manifest: dict[str, Any], project_state: dict[str, Any] | None = None) -> str:
    state = project_state or {}
    return str(state.get("workflow_migration_version") or state.get("workflow_version") or manifest.get("workflow_version") or "")


def is_four_zero(manifest: dict[str, Any], project_state: dict[str, Any] | None = None) -> bool:
    return effective_workflow_version(manifest, project_state) == WORKFLOW_VERSION


def decide_cycle(*, formal_until: int, candidate_numbers: list[int]) -> CycleDecision:
    if formal_until < 0 or formal_until % 10 != 0:
        raise ValueError("FOUR_ZERO_FORMAL_BOUNDARY_MUST_BE_MULTIPLE_OF_TEN")
    if not candidate_numbers:
        raise ValueError("FOUR_ZERO_CANDIDATE_RANGE_EMPTY")
    expected = list(range(formal_until + 1, max(candidate_numbers) + 1))
    if candidate_numbers != expected:
        raise ValueError("FOUR_ZERO_CANDIDATE_RANGE_NOT_CONTIGUOUS")
    end = candidate_numbers[-1]
    offset = end - formal_until
    if offset > 10:
        raise ValueError(f"FOUR_ZERO_QUALITY_BOUNDARY_EXCEEDED:{formal_until}:{end}")
    if formal_until == 0 and end == 3:
        return CycleDecision(end, True, False, False, "OPENING_THREE")
    if offset == 5:
        return CycleDecision(end, True, False, False, "FIVE_CHAPTER")
    if offset == 10:
        return CycleDecision(end, True, True, True, "TEN_CHAPTER")
    return CycleDecision(end, False, False, False, "IN_PROGRESS")


def validate_long_term_memory(payload: dict[str, Any], *, project_id: str, formal_until: int) -> list[str]:
    errors: list[str] = []
    if payload.get("schema_version") != "1.0": errors.append("LONG_TERM_MEMORY_SCHEMA_INVALID")
    if payload.get("project_id") != project_id: errors.append("LONG_TERM_MEMORY_PROJECT_MISMATCH")
    if int(payload.get("formal_until", -1)) != formal_until: errors.append("LONG_TERM_MEMORY_FORMAL_BOUNDARY_MISMATCH")
    for key in REQUIRED_LONG_TERM_SECTIONS:
        if not isinstance(payload.get(key), list): errors.append(f"LONG_TERM_MEMORY_SECTION_INVALID:{key}")
    return errors



def merge_working_memory(long_term: dict[str, Any], working: dict[str, Any], *, new_formal_until: int) -> dict[str, Any]:
    result = {key: value for key, value in long_term.items()}
    for key in REQUIRED_LONG_TERM_SECTIONS:
        result[key] = list(result.get(key) or [])

    def add_unique(section: str, rows: list[Any]) -> None:
        for item in rows:
            if item not in result[section]:
                result[section].append(item)

    def resolve(section: str, rows: list[Any]) -> None:
        for item in rows:
            while item in result[section]:
                result[section].remove(item)

    for row in working.get("chapters") or []:
        if not isinstance(row, dict):
            continue
        delta = row.get("fact_delta") or {}
        add_unique("facts", list(delta.get("facts_added") or []))
        add_unique("character_states", list(delta.get("character_state_changes") or []))
        add_unique("relationships", list(delta.get("relationship_state_changes") or []))
        add_unique("knowledge_boundaries", list(delta.get("knowledge_changes") or []))
        add_unique("open_tasks", list(delta.get("tasks_opened") or []))
        resolve("open_tasks", list(delta.get("tasks_resolved") or []))
        add_unique("open_debts", list(delta.get("debts_opened") or []))
        resolve("open_debts", list(delta.get("debts_resolved") or []))
        add_unique("foreshadowing", list(delta.get("foreshadowing_opened") or []))
        resolve("foreshadowing", list(delta.get("foreshadowing_resolved") or []))
        add_unique("promises", list(delta.get("promises_opened") or []))
        resolve("promises", list(delta.get("promises_resolved") or []))
        add_unique("causal_chains", list(delta.get("causal_links_added") or []))
    result["formal_until"] = new_formal_until
    result["working_memory_merged_through"] = f"CH{new_formal_until:03d}"
    return result


def validate_four_zero_project_memory(*, project_root, project_id: str, formal_until: int, candidate_numbers: list[int]) -> list[str]:
    import json
    from pathlib import Path
    project_root = Path(project_root)
    errors: list[str] = []
    long_path = project_root / LONG_TERM_MEMORY_REF
    working_path = project_root / BATCH_WORKING_MEMORY_REF
    if not long_path.is_file():
        errors.append("LONG_TERM_MEMORY_MISSING")
    else:
        try:
            errors.extend(validate_long_term_memory(json.loads(long_path.read_text(encoding="utf-8-sig")), project_id=project_id, formal_until=formal_until))
        except Exception:
            errors.append("LONG_TERM_MEMORY_INVALID")
    if not working_path.is_file():
        errors.append("BATCH_WORKING_MEMORY_MISSING")
    else:
        try:
            errors.extend(validate_batch_working_memory(json.loads(working_path.read_text(encoding="utf-8-sig")), project_id=project_id, base_formal_until=formal_until, candidate_numbers=candidate_numbers))
        except Exception:
            errors.append("BATCH_WORKING_MEMORY_INVALID")
    return list(dict.fromkeys(errors))

def batch_working_memory_prefix_sha256(payload: dict[str, Any], *, prior_count: int) -> str:
    entries = payload.get("chapters")
    if not isinstance(entries, list) or prior_count < 0 or prior_count > len(entries):
        raise ValueError("BATCH_WORKING_MEMORY_PREFIX_RANGE_INVALID")
    prefix = {
        "schema_version": payload.get("schema_version"),
        "project_id": payload.get("project_id"),
        "base_formal_until": payload.get("base_formal_until"),
        "chapters": entries[:prior_count],
    }
    return canonical_sha256(prefix)


def validate_batch_working_memory(payload: dict[str, Any], *, project_id: str, base_formal_until: int, candidate_numbers: list[int]) -> list[str]:
    errors: list[str] = []
    if payload.get("schema_version") != "1.0": errors.append("BATCH_WORKING_MEMORY_SCHEMA_INVALID")
    if payload.get("project_id") != project_id: errors.append("BATCH_WORKING_MEMORY_PROJECT_MISMATCH")
    if int(payload.get("base_formal_until", -1)) != base_formal_until: errors.append("BATCH_WORKING_MEMORY_BASE_MISMATCH")
    entries = payload.get("chapters")
    if not isinstance(entries, list): return errors + ["BATCH_WORKING_MEMORY_CHAPTERS_INVALID"]
    expected_ids = [f"CH{number:03d}" for number in candidate_numbers]
    actual_ids = [str(row.get("chapter") or "") for row in entries if isinstance(row, dict)]
    if actual_ids != expected_ids: errors.append("BATCH_WORKING_MEMORY_NOT_CONTIGUOUS")
    required_delta = ("facts_added", "debts_opened", "debts_resolved", "character_state_changes", "relationship_state_changes", "knowledge_changes", "tasks_opened", "tasks_resolved", "foreshadowing_opened", "foreshadowing_resolved", "promises_opened", "promises_resolved", "causal_links_added")
    for row in entries:
        if not isinstance(row, dict): continue
        delta = row.get("fact_delta")
        if not isinstance(delta, dict):
            errors.append(f"BATCH_WORKING_MEMORY_FACT_DELTA_MISSING:{row.get('chapter')}")
            continue
        for key in required_delta:
            if key not in delta or not isinstance(delta[key], list): errors.append(f"BATCH_WORKING_MEMORY_FACT_DELTA_FIELD_INVALID:{row.get('chapter')}:{key}")
        if row.get("web_self_review_result") != "PASS": errors.append(f"BATCH_WORKING_MEMORY_WEB_REVIEW_NOT_PASS:{row.get('chapter')}")
    return errors
