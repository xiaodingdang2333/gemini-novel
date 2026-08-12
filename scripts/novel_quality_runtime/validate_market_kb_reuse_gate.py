from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

from market_kb_retrieval_common import knowledge_inventory

ROOT = Path(__file__).resolve().parents[2]
GATE_REF = "workflow/current/MARKET_KB_RETRIEVAL_AND_REUSE_GATE.json"
RETRIEVAL_REF = "工程元数据/KB_RETRIEVAL_RECEIPT.json"
REUSE_REF = "工程元数据/KB_REUSE_OR_GAP_DECISION.json"
CONSUMPTION_REF = "工程元数据/KB_CONSUMPTION_RECEIPT.json"

PHASE_RANK = {
    "P1_PROJECT_BRIEF": 1, "PROJECT_BRIEF": 1, "P2_RESEARCH": 2, "RESEARCH": 2,
    "P3_BOOK_DIRECTION": 3, "BOOK_DIRECTION": 3, "P4_MASTER_PLAN": 4, "MASTER_PLAN": 4,
    "P5_STORY_STAGE": 5, "STORY_STAGE": 5, "P6_PUBLICATION_PACKAGE": 6, "PUBLICATION_PACKAGE": 6,
    "P6_CHAPTER_PRODUCTION": 7, "P7_CHAPTER_PRODUCTION": 7, "CURRENT_VOLUME_READY": 7,
    "CHAPTER_PRODUCTION": 7, "READY_TO_WRITE": 7, "PUBLICATION_READY": 7,
    "P8_ROLLING_DETAIL": 8, "P9_UPLOAD_AND_FINISH": 9,
}


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_time(value: object) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else None


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def require(project: Path, ref: str, code: str) -> dict:
    path = project / ref
    if not path.is_file():
        fail(code, {"project": project.as_posix(), "ref": ref})
    return read_json(path)


def registry_rows(payload: dict) -> list[dict]:
    samples = payload.get("samples") or {}
    if isinstance(samples, dict):
        return [row for row in samples.values() if isinstance(row, dict)]
    if isinstance(samples, list):
        return [row for row in samples if isinstance(row, dict)]
    return []


def registered_title_author_pairs(root: Path, registry_refs: list[str]) -> set[tuple[str, str]]:
    pairs: set[tuple[str, str]] = set()
    for ref in registry_refs:
        path = root / ref
        if not path.is_file():
            fail("KB_SAMPLE_REGISTRY_MISSING", ref)
        for row in registry_rows(read_json(path)):
            title = str(row.get("title") or "").strip().casefold()
            author = str(row.get("author") or "").strip().casefold()
            if title and author:
                pairs.add((title, author))
    return pairs


