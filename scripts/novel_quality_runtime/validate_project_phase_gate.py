from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

from validate_character_name_gate import validate_character_name_gate
from reader_experience import validate_stage_reader_experience_file
from first_100k_story_engine import load_and_validate as validate_first_100k_story_engine

from workflow_common import (
    active_project_record,
    compatible_project_workflow_versions,
    load_current,
    load_registry,
    load_version,
    project_is_created_under_current,
    project_workflow_version,
    read_json,
)

PHASE_RANK = {
    "P1_PROJECT_BRIEF": 1, "PROJECT_BRIEF": 1,
    "P2_RESEARCH": 2, "RESEARCH": 2,
    "P3_BOOK_DIRECTION": 3, "BOOK_DIRECTION": 3,
    "P4_MASTER_PLAN": 4, "MASTER_PLAN": 4,
    "P5_STORY_STAGE": 5, "STORY_STAGE": 5, "P6_PUBLICATION_PACKAGE": 6, "PUBLICATION_PACKAGE": 6,
    "P6_CHAPTER_PRODUCTION": 7, "P7_CHAPTER_PRODUCTION": 7, "CURRENT_VOLUME_READY": 7,
    "CHAPTER_PRODUCTION": 7, "READY_TO_WRITE": 7, "PUBLICATION_READY": 7,
    "P8_ROLLING_DETAIL": 8, "P9_UPLOAD_AND_FINISH": 9,
}

PROJECT_BOOTSTRAP_GATE_EFFECTIVE_AT = datetime.fromisoformat("2026-08-12T18:51:00+08:00")
BLANK_SLATE_P1_GATE_EFFECTIVE_AT = datetime.fromisoformat("2026-08-16T12:36:00+08:00")
PROJECT_BOOTSTRAP_RECEIPT_REF = "工程元数据/PROJECT_BOOTSTRAP_RECEIPT.json"
MARKET_KB_COVERAGE_GATE_REF = "workflow/current/MARKET_KB_COVERAGE_GATE.json"
SAMPLE_COVERAGE_CHECK_REF = "工程元数据/SAMPLE_COVERAGE_CHECK.json"
MARKET_KB_INCREMENTAL_RECEIPT_REF = "工程元数据/MARKET_KB_INCREMENTAL_RECEIPT.json"
UNDECIDED = "UNDECIDED"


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


def missing(value: object) -> bool:
    return value is None or value == "" or value == [] or value == {}


def is_undecided(value: object) -> bool:
    return str(value or "").strip().upper() == UNDECIDED


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_confirmation_time(value: object) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed


def resolve_project_record(root: Path, explicit_project_path: str | None) -> tuple[dict, dict, dict]:
    if not explicit_project_path:
        return active_project_record(root)
    current = load_current(root)
    registry = load_registry(root, current)
    wanted = Path(explicit_project_path).as_posix().strip("/")
    matches = [
        row for row in registry.get("projects", [])
        if Path(str(row.get("project_path") or "")).as_posix().strip("/") == wanted
    ]
    if len(matches) != 1:
        fail("PROJECT_BOOTSTRAP_REGISTRY_COUNT_INVALID", {"project_path": wanted, "count": len(matches)})
    return current, registry, matches[0]


