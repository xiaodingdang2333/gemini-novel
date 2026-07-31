from __future__ import annotations

import json
import sys
from pathlib import Path

from workflow_common import active_project_record, compatible_project_workflow_versions, load_version, project_is_created_under_current, project_workflow_version, read_json

PHASE_RANK = {
    "P1_PROJECT_BRIEF": 1, "PROJECT_BRIEF": 1, "P2_RESEARCH": 2, "RESEARCH": 2,
    "P3_BOOK_DIRECTION": 3, "BOOK_DIRECTION": 3, "P4_MASTER_PLAN": 4, "MASTER_PLAN": 4,
    "P5_STORY_STAGE": 5, "STORY_STAGE": 5, "P6_PUBLICATION_PACKAGE": 6, "PUBLICATION_PACKAGE": 6,
    "P6_CHAPTER_PRODUCTION": 7, "P7_CHAPTER_PRODUCTION": 7, "CURRENT_VOLUME_READY": 7,
    "CHAPTER_PRODUCTION": 7, "READY_TO_WRITE": 7, "PUBLICATION_READY": 7,
    "P8_ROLLING_DETAIL": 8, "P9_UPLOAD_AND_FINISH": 9,
}

def fail(code: str, detail: object = None) -> None:
    payload = {"result":"BLOCKED","code":code}
    if detail is not None: payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2)); raise SystemExit(1)

def require_file(project: Path, ref: str, code: str) -> dict:
    path = project / ref
    if not path.is_file(): fail(code, ref)
    return read_json(path) if path.suffix == ".json" else {}

def missing(value: object) -> bool:
    return value is None or value == "" or value == [] or value == {}

def validate_research_coverage(project: Path, project_id: str, project_version: str, project_ruleset_id: str, risk: dict) -> dict:
    coverage = require_file(project, "工程元数据/RESEARCH_COVERAGE.json", "RESEARCH_COVERAGE_MISSING")
    selected = risk.get("selected_level")
    if coverage.get("project_id") != project_id or coverage.get("workflow_version") != project_version or coverage.get("selected_level") != selected or coverage.get("status") != "PASS": fail("RESEARCH_COVERAGE_ID_VERSION_LEVEL_OR_STATUS_INVALID")
    if coverage.get("risk_receipt_ref") != "工程元数据/RESEARCH_RISK_RECEIPT.json": fail("RESEARCH_COVERAGE_RISK_REF_INVALID")
    collision_ref = str(coverage.get("structural_collision_matrix_ref") or "")
    if not collision_ref or not (project / collision_ref).is_file(): fail("STRUCTURAL_COLLISION_MATRIX_REF_MISSING", collision_ref)
    directions = coverage.get("directions")
    if not isinstance(directions, list) or not directions: fail("RESEARCH_COVERAGE_DIRECTIONS_MISSING")
    seen_ids, seen_keys, counts = set(), set(), {}; total = 0
    for direction in directions:
        direction_id = str((direction or {}).get("direction_id") or "")
        if not direction_id or direction_id in seen_ids: fail("RESEARCH_DIRECTION_ID_MISSING_OR_DUPLICATE", direction_id)
        seen_ids.add(direction_id); packs = (direction or {}).get("effective_material_packs")
        if not isinstance(packs, list): fail("RESEARCH_MATERIAL_PACKS_INVALID", direction_id)
        count = 0
        for pack in packs:
            if not isinstance(pack, dict) or pack.get("status") != "EFFECTIVE": fail("RESEARCH_MATERIAL_PACK_NOT_EFFECTIVE", direction_id)
            for field in ["material_id","material_ref","teardown_ref","legal_access_basis","coverage_scope","dedup_key"]:
                if missing(pack.get(field)): fail("RESEARCH_MATERIAL_FIELD_MISSING", {"direction":direction_id,"field":field})
            key = str(pack["dedup_key"]).casefold().strip()
            if key in seen_keys: fail("RESEARCH_MATERIAL_DUPLICATED_ACROSS_DIRECTIONS", key)
            seen_keys.add(key)
            for field in ["material_ref","teardown_ref"]:
                if not (project / str(pack[field])).is_file(): fail("RESEARCH_MATERIAL_OR_TEARDOWN_REF_MISSING", {"direction":direction_id,"field":field,"ref":pack[field]})
            count += 1
        counts[direction_id] = count; total += count
    if selected == "LIGHT" and total < 2: fail("LIGHT_RESEARCH_COVERAGE_INSUFFICIENT", total)
    if selected == "STANDARD" and any(v < 3 for v in counts.values()): fail("STANDARD_RESEARCH_DIRECTION_COVERAGE_INSUFFICIENT", counts)
    if selected == "ENHANCED":
        if any(v < 5 for v in counts.values()): fail("ENHANCED_RESEARCH_DIRECTION_COVERAGE_INSUFFICIENT", counts)
        receipt_ref = str(coverage.get("sample_selection_5n_receipt_ref") or "")
        receipt = require_file(project, receipt_ref, "ENHANCED_RESEARCH_5N_RECEIPT_MISSING")
        if receipt.get("status") != "PASS" or receipt.get("workflow_version") != project_version or receipt.get("ruleset_id") != project_ruleset_id: fail("ENHANCED_RESEARCH_5N_RECEIPT_INVALID")
    return {"selected_level":selected,"direction_counts":counts,"total_effective_materials":total}

