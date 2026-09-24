#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from workflow_common import compatible_project_workflow_versions, load_version, project_workflow_version, read_json
from reader_experience import validate_stage_reader_experience_file, validate_chapter_reader_experience_binding
from first_100k_story_engine import load_and_validate as validate_first_100k_story_engine


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalized(value: Any) -> str:
    return re.sub(r"\s+", "", str(value or "")).strip("。；;，, ")


def parse_chapters(path: Path) -> dict[int, dict[str, Any]]:
    rows: dict[int, dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = re.search(r"CH(\d{3})(?:｜(\d+)[—-](\d+)(?:字|个中文字符))?[^：:]*[：:]\s*(.+)$", line)
        if not match:
            fallback = re.search(r"CH(\d{3})[^：:]*[：:]\s*(.+)$", line)
            if fallback:
                rows[int(fallback.group(1))] = {"summary": fallback.group(2).strip(), "min": None, "max": None}
            continue
        rows[int(match.group(1))] = {
            "summary": match.group(4).strip(),
            "min": int(match.group(2)) if match.group(2) else None,
            "max": int(match.group(3)) if match.group(3) else None,
        }
    return rows


def nonempty(value: Any) -> bool:
    return value is not None and value != "" and value != [] and value != {}


def stage_structure_errors(stage: dict[str, Any]) -> list[str]:
    errors = []
    goal = stage.get("step_1_goal")
    if not isinstance(goal, dict) or any(not nonempty(goal.get(key)) for key in ["goal", "why_now", "failure_cost"]):
        errors.append("STEP1_GOAL_WHY_NOW_FAILURE_COST")
    if not isinstance(stage.get("step_2_obstacles"), list) or not stage.get("step_2_obstacles") or any(not nonempty(item) for item in stage["step_2_obstacles"]):
        errors.append("STEP2_OBSTACLES")
    if not isinstance(stage.get("step_3_effort"), list) or not stage.get("step_3_effort") or any(not nonempty(item) for item in stage["step_3_effort"]):
        errors.append("STEP3_EFFORT")
    payoff = stage.get("step_4_payoff")
    if not isinstance(payoff, dict) or payoff.get("type") not in {"TRUE_SUCCESS", "PARTIAL_SUCCESS", "FALSE_SUCCESS"} or not nonempty(payoff.get("result")):
        errors.append("STEP4_PAYOFF")
    surprise = stage.get("step_5_surprise")
    if surprise is not None and (not isinstance(surprise, dict) or any(not nonempty(surprise.get(key)) for key in ["event", "causal_support", "path_change", "growth_preserved"])):
        errors.append("STEP5_SURPRISE")
    reversal = stage.get("step_6_reversal")
    if reversal is not None and (not isinstance(reversal, dict) or any(not nonempty(reversal.get(key)) for key in ["new_understanding", "earlier_support", "choice_changed"])):
        errors.append("STEP6_REVERSAL")
    ending = stage.get("step_7_ending")
    if not isinstance(ending, dict) or any(not nonempty(ending.get(key)) for key in ["event_ending", "character_change", "next_stage_trigger"]):
        errors.append("STEP7_ENDING")
    if stage.get("source_collision_status") not in {"PASS", "NOT_APPLICABLE"}:
        errors.append("SOURCE_COLLISION_STATUS")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--output-json")
    parser.add_argument("--chapter-contract")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[2]
    version = load_version(root)
    workflow_version = version["canonical_workflow_version"]
    compatible_versions = compatible_project_workflow_versions(version)
    ruleset_id = read_json(root / version["effective_ruleset_manifest"])["ruleset_id"]
    project = root / args.project_dir
    lock_path = project / "工程元数据/MASTER_PLAN_LOCK.json"
    checks: list[dict[str, Any]] = []
    blockers: list[str] = []

    def add(code: str, ok: bool, evidence: Any = None) -> None:
        checks.append({"code": code, "result": "PASS" if ok else "FAIL", "evidence": evidence})
        if not ok:
            blockers.append(code)

    lock = read_json(lock_path) if lock_path.is_file() else {}
    project_json = read_json(project / "00_PROJECT.json") if (project / "00_PROJECT.json").is_file() else {}
    state = read_json(project / "工程元数据/PROJECT_STATE.json") if (project / "工程元数据/PROJECT_STATE.json").is_file() else {}
    project_version = project_workflow_version(static=project_json, state=state)
    project_id = project_json.get("project_id", project_json.get("book_id"))
    migrated = bool(state.get("migration_boundary"))
    planning_version = str(state.get("workflow_version") or project_json.get("workflow_version") or project_version)
    if migrated:
        migration_ref = str(state.get("workflow_migration_ref") or "")
        migration_path = project / migration_ref
        if migration_path.is_file():
            migration_receipt = read_json(migration_path)
            planning_version = str(migration_receipt.get("to_workflow") or migration_receipt.get("to_workflow_version") or planning_version)
    add("PROJECT_WORKFLOW_VERSION_COMPATIBLE", project_version in compatible_versions, {"project": project_version, "compatible": sorted(compatible_versions)})
    add("MASTER_PLAN_LOCK_EXISTS", bool(lock), str(lock_path.relative_to(root)))
    add("MASTER_PLAN_PROJECT_MATCH", bool(lock) and lock.get("project_id") == project_id, {"lock": lock.get("project_id"), "project": project_id})
    add("HUMAN_CONFIRMED_LOCKED", lock.get("status") == "HUMAN_CONFIRMED_LOCKED", lock.get("status"))
    if not migrated:
        add("PROJECT_MASTER_PLAN_WORKFLOW_VERSION", lock.get("workflow_version") == planning_version, {"lock": lock.get("workflow_version"), "planning": planning_version, "effective": project_version})

    decision_path = project / str(lock.get("decision_ref") or "")
    decision = read_json(decision_path) if decision_path.is_file() else {}
    add("HUMAN_DECISION_RECEIPT_EXISTS", decision_path.is_file(), str(decision_path))
    add("HUMAN_DECISION_PROJECT_MATCH", decision_path.is_file() and decision.get("project_id") == lock.get("project_id"), decision.get("project_id"))
    selected_plan = decision.get("selected_plan_id") or (decision.get("decision") or {}).get("selected_plan_id") if decision else None
    add("HUMAN_DECISION_PLAN_MATCH", selected_plan == lock.get("selected_plan_id") if not migrated else selected_plan in {None, lock.get("selected_plan_id")}, {"decision": selected_plan, "lock": lock.get("selected_plan_id")})

    if not migrated:
        direction_ref = str(lock.get("book_direction_decision_ref") or "")
        direction_path = project / direction_ref
        direction = read_json(direction_path) if direction_path.is_file() else {}
        add("BOOK_DIRECTION_DECISION_EXISTS", direction_path.is_file(), direction_ref)
        add("BOOK_DIRECTION_DECISION_CONFIRMED", direction.get("human_confirmed") is True and direction.get("project_id") == project_id and direction.get("workflow_version") == planning_version, direction)
        add("MASTER_PLAN_SELECTED_DIRECTION_MATCH", lock.get("selected_direction_id") == direction.get("selected_option_id") and nonempty(lock.get("selected_direction_id")), {"lock": lock.get("selected_direction_id"), "direction": direction.get("selected_option_id")})

    outline_ref = str(lock.get("master_outline_ref") or "")
    outline = project / outline_ref
    add("MASTER_OUTLINE_EXISTS", outline.is_file(), outline_ref)
    refs = lock.get("volume_plan_refs") or []
    add(
        "VOLUME_REFS_VALID_PLANNING_HORIZON",
        isinstance(refs, list) and bool(refs) and all(isinstance(ref, str) and bool(ref.strip()) for ref in refs),
        refs,
    )
    for ref in refs if isinstance(refs, list) else []:
        add(f"VOLUME_EXISTS:{ref}", (project / ref).is_file(), ref)

    # Total book size fields are legacy/non-binding metadata only. They are intentionally
    # not validated as gates: no minimum/target total words, volume count, or chapter count.
    brief_path = project / "工程元数据/PROJECT_BRIEF.json"
    brief = read_json(brief_path) if brief_path.is_file() else {}
    first_100k_ref, first_100k_errors = validate_first_100k_story_engine(
        root=root,
        project=project,
        project_id=project_id,
        project_workflow_version=planning_version,
        brief=brief,
        master_lock=lock,
        static=project_json,
    )
    add(
        "FIRST_100K_STORY_ENGINE_PASS",
        not first_100k_errors,
        {"ref": first_100k_ref, "errors": first_100k_errors},
    )

    locked = lock.get("locked_file_sha256") or {}
    expected_refs = [outline_ref, *refs]
    if first_100k_ref:
        expected_refs.append(first_100k_ref)
    for ref in expected_refs:
        if not ref:
            continue
        path = project / ref
        add(f"LOCKED_SHA:{ref}", path.is_file() and locked.get(ref) == sha256(path), {"expected": locked.get(ref), "actual": sha256(path) if path.is_file() else None})
    add("LOCKED_SHA_SET_EXACT", set(locked) == {ref for ref in expected_refs if ref}, {"expected": sorted(ref for ref in expected_refs if ref), "actual": sorted(locked)})

    pointer_path = project / "L1_卷层/CURRENT_VOLUME.json"
    add("CURRENT_VOLUME_POINTER_EXISTS", pointer_path.is_file(), str(pointer_path.relative_to(project)))
    pointer = read_json(pointer_path) if pointer_path.is_file() else {}
    add("CURRENT_VOLUME_POINTER_PROJECT_WORKFLOW_VERSION", pointer.get("workflow_version") == planning_version, {"pointer": pointer.get("workflow_version"), "planning": planning_version, "effective": project_version})
    current = pointer.get("current_volume") or {}
    current_ref = str(current.get("plan_ref") or "")
    current_plan = project / current_ref
    add("CURRENT_VOLUME_PLAN_EXISTS", current_plan.is_file(), current_ref)
    add("CURRENT_VOLUME_HUMAN_LOCKED", current.get("human_lock_status") == "HUMAN_CONFIRMED_LOCKED", current.get("human_lock_status"))
    add("CURRENT_VOLUME_REF_IN_MASTER_LOCK", current_ref in refs, current_ref)

    current_chapters = parse_chapters(current_plan) if current_plan.is_file() else {}
    chapter_from = int(current.get("chapter_from", 0) or 0)
    chapter_to = int(current.get("chapter_to", 0) or 0)
    expected_numbers = list(range(chapter_from, chapter_to + 1)) if chapter_from and chapter_to >= chapter_from else []
    add("CURRENT_VOLUME_CHAPTER_COVERAGE_CONTINUOUS", sorted(current_chapters) == expected_numbers, {"expected": expected_numbers, "actual": sorted(current_chapters)})
    default_target = current.get("default_chapter_target_length")
    default_target = default_target if isinstance(default_target, dict) else {}
    try:
        default_min = int(default_target.get("min", 0) or 0)
        default_max = int(default_target.get("max", 0) or 0)
    except (TypeError, ValueError):
        default_min = default_max = 0
    missing_target_numbers = [
        number for number, row in current_chapters.items()
        if not row.get("min") or not row.get("max")
    ]
    if missing_target_numbers:
        add(
            "CURRENT_VOLUME_DEFAULT_TARGET_LENGTH_VALID",
            default_min > 0 and default_max >= default_min,
            {"min": default_min, "max": default_max, "applies_to": missing_target_numbers},
        )
    effective_targets = {
        number: {
            "min": int(row.get("min") or default_min or 0),
            "max": int(row.get("max") or default_max or 0),
        }
        for number, row in current_chapters.items()
    }
    add(
        "CURRENT_VOLUME_TARGET_LENGTH_COMPLETE",
        bool(current_chapters) and all(row["min"] > 0 and row["max"] >= row["min"] for row in effective_targets.values()),
        {number: row for number, row in effective_targets.items() if row["min"] <= 0 or row["max"] < row["min"]},
    )

    raw_next_volume = pointer.get("next_volume")
    next_volume = raw_next_volume if isinstance(raw_next_volume, dict) else {}
    next_ref = str(next_volume.get("plan_ref") or "")
    future_refs = []
    for item in pointer.get("future_volumes") or []:
        ref = str(item.get("plan_ref") or "")
        future_refs.append(ref)
        add(f"FUTURE_VOLUME_PLAN_EXISTS:{item.get('volume_id')}", bool(ref) and (project / ref).is_file(), ref)
        add(f"FUTURE_VOLUME_DETAIL_LEVEL_ACCEPTED:{item.get('volume_id')}", item.get("detail_level") in {"DIRECTION_ONLY_LOCK","LEGACY_FULL_DETAIL_SUPERSET_OF_DIRECTION_LOCK"}, item.get("detail_level"))
    if current_ref in refs:
        current_index = refs.index(current_ref)
        expected_next = refs[current_index + 1] if current_index + 1 < len(refs) else ""
        expected_future = refs[current_index + 2:]
        terminal_volume = current.get("terminal_volume") is True

        if terminal_volume:
            add("TERMINAL_VOLUME_NEXT_VOLUME_EMPTY", raw_next_volume is None, raw_next_volume)
            add("TERMINAL_VOLUME_FUTURE_VOLUMES_EMPTY", not future_refs, future_refs)
        elif expected_next:
            add("CURRENT_VOLUME_NOT_TERMINAL_WITH_KNOWN_NEXT_VOLUME", True, terminal_volume)
            add("NEXT_VOLUME_PLAN_EXISTS", bool(next_ref) and (project / next_ref).is_file(), next_ref)
            add("NEXT_VOLUME_DETAIL_LEVEL_ACCEPTED", next_volume.get("detail_level") in {"GROUP_LEVEL_LOCK","LEGACY_FULL_DETAIL_SUPERSET_OF_GROUP_LOCK"}, next_volume.get("detail_level"))
            add("NEXT_VOLUME_REF_FOLLOWS_CURRENT", next_ref == expected_next, {"expected": expected_next, "actual": next_ref})
            add("FUTURE_VOLUME_REFS_EXACT", future_refs == expected_future, {"expected": expected_future, "actual": future_refs})
        else:
            # The planning horizon may intentionally stop at the current volume. This is
            # not a declaration that the book must end here and does not create a total-volume gate.
            add("OPEN_ENDED_PLANNING_HORIZON_ALLOWED", raw_next_volume is None and not future_refs, {
                "next_volume": raw_next_volume,
                "future_volumes": future_refs,
            })

    stage_files = sorted((project / "L2_故事阶段").glob(f"{current.get('volume_id')}_STAGE*.json")) if (project / "L2_故事阶段").is_dir() else []
    add("CURRENT_VOLUME_STORY_STAGES_EXIST", bool(stage_files), [path.name for path in stage_files])
    stage_ranges = []
    for path in stage_files:
        stage = read_json(path)
        rng = stage.get("chapter_range") or {}
        stage_ranges.extend(range(int(rng.get("from", 0) or 0), int(rng.get("to", -1) or -1) + 1))
        errors = stage_structure_errors(stage)
        add(f"SEVEN_STEP_COMPLETE:{path.name}", not errors and stage.get("status") == "STORY_STAGE_LOCKED" and stage.get("volume_id") == current.get("volume_id"), errors)
        experience_ref, experience_errors = validate_stage_reader_experience_file(project, stage=stage, project_id=project_id)
        add(f"READER_EXPERIENCE_COMPLETE:{path.name}", not experience_errors, {"ref": experience_ref, "errors": experience_errors})
    add("STORY_STAGE_COVERAGE_EQUALS_CURRENT_VOLUME", sorted(stage_ranges) == expected_numbers, {"expected": expected_numbers, "actual": sorted(stage_ranges)})

    if args.chapter_contract:
        contract_path = project / args.chapter_contract
        contract = read_json(contract_path) if contract_path.is_file() else {}
        add("CONTRACT_EXISTS", contract_path.is_file(), str(contract_path))
        required = ["master_plan_lock_ref","volume_plan_ref","planned_chapter_id","planned_chapter_summary","planned_target_length","plan_alignment_status","story_stage_ref"]
        add("CONTRACT_PLAN_FIELDS", all(key in contract for key in required), required)
        chapter_id = str(contract.get("planned_chapter_id") or "")
        match = re.fullmatch(r"CH(\d{3})", chapter_id)
        number = int(match.group(1)) if match else 0
        planned = current_chapters.get(number)
        add("CONTRACT_CHAPTER_IN_CURRENT_VOLUME", planned is not None, chapter_id)
        if planned:
            add("CONTRACT_VOLUME_MATCH", contract.get("volume_plan_ref") == current_ref, {"contract": contract.get("volume_plan_ref"), "plan": current_ref})
            add("CONTRACT_SUMMARY_EXACT_MATCH", normalized(contract.get("planned_chapter_summary")) == normalized(planned["summary"]), {"contract": contract.get("planned_chapter_summary"), "plan": planned["summary"]})
            target = contract.get("planned_target_length") if isinstance(contract.get("planned_target_length"), dict) else {}
            effective = effective_targets.get(number) or {"min": 0, "max": 0}
            add("CONTRACT_TARGET_LENGTH_MATCH", target.get("min") == effective["min"] and target.get("max") == effective["max"], {"contract": target, "plan": effective})
        stage_ref = contract.get("story_stage_ref")
        stage_path = project / str(stage_ref or "")
        add("CONTRACT_STORY_STAGE_EXISTS", bool(stage_ref) and stage_path.is_file(), stage_ref)
        if stage_path.is_file():
            stage = read_json(stage_path)
            binding_errors = validate_chapter_reader_experience_binding(contract, stage=stage, project=project, project_id=project_id)
            add("CONTRACT_READER_EXPERIENCE_BINDING", not binding_errors, binding_errors)
        add("CONTRACT_ALIGNMENT_STATUS", contract.get("plan_alignment_status") == "PASS", contract.get("plan_alignment_status"))

    payload = {
        "gate": "ROLLING_MASTER_PLAN_LOCK_GATE",
        "workflow_version": workflow_version,
        "project_workflow_version": project_version,
        "planning_artifact_workflow_version": planning_version,
        "ruleset_id": ruleset_id,
        "project": project.name,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "result": "PASS" if not blockers else "BLOCKED",
        "checks": checks,
        "blocking_codes": blockers,
        "legacy_full_detail_superset_accepted": True,
        "migrated_existing_project": migrated,
    }
    if args.output_json:
        output = root / args.output_json
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not blockers else 1


if __name__ == "__main__":
    raise SystemExit(main())