def validate_project_bootstrap(
    *,
    root: Path,
    project: Path,
    registry_record: dict,
    project_id: str,
    project_version: str,
    brief: dict,
    state: dict,
    static: dict,
) -> bool:
    confirmed_at = parse_confirmation_time(brief.get("confirmed_at"))
    if confirmed_at is None or confirmed_at < PROJECT_BOOTSTRAP_GATE_EFFECTIVE_AT:
        return False

    receipt = require_file(project, PROJECT_BOOTSTRAP_RECEIPT_REF, "PROJECT_BOOTSTRAP_RECEIPT_MISSING")
    project_path = Path(str(registry_record.get("project_path") or "")).as_posix().strip("/")
    expected = {
        "schema_version": "1.0",
        "workflow_version": project_version,
        "project_id": project_id,
        "project_path": project_path,
        "status": "PASS",
        "registered": True,
        "registry_ref": "workflow/PROJECT_REGISTRY.json",
        "static_project_ref": "00_PROJECT.json",
        "project_state_ref": "工程元数据/PROJECT_STATE.json",
        "project_brief_ref": "工程元数据/PROJECT_BRIEF.json",
        "status_card_ref": "状态卡/PROJECT_STATUS_CARD.json",
        "project_requirements_dir": "项目级要求",
        "human_confirmation_at": str(brief.get("confirmed_at")),
    }
    mismatches = {
        key: {"expected": value, "actual": receipt.get(key)}
        for key, value in expected.items()
        if receipt.get(key) != value
    }
    if mismatches:
        fail("PROJECT_BOOTSTRAP_RECEIPT_MISMATCH", mismatches)

    materialized_at = parse_confirmation_time(receipt.get("materialized_at"))
    if materialized_at is None or materialized_at < confirmed_at:
        fail("PROJECT_BOOTSTRAP_MATERIALIZED_AT_INVALID", receipt.get("materialized_at"))

    if confirmed_at >= BLANK_SLATE_P1_GATE_EFFECTIVE_AT:
        brief_path = project / "工程元数据/PROJECT_BRIEF.json"
        if not brief_path.is_file():
            fail("PROJECT_BOOTSTRAP_REQUIRED_FILE_MISSING", "工程元数据/PROJECT_BRIEF.json")
        actual_brief_sha = sha256_file(brief_path)
        if receipt.get("project_brief_sha256") != actual_brief_sha:
            fail(
                "PROJECT_BOOTSTRAP_BRIEF_SHA_MISMATCH",
                {"expected": receipt.get("project_brief_sha256"), "actual": actual_brief_sha},
            )

    if static.get("project_id") != project_id:
        fail("PROJECT_BOOTSTRAP_STATIC_PROJECT_ID_MISMATCH", static.get("project_id"))
    if state.get("project_id") != project_id:
        fail("PROJECT_BOOTSTRAP_STATE_PROJECT_ID_MISMATCH", state.get("project_id"))
    expected_state_ref = f"{project_path}/工程元数据/PROJECT_STATE.json"
    if registry_record.get("project_state_ref") != expected_state_ref:
        fail(
            "PROJECT_BOOTSTRAP_REGISTRY_STATE_REF_MISMATCH",
            {"expected": expected_state_ref, "actual": registry_record.get("project_state_ref")},
        )
    if registry_record.get("project_status") not in {
        "PROVISIONAL_RESEARCH", "ACTIVE_PLANNING", "ACTIVE_PRODUCTION", "INACTIVE_ARCHIVED_IN_MAIN"
    }:
        fail("PROJECT_BOOTSTRAP_REGISTRY_STATUS_INVALID", registry_record.get("project_status"))

    required_files = [
        "00_PROJECT.json",
        "工程元数据/PROJECT_STATE.json",
        "工程元数据/PROJECT_BRIEF.json",
        "状态卡/PROJECT_STATUS_CARD.json",
        PROJECT_BOOTSTRAP_RECEIPT_REF,
    ]
    missing_files = [ref for ref in required_files if not (project / ref).is_file()]
    if missing_files:
        fail("PROJECT_BOOTSTRAP_REQUIRED_FILE_MISSING", missing_files)
    if not (project / "项目级要求").is_dir():
        fail("PROJECT_BOOTSTRAP_REQUIREMENTS_DIRECTORY_MISSING", "项目级要求")
    return True


