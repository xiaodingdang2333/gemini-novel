from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from scripts.novel_quality_runtime.workflow_common import canonical_sha256

WORKFLOW_VERSIONS = {"4.0.0", "4.1.0", "4.2.0"}
LONG_TERM_MEMORY_REF = "工程元数据/长期记忆.json"
BATCH_WORKING_MEMORY_REF = "工程元数据/批次工作记忆.json"
REQUIRED_LONG_TERM_SECTIONS = (
    "facts", "character_states", "relationships", "knowledge_boundaries",
    "open_tasks", "open_debts", "foreshadowing", "promises", "causal_chains",
)
HISTORICAL_REREAD_SECTIONS = (
    "character_states", "relationships", "knowledge_boundaries",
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
    return effective_workflow_version(manifest, project_state) in WORKFLOW_VERSIONS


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
        if not isinstance(payload.get(key), list):
            errors.append(f"LONG_TERM_MEMORY_SECTION_INVALID:{key}")
    history = payload.get("history_index")
    if not isinstance(history, list):
        errors.append("LONG_TERM_MEMORY_HISTORY_INDEX_INVALID")
        return errors
    seen: set[tuple[str, str]] = set()
    covered: set[tuple[str, str]] = set()
    for row in history:
        if not isinstance(row, dict):
            errors.append("LONG_TERM_MEMORY_HISTORY_INDEX_ROW_INVALID")
            continue
        section = str(row.get("section") or "")
        item = str(row.get("memory_item") or "")
        refs = row.get("chapter_refs")
        key = (section, item)
        if section not in REQUIRED_LONG_TERM_SECTIONS or not item:
            errors.append("LONG_TERM_MEMORY_HISTORY_INDEX_KEY_INVALID")
            continue
        if key in seen:
            errors.append(f"LONG_TERM_MEMORY_HISTORY_INDEX_DUPLICATE:{section}:{item}")
        seen.add(key)
        if item not in (payload.get(section) or []):
            errors.append(f"LONG_TERM_MEMORY_HISTORY_INDEX_STALE:{section}:{item}")
        if not isinstance(refs, list) or not refs or len(set(refs)) != len(refs):
            errors.append(f"LONG_TERM_MEMORY_HISTORY_INDEX_REFS_INVALID:{section}:{item}")
            continue
        for ref in refs:
            text = str(ref)
            if len(text) != 5 or not text.startswith("CH") or not text[2:].isdigit():
                errors.append(f"LONG_TERM_MEMORY_HISTORY_INDEX_CHAPTER_INVALID:{section}:{item}")
                continue
            if int(text[2:]) < 1 or int(text[2:]) > formal_until:
                errors.append(f"LONG_TERM_MEMORY_HISTORY_INDEX_CHAPTER_OUT_OF_RANGE:{section}:{item}:{text}")
        covered.add(key)
    for section in REQUIRED_LONG_TERM_SECTIONS:
        for item in payload.get(section) or []:
            if (section, str(item)) not in covered:
                errors.append(f"LONG_TERM_MEMORY_HISTORY_INDEX_MISSING:{section}:{item}")
    return errors



def merge_working_memory(long_term: dict[str, Any], working: dict[str, Any], *, new_formal_until: int) -> dict[str, Any]:
    result = {key: value for key, value in long_term.items()}
    for key in REQUIRED_LONG_TERM_SECTIONS:
        result[key] = list(result.get(key) or [])
    history_rows = [dict(row) for row in (result.get("history_index") or []) if isinstance(row, dict)]
    history: dict[tuple[str, str], list[str]] = {}
    for row in history_rows:
        section = str(row.get("section") or "")
        item = str(row.get("memory_item") or "")
        refs = [str(ref) for ref in (row.get("chapter_refs") or [])]
        if section in REQUIRED_LONG_TERM_SECTIONS and item:
            history[(section, item)] = list(dict.fromkeys(refs))

    def index_add(section: str, item: Any, chapter: str) -> None:
        text = str(item)
        refs = history.setdefault((section, text), [])
        if chapter not in refs:
            refs.append(chapter)

    def add_unique(section: str, rows: list[Any], chapter: str) -> None:
        for item in rows:
            if item not in result[section]:
                result[section].append(item)
            index_add(section, item, chapter)

    def resolve(section: str, rows: list[Any]) -> None:
        for item in rows:
            while item in result[section]:
                result[section].remove(item)
            history.pop((section, str(item)), None)

    for row in working.get("chapters") or []:
        if not isinstance(row, dict):
            continue
        chapter = str(row.get("chapter") or "")
        delta = row.get("fact_delta") or {}
        add_unique("facts", list(delta.get("facts_added") or []), chapter)
        add_unique("character_states", list(delta.get("character_state_changes") or []), chapter)
        add_unique("relationships", list(delta.get("relationship_state_changes") or []), chapter)
        add_unique("knowledge_boundaries", list(delta.get("knowledge_changes") or []), chapter)
        add_unique("open_tasks", list(delta.get("tasks_opened") or []), chapter)
        resolve("open_tasks", list(delta.get("tasks_resolved") or []))
        add_unique("open_debts", list(delta.get("debts_opened") or []), chapter)
        resolve("open_debts", list(delta.get("debts_resolved") or []))
        add_unique("foreshadowing", list(delta.get("foreshadowing_opened") or []), chapter)
        resolve("foreshadowing", list(delta.get("foreshadowing_resolved") or []))
        add_unique("promises", list(delta.get("promises_opened") or []), chapter)
        resolve("promises", list(delta.get("promises_resolved") or []))
        add_unique("causal_chains", list(delta.get("causal_links_added") or []), chapter)

    result["history_index"] = [
        {"section": section, "memory_item": item, "chapter_refs": refs}
        for (section, item), refs in sorted(history.items())
        if item in result.get(section, [])
    ]
    result["formal_until"] = new_formal_until
    result["working_memory_merged_through"] = f"CH{new_formal_until:03d}"
    return result

def validate_four_zero_project_memory(
    *, project_root, project_id: str, formal_until: int, candidate_numbers: list[int],
    formal_directory: str = "正文", draft_directory: str = "草稿",
    project_state: dict[str, Any] | None = None,
) -> list[str]:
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
            long_term = json.loads(long_path.read_text(encoding="utf-8-sig"))
            errors.extend(validate_long_term_memory(long_term, project_id=project_id, formal_until=formal_until))
            history = long_term.get("history_index") if isinstance(long_term, dict) else None
            if isinstance(history, list):
                refs = {
                    str(ref)
                    for row in history if isinstance(row, dict)
                    for ref in (row.get("chapter_refs") or [])
                    if isinstance(ref, str)
                }
                formal_root = project_root / formal_directory
                for chapter in sorted(refs):
                    matches = sorted(formal_root.glob(f"{chapter}_*.md"))
                    if len(matches) != 1:
                        errors.append(f"LONG_TERM_MEMORY_HISTORY_PROSE_BINDING_INVALID:{chapter}:{len(matches)}")
        except Exception:
            errors.append("LONG_TERM_MEMORY_INVALID")
    if not working_path.is_file():
        errors.append("BATCH_WORKING_MEMORY_MISSING")
    else:
        try:
            errors.extend(validate_batch_working_memory(
                json.loads(working_path.read_text(encoding="utf-8-sig")),
                project_id=project_id,
                base_formal_until=formal_until,
                candidate_numbers=candidate_numbers,
                project_root=project_root,
                draft_directory=draft_directory,
                project_state=project_state,
            ))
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
        "chapters": [
            {
                "chapter": row.get("chapter"),
                "fact_delta": row.get("fact_delta"),
            }
            for row in entries[:prior_count]
            if isinstance(row, dict)
        ],
    }
    return canonical_sha256(prefix)


