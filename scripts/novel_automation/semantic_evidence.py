from __future__ import annotations

from typing import Any


FACT_DELTA_KEYS = (
    "facts_added",
    "debts_opened",
    "debts_resolved",
    "character_state_changes",
    "relationship_state_changes",
)


def validate_fact_delta(value: Any, *, require_material_change: bool = True) -> list[str]:
    if not isinstance(value, dict) or set(value) != set(FACT_DELTA_KEYS):
        return ["SEMANTIC_FACT_DELTA_SCHEMA_INVALID"]
    errors: list[str] = []
    total = 0
    for key in FACT_DELTA_KEYS:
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
