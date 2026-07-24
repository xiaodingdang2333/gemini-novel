from __future__ import annotations

import json
import sys
from pathlib import Path

from workflow_common import active_project_record, load_version, read_json

PHASE_RANK = {
    "P1_PROJECT_BRIEF": 1, "PROJECT_BRIEF": 1,
    "P2_RESEARCH": 2, "RESEARCH": 2,
    "P3_BOOK_DIRECTION": 3, "BOOK_DIRECTION": 3,
    "P4_MASTER_PLAN": 4, "MASTER_PLAN": 4,
    "P5_STORY_STAGE": 5, "STORY_STAGE": 5,
    "P6_PUBLICATION_PACKAGE": 6, "PUBLICATION_PACKAGE": 6,
    "P7_CHAPTER_PRODUCTION": 7, "CURRENT_VOLUME_READY": 7,
    "CHAPTER_PRODUCTION": 7, "READY_TO_WRITE": 7, "PUBLICATION_READY": 7,
    "P8_ROLLING_DETAIL": 8, "P9_UPLOAD_AND_FINISH": 9,
}


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def require_file(project: Path, ref: str, code: str) -> dict:
    path = project / ref
    if not path.is_file():
        fail(code, ref)
    return read_json(path) if path.suffix == ".json" else {}


def missing_value(value: object) -> bool:
    return value is None or value == "" or value == [] or value == {}


