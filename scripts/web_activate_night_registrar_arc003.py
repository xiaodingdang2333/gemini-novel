#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"


def main() -> None:
    novelty = (PROJECT / "ARC审计/PLOT_NOVELTY_REVIEW_ARC003_PREWRITE.md").read_text(encoding="utf-8")
    arc = (PROJECT / "L3_ARC状态/ARC003.md").read_text(encoding="utf-8")
    if "结果：NOVELTY_PASS" not in novelty or "status：ACTIVE_PREWRITE_PASS_CH025_CONTRACT_REQUIRED" not in arc:
        raise SystemExit("ARC003 prewrite gate not PASS")
    for rel in ["L2_分卷状态/VOL02.md", "L4_热状态/HOT_CH025_CH034.md"]:
        if not (PROJECT / rel).exists():
            raise SystemExit(f"missing {rel}")

    receipt = {
        "schema_version": "1.0",
        "receipt_id": "YB-HJ-ARC003-PREWRITE-READY-20260713",
        "project": "夜班户籍员：我给非人办身份证",
        "arc": "ARC003",
        "novelty_review_ref": "ARC审计/PLOT_NOVELTY_REVIEW_ARC003_PREWRITE.md",
        "arc_state_ref": "L3_ARC状态/ARC003.md",
        "volume_state_ref": "L2_分卷状态/VOL02.md",
        "hot_state_ref": "L4_热状态/HOT_CH025_CH034.md",
        "novelty_result": "PASS",
        "write_gate": "ALLOWED_FROM_CH025",
        "next_action": "BUILD_CH025_CONTRACT_AND_WRITE_CH025_INCITING_CASE",
        "created_at": "2026-07-13"
    }
    path = PROJECT / "检查点/ARC003_PREWRITE_READY_20260713.json"
    path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    current_path = ROOT / "CURRENT.json"
    current = json.loads(current_path.read_text(encoding="utf-8"))
    novel = current["novels"]["night-registrar-001"]
    novel.update({
        "status": "CH001_CH024_CANONICAL_READY_VOL01_CLOSED_ARC003_ACTIVE_CH025_NEXT",
        "current_volume_id": "VOL02",
        "current_arc_id": "ARC003",
        "next_action": "BUILD_CH025_CONTRACT_AND_WRITE_CH025",
        "arc003_prewrite_receipt_ref": "novels/夜班户籍员：我给非人办身份证/检查点/ARC003_PREWRITE_READY_20260713.json"
    })
    task = current["current_task"]
    task.update({
        "status": "READY_TO_RESUME",
        "type": "NIGHT_REGISTRAR_ARC003_CONTINUE",
        "phase": "ARC003_PREWRITE_PASS_CH025_CONTRACT_REQUIRED",
        "current_volume_id": "VOL02",
        "current_arc_id": "ARC003",
        "next_action": "BUILD_CH025_CONTRACT_AND_WRITE_CH025",
        "arc003_prewrite_receipt_ref": "novels/夜班户籍员：我给非人办身份证/检查点/ARC003_PREWRITE_READY_20260713.json"
    })
    current["short_command_protocol"]["current_required_terminal_state"] = "CH025_WRITTEN_AND_CLOSED_OR_EXPLICIT_GATE_FAILURE"
    current["execution_policy"]["scoped_execution_gates"]["night-registrar-001"].update({
        "prose_gate": "ALLOWED_FROM_CH025_AFTER_ARC003_PREWRITE_PASS",
        "arc_gate": "ARC003_ACTIVE_CH025_ALLOWED"
    })
    current["updated_at"] = "2026-07-13"
    current_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    router_path = PROJECT / "00_作品总控.md"
    router = router_path.read_text(encoding="utf-8")
    router = re.sub(r"current_arc_id：[^\n]+", "current_arc_id：ARC003  ", router, count=1)
    router = re.sub(r"current_hot_state_id：[^\n]+", "current_hot_state_id：HOT_CH025_CH034  ", router, count=1)
    router = re.sub(r"current_contract_id：[^\n]+", "current_contract_id：PENDING_CONTRACT_CH025  ", router, count=1)
    router = re.sub(r"next_action：[^\n]+", "next_action：BUILD_CH025_CONTRACT_AND_WRITE_CH025", router, count=1)
    router = router.replace("arc_state：ARC003_PREWRITE_REQUIRED", "arc_state：ARC003_ACTIVE_CH025_CONTRACT_REQUIRED")
    router = router.replace("next_story_route：ARC003_HOSPITAL_PATIENT_IDENTITY_AND_MEDICAL_PERMISSION", "next_story_route：CH025_MEDICAL_CONTINUITY_ANCHOR_FIRST_CASE")
    router_path.write_text(router, encoding="utf-8")

    registry_path = PROJECT / "工程元数据/QUALITY_GATE_REGISTRY.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry.update({
        "route_gate": "CH025_PRODUCTION_ALLOWED_AFTER_ARC003_PREWRITE_PASS",
        "next_required_action": "BUILD_CH025_CONTRACT_AND_WRITE_CH025",
        "arc003_prewrite_receipt_ref": "检查点/ARC003_PREWRITE_READY_20260713.json"
    })
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