def validate_market_kb_coverage(
    *,
    root: Path,
    project: Path,
    project_id: str,
    project_version: str,
    brief: dict,
    static: dict,
) -> dict:
    gate = read_json(root / MARKET_KB_COVERAGE_GATE_REF)
    effective_at = parse_confirmation_time(gate.get("gate_effective_at"))
    confirmed_at = parse_confirmation_time(brief.get("confirmed_at"))
    explicit_opt_in = static.get("market_kb_coverage_gate_required") is True
    required = explicit_opt_in or (
        confirmed_at is not None and effective_at is not None and confirmed_at >= effective_at
    )
    if not required:
        return {"required": False, "result": "NOT_APPLICABLE"}

    check = require_file(project, SAMPLE_COVERAGE_CHECK_REF, "SAMPLE_COVERAGE_CHECK_MISSING")
    if (
        check.get("schema_version") != "1.1"
        or check.get("project_id") != project_id
        or check.get("workflow_version") != project_version
        or check.get("decision") not in {"NO_INCREMENTAL_SAMPLE_REQUIRED", "INCREMENTAL_SAMPLE_REQUIRED"}
        or check.get("kb_control_ref") != "market-kb/00_KB_CONTROL.json"
        or check.get("foundation_manifest_ref") != "market-kb/12_KB_MANIFEST.json"
        or check.get("coverage_matrix_ref") != "market-kb/02_GENRE_COVERAGE_MATRIX.json"
        or missing(check.get("target_coverage_key"))
        or missing(check.get("evidence_refs"))
    ):
        fail("SAMPLE_COVERAGE_CHECK_INVALID")

    for ref in check.get("evidence_refs", []):
        rel = Path(str(ref))
        if not (root / rel).exists() and not (project / rel).exists():
            fail("SAMPLE_COVERAGE_EVIDENCE_REF_MISSING", str(ref))

    control = read_json(root / str(check["kb_control_ref"]))
    foundation_manifest = read_json(root / str(check["foundation_manifest_ref"]))
    matrix = read_json(root / str(check["coverage_matrix_ref"]))
    coverage_rows = matrix.get("coverage_by_platform_channel_role") or {}
    key = str(check["target_coverage_key"])
    decision = check.get("decision")

    if missing(control.get("snapshot_id")) or missing(control.get("sample_count")):
        fail("MARKET_KB_CONTROL_INVALID")
    if missing(foundation_manifest.get("snapshot_id")):
        fail("MARKET_KB_FOUNDATION_MANIFEST_INVALID")

    if decision == "NO_INCREMENTAL_SAMPLE_REQUIRED":
        if check.get("coverage_status") != "COVERED":
            fail("SAMPLE_COVERAGE_NO_INCREMENTAL_STATUS_INVALID", check.get("coverage_status"))
        if check.get("kb_snapshot_id_before") != control.get("snapshot_id"):
            fail(
                "SAMPLE_COVERAGE_SNAPSHOT_NOT_CURRENT",
                {"receipt": check.get("kb_snapshot_id_before"), "current": control.get("snapshot_id")},
            )
        row = coverage_rows.get(key)
        if not isinstance(row, dict) or "COVERED" not in str(row.get("status") or ""):
            fail("SAMPLE_COVERAGE_EXISTING_ROLE_NOT_COVERED", key)
        return {
            "required": True,
            "result": "PASS",
            "decision": decision,
            "target_coverage_key": key,
            "kb_snapshot_id": control.get("snapshot_id"),
        }

    if check.get("coverage_status") != "GAP_FOUND" or not check.get("gap_reasons") or not check.get("required_incremental_scope"):
        fail("SAMPLE_COVERAGE_INCREMENTAL_GAP_INVALID")

    receipt = require_file(project, MARKET_KB_INCREMENTAL_RECEIPT_REF, "MARKET_KB_INCREMENTAL_RECEIPT_MISSING")
    if (
        receipt.get("schema_version") != "1.1"
        or receipt.get("project_id") != project_id
        or receipt.get("workflow_version") != project_version
        or receipt.get("status") != "PASS"
        or receipt.get("coverage_check_ref") != SAMPLE_COVERAGE_CHECK_REF
        or receipt.get("transaction_protocol") != "KB_BATCH_MERGE"
        or receipt.get("transaction_status") != "COMMITTED"
        or receipt.get("kb_control_ref") != "market-kb/00_KB_CONTROL.json"
        or receipt.get("target_coverage_key") != key
        or int(receipt.get("sample_count_added", 0) or 0) < 1
        or not receipt.get("sample_refs")
    ):
        fail("MARKET_KB_INCREMENTAL_RECEIPT_INVALID")

    transaction_ref = str(receipt.get("transaction_ref") or "")
    transaction_path = root / transaction_ref
    if not transaction_path.is_file():
        fail("MARKET_KB_TRANSACTION_MISSING", transaction_ref)
    transaction = read_json(transaction_path)
    if (
        transaction.get("protocol") != "KB_BATCH_MERGE"
        or transaction.get("status") != "COMMITTED"
        or transaction.get("transaction_id") != receipt.get("transaction_id")
        or int(transaction.get("sample_count_added", 0) or 0) != int(receipt.get("sample_count_added", 0) or 0)
    ):
        fail("MARKET_KB_TRANSACTION_MISMATCH")

    for ref in receipt.get("sample_refs", []):
        if not (root / str(ref)).exists():
            fail("MARKET_KB_INCREMENTAL_SAMPLE_REF_MISSING", ref)

    if receipt.get("kb_snapshot_id_after") != control.get("snapshot_id"):
        fail(
            "MARKET_KB_INCREMENTAL_SNAPSHOT_NOT_CURRENT",
            {"receipt": receipt.get("kb_snapshot_id_after"), "current": control.get("snapshot_id")},
        )
    if receipt.get("kb_snapshot_id_after") == check.get("kb_snapshot_id_before"):
        fail("MARKET_KB_INCREMENTAL_SNAPSHOT_DID_NOT_ADVANCE")
    row = coverage_rows.get(key)
    if not isinstance(row, dict) or "COVERED" not in str(row.get("status") or ""):
        fail("MARKET_KB_INCREMENTAL_TARGET_ROLE_NOT_COVERED", key)

    return {
        "required": True,
        "result": "PASS",
        "decision": decision,
        "target_coverage_key": key,
        "kb_snapshot_id_before": check.get("kb_snapshot_id_before"),
        "kb_snapshot_id_after": receipt.get("kb_snapshot_id_after"),
        "transaction_id": receipt.get("transaction_id"),
    }