def validate_research_coverage(project: Path, project_id: str, workflow_version: str, ruleset_id: str, risk: dict) -> dict:
    coverage = require_file(project, "工程元数据/RESEARCH_COVERAGE.json", "RESEARCH_COVERAGE_MISSING")
    selected = risk.get("selected_level")
    if coverage.get("project_id") != project_id or coverage.get("workflow_version") != workflow_version or coverage.get("selected_level") != selected or coverage.get("status") != "PASS":
        fail("RESEARCH_COVERAGE_ID_VERSION_LEVEL_OR_STATUS_INVALID")
    if coverage.get("risk_receipt_ref") != "工程元数据/RESEARCH_RISK_RECEIPT.json":
        fail("RESEARCH_COVERAGE_RISK_REF_INVALID")
    collision_ref = str(coverage.get("structural_collision_matrix_ref") or "")
    if not collision_ref or not (project / collision_ref).is_file():
        fail("STRUCTURAL_COLLISION_MATRIX_REF_MISSING", collision_ref)

    directions = coverage.get("directions")
    if not isinstance(directions, list) or not directions:
        fail("RESEARCH_COVERAGE_DIRECTIONS_MISSING")
    seen_direction_ids = set()
    seen_dedup_keys = set()
    counts = {}
    total = 0
    for direction in directions:
        direction_id = str((direction or {}).get("direction_id") or "")
        if not direction_id or direction_id in seen_direction_ids:
            fail("RESEARCH_DIRECTION_ID_MISSING_OR_DUPLICATE", direction_id)
        seen_direction_ids.add(direction_id)
        packs = (direction or {}).get("effective_material_packs")
        if not isinstance(packs, list):
            fail("RESEARCH_MATERIAL_PACKS_INVALID", direction_id)
        effective_count = 0
        for pack in packs:
            if not isinstance(pack, dict) or pack.get("status") != "EFFECTIVE":
                fail("RESEARCH_MATERIAL_PACK_NOT_EFFECTIVE", direction_id)
            for field in ["material_id","material_ref","teardown_ref","legal_access_basis","coverage_scope","dedup_key"]:
                if missing_value(pack.get(field)):
                    fail("RESEARCH_MATERIAL_FIELD_MISSING", {"direction": direction_id, "field": field})
            dedup_key = str(pack["dedup_key"]).casefold().strip()
            if dedup_key in seen_dedup_keys:
                fail("RESEARCH_MATERIAL_DUPLICATED_ACROSS_DIRECTIONS", dedup_key)
            seen_dedup_keys.add(dedup_key)
            for field in ["material_ref", "teardown_ref"]:
                if not (project / str(pack[field])).is_file():
                    fail("RESEARCH_MATERIAL_OR_TEARDOWN_REF_MISSING", {"direction": direction_id, "field": field, "ref": pack[field]})
            effective_count += 1
        counts[direction_id] = effective_count
        total += effective_count

    if selected == "LIGHT" and total < 2:
        fail("LIGHT_RESEARCH_COVERAGE_INSUFFICIENT", {"required_total": 2, "actual_total": total})
    if selected == "STANDARD":
        short = {key: count for key, count in counts.items() if count < 3}
        if short:
            fail("STANDARD_RESEARCH_DIRECTION_COVERAGE_INSUFFICIENT", short)
    if selected == "ENHANCED":
        short = {key: count for key, count in counts.items() if count < 5}
        if short:
            fail("ENHANCED_RESEARCH_DIRECTION_COVERAGE_INSUFFICIENT", short)
        receipt_ref = str(coverage.get("sample_selection_5n_receipt_ref") or "")
        receipt = require_file(project, receipt_ref, "ENHANCED_RESEARCH_5N_RECEIPT_MISSING")
        if receipt.get("status") != "PASS" or receipt.get("workflow_version") != workflow_version or receipt.get("ruleset_id") != ruleset_id:
            fail("ENHANCED_RESEARCH_5N_RECEIPT_INVALID")
    elif coverage.get("sample_selection_5n_receipt_ref"):
        fail("NON_ENHANCED_RESEARCH_SHOULD_NOT_REQUIRE_5N_RECEIPT")

    return {"selected_level": selected, "direction_counts": counts, "total_effective_materials": total}


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    version = load_version(root)
    workflow_version = version["canonical_workflow_version"]
    ruleset_id = read_json(root / version["effective_ruleset_manifest"])["ruleset_id"]
    _, _, active = active_project_record(root)
    project = root / active["project_path"]
    state = read_json(root / active["project_state_ref"])
    project_id = state.get("project_id")
    formal_until = int(state.get("formal_until", 0) or 0)
    migration = state.get("migration_boundary")
    phase = str(state.get("phase") or "")
    rank = PHASE_RANK.get(phase)
    if rank is None:
        fail("UNKNOWN_PROJECT_PHASE", phase)

    status = require_file(project, "状态卡/PROJECT_STATUS_CARD.json", "PLAIN_STATUS_CARD_MISSING")
    if status.get("project_id") != project_id or status.get("workflow_version") != workflow_version:
        fail("PLAIN_STATUS_CARD_INVALID")

    if migration:
        receipt_ref = state.get("workflow_migration_ref")
        receipt = require_file(project, str(receipt_ref or ""), "LEGACY_MIGRATION_RECEIPT_MISSING")
        if receipt.get("project_id") != project_id or receipt.get("to_workflow") != workflow_version:
            fail("LEGACY_MIGRATION_RECEIPT_MISMATCH")
        if receipt.get("story_change") is not False:
            fail("LEGACY_MIGRATION_SILENT_STORY_CHANGE")
        if receipt.get("migration_boundary") != migration:
            fail("LEGACY_MIGRATION_BOUNDARY_RECEIPT_MISMATCH")
        mode = "MIGRATED_EXISTING_PROJECT"
        rank = max(rank, 7)
    else:
        if formal_until > 0 and not state.get("current_origin_receipt_ref"):
            fail("FORMAL_CURRENT_PROJECT_ORIGIN_RECEIPT_MISSING")
        mode = "NEW_PROJECT_PHASE_GATES"

    if rank >= 2 and not migration:
        brief = require_file(project, "工程元数据/PROJECT_BRIEF.json", "PROJECT_BRIEF_MISSING")
        if brief.get("project_id") != project_id or brief.get("workflow_version") != workflow_version or brief.get("human_confirmed") is not True:
            fail("PROJECT_BRIEF_INVALID")
        for key in ["genre","target_platform","minimum_word_count","main_line","romance_level","forbidden_elements","success_definition","confirmed_at"]:
            if missing_value(brief.get(key)):
                fail("PROJECT_BRIEF_FIELD_MISSING", key)

    research_result = None
    if rank >= 3 and not migration:
        risk = require_file(project, "工程元数据/RESEARCH_RISK_RECEIPT.json", "RESEARCH_RISK_RECEIPT_MISSING")
        if risk.get("project_id") != project_id or risk.get("workflow_version") != workflow_version or risk.get("selected_level") not in {"LIGHT","STANDARD","ENHANCED"}:
            fail("RESEARCH_RISK_RECEIPT_INVALID")
        research_result = validate_research_coverage(project, project_id, workflow_version, ruleset_id, risk)
        for ref, code in [
            ("工程元数据/RESEARCH_REPORT.md", "RESEARCH_REPORT_MISSING"),
            ("工程元数据/BOOK_DIRECTION_OPTIONS.md", "BOOK_DIRECTION_OPTIONS_MISSING"),
        ]:
            require_file(project, ref, code)

    if rank >= 4 and not migration:
        decision = require_file(project, "audits/BOOK_DIRECTION_DECISION.json", "BOOK_DIRECTION_DECISION_MISSING")
        option_ids = decision.get("option_ids") or []
        if decision.get("project_id") != project_id or decision.get("workflow_version") != workflow_version or decision.get("human_confirmed") is not True:
            fail("BOOK_DIRECTION_DECISION_INVALID")
        if not (2 <= int(decision.get("option_count", 0)) <= 3) or len(option_ids) != int(decision.get("option_count", 0)) or decision.get("selected_option_id") not in option_ids:
            fail("BOOK_DIRECTION_OPTION_COUNT_OR_SELECTION_INVALID")

    stage = None
    if rank >= 5:
        lock = require_file(project, "工程元数据/MASTER_PLAN_LOCK.json", "MASTER_PLAN_LOCK_MISSING")
        if lock.get("status") != "HUMAN_CONFIRMED_LOCKED" or lock.get("project_id") != project_id:
            fail("MASTER_PLAN_NOT_HUMAN_CONFIRMED")
        require_file(project, "L1_卷层/CURRENT_VOLUME.json", "CURRENT_VOLUME_POINTER_MISSING")

    if rank >= 6:
        stage_ref = state.get("current_story_stage_ref")
        stage = require_file(project, str(stage_ref or ""), "CURRENT_STORY_STAGE_MISSING")
        if stage.get("status") != "STORY_STAGE_LOCKED":
            fail("CURRENT_STORY_STAGE_NOT_LOCKED")
        seven = ["step_1_goal","step_2_obstacles","step_3_effort","step_4_payoff","step_5_surprise","step_6_reversal","step_7_ending"]
        if any(key not in stage for key in seven):
            fail("CURRENT_STORY_STAGE_SEVEN_GROUPS_MISSING")

    if rank >= 7:
        if migration:
            publication_profile = project / "工程元数据/PUBLICATION_PROFILE.json"
            if not publication_profile.is_file():
                fail("MIGRATED_PROJECT_PUBLICATION_PROFILE_MISSING")
        else:
            publication = require_file(project, "工程元数据/PUBLICATION_PACKAGE.json", "PUBLICATION_PACKAGE_MISSING")
            if publication.get("project_id") != project_id or publication.get("workflow_version") != workflow_version or publication.get("human_confirmed") is not True:
                fail("PUBLICATION_PACKAGE_NOT_HUMAN_CONFIRMED")
            if publication.get("master_plan_lock_ref") != "工程元数据/MASTER_PLAN_LOCK.json":
                fail("PUBLICATION_PACKAGE_MASTER_PLAN_REF_INVALID")

    print(json.dumps({
        "result": "PASS",
        "workflow_version": workflow_version,
        "project_id": project_id,
        "mode": mode,
        "phase": phase,
        "phase_rank": rank,
        "formal_until": formal_until,
        "research": research_result,
        "current_story_stage": stage.get("stage_id") if stage else None,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
