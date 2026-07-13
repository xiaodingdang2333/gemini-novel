#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Repair a cross-project CURRENT.json pointer overwrite after Night Registrar CH020 re-audit."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURRENT_PATH = ROOT / "CURRENT.json"
FINALIZER_PATH = ROOT / "scripts/web_finalize_night_registrar_creative_craft_reaudit_ch016_ch020.py"
INCIDENT_PATH = ROOT / "novels/夜班户籍员：我给非人办身份证/audits/CROSS_PROJECT_CURRENT_POINTER_REPAIR_CH020_20260713.json"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


current = read_json(CURRENT_PATH)
night = current["novels"]["night-registrar-001"]
border = current["novels"]["border-granary-001"]

if night.get("reaudited_until") != 20:
    raise SystemExit("Night Registrar CH020 progress is not present; refusing pointer repair")
if border.get("reaudited_until") != 10:
    raise SystemExit("Border Granary safe checkpoint changed; refusing automatic pointer repair")
if current.get("current_task", {}).get("project_id") != "border-granary-001":
    raise SystemExit("Global current task is not Border Granary; refusing automatic pointer repair")

current["current_task"] = {
    "status": "IN_PROGRESS",
    "type": "BORDER_GRANARY_FULL_CREATIVE_CRAFT_REAUDIT",
    "phase": "CH001_CH010_PASS_SESSION_ROTATION_REQUIRED_CH011_NEXT",
    "selected_title": "六零边疆：我把荒漠修成粮仓",
    "project_id": "border-granary-001",
    "project_path": "novels/六零边疆：我把荒漠修成粮仓",
    "execution_origin": "web_chatgpt",
    "execution_owner": "web_chatgpt",
    "ownership_entry_event": "USER_AUTHORIZED_FULL_CREATIVE_CRAFT_REAUDIT_IN_WEB_CHATGPT",
    "working_branch": "chatgpt/full-creative-craft-reaudit-border-granary-20260713",
    "active_branch_or_ref": "chatgpt/full-creative-craft-reaudit-border-granary-20260713",
    "server_writing_dependency": False,
    "server_listener_scope": ["market_sample_book_download", "sample_packet_upload", "fanqie_draft_box_upload"],
    "canonical_formal_until": 60,
    "formal_until": 60,
    "historical_ready_until": 60,
    "latest_historical_handoff_ref": "novels/六零边疆：我把荒漠修成粮仓/handoff/SESSION_HANDOFF_CH001_CH060_READY_20260709.json",
    "handoff_path": "novels/六零边疆：我把荒漠修成粮仓/handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH010_PASS_20260713.json",
    "creative_craft_profile_ref": "novels/六零边疆：我把荒漠修成粮仓/工程元数据/CREATIVE_CRAFT_PROFILE.json",
    "creative_craft_profile_blob_sha": "53df5630d770c59a1091c06ccec643b43ec19af0",
    "creative_craft_task_ref": "novels/六零边疆：我把荒漠修成粮仓/工程元数据/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH060_20260713.json",
    "creative_craft_registry_ref": "novels/六零边疆：我把荒漠修成粮仓/工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json",
    "reaudit_scope": "CH001-CH060",
    "whole_book_diagnostic_status": "PROVISIONAL_MACRO_BASELINE_CH001_CH010_BODY_COMPLETE",
    "active_batch": "CH011-CH015",
    "completed_batches": ["CH001-CH005", "CH006-CH010"],
    "completed_deep_audits": ["CH001-CH010"],
    "reaudited_until": 10,
    "next_action": "OPEN_NEW_CHAT_AND_RESUME_CREATIVE_CRAFT_REAUDIT_FROM_CH011",
    "publication_upload_status": "BLOCKED_PENDING_FULL_REAUDIT_PASS",
    "prose_production_status": "REVIEW_AND_REPAIR_ALLOWED_NEW_CHAPTERS_PAUSED",
    "session_rotation_required": True,
    "safe_checkpoint": "novels/六零边疆：我把荒漠修成粮仓/检查点/CREATIVE_CRAFT_RANGE_VALIDATION_CH001_CH010_20260713.json",
    "next_batch_start": "CH011"
}
current["updated_at"] = "2026-07-13"
write_json(CURRENT_PATH, current)

text = FINALIZER_PATH.read_text(encoding="utf-8")
old = '''    current_task = current["current_task"]
    current_task.update({
        "phase": "CH001_CH020_PASS_CH021_CH025_REVIEW_NEXT",
        "handoff_path": str((PROJECT / handoff_ref).relative_to(ROOT)),
        "creative_craft_profile_blob_sha": profile_sha,
        "active_batch": "CH021-CH025",
        "completed_batches": ["CH001-CH005", "CH006-CH010", "CH011-CH015", "CH016-CH020"],
        "reaudited_until": 20,
        "next_action": "FORMAL_REVIEW_CH021_CH025",
    })'''
new = '''    current_task = current["current_task"]
    if current_task.get("project_id") == "night-registrar-001":
        current_task.update({
            "phase": "CH001_CH020_PASS_CH021_CH025_REVIEW_NEXT",
            "handoff_path": str((PROJECT / handoff_ref).relative_to(ROOT)),
            "creative_craft_profile_blob_sha": profile_sha,
            "active_batch": "CH021-CH025",
            "completed_batches": ["CH001-CH005", "CH006-CH010", "CH011-CH015", "CH016-CH020"],
            "reaudited_until": 20,
            "next_action": "FORMAL_REVIEW_CH021_CH025",
        })'''
if old not in text:
    raise SystemExit("Expected unguarded Night Registrar current_task block not found")
FINALIZER_PATH.write_text(text.replace(old, new, 1), encoding="utf-8")

incident = {
    "schema_version": "1.0",
    "gate": "CROSS_PROJECT_CURRENT_POINTER_REPAIR_V1",
    "detected_after_commit": "f19ff665e948f70ace11de739963d0d1bd67691f",
    "night_registrar_state_preserved": {
        "reaudited_until": night["reaudited_until"],
        "active_batch": night["active_reaudit_batch"],
        "latest_handoff_ref": night["latest_handoff_ref"]
    },
    "global_task_owner_preserved": "border-granary-001",
    "corruption": "Night Registrar finalizer updated shared current_task fields after another session had selected Border Granary.",
    "repair_actions": [
        "Restored the exact Border Granary CH001-CH010 safe-checkpoint current_task payload.",
        "Kept Night Registrar project-local CH001-CH020 PASS state and handoff unchanged.",
        "Added a project_id guard so the Night Registrar CH016-CH020 finalizer cannot overwrite another project's current_task."
    ],
    "result": "PASS",
    "repaired_at": "2026-07-13"
}
write_json(INCIDENT_PATH, incident)
print("Cross-project CURRENT pointer repair: PASS")