def validate_batch_working_memory(
    payload: dict[str, Any],
    *,
    project_id: str,
    base_formal_until: int,
    candidate_numbers: list[int],
    project_root=None,
    draft_directory: str = "草稿",
    project_state: dict[str, Any] | None = None,
) -> list[str]:
    import hashlib
    import json
    from pathlib import Path

    errors: list[str] = []
    if payload.get("schema_version") != "1.0":
        errors.append("BATCH_WORKING_MEMORY_SCHEMA_INVALID")
    if payload.get("project_id") != project_id:
        errors.append("BATCH_WORKING_MEMORY_PROJECT_MISMATCH")
    if int(payload.get("base_formal_until", -1)) != base_formal_until:
        errors.append("BATCH_WORKING_MEMORY_BASE_MISMATCH")
    entries = payload.get("chapters")
    if not isinstance(entries, list):
        return errors + ["BATCH_WORKING_MEMORY_CHAPTERS_INVALID"]

    expected_ids = [f"CH{number:03d}" for number in candidate_numbers]
    actual_ids = [str(row.get("chapter") or "") for row in entries if isinstance(row, dict)]
    if actual_ids != expected_ids:
        errors.append("BATCH_WORKING_MEMORY_NOT_CONTIGUOUS")

    state = project_state or {}
    boundary = state.get("migration_boundary") or {}
    preserved_through = 0
    if str(state.get("workflow_migration_version") or "") in WORKFLOW_VERSIONS:
        last = str(boundary.get("last_historical_chapter") or "")
        first = str(boundary.get("first_current_workflow_chapter") or "")
        try:
            last_number = int(last[2:]) if last.startswith("CH") else 0
            first_number = int(first[2:]) if first.startswith("CH") else 0
            if first_number == last_number + 1:
                preserved_through = last_number
        except ValueError:
            preserved_through = 0

    required_delta = (
        "facts_added", "debts_opened", "debts_resolved", "character_state_changes",
        "relationship_state_changes", "knowledge_changes", "tasks_opened", "tasks_resolved",
        "foreshadowing_opened", "foreshadowing_resolved", "promises_opened",
        "promises_resolved", "causal_links_added",
    )
    root = Path(project_root) if project_root is not None else None
    for row in entries:
        if not isinstance(row, dict):
            errors.append("BATCH_WORKING_MEMORY_ROW_INVALID")
            continue
        chapter = str(row.get("chapter") or "")
        delta = row.get("fact_delta")
        if not isinstance(delta, dict):
            errors.append(f"BATCH_WORKING_MEMORY_FACT_DELTA_MISSING:{chapter}")
            continue
        for key in required_delta:
            if key not in delta or not isinstance(delta[key], list):
                errors.append(f"BATCH_WORKING_MEMORY_FACT_DELTA_FIELD_INVALID:{chapter}:{key}")

        for field in ("draft_sha256", "review_ref", "review_sha256", "review_result", "review_origin"):
            if not row.get(field):
                errors.append(f"BATCH_WORKING_MEMORY_BINDING_FIELD_MISSING:{chapter}:{field}")
        if row.get("review_result") not in {"PASS", "PASS_WITH_OWNER_APPROVAL"}:
            errors.append(f"BATCH_WORKING_MEMORY_REVIEW_NOT_PASS:{chapter}")

        try:
            number = int(chapter[2:])
        except ValueError:
            number = 0
        expected_origin = "HISTORICAL_PRESERVED" if number and number <= preserved_through and number > base_formal_until else "WEB_CHATGPT"
        if row.get("review_origin") != expected_origin:
            errors.append(f"BATCH_WORKING_MEMORY_REVIEW_ORIGIN_INVALID:{chapter}:{expected_origin}")

        if root is None:
            continue
        draft_matches = sorted((root / draft_directory).glob(f"{chapter}_*.md"))
        if len(draft_matches) != 1:
            errors.append(f"BATCH_WORKING_MEMORY_DRAFT_BINDING_INVALID:{chapter}:{len(draft_matches)}")
            continue
        draft = draft_matches[0]
        draft_sha = hashlib.sha256(draft.read_bytes()).hexdigest()
        if row.get("draft_sha256") != draft_sha:
            errors.append(f"BATCH_WORKING_MEMORY_DRAFT_SHA_MISMATCH:{chapter}")

        review_ref = str(row.get("review_ref") or "")
        if not review_ref or Path(review_ref).is_absolute() or ".." in Path(review_ref).parts:
            errors.append(f"BATCH_WORKING_MEMORY_REVIEW_REF_INVALID:{chapter}")
            continue
        review_path = root / review_ref
        if not review_path.is_file():
            errors.append(f"BATCH_WORKING_MEMORY_REVIEW_MISSING:{chapter}")
            continue
        review_sha = hashlib.sha256(review_path.read_bytes()).hexdigest()
        if row.get("review_sha256") != review_sha:
            errors.append(f"BATCH_WORKING_MEMORY_REVIEW_SHA_MISMATCH:{chapter}")
        try:
            review = json.loads(review_path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            errors.append(f"BATCH_WORKING_MEMORY_REVIEW_INVALID_JSON:{chapter}")
            continue
        if (
            not isinstance(review, dict)
            or review.get("project_id") != project_id
            or review.get("chapter") != chapter
            or review.get("draft_sha256") != draft_sha
            or review.get("review_result") != row.get("review_result")
        ):
            errors.append(f"BATCH_WORKING_MEMORY_REVIEW_BINDING_MISMATCH:{chapter}")
            continue
        schema_version = str(review.get("schema_version") or "")
        review_delta = review.get("fact_delta")
        if schema_version == "2.2":
            if review_delta != delta:
                errors.append(f"BATCH_WORKING_MEMORY_FACT_DELTA_REVIEW_MISMATCH:{chapter}")
        elif schema_version == "2.1" and expected_origin == "HISTORICAL_PRESERVED":
            legacy_keys = (
                "facts_added", "debts_opened", "debts_resolved",
                "character_state_changes", "relationship_state_changes",
            )
            if not isinstance(review_delta, dict) or any(review_delta.get(key) != delta.get(key) for key in legacy_keys):
                errors.append(f"BATCH_WORKING_MEMORY_LEGACY_FACT_DELTA_MISMATCH:{chapter}")
        else:
            errors.append(f"BATCH_WORKING_MEMORY_REVIEW_SCHEMA_INVALID:{chapter}:{schema_version}")

    return list(dict.fromkeys(errors))