def validate_research_coverage(project: Path, project_id: str, project_version: str, project_ruleset_id: str, risk: dict) -> dict:
    coverage = require_file(project, "工程元数据/RESEARCH_COVERAGE.json", "RESEARCH_COVERAGE_MISSING")
    selected = risk.get("selected_level")
    if coverage.get("project_id") != project_id or coverage.get("workflow_version") != project_version or coverage.get("selected_level") != selected or coverage.get("status") != "PASS":
        fail("RESEARCH_COVERAGE_ID_VERSION_LEVEL_OR_STATUS_INVALID")
    if coverage.get("risk_receipt_ref") != "工程元数据/RESEARCH_RISK_RECEIPT.json":
        fail("RESEARCH_COVERAGE_RISK_REF_INVALID")
    collision_ref = str(coverage.get("structural_collision_matrix_ref") or "")
    if not collision_ref or not (project / collision_ref).is_file():
        fail("STRUCTURAL_COLLISION_MATRIX_REF_MISSING", collision_ref)
    directions = coverage.get("directions")
    if not isinstance(directions, list) or not directions:
        fail("RESEARCH_COVERAGE_DIRECTIONS_MISSING")
    seen_ids, seen_keys, counts = set(), set(), {}
    total = 0
    for direction in directions:
        direction_id = str((direction or {}).get("direction_id") or "")
        if not direction_id or direction_id in seen_ids:
            fail("RESEARCH_DIRECTION_ID_MISSING_OR_DUPLICATE", direction_id)
        seen_ids.add(direction_id)
        packs = (direction or {}).get("effective_material_packs")
        if not isinstance(packs, list):
            fail("RESEARCH_MATERIAL_PACKS_INVALID", direction_id)
        count = 0
        for pack in packs:
            if not isinstance(pack, dict) or pack.get("status") != "EFFECTIVE":
                fail("RESEARCH_MATERIAL_PACK_NOT_EFFECTIVE", direction_id)
            for field in ["material_id", "material_ref", "teardown_ref", "legal_access_basis", "coverage_scope", "dedup_key"]:
                if missing(pack.get(field)):
                    fail("RESEARCH_MATERIAL_FIELD_MISSING", {"direction": direction_id, "field": field})
            key_dedup = str(pack["dedup_key"]).casefold().strip()
            if key_dedup in seen_keys:
                fail("RESEARCH_MATERIAL_DUPLICATED_ACROSS_DIRECTIONS", key_dedup)
            seen_keys.add(key_dedup)
            for field in ["material_ref", "teardown_ref"]:
                if not (project / str(pack[field])).is_file():
                    fail("RESEARCH_MATERIAL_OR_TEARDOWN_REF_MISSING", {"direction": direction_id, "field": field, "ref": pack[field]})
            count += 1
        counts[direction_id] = count
        total += count
    if selected == "LIGHT" and total < 2:
        fail("LIGHT_RESEARCH_COVERAGE_INSUFFICIENT", total)
    if selected == "STANDARD" and any(v < 3 for v in counts.values()):
        fail("STANDARD_RESEARCH_DIRECTION_COVERAGE_INSUFFICIENT", counts)
    if selected == "ENHANCED":
        if any(v < 5 for v in counts.values()):
            fail("ENHANCED_RESEARCH_DIRECTION_COVERAGE_INSUFFICIENT", counts)
        receipt_ref = str(coverage.get("sample_selection_5n_receipt_ref") or "")
        receipt = require_file(project, receipt_ref, "ENHANCED_RESEARCH_5N_RECEIPT_MISSING")
        if receipt.get("status") != "PASS" or receipt.get("workflow_version") != project_version or receipt.get("ruleset_id") != project_ruleset_id:
            fail("ENHANCED_RESEARCH_5N_RECEIPT_INVALID")
    return {"selected_level": selected, "direction_counts": counts, "total_effective_materials": total}