def validate_project(root: Path, project: Path, gate: dict, inventory: dict) -> dict:
    static = read_json(project / "00_PROJECT.json")
    state = read_json(project / "工程元数据/PROJECT_STATE.json")
    phase = str(state.get("phase") or "")
    rank = PHASE_RANK.get(phase, 0)
    if rank < 3:
        return {"project": project.name, "result": "NOT_YET_REQUIRED", "phase": phase}

    brief = read_json(project / "工程元数据/PROJECT_BRIEF.json")
    effective_at = parse_time(gate.get("gate_effective_at"))
    confirmed_at = parse_time(brief.get("confirmed_at"))
    explicit = static.get("market_kb_reuse_gate_required") is True
    required = explicit or (effective_at is not None and confirmed_at is not None and confirmed_at >= effective_at)
    if not required:
        return {"project": project.name, "result": "NOT_APPLICABLE", "phase": phase}

    project_id = str(state.get("project_id") or static.get("project_id") or "")
    workflow_version = str(static.get("workflow_version") or state.get("workflow_version") or "")
    control = read_json(root / "market-kb/00_KB_CONTROL.json")
    current_snapshot = str(control.get("snapshot_id") or "")
    valid_ids = set(inventory["knowledge_ids"])
    source_refs = set(inventory["source_refs"])

    retrieval = require(project, RETRIEVAL_REF, "KB_RETRIEVAL_RECEIPT_MISSING")
    if (
        retrieval.get("schema_version") != "1.0" or retrieval.get("status") != "PASS"
        or retrieval.get("project_id") != project_id or retrieval.get("workflow_version") != workflow_version
        or retrieval.get("kb_control_ref") != "market-kb/00_KB_CONTROL.json"
        or retrieval.get("kb_snapshot_id") != current_snapshot
        or retrieval.get("retrieval_algorithm") != "DETERMINISTIC_FULL_INDEX_SCAN_V1"
        or retrieval.get("index_snapshot_sha256") != inventory["index_snapshot_sha256"]
        or int(retrieval.get("indexed_source_file_count", 0) or 0) != inventory["source_file_count"]
        or int(retrieval.get("indexed_knowledge_entry_count", 0) or 0) != inventory["knowledge_entry_count"]
        or retrieval.get("full_index_traversal") is not True or retrieval.get("raw_sample_text_injected") is not False
    ):
        fail("KB_RETRIEVAL_RECEIPT_INVALID", project_id)

    query = retrieval.get("query_dimensions") or {}
    if (
        not str(query.get("target_platform") or "").strip()
        or not str(query.get("channel") or "").strip()
        or not str(query.get("genre_niche") or "").strip()
        or len(query.get("duties") or []) < 3
    ):
        fail("KB_RETRIEVAL_QUERY_DIMENSIONS_INSUFFICIENT", project_id)

    top_hits = retrieval.get("top_hits") or []
    if not top_hits:
        fail("KB_RETRIEVAL_TOP_HITS_MISSING", project_id)
    top_ids: set[str] = set()
    for hit in top_hits:
        kid = str((hit or {}).get("knowledge_id") or "")
        ref = str((hit or {}).get("source_ref") or "")
        if kid not in valid_ids or ref not in source_refs or not str((hit or {}).get("relevance_reason") or "").strip():
            fail("KB_RETRIEVAL_TOP_HIT_INVALID", {"project_id": project_id, "hit": hit})
        top_ids.add(kid)

    reuse = require(project, REUSE_REF, "KB_REUSE_OR_GAP_DECISION_MISSING")
    if (
        reuse.get("schema_version") != "1.0" or reuse.get("status") != "PASS"
        or reuse.get("project_id") != project_id or reuse.get("workflow_version") != workflow_version
        or reuse.get("retrieval_receipt_ref") != RETRIEVAL_REF
        or reuse.get("kb_snapshot_id") != current_snapshot
        or reuse.get("all_required_duties_decided") is not True
        or len(reuse.get("duties") or []) < 3
    ):
        fail("KB_REUSE_OR_GAP_DECISION_INVALID", project_id)

    for duty in reuse.get("duties") or []:
        decision = str((duty or {}).get("decision") or "")
        selected = set((duty or {}).get("selected_knowledge_ids") or [])
        if decision not in {"REUSE_EXISTING", "PARTIAL_GAP_INCREMENTAL", "NEW_SAMPLE_REQUIRED"}:
            fail("KB_REUSE_DUTY_DECISION_INVALID", duty)
        if not selected.issubset(valid_ids):
            fail("KB_REUSE_DUTY_UNKNOWN_KNOWLEDGE_ID", {"duty": duty.get("duty_id"), "unknown": sorted(selected - valid_ids)})
        if decision == "REUSE_EXISTING" and not selected:
            fail("KB_REUSE_EXISTING_WITHOUT_KNOWLEDGE", duty.get("duty_id"))
        if decision != "REUSE_EXISTING" and not str((duty or {}).get("gap_description") or "").strip():
            fail("KB_REUSE_GAP_DESCRIPTION_MISSING", duty.get("duty_id"))

    expected_registry_refs = gate.get("sample_registry_refs") or ["market-kb/01_SAMPLE_REGISTRY.json"]
    duplicate = reuse.get("duplicate_full_teardown_check") or {}
    actual_registry_refs = duplicate.get("registry_refs") or []
    if (
        duplicate.get("status") != "PASS"
        or set(actual_registry_refs) != set(expected_registry_refs)
        or len(actual_registry_refs) != len(expected_registry_refs)
        or duplicate.get("all_registered_samples_checked") is not True
    ):
        fail("KB_DUPLICATE_TEARDOWN_CHECK_INVALID", {"project_id": project_id, "expected_registry_refs": expected_registry_refs})

    existing_pairs = registered_title_author_pairs(root, expected_registry_refs)
    for proposal in duplicate.get("proposed_new_full_teardowns") or []:
        title = str((proposal or {}).get("title") or "").strip()
        author = str((proposal or {}).get("author") or "").strip()
        decision = str((proposal or {}).get("decision") or "")
        if decision == "BLOCK_DUPLICATE_FULL_TEARDOWN":
            fail("DUPLICATE_FULL_TEARDOWN_BLOCKED", {"title": title, "author": author})
        if (title.casefold(), author.casefold()) in existing_pairs and decision == "NEW_FULL_TEARDOWN_ALLOWED":
            fail("REGISTERED_SAMPLE_CANNOT_BE_FULL_TEARDOWN_AGAIN", {"title": title, "author": author})
        if decision not in {"NEW_FULL_TEARDOWN_ALLOWED", "SAMPLE_INCREMENTAL_UPDATE_ONLY"}:
            fail("KB_NEW_SAMPLE_DECISION_INVALID", proposal)

    consumption = require(project, CONSUMPTION_REF, "KB_CONSUMPTION_RECEIPT_MISSING")
    directions = consumption.get("direction_consumption") or []
    if (
        consumption.get("schema_version") != "1.0" or consumption.get("status") != "PASS"
        or consumption.get("project_id") != project_id or consumption.get("workflow_version") != workflow_version
        or consumption.get("retrieval_receipt_ref") != RETRIEVAL_REF or consumption.get("reuse_or_gap_ref") != REUSE_REF
        or consumption.get("kb_snapshot_id") != current_snapshot
        or consumption.get("direction_count") != len(directions) or not (2 <= len(directions) <= 3)
        or consumption.get("all_retrieval_top_hits_accounted_for") is not True
        or consumption.get("no_sample_specific_expression_or_event_chain_injected") is not True
    ):
        fail("KB_CONSUMPTION_RECEIPT_INVALID", project_id)

    consumed_ids: set[str] = set()
    direction_ids: set[str] = set()
    for direction in directions:
        did = str((direction or {}).get("direction_id") or "")
        if not did or did in direction_ids:
            fail("KB_CONSUMPTION_DIRECTION_ID_INVALID", did)
        direction_ids.add(did)
        consumed = (direction or {}).get("consumed") or []
        if not consumed:
            fail("KB_CONSUMPTION_DIRECTION_EMPTY", did)
        for row in consumed:
            kid = str((row or {}).get("knowledge_id") or "")
            if kid not in valid_ids or (row or {}).get("source_expression_inherited") is not False:
                fail("KB_CONSUMPTION_ENTRY_INVALID", {"direction": did, "entry": row})
            if not str((row or {}).get("use_for") or "").strip() or not str((row or {}).get("functional_transformation") or "").strip():
                fail("KB_CONSUMPTION_TRANSFORMATION_MISSING", {"direction": did, "knowledge_id": kid})
            consumed_ids.add(kid)

    if len(consumed_ids) < 3 or int(consumption.get("distinct_consumed_knowledge_count", 0) or 0) != len(consumed_ids):
        fail("KB_CONSUMPTION_DISTINCT_KNOWLEDGE_INSUFFICIENT", {"actual": len(consumed_ids), "recorded": consumption.get("distinct_consumed_knowledge_count")})

    rejected_ids: set[str] = set()
    for row in consumption.get("rejected_high_relevance") or []:
        kid = str((row or {}).get("knowledge_id") or "")
        if kid not in valid_ids or not str((row or {}).get("reason") or "").strip():
            fail("KB_REJECTED_HIGH_RELEVANCE_INVALID", row)
        rejected_ids.add(kid)
    if not top_ids.issubset(consumed_ids | rejected_ids):
        fail("KB_RETRIEVAL_TOP_HITS_NOT_FULLY_ACCOUNTED_FOR", sorted(top_ids - consumed_ids - rejected_ids))

    return {
        "project": project.name, "project_id": project_id, "result": "PASS", "phase": phase,
        "kb_snapshot_id": current_snapshot,
        "indexed_source_file_count": inventory["source_file_count"],
        "indexed_knowledge_entry_count": inventory["knowledge_entry_count"],
        "sample_registry_count": len(expected_registry_refs),
        "distinct_consumed_knowledge_count": len(consumed_ids),
    }


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT).resolve()
    gate = read_json(root / GATE_REF)
    inventory = knowledge_inventory(root)
    registry = read_json(root / "workflow/PROJECT_REGISTRY.json")
    results = []
    for row in registry.get("projects") or []:
        if not isinstance(row, dict):
            continue
        rel = str(row.get("project_path") or "")
        if not rel:
            continue
        project = root / rel
        if not all((project / ref).is_file() for ref in ["00_PROJECT.json", "工程元数据/PROJECT_STATE.json", "工程元数据/PROJECT_BRIEF.json"]):
            continue
        results.append(validate_project(root, project, gate, inventory))
    print(json.dumps({"result": "PASS", "gate_id": gate.get("gate_id"), "inventory": inventory, "projects": results}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
