#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import json, re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"novels/夜班户籍员：我给非人办身份证"


def main():
    novelty=(PROJECT/"ARC审计/PLOT_NOVELTY_REVIEW_ARC004_PREWRITE.md").read_text(encoding="utf-8")
    arc3=(PROJECT/"L3_ARC状态/ARC003.md").read_text(encoding="utf-8")
    arc4=(PROJECT/"L3_ARC状态/ARC004.md").read_text(encoding="utf-8")
    if "结果：NOVELTY_PASS" not in novelty:raise SystemExit("ARC004 novelty not pass")
    if "status：CLOSED_CH034_PAYOFF_COMPLETE" not in arc3:raise SystemExit("ARC003 not closed")
    if "status：ACTIVE_PREWRITE_PASS_CH035_CONTRACT_REQUIRED" not in arc4:raise SystemExit("ARC004 state invalid")
    receipt={"schema_version":"1.0","receipt_id":"YB-HJ-ARC004-PREWRITE-READY-20260713","project":"夜班户籍员：我给非人办身份证","arc":"ARC004","novelty_review_ref":"ARC审计/PLOT_NOVELTY_REVIEW_ARC004_PREWRITE.md","arc_state_ref":"L3_ARC状态/ARC004.md","hot_state_ref":"L4_热状态/HOT_CH035_CH046.md","entry_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH034_R1_WEB_20260713.json","novelty_result":"PASS","write_gate":"ALLOWED_FROM_CH035","next_action":"BUILD_CH035_CONTRACT_AND_WRITE_CH035_INCITING_CASE","created_at":"2026-07-13"}
    path=PROJECT/"检查点/ARC004_PREWRITE_READY_20260713.json";path.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    currentp=ROOT/"CURRENT.json";current=json.loads(currentp.read_text(encoding="utf-8"));novel=current["novels"]["night-registrar-001"];novel.update({"status":"CH001_CH034_CANONICAL_READY_ARC004_ACTIVE_CH035_NEXT","current_arc_id":"ARC004","next_action":"BUILD_CH035_CONTRACT_AND_WRITE_CH035","arc004_prewrite_receipt_ref":"novels/夜班户籍员：我给非人办身份证/检查点/ARC004_PREWRITE_READY_20260713.json"});task=current["current_task"];task.update({"status":"READY_TO_RESUME","type":"NIGHT_REGISTRAR_ARC004_CONTINUE","phase":"ARC004_PREWRITE_PASS_CH035_CONTRACT_REQUIRED","current_arc_id":"ARC004","next_action":"BUILD_CH035_CONTRACT_AND_WRITE_CH035","arc004_prewrite_receipt_ref":"novels/夜班户籍员：我给非人办身份证/检查点/ARC004_PREWRITE_READY_20260713.json"});current["short_command_protocol"]["current_required_terminal_state"]="CH035_WRITTEN_AND_CLOSED_OR_EXPLICIT_GATE_FAILURE";current["execution_policy"]["scoped_execution_gates"]["night-registrar-001"].update({"prose_gate":"ALLOWED_FROM_CH035_AFTER_ARC004_PREWRITE_PASS","arc_gate":"ARC004_ACTIVE_CH035_ALLOWED"});current["updated_at"]="2026-07-13";currentp.write_text(json.dumps(current,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    routerp=PROJECT/"00_作品总控.md";router=routerp.read_text(encoding="utf-8");router=re.sub(r"current_arc_id：[^\n]+","current_arc_id：ARC004  ",router,count=1);router=re.sub(r"current_hot_state_id：[^\n]+","current_hot_state_id：HOT_CH035_CH046  ",router,count=1);router=re.sub(r"current_contract_id：[^\n]+","current_contract_id：PENDING_CONTRACT_CH035  ",router,count=1);router=re.sub(r"next_action：[^\n]+","next_action：BUILD_CH035_CONTRACT_AND_WRITE_CH035",router,count=1);router=router.replace("arc_state：ARC003_CLOSED_ARC004_PREWRITE_REQUIRED","arc_state：ARC004_ACTIVE_CH035_CONTRACT_REQUIRED");router=router.replace("next_story_route：ARC004_RECORD_LEVEL_CITY_BLACKLIST_GOVERNANCE","next_story_route：CH035_FIRST_DEAD_BUT_WORKING_RECORD");routerp.write_text(router,encoding="utf-8")
    regp=PROJECT/"工程元数据/QUALITY_GATE_REGISTRY.json";reg=json.loads(regp.read_text(encoding="utf-8"));reg.update({"route_gate":"CH035_PRODUCTION_ALLOWED_AFTER_ARC004_PREWRITE_PASS","next_required_action":"BUILD_CH035_CONTRACT_AND_WRITE_CH035","arc004_prewrite_receipt_ref":"检查点/ARC004_PREWRITE_READY_20260713.json"});regp.write_text(json.dumps(reg,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":main()