def validate_creative_core(project: Path, project_id: str) -> None:
    core = require_file(project, "工程元数据/CREATIVE_CORE.json", "CREATIVE_CORE_MISSING")
    required = ["reader_promise","story_engine","unique_relationship_pressure","irreversible_cost","distinct_win_condition"]
    replaceability = core.get("replaceability_test")
    if core.get("schema_version") != "1.0" or core.get("project_id") != project_id or core.get("status") != "HUMAN_CONFIRMED_LOCKED" or any(not str(core.get(k) or "").strip() for k in required) or not isinstance(replaceability, dict) or replaceability.get("result") != "PASS": fail("CREATIVE_CORE_INVALID")

def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    version = load_version(root); workflow_version = version["canonical_workflow_version"]
    compatible = compatible_project_workflow_versions(version)
    current_ruleset_id = read_json(root / version["effective_ruleset_manifest"])["ruleset_id"]
    _, _, active = active_project_record(root); project = root / active["project_path"]
    state = read_json(root / active["project_state_ref"]); static = read_json(project / "00_PROJECT.json")
    project_id = state.get("project_id"); project_version = project_workflow_version(static=static, state=state)
    if project_version not in compatible: fail("PROJECT_WORKFLOW_VERSION_INCOMPATIBLE", project_version)
    created_current = project_is_created_under_current(version=version, static=static)
    project_ruleset_id = state.get("ruleset_id") or current_ruleset_id
    formal_until = int(state.get("formal_until",0) or 0); migration = state.get("migration_boundary")
    phase = str(state.get("phase") or ""); rank = PHASE_RANK.get(phase)
    if rank is None: fail("UNKNOWN_PROJECT_PHASE", phase)
    status = require_file(project, "状态卡/PROJECT_STATUS_CARD.json", "PLAIN_STATUS_CARD_MISSING")
    if status.get("project_id") != project_id or status.get("workflow_version") not in compatible: fail("PLAIN_STATUS_CARD_INVALID")
    if migration:
        ref = state.get("workflow_migration_ref"); receipt = require_file(project, str(ref or ""), "LEGACY_MIGRATION_RECEIPT_MISSING")
        if receipt.get("project_id") != project_id or receipt.get("to_workflow") != project_version or receipt.get("story_change") is not False or receipt.get("migration_boundary") != migration: fail("LEGACY_MIGRATION_RECEIPT_MISMATCH")
        mode = "COMPATIBLE_MIGRATED_EXISTING_PROJECT"; rank = max(rank,7)
    else:
        if formal_until > 0 and not state.get("current_origin_receipt_ref"): fail("FORMAL_CURRENT_PROJECT_ORIGIN_RECEIPT_MISSING")
        mode = "NEW_OR_CURRENT_PROJECT_PHASE_GATES"
    if rank >= 2 and not migration:
        brief = require_file(project, "工程元数据/PROJECT_BRIEF.json", "PROJECT_BRIEF_MISSING")
        if brief.get("project_id") != project_id or brief.get("workflow_version") != project_version or brief.get("human_confirmed") is not True: fail("PROJECT_BRIEF_INVALID")
        for key in ["genre","target_platform","minimum_word_count","main_line","romance_level","forbidden_elements","success_definition","confirmed_at"]:
            if missing(brief.get(key)): fail("PROJECT_BRIEF_FIELD_MISSING", key)
    research = None
    if rank >= 3 and not migration:
        risk = require_file(project, "工程元数据/RESEARCH_RISK_RECEIPT.json", "RESEARCH_RISK_RECEIPT_MISSING")
        if risk.get("project_id") != project_id or risk.get("workflow_version") != project_version or risk.get("selected_level") not in {"LIGHT","STANDARD","ENHANCED"}: fail("RESEARCH_RISK_RECEIPT_INVALID")
        research = validate_research_coverage(project, project_id, project_version, project_ruleset_id, risk)
        require_file(project, "工程元数据/RESEARCH_REPORT.md", "RESEARCH_REPORT_MISSING"); require_file(project, "工程元数据/BOOK_DIRECTION_OPTIONS.md", "BOOK_DIRECTION_OPTIONS_MISSING")
    if rank >= 4 and not migration:
        decision = require_file(project, "audits/BOOK_DIRECTION_DECISION.json", "BOOK_DIRECTION_DECISION_MISSING"); ids = decision.get("option_ids") or []
        if decision.get("project_id") != project_id or decision.get("workflow_version") != project_version or decision.get("human_confirmed") is not True or not (2 <= int(decision.get("option_count",0)) <= 3) or len(ids) != int(decision.get("option_count",0)) or decision.get("selected_option_id") not in ids: fail("BOOK_DIRECTION_DECISION_INVALID")
        if created_current: validate_creative_core(project, project_id)
    stage = None
    if rank >= 5:
        lock = require_file(project, "工程元数据/MASTER_PLAN_LOCK.json", "MASTER_PLAN_LOCK_MISSING")
        if lock.get("status") != "HUMAN_CONFIRMED_LOCKED" or lock.get("project_id") != project_id: fail("MASTER_PLAN_NOT_HUMAN_CONFIRMED")
        require_file(project, "L1_卷层/CURRENT_VOLUME.json", "CURRENT_VOLUME_POINTER_MISSING")
    if rank >= 6:
        ref = state.get("current_story_stage_ref"); stage = require_file(project, str(ref or ""), "CURRENT_STORY_STAGE_MISSING")
        if stage.get("status") != "STORY_STAGE_LOCKED" or any(k not in stage for k in ["step_1_goal","step_2_obstacles","step_3_effort","step_4_payoff","step_5_surprise","step_6_reversal","step_7_ending"]): fail("CURRENT_STORY_STAGE_INVALID")
    if rank >= 7:
        if migration:
            if not (project / "工程元数据/PUBLICATION_PROFILE.json").is_file(): fail("MIGRATED_PROJECT_PUBLICATION_PROFILE_MISSING")
        else:
            publication = require_file(project, "工程元数据/PUBLICATION_PACKAGE.json", "PUBLICATION_PACKAGE_MISSING")
            if publication.get("project_id") != project_id or publication.get("workflow_version") != project_version or publication.get("human_confirmed") is not True: fail("PUBLICATION_PACKAGE_NOT_HUMAN_CONFIRMED")
    print(json.dumps({"result":"PASS","workflow_version":workflow_version,"project_workflow_version":project_version,"project_id":project_id,"mode":mode,"phase":phase,"phase_rank":rank,"formal_until":formal_until,"research":research,"current_story_stage":stage.get("stage_id") if stage else None,"new_project_3_1_artifacts_required":created_current}, ensure_ascii=False, indent=2))

if __name__ == "__main__": main()
