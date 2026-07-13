#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
PROJECT_PATH = "novels/夜班户籍员：我给非人办身份证"
HANDOFF_REF = f"{PROJECT_PATH}/handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_PASS_20260713.json"
RECEIPT_REF = f"{PROJECT_PATH}/检查点/ARC004_PREWRITE_READY_20260713.json"


def main() -> None:
    novelty = (PROJECT / "ARC审计/PLOT_NOVELTY_REVIEW_ARC004_PREWRITE.md").read_text(encoding="utf-8")
    arc3 = (PROJECT / "L3_ARC状态/ARC003.md").read_text(encoding="utf-8")
    arc4 = (PROJECT / "L3_ARC状态/ARC004.md").read_text(encoding="utf-8")
    handoff = json.loads((PROJECT / "handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_PASS_20260713.json").read_text(encoding="utf-8"))

    if "结果：NOVELTY_PASS" not in novelty:
        raise SystemExit("ARC004 novelty not pass")
    if "status：CLOSED_CH034_PAYOFF_COMPLETE" not in arc3:
        raise SystemExit("ARC003 not closed")
    if "status：ACTIVE_PREWRITE_PASS_CH035_CONTRACT_REQUIRED" not in arc4:
        raise SystemExit("ARC004 state invalid")
    if handoff.get("status") != "CH001_CH034_FULL_PASS" or handoff.get("final_result") != "PASS":
        raise SystemExit("full creative craft reaudit handoff not pass")

    receipt = {
        "schema_version": "1.0",
        "receipt_id": "YB-HJ-ARC004-PREWRITE-READY-20260713",
        "project": "夜班户籍员：我给非人办身份证",
        "execution_origin": "web_chatgpt",
        "execution_owner": "web_chatgpt",
        "arc": "ARC004",
        "novelty_review_ref": "ARC审计/PLOT_NOVELTY_REVIEW_ARC004_PREWRITE.md",
        "arc_state_ref": "L3_ARC状态/ARC004.md",
        "hot_state_ref": "L4_热状态/HOT_CH035_CH046.md",
        "entry_snapshot_ref": "状态快照/STATE_SNAPSHOT_CH034_R1_WEB_20260713.json",
        "historical_reaudit_handoff_ref": "handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_PASS_20260713.json",
        "historical_reaudit_result": "PASS_CH001_CH034",
        "novelty_result": "PASS",
        "write_gate": "ALLOWED_FROM_CH035",
        "next_action": "BUILD_CH035_CONTRACT_AND_WRITE_CH035_INCITING_CASE",
        "created_at": "2026-07-13",
    }
    receipt_path = PROJECT / "检查点/ARC004_PREWRITE_READY_20260713.json"
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    current_path = ROOT / "CURRENT.json"
    current = json.loads(current_path.read_text(encoding="utf-8"))
    novel = current["novels"]["night-registrar-001"]
    novel.update(
        {
            "status": "CH001_CH034_CANONICAL_READY_ARC004_ACTIVE_CH035_NEXT",
            "current_volume_id": "VOL02",
            "current_arc_id": "ARC004",
            "next_action": "BUILD_CH035_CONTRACT_AND_WRITE_CH035",
            "arc004_prewrite_receipt_ref": RECEIPT_REF,
            "session_rotation_required": False,
            "session_rotation_checkpoint": RECEIPT_REF,
            "prose_production_status": "ALLOWED_FROM_CH035_AFTER_ARC004_PREWRITE_PASS",
            "execution_origin": "web_chatgpt",
            "execution_owner": "web_chatgpt",
            "ownership_started_at": "2026-07-13",
            "ownership_entry_event": "USER_RESUMED_NIGHT_REGISTRAR_ARC004_IN_WEB_CHATGPT",
            "working_branch": "main",
        }
    )
    current["current_task"] = {
        "status": "READY_TO_RESUME",
        "type": "NIGHT_REGISTRAR_ARC004_CONTINUE",
        "phase": "ARC004_PREWRITE_PASS_CH035_CONTRACT_REQUIRED",
        "selected_title": "夜班户籍员：我给非人办身份证",
        "project_id": "night-registrar-001",
        "project_path": PROJECT_PATH,
        "execution_origin": "web_chatgpt",
        "execution_owner": "web_chatgpt",
        "ownership_entry_event": "USER_RESUMED_NIGHT_REGISTRAR_ARC004_IN_WEB_CHATGPT",
        "working_branch": "main",
        "active_branch_or_ref": "main",
        "server_writing_dependency": False,
        "server_listener_scope": [
            "market_sample_book_download",
            "sample_packet_upload",
            "fanqie_draft_box_upload",
        ],
        "canonical_formal_until": 34,
        "formal_until": 34,
        "historical_ready_until": 34,
        "handoff_path": HANDOFF_REF,
        "creative_craft_profile_ref": novel["creative_craft_profile_ref"],
        "creative_craft_profile_blob_sha": novel["creative_craft_profile_blob_sha"],
        "current_volume_id": "VOL02",
        "current_arc_id": "ARC004",
        "arc004_prewrite_receipt_ref": RECEIPT_REF,
        "next_action": "BUILD_CH035_CONTRACT_AND_WRITE_CH035",
        "publication_upload_status": "BLOCKED_PENDING_PUBLICATION_SETUP",
        "prose_production_status": "ALLOWED_FROM_CH035_AFTER_ARC004_PREWRITE_PASS",
        "session_rotation_required": False,
        "safe_checkpoint": RECEIPT_REF,
        "next_chapter": "CH035",
    }
    current["short_command_protocol"]["current_required_terminal_state"] = "CH035_WRITTEN_AND_CLOSED_OR_EXPLICIT_GATE_FAILURE"
    current["execution_policy"]["scoped_execution_gates"]["night-registrar-001"].update(
        {
            "historical_reaudit_gate": "SATISFIED_CH001_CH034_FULL_PASS",
            "prose_gate": "ALLOWED_FROM_CH035_AFTER_ARC004_PREWRITE_PASS",
            "arc_gate": "ARC004_ACTIVE_CH035_ALLOWED",
            "session_rotation_gate": "SATISFIED_NEW_CHAT_ARC004_PREWRITE_PASS",
        }
    )
    current["updated_at"] = "2026-07-13"
    current_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    router_path = PROJECT / "00_作品总控.md"
    router = router_path.read_text(encoding="utf-8")
    router = re.sub(r"canonical_formal_until：[^\n]+", "canonical_formal_until：34  ", router, count=1)
    router = re.sub(r"formal_until：[^\n]+", "formal_until：34  ", router, count=1)
    router = re.sub(r"current_arc_id：[^\n]+", "current_arc_id：ARC004  ", router, count=1)
    router = re.sub(r"current_hot_state_id：[^\n]+", "current_hot_state_id：HOT_CH035_CH046  ", router, count=1)
    router = re.sub(r"current_contract_id：[^\n]+", "current_contract_id：PENDING_CONTRACT_CH035  ", router, count=1)
    router = re.sub(r"next_action：[^\n]+", "next_action：BUILD_CH035_CONTRACT_AND_WRITE_CH035", router, count=1)
    router = router.replace("arc_state：ARC003_CLOSED_ARC004_PREWRITE_REQUIRED", "arc_state：ARC004_ACTIVE_CH035_CONTRACT_REQUIRED")
    router = router.replace("next_story_route：ARC004_RECORD_LEVEL_CITY_BLACKLIST_GOVERNANCE", "next_story_route：CH035_FIRST_DEAD_BUT_WORKING_RECORD")
    router_path.write_text(router, encoding="utf-8")

    registry_path = PROJECT / "工程元数据/QUALITY_GATE_REGISTRY.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry.update(
        {
            "registry_status": "FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_PASS_ARC004_ACTIVE",
            "production_ready": True,
            "route_gate": "CH035_PRODUCTION_ALLOWED_AFTER_ARC004_PREWRITE_PASS",
            "next_required_action": "BUILD_CH035_CONTRACT_AND_WRITE_CH035",
            "arc004_prewrite_receipt_ref": "检查点/ARC004_PREWRITE_READY_20260713.json",
            "full_creative_craft_reaudit_handoff_ref": "handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_PASS_20260713.json",
            "full_creative_craft_reaudit_result": "PASS",
        }
    )
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
