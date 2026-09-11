from __future__ import annotations

from typing import Any


LEGACY_FACT_DELTA_KEYS = (
    "facts_added",
    "debts_opened",
    "debts_resolved",
    "character_state_changes",
    "relationship_state_changes",
)
FOUR_ZERO_FACT_DELTA_KEYS = LEGACY_FACT_DELTA_KEYS + (
    "knowledge_changes",
    "tasks_opened",
    "tasks_resolved",
    "foreshadowing_opened",
    "foreshadowing_resolved",
    "promises_opened",
    "promises_resolved",
    "causal_links_added",
)
# Historical import compatibility.
FACT_DELTA_KEYS = LEGACY_FACT_DELTA_KEYS


def _validate_fact_delta_keys(
    value: Any,
    *,
    keys: tuple[str, ...],
    require_material_change: bool = True,
) -> list[str]:
    if not isinstance(value, dict) or set(value) != set(keys):
        return ["SEMANTIC_FACT_DELTA_SCHEMA_INVALID"]
    errors: list[str] = []
    total = 0
    for key in keys:
        rows = value.get(key)
        if not isinstance(rows, list):
            errors.append(f"SEMANTIC_FACT_DELTA_LIST_INVALID:{key}")
            continue
        if len(set(str(item).strip() for item in rows)) != len(rows):
            errors.append(f"SEMANTIC_FACT_DELTA_DUPLICATE:{key}")
        for item in rows:
            if not isinstance(item, str) or len(item.strip()) < 4:
                errors.append(f"SEMANTIC_FACT_DELTA_ITEM_INVALID:{key}")
            elif item.strip() != item:
                errors.append(f"SEMANTIC_FACT_DELTA_ITEM_WHITESPACE:{key}")
        total += len(rows)
    if require_material_change and total == 0:
        errors.append("SEMANTIC_FACT_DELTA_EMPTY_CHAPTER")
    return list(dict.fromkeys(errors))


def validate_legacy_fact_delta(value: Any, *, require_material_change: bool = True) -> list[str]:
    return _validate_fact_delta_keys(
        value, keys=LEGACY_FACT_DELTA_KEYS, require_material_change=require_material_change
    )


def validate_four_zero_fact_delta(value: Any, *, require_material_change: bool = True) -> list[str]:
    return _validate_fact_delta_keys(
        value, keys=FOUR_ZERO_FACT_DELTA_KEYS, require_material_change=require_material_change
    )


def validate_fact_delta(value: Any, *, require_material_change: bool = True) -> list[str]:
    if not isinstance(value, dict):
        return ["SEMANTIC_FACT_DELTA_SCHEMA_INVALID"]
    keys = set(value)
    if keys == set(LEGACY_FACT_DELTA_KEYS):
        return validate_legacy_fact_delta(value, require_material_change=require_material_change)
    if keys == set(FOUR_ZERO_FACT_DELTA_KEYS):
        return validate_four_zero_fact_delta(value, require_material_change=require_material_change)
    return ["SEMANTIC_FACT_DELTA_SCHEMA_INVALID"]