def validate_creative_core(project: Path, project_id: str, brief: dict | None = None) -> None:
    core = require_file(project, "工程元数据/CREATIVE_CORE.json", "CREATIVE_CORE_MISSING")
    required = ["reader_promise", "story_engine", "unique_relationship_pressure", "irreversible_cost", "distinct_win_condition"]
    replaceability = core.get("replaceability_test")
    if core.get("schema_version") != "1.0" or core.get("project_id") != project_id or core.get("status") != "HUMAN_CONFIRMED_LOCKED" or any(not str(core.get(k) or "").strip() for k in required) or not isinstance(replaceability, dict) or replaceability.get("result") != "PASS":
        fail("CREATIVE_CORE_INVALID")

    confirmed_at = parse_confirmation_time((brief or {}).get("confirmed_at"))
    if confirmed_at is not None and confirmed_at >= BLANK_SLATE_P1_GATE_EFFECTIVE_AT:
        for field in ["genre", "subgenre", "main_line", "romance_level"]:
            value = core.get(field)
            if missing(value) or is_undecided(value):
                fail("CREATIVE_CORE_DIRECTION_FIELD_UNRESOLVED", field)


def validate_publication_package(
    publication: dict,
    *,
    project_id: str,
    compatible_versions: set[str],
) -> None:
    """Validate current publication approval without rewriting historical evidence.

    VERSION.json is the authority for compatible 3.x evidence. A runtime patch
    upgrade must not invalidate an otherwise immutable human confirmation merely
    because its receipt records the workflow version under which it was made.
    """
    if publication.get("project_id") != project_id:
        fail("PUBLICATION_PACKAGE_PROJECT_ID_MISMATCH", publication.get("project_id"))
    package_version = str(publication.get("workflow_version") or "")
    if package_version not in compatible_versions:
        fail("PUBLICATION_PACKAGE_WORKFLOW_VERSION_INCOMPATIBLE", package_version or None)
    if publication.get("human_confirmed") is not True:
        fail("PUBLICATION_PACKAGE_NOT_HUMAN_CONFIRMED")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--project-path", default=None)
    args = parser.parse_args()

    root = Path(args.root).resolve()
    version = load_version(root)
    workflow_version = version["canonical_workflow_version"]
    compatible = compatible_project_workflow_versions(version)
    current_ruleset_id = read_json(root / version["effective_ruleset_manifest"])["ruleset_id"]
    _, _, active = resolve_project_record(root, args.project_path)
    project = root / active["project_path"]
    state = read_json(root / active["project_state_ref"])
    static = read_json(project / "00_PROJECT.json")
    project_id = state.get("project_id")
    project_version = project_workflow_version(static=static, state=state)
    if project_version not in compatible:
        fail("PROJECT_WORKFLOW_VERSION_INCOMPATIBLE", project_version)
    created_current = project_is_created_under_current(version=version, static=static)
    project_ruleset_id = state.get("ruleset_id") or current_ruleset_id
    formal_until = int(state.get("formal_until", 0) or 0)
    migration = state.get("migration_boundary")
    phase = str(state.get("phase") or "")
    rank = PHASE_RANK.get(phase)
    if rank is None:
        fail("UNKNOWN_PROJECT_PHASE", phase)
    status = require_file(project, "状态卡/PROJECT_STATUS_CARD.json", "PLAIN_STATUS_CARD_MISSING")
    if status.get("project_id") != project_id or status.get("workflow_version") not in compatible:
        fail("PLAIN_STATUS_CARD_INVALID")
    planning_artifact_workflow_version = str(state.get("workflow_version") or static.get("workflow_version") or project_version)
    if planning_artifact_workflow_version not in compatible:
        fail("PROJECT_ARTIFACT_WORKFLOW_VERSION_INCOMPATIBLE", planning_artifact_workflow_version)
    if migration:
        ref = state.get("workflow_migration_ref")
        receipt = require_file(project, str(ref or ""), "LEGACY_MIGRATION_RECEIPT_MISSING")
        receipt_from = receipt.get("from_workflow") or receipt.get("from_workflow_version")
        receipt_to = receipt.get("to_workflow") or receipt.get("to_workflow_version")
        historical_project_version = state.get("workflow_version") or static.get("workflow_version")
        effective_migration_version = state.get("workflow_migration_version") or receipt_to
        if (
            receipt.get("project_id") != project_id
            or receipt_from != historical_project_version
            or receipt_to not in compatible
            or effective_migration_version not in compatible
            or receipt.get("story_change") is not False
            or receipt.get("migration_boundary") != migration
        ):
            fail("LEGACY_MIGRATION_RECEIPT_MISMATCH")
        planning_artifact_workflow_version = receipt_to
        mode = "COMPATIBLE_MIGRATED_EXISTING_PROJECT"
        rank = max(rank, 7)
    else:
        if formal_until > 0 and not state.get("current_origin_receipt_ref"):
            fail("FORMAL_CURRENT_PROJECT_ORIGIN_RECEIPT_MISSING")
        mode = "NEW_OR_CURRENT_PROJECT_PHASE_GATES"

    project_bootstrap_required = False
    project_bootstrap_pass = False
    brief = None
    if rank >= 2 and not migration:
        brief = require_file(project, "工程元数据/PROJECT_BRIEF.json", "PROJECT_BRIEF_MISSING")
        if brief.get("project_id") != project_id or brief.get("workflow_version") != planning_artifact_workflow_version or brief.get("human_confirmed") is not True:
            fail("PROJECT_BRIEF_INVALID")
        for key_brief in ["genre", "target_platform", "main_line", "romance_level", "forbidden_elements", "success_definition", "confirmed_at"]:
            if missing(brief.get(key_brief)):
                fail("PROJECT_BRIEF_FIELD_MISSING", key_brief)
        confirmed_at = parse_confirmation_time(brief.get("confirmed_at"))
        if confirmed_at is not None and confirmed_at >= BLANK_SLATE_P1_GATE_EFFECTIVE_AT:
            if missing(brief.get("channel")) or is_undecided(brief.get("channel")):
                fail("PROJECT_BRIEF_HARD_CONSTRAINT_UNRESOLVED", "channel")
            if is_undecided(brief.get("target_platform")):
                fail("PROJECT_BRIEF_HARD_CONSTRAINT_UNRESOLVED", "target_platform")
            for field in ["genre", "main_line", "romance_level"]:
                if missing(brief.get(field)):
                    fail("PROJECT_BRIEF_FIELD_MISSING", field)
        project_bootstrap_required = confirmed_at is not None and confirmed_at >= PROJECT_BOOTSTRAP_GATE_EFFECTIVE_AT
        if project_bootstrap_required:
            project_bootstrap_pass = validate_project_bootstrap(
                root=root,
                project=project,
                registry_record=active,
                project_id=project_id,
                project_version=planning_artifact_workflow_version,
                brief=brief,
                state=state,
                static=static,
            )

    market_kb_coverage = None
    research = None
    if rank >= 3 and not migration:
        market_kb_coverage = validate_market_kb_coverage(
            root=root,
            project=project,
            project_id=project_id,
            project_version=planning_artifact_workflow_version,
            brief=brief or {},
            static=static,
        )
        risk = require_file(project, "工程元数据/RESEARCH_RISK_RECEIPT.json", "RESEARCH_RISK_RECEIPT_MISSING")
        if risk.get("project_id") != project_id or risk.get("workflow_version") != planning_artifact_workflow_version or risk.get("selected_level") not in {"LIGHT", "STANDARD", "ENHANCED"}:
            fail("RESEARCH_RISK_RECEIPT_INVALID")
        research = validate_research_coverage(project, project_id, planning_artifact_workflow_version, project_ruleset_id, risk)
        require_file(project, "工程元数据/RESEARCH_REPORT.md", "RESEARCH_REPORT_MISSING")
        require_file(project, "工程元数据/BOOK_DIRECTION_OPTIONS.md", "BOOK_DIRECTION_OPTIONS_MISSING")
    if rank >= 4 and not migration:
        decision = require_file(project, "audits/BOOK_DIRECTION_DECISION.json", "BOOK_DIRECTION_DECISION_MISSING")
        ids = decision.get("option_ids") or []
        if decision.get("project_id") != project_id or decision.get("workflow_version") != planning_artifact_workflow_version or decision.get("human_confirmed") is not True or not (2 <= int(decision.get("option_count", 0)) <= 3) or len(ids) != int(decision.get("option_count", 0)) or decision.get("selected_option_id") not in ids:
            fail("BOOK_DIRECTION_DECISION_INVALID")
        if created_current:
            validate_creative_core(project, project_id, brief or {})
    stage = None
    if rank >= 4 and not migration:
        try:
            validate_character_name_gate(
                root=root, project=project, project_id=project_id, project_version=planning_artifact_workflow_version,
                brief=brief or {}, static=static,
            )
        except ValueError as exc:
            print(str(exc))
            raise SystemExit(1)
    # Existing 4.2.0-migrated books keep their locked historical planning
    # evidence; a forward-only 4.2.1 candidate gate must not retroactively
    # reinterpret the already-approved 100k engine with amended rules.
    migrated_420_ref = project / "工程元数据/WORKFLOW_4_2_0_MIGRATION.json"
    forward_only_421 = False
    if workflow_version == "4.2.1" and project_version != workflow_version and migrated_420_ref.is_file():
        try:
            migration_420 = read_json(migrated_420_ref)
        except (OSError, ValueError, json.JSONDecodeError):
            migration_420 = {}
        forward_only_421 = (
            migration_420.get("project_id") == project_id
            and migration_420.get("result") == "PASS"
            and migration_420.get("workflow_version") == "4.2.0"
        )
    first_100k_story_engine_ref = None
    if rank >= 5:
        lock = require_file(project, "工程元数据/MASTER_PLAN_LOCK.json", "MASTER_PLAN_LOCK_MISSING")
        if lock.get("status") != "HUMAN_CONFIRMED_LOCKED" or lock.get("project_id") != project_id:
            fail("MASTER_PLAN_NOT_HUMAN_CONFIRMED")
        if forward_only_421:
            first_100k_story_engine_ref = lock.get("first_100k_story_engine_ref")
        else:
            first_100k_story_engine_ref, first_100k_errors = validate_first_100k_story_engine(
                root=root,
                project=project,
                project_id=project_id,
                project_workflow_version=planning_artifact_workflow_version,
                brief=brief or {},
                master_lock=lock,
                static=static,
            )
            if first_100k_errors:
                fail("FIRST_100K_STORY_ENGINE_BLOCKED", {
                    "ref": first_100k_story_engine_ref,
                    "errors": first_100k_errors,
                })
        require_file(project, "L1_卷层/CURRENT_VOLUME.json", "CURRENT_VOLUME_POINTER_MISSING")
    if rank >= 6:
        ref = state.get("current_story_stage_ref")
        stage = require_file(project, str(ref or ""), "CURRENT_STORY_STAGE_MISSING")
        if forward_only_421:
            # A 4.2.0 production-stage artifact can use the newer explicit
            # goal/chapter_plan/payoff shape, not the 4.1 seven-step shape.
            # Validate it as a pending stage without retrospectively rewriting
            # its already human-approved plan.
            r = stage.get("chapter_range") or {}
            if (stage.get("project_id") != project_id
                    or not stage.get("stage_id")
                    or not stage.get("goal")
                    or not stage.get("chapter_plan")
                    or not isinstance(r, dict)
                    or int(r.get("from", 0) or 0) > formal_until + 1
                    or int(r.get("to", 0) or 0) < formal_until + 1):
                fail("CURRENT_421_PENDING_STAGE_INVALID")
        else:
            if stage.get("status") != "STORY_STAGE_LOCKED" or any(k not in stage for k in ["step_1_goal", "step_2_obstacles", "step_3_effort", "step_4_payoff", "step_5_surprise", "step_6_reversal", "step_7_ending"]):
                fail("CURRENT_STORY_STAGE_INVALID")
            _, experience_errors = validate_stage_reader_experience_file(project, stage=stage, project_id=project_id)
            if experience_errors:
                fail("CURRENT_STORY_STAGE_READER_EXPERIENCE_INVALID", experience_errors)
    if rank >= 7:
        if migration:
            if not (project / "工程元数据/PUBLICATION_PROFILE.json").is_file():
                fail("MIGRATED_PROJECT_PUBLICATION_PROFILE_MISSING")
        else:
            publication = require_file(project, "工程元数据/PUBLICATION_PACKAGE.json", "PUBLICATION_PACKAGE_MISSING")
            validate_publication_package(
                publication,
                project_id=project_id,
                compatible_versions=compatible,
            )
    print(json.dumps({
        "result": "PASS",
        "workflow_version": workflow_version,
        "project_workflow_version": project_version,
        "project_id": project_id,
        "project_path": active["project_path"],
        "mode": mode,
        "phase": phase,
        "phase_rank": rank,
        "formal_until": formal_until,
        "project_bootstrap_required": project_bootstrap_required,
        "project_bootstrap_pass": project_bootstrap_pass,
        "market_kb_coverage": market_kb_coverage,
        "research": research,
        "current_story_stage": stage.get("stage_id") if stage else None,
        "first_100k_story_engine_ref": first_100k_story_engine_ref,
        "new_project_3_1_artifacts_required": created_current,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
