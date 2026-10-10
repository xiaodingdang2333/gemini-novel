from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from workflow_common import (
    active_project_record, compatible_project_workflow_versions, load_version,
    project_is_created_under_current, project_ruleset_is_compatible,
    project_workflow_version, read_json,
)

PHASE_RANK = {
    "P1_PROJECT_BRIEF": 1, "PROJECT_BRIEF": 1,
    "P2_RESEARCH": 2, "RESEARCH": 2,
    "P3_BOOK_DIRECTION": 3, "BOOK_DIRECTION": 3,
    "P4_MASTER_PLAN": 4, "MASTER_PLAN": 4,
    "P5_STORY_STAGE": 5, "STORY_STAGE": 5,
    "P6_PUBLICATION_PACKAGE": 6, "PUBLICATION_PACKAGE": 6,
    "P6_CHAPTER_PRODUCTION": 7, "P7_CHAPTER_PRODUCTION": 7,
    "CURRENT_VOLUME_READY": 7, "CHAPTER_PRODUCTION": 7,
    "READY_TO_WRITE": 7, "PUBLICATION_READY": 7,
    "P8_ROLLING_DETAIL": 8, "P9_UPLOAD_AND_FINISH": 9,
}


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None: payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2)); raise SystemExit(1)


def _production_progress_until(*, state_version: str, formal_until: int, draft_until: int, book_complete: bool = False) -> int:
    if book_complete or state_version not in {"4.0.0", "4.1.0", "4.2.0"}:
        return formal_until
    if draft_until < formal_until:
        raise ValueError("DRAFT_UNTIL_BEFORE_FORMAL")
    max_candidate_window = 5 if state_version == "4.2.0" else 10
    if draft_until - formal_until > max_candidate_window:
        raise ValueError("FOUR_ZERO_CANDIDATE_WINDOW_EXCEEDED")
    return draft_until


def _next_chapter_within_scope(
    *, phase: str, formal_until: int, first: int, last: int, terminal_complete: bool = False,
    rolling_detail_horizon: bool = False,
) -> bool:
    next_number = formal_until + 1
    if rolling_detail_horizon and next_number >= first:
        return True
    if first <= next_number <= last:
        return True
    if terminal_complete and formal_until == last and next_number == last + 1:
        return True
    return phase == "P8_ROLLING_DETAIL" and formal_until == last and next_number == last + 1


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    version = load_version(root); workflow_version = version["canonical_workflow_version"]
    compatible_versions = compatible_project_workflow_versions(version)
    current, _, active = active_project_record(root); system = current["system"]
    state_ref = active.get("project_state_ref")
    project_override = str(os.environ.get("NOVEL_VALIDATION_PROJECT_PATH") or "").strip()
    if not state_ref or (not project_override and state_ref != system.get("project_state_ref")):
        fail("ACTIVE_PROJECT_STATE_REF_MISMATCH", {"registry": state_ref, "current": system.get("project_state_ref")})
    state = read_json(root / state_ref)
    if state.get("project_id") != active.get("project_id"): fail("PROJECT_STATE_ID_MISMATCH")
    if state.get("state_model") != "SINGLE_DYNAMIC_SOURCE": fail("PROJECT_STATE_MODEL_NOT_CURRENT", state.get("state_model"))

    project = root / active["project_path"]; static = read_json(project / "00_PROJECT.json")
    state_version = project_workflow_version(static=static, state=state)
    if state_version not in compatible_versions:
        fail("PROJECT_STATE_WORKFLOW_VERSION_INCOMPATIBLE", {"project": state_version, "compatible": sorted(compatible_versions)})
    if static.get("project_id") != state.get("project_id"): fail("STATIC_PROJECT_ID_MISMATCH")
    if static.get("workflow_version") not in compatible_versions: fail("STATIC_PROJECT_WORKFLOW_VERSION_INCOMPATIBLE", static.get("workflow_version"))

    current_ruleset = read_json(root / version["effective_ruleset_manifest"])["ruleset_id"]
    created_current = project_is_created_under_current(version=version, static=static)
    static_ruleset = static.get("effective_ruleset_id"); state_ruleset = state.get("ruleset_id")
    if static_ruleset is not None and not project_ruleset_is_compatible(version=version, ruleset_id=static_ruleset):
        fail("STATIC_PROJECT_RULESET_ID_INCOMPATIBLE", static_ruleset)
    if not project_ruleset_is_compatible(version=version, ruleset_id=state_ruleset):
        fail("PROJECT_RULESET_ID_INCOMPATIBLE", state_ruleset)

    phase = str(state.get("phase") or ""); rank = PHASE_RANK.get(phase)
    if rank is None: fail("UNKNOWN_PROJECT_PHASE", phase)
    book_complete = state.get("book_complete") is True
    formal_until = int(state.get("formal_until", 0) or 0); draft_until = int(state.get("draft_until", formal_until) or 0); next_chapter = str(state.get("next_chapter") or "")
    try:
        progress_until = _production_progress_until(
            state_version=state_version, formal_until=formal_until, draft_until=draft_until, book_complete=book_complete,
        )
    except ValueError as exc:
        fail(str(exc), {"formal_until": formal_until, "draft_until": draft_until})
    expected_next = f"CH{progress_until + 1:03d}"
    if rank >= 7 and next_chapter != expected_next: fail("NEXT_CHAPTER_NOT_CONTIGUOUS", {"expected": expected_next, "actual": next_chapter})
    if rank < 7 and next_chapter not in {"", expected_next}: fail("PREPRODUCTION_NEXT_CHAPTER_INVALID", {"allowed": ["", expected_next], "actual": next_chapter})

    prose: dict[int, Path] = {}; formal_dir = project / "正文"
    for path in formal_dir.glob("CH*.md") if formal_dir.is_dir() else []:
        match = re.match(r"CH(\d{3})_", path.name)
        if not match: fail("ILLEGAL_FORMAL_FILENAME", path.as_posix())
        number = int(match.group(1))
        if number in prose: fail("DUPLICATE_FORMAL_CHAPTER", number)
        prose[number] = path
    expected = set(range(1, formal_until + 1))
    if set(prose) != expected: fail("FORMAL_RANGE_MISMATCH", {"expected_first": 1 if expected else None, "expected_last": formal_until, "actual_count": len(prose)})

    status_path = project / "状态卡/PROJECT_STATUS_CARD.json"
    if not status_path.is_file(): fail("PLAIN_STATUS_CARD_MISSING")
    status = read_json(status_path)
    if status.get("project_id") != state.get("project_id") or status.get("workflow_version") not in compatible_versions: fail("PLAIN_STATUS_CARD_ID_OR_VERSION_MISMATCH")
    if status.get("user_action_required") is False and status.get("user_action") not in {"", None}: fail("PLAIN_STATUS_CARD_FALSE_USER_ACTION_HAS_TEXT")
    if status.get("user_action_required") is True and not str(status.get("user_action") or "").strip(): fail("PLAIN_STATUS_CARD_REQUIRED_USER_ACTION_MISSING")

    current_volume_id = current_story_stage_id = None
    if rank >= 5:
        current_volume_ref = state.get("current_volume_ref")
        if not current_volume_ref or not (project / current_volume_ref).is_file(): fail("CURRENT_VOLUME_POINTER_MISSING", current_volume_ref)
        volume_pointer = read_json(project / current_volume_ref); current_volume = volume_pointer.get("current_volume") or {}
        current_volume_id = current_volume.get("volume_id")
        if current_volume_id != state.get("current_volume_id"): fail("CURRENT_VOLUME_ID_MISMATCH", {"state": state.get("current_volume_id"), "pointer": current_volume_id})
        plan_ref = current_volume.get("plan_ref")
        if not plan_ref or not (project / plan_ref).is_file(): fail("CURRENT_VOLUME_PLAN_MISSING", plan_ref)
        volume_from = int(current_volume.get("chapter_from", 0) or 0)
        volume_to = int(current_volume.get("chapter_to", 0) or 0)
        terminal_volume = current_volume.get("terminal_volume") is True
        if book_complete:
            if not terminal_volume:
                fail("BOOK_COMPLETE_REQUIRES_TERMINAL_VOLUME")
            if formal_until != volume_to:
                fail("BOOK_COMPLETE_NOT_AT_VOLUME_END", {"formal_until": formal_until, "volume_to": volume_to})
            if state.get("terminal_volume_id") != current_volume_id:
                fail("BOOK_COMPLETE_TERMINAL_VOLUME_ID_MISMATCH", {
                    "state": state.get("terminal_volume_id"), "pointer": current_volume_id,
                })
            expected_terminal = f"CH{formal_until:03d}"
            if state.get("terminal_chapter") != expected_terminal:
                fail("BOOK_COMPLETE_TERMINAL_CHAPTER_MISMATCH", {
                    "expected": expected_terminal, "actual": state.get("terminal_chapter"),
                })
            if state.get("chapter_production_authorized") is not False:
                fail("BOOK_COMPLETE_CHAPTER_PRODUCTION_MUST_BE_BLOCKED")
            if volume_pointer.get("next_volume") is not None:
                fail("BOOK_COMPLETE_TERMINAL_VOLUME_HAS_NEXT_VOLUME")
            if list(volume_pointer.get("future_volumes") or []):
                fail("BOOK_COMPLETE_TERMINAL_VOLUME_HAS_FUTURE_VOLUMES")
        range_semantics = str(current_volume.get("chapter_range_semantics") or "")
        rolling_detail_horizon = range_semantics in {
            "ROLLING_DETAIL_HORIZON_NOT_VOLUME_LENGTH_QUOTA",
            "ROLLING_DETAIL_HORIZON_ONLY",
            "ROLLING_ESTIMATE_NOT_QUOTA",  # 4.2.0 owner-approved compressed volume plan
        }
        if rank >= 7 and not _next_chapter_within_scope(
            phase=phase, formal_until=progress_until, first=volume_from, last=volume_to,
            terminal_complete=book_complete, rolling_detail_horizon=rolling_detail_horizon,
        ):
            fail("NEXT_CHAPTER_OUTSIDE_CURRENT_VOLUME", {"next": formal_until + 1, "volume": current_volume})
        if phase == "P8_ROLLING_DETAIL":
            next_volume = volume_pointer.get("next_volume")
            if not isinstance(next_volume, dict):
                fail("ROLLING_DETAIL_NEXT_VOLUME_POINTER_MISSING")
            next_volume_id = str(next_volume.get("volume_id") or "")
            next_plan_ref = str(next_volume.get("plan_ref") or "")
            try:
                next_volume_from = int(next_volume.get("chapter_from", 0) or 0)
            except (TypeError, ValueError):
                next_volume_from = 0
            if not next_volume_id or not next_plan_ref or next_volume_from != formal_until + 1:
                fail("ROLLING_DETAIL_NEXT_VOLUME_POINTER_INVALID", {
                    "next": formal_until + 1,
                    "next_volume": next_volume,
                })
            if not (project / next_plan_ref).is_file():
                fail("ROLLING_DETAIL_NEXT_VOLUME_PLAN_MISSING", next_plan_ref)
            expected_transition = {
                "from_volume_id": current_volume_id,
                "to_volume_id": next_volume_id,
                "next_volume_plan_ref": next_plan_ref,
                "trigger_chapter": f"CH{formal_until:03d}",
                "next_chapter": expected_next,
            }
            if state.get("rolling_detail_transition") != expected_transition:
                fail("ROLLING_DETAIL_TRANSITION_BINDING_INVALID", {
                    "expected": expected_transition,
                    "actual": state.get("rolling_detail_transition"),
                })
            if state.get("chapter_production_authorized") is not False:
                fail("ROLLING_DETAIL_CHAPTER_PRODUCTION_MUST_BE_BLOCKED")

    if rank >= 6:
        stage_ref = state.get("current_story_stage_ref")
        if not stage_ref or not (project / stage_ref).is_file(): fail("CURRENT_STORY_STAGE_MISSING", stage_ref)
        stage = read_json(project / stage_ref); current_story_stage_id = stage.get("stage_id")
        if current_story_stage_id != state.get("current_story_stage_id") or stage.get("volume_id") != state.get("current_volume_id"): fail("CURRENT_STORY_STAGE_ID_OR_VOLUME_MISMATCH")
        chapter_range = stage.get("chapter_range") or {}
        stage_from = int(chapter_range.get("from", 0) or 0)
        stage_to = int(chapter_range.get("to", 0) or 0)
        if rank >= 7 and not _next_chapter_within_scope(
            phase=phase, formal_until=progress_until, first=stage_from, last=stage_to,
            terminal_complete=book_complete,
        ):
            fail("NEXT_CHAPTER_OUTSIDE_CURRENT_STORY_STAGE", {"next": formal_until + 1, "range": chapter_range})
        seven_keys = [f"step_{i}_{name}" for i, name in [(1,"goal"),(2,"obstacles"),(3,"effort"),(4,"payoff"),(5,"surprise"),(6,"reversal"),(7,"ending")]]
        # Existing 4.2.0 stage artifacts are goal/chapter_plan/payoff packets.
        # Keep their human-approved shape intact across the forward-only patch.
        migrated_420 = project / "工程元数据/WORKFLOW_4_2_0_MIGRATION.json"
        stage_420 = False
        if workflow_version == "4.2.1" and state_version == "4.2.0" and migrated_420.is_file():
            mig = read_json(migrated_420)
            stage_420 = mig.get("project_id") == state.get("project_id") and mig.get("result") == "PASS"
        if stage_420:
            if not all(stage.get(k) for k in ("stage_id", "volume_id", "goal", "chapter_plan", "payoff")):
                fail("STORY_STAGE_420_CHAPTER_PLAN_INCOMPLETE")
        elif any(key not in stage for key in seven_keys) or stage.get("status") != "STORY_STAGE_LOCKED":
            fail("STORY_STAGE_SEVEN_STEP_INCOMPLETE", seven_keys)

    boundary = state.get("migration_boundary"); origin_ref = state.get("current_origin_receipt_ref"); origin = None
    if boundary:
        last_match = re.fullmatch(r"CH(\d{3})", str(boundary.get("last_historical_chapter") or "")); first_match = re.fullmatch(r"CH(\d{3})", str(boundary.get("first_current_workflow_chapter") or ""))
        if not last_match or not first_match: fail("WORKFLOW_MIGRATION_BOUNDARY_FORMAT_INVALID", boundary)
        last_historical = int(last_match.group(1)); first_current = int(first_match.group(1))
        if first_current != last_historical + 1 or last_historical > max(formal_until, draft_until): fail("WORKFLOW_MIGRATION_BOUNDARY_MISMATCH", {"boundary": boundary, "formal_until": formal_until, "draft_until": draft_until})
        migration_ref = state.get("workflow_migration_ref")
        if not migration_ref or not (project / migration_ref).is_file(): fail("WORKFLOW_MIGRATION_RECEIPT_MISSING", migration_ref)
        receipt = read_json(project / migration_ref)
        receipt_from = receipt.get("from_workflow") or receipt.get("from_workflow_version")
        receipt_to = receipt.get("to_workflow") or receipt.get("to_workflow_version")
        historical_version = str(state.get("workflow_version") or static.get("workflow_version") or "")
        if (
            receipt.get("project_id") != state.get("project_id")
            or receipt_from != historical_version
            or receipt_to not in compatible_versions
            or receipt.get("migration_boundary") != boundary
        ):
            fail("WORKFLOW_MIGRATION_RECEIPT_VERSION_MISMATCH")
        if origin_ref: fail("PROJECT_CANNOT_HAVE_BOTH_MIGRATION_AND_CURRENT_ORIGIN")
    elif origin_ref:
        origin_path = project / str(origin_ref)
        if not origin_path.is_file(): fail("CURRENT_ORIGIN_RECEIPT_MISSING", origin_ref)
        origin = read_json(origin_path)
        historical_version = str(state.get("workflow_version") or static.get("workflow_version") or state_version)
        if origin.get("receipt_type") != "CURRENT_WORKFLOW_PROJECT_ORIGIN" or origin.get("project_id") != state.get("project_id") or origin.get("workflow_version") != historical_version or origin.get("first_current_workflow_chapter") != "CH001" or origin.get("created_from_current_workflow") is not True: fail("CURRENT_ORIGIN_RECEIPT_INVALID")
    elif formal_until > 0 or rank >= 7:
        fail("PROJECT_WITHOUT_MIGRATION_OR_CURRENT_ORIGIN_RECEIPT")

    print(json.dumps({
        "result": "PASS", "workflow_version": workflow_version, "project_workflow_version": state_version,
        "project_ruleset_id": state_ruleset, "current_runtime_ruleset_id": current_ruleset,
        "project_id": state.get("project_id"), "phase": phase, "phase_rank": rank, "formal_until": formal_until,
        "next_chapter": next_chapter or None, "current_volume_id": current_volume_id,
        "current_story_stage_id": current_story_stage_id, "migration_boundary": boundary,
        "current_origin": origin.get("receipt_type") if origin else None, "new_project_3_1_artifacts_required": created_current,
    }, ensure_ascii=False, indent=2))

if __name__ == "__main__": main()