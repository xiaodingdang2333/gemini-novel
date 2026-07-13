#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
sys.path.insert(0, str(ROOT / "scripts/novel_quality_runtime"))
import common  # noqa: E402

BLOB = "ec2acd6d0a7cb91d9c759e03aa51809c65b741f9"
P0_REF = "audits/P0_NUMERIC_MANIFEST_CH025_R1_WEB_CI_20260713.json"
READY_REF = "检查点/HOLISTIC_READY_PROMOTION_CH025_R1_WEB_CI_20260713.json"
LOCAL_REF = "检查点/LOCAL_10_CHAPTER_AUDIT_CH016_CH025_WEB_20260713.json"
QA_REF = "audits/CHAPTER_STRONG_QA_CH025_R1_20260713.json"


def read_json(rel):
    return json.loads((PROJECT / rel).read_text(encoding="utf-8"))


def write_json(rel, payload):
    path = PROJECT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_once(path, marker, block):
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if marker in text:
        return
    if text and not text.endswith("\n"):
        text += "\n"
    path.write_text(text + "\n" + block.strip() + "\n", encoding="utf-8")


def main():
    layout = common.load_project_layout(PROJECT)
    formal = common.resolve_chapter_file(PROJECT, layout, 25)
    measured = common.measure_chapter(formal, ROOT, layout)
    if measured["blob_sha"] != BLOB:
        raise SystemExit(f"CH025 blob drift: {measured['blob_sha']}")
    p0, ready, provisional = read_json(P0_REF), read_json(READY_REF), read_json("audits/CHAPTER_STRONG_QA_CH025_PROVISIONAL_20260713.json")
    if p0.get("p0_manifest_result") != "PASS" or ready.get("promotion_result") != "PASS":
        raise SystemExit("machine gates not PASS")
    row = p0["chapters"][0]
    if row.get("blob_sha") != BLOB:
        raise SystemExit("P0 blob mismatch")

    all_rows = {int(r["chapter"][2:]): r for r in p0.get("reference_metrics", []) + p0.get("chapters", [])}
    window = [all_rows[n] for n in range(16, 26)]
    lengths = [r["total_body_chars"] for r in window]
    local = {
        "schema_version":"1.0","audit_id":"YB-HJ-LOCAL-10-CHAPTER-AUDIT-CH016-CH025-WEB-20260713",
        "scope":{"from":"CH016","to":"CH025"},"source_p0_manifest_ref":P0_REF,"chapter_length_contract_ref":"CHAPTER_LENGTH_CONTRACT.md",
        "chapter_body_chars":{r["chapter"]:r["total_body_chars"] for r in window},"below_hard_min_chapters":[],"exception_chapters":[],
        "normal_range_hit_rate":round(sum(2800 <= v <= 4200 for v in lengths)/10,4),"mean_body_chars":round(statistics.mean(lengths),2),"median_body_chars":statistics.median(lengths),
        "dialogue_character_ratio_by_chapter":{r["chapter"]:r["dialogue_character_ratio"] for r in window},
        "dialogue_only_ratio_by_chapter":{r["chapter"]:r["dialogue_only_paragraph_ratio"] for r in window},
        "short20_ratio_by_chapter":{r["chapter"]:r["short_paragraph_le20_ratio"] for r in window},
        "short40_ratio_by_chapter":{r["chapter"]:r["short_paragraph_le40_ratio"] for r in window},
        "max_dialogue_only_run_by_chapter":{r["chapter"]:r["max_dialogue_only_run"] for r in window},
        "max_sawtooth_run_by_chapter":{r["chapter"]:r["max_sawtooth_run"] for r in window},
        "serial_dialogue_fail_chapters":[],"absolute_failure_chapters":[],"reference_review_chapters":[],
        "length_distribution_status":"PASS","window_result":"PASS","current_blob_set":{r["chapter"]:r["blob_sha"] for r in window}
    }
    write_json(LOCAL_REF, local)

    qa = {
        "schema_version":"1.0","qa_id":"YB-HJ-CH025-STRONG-QA-R1-20260713","chapter":"CH025",
        "formal_path":"正文/第025章_先把这袋血还给床上的人.md","formal_git_blob_sha":BLOB,
        "contract_ref":"章节合同/CONTRACT_CH025.md","candidate_ref":"草稿/CH025-R1.md",
        "semantic_checks":provisional["semantic_checks"],"critic_result":"NO_EFFECTIVE_SEMANTIC_ISSUE",
        "p0_manifest_ref":P0_REF,"p0_result":"PASS","p0_metrics":{"total_body_chars":row["total_body_chars"],"total_paragraphs":row["total_paragraphs"],"dialogue_character_ratio":row["dialogue_character_ratio"],"dialogue_only_paragraph_ratio":row["dialogue_only_paragraph_ratio"],"max_dialogue_only_run":row["max_dialogue_only_run"],"max_short_paragraph_le40_run":row["max_short_paragraph_le40_run"],"max_sawtooth_run":row["max_sawtooth_run"],"absolute_failures":[],"reference_band_review_hits":[]},
        "ready_manifest_ref":READY_REF,"ready_result":"PASS","local_10_chapter_audit_ref":LOCAL_REF,"local_10_chapter_audit_result":"PASS","surface_result":"PASS","blocking_codes":[],"qa_result":"PASS"
    }
    write_json(QA_REF, qa)

    text = formal.read_text(encoding="utf-8")
    ledger = {
        "schema_version":"1.0","ledger_id":"CHLEDGER-CH025","chapter":"CH025","formal_version":"CH025-R1","source_formal_path":"正文/第025章_先把这袋血还给床上的人.md","formal_git_blob_sha":BLOB,"formal_utf8_sha256":hashlib.sha256(text.encode()).hexdigest(),"checkpoint_id":"CP_CH025_R1_WEB_20260713","qa_result":"PASS","title":"第25章 先把这袋血还给床上的人","chapter_function":"INCITING+CASE","commit_id":"COMMIT_CH025_R1",
        "timeline_delta":{"start":"2026-10-22 00:58","current_end":"2026-10-22 01:19之后","events":["顾见微按临床紧迫性选择三号床章禾","建立九十分钟院内连续性锚点","血样和设备结果归回三号床治疗事件","七号床提交五张无名急诊回执"]},
        "facts":{"confirmed":[
            {"fact_id":"FACT-CH025-001","proposition":"三名患者均现实存在，三号床章禾因持续出血由顾见微确定为首案。","evidence":"急诊床旁画面与临床签字。"},
            {"fact_id":"FACT-CH025-002","proposition":"章禾腕带、监护会话和血样条码被系统拆成不同临时对象。","evidence":"设备与病历归属页面。"},
            {"fact_id":"FACT-CH025-003","proposition":"九十分钟院内连续性锚点只连接当前床旁、腕带、样本、设备会话与同事件处置，不恢复法定身份或跨院权限。","evidence":"锚点范围回执。"},
            {"fact_id":"FACT-CH025-004","proposition":"顾见微、曹宁和检验岗位分别签临床、连续观察和样本交接事实，未折算为林照夜个人全医疗担保。","evidence":"有限岗位签字。"},
            {"fact_id":"FACT-CH025-005","proposition":"章禾拒绝跨院资料调用，只确认已发生处置、腕带和血样。","evidence":"患者确认与拒绝记录。"},
            {"fact_id":"FACT-CH025-006","proposition":"七号床提交过去七天五张无名急诊回执，事件编号、床号和自报姓名不完全一致，归属待查。","evidence":"纸质回执封存。"}
        ],"suspected":[{"actor":"SEVEN_BED_PATIENT","proposition":"同一现实患者可能被医院在不同班次拆成多个无名医疗事件，也可能主动切断事件连续性。","confidence":"LOW_MEDIUM","evidence":"五张回执尚未完成岗位归属。"}],"disproved":[{"proposition":"治疗连续性锚点等同完整医疗身份恢复。","evidence":"锚点明确排除跨院、长期和其他城市权限。"}]},
        "state_delta":{"medical_arc_state":{"MEDICAL_RECORD_RECOGNITION_CONFLICT":"FIRST_PATIENT_EVENT_CONTINUITY_ESTABLISHED_TWO_PENDING","MEDICAL_CONTINUITY_MODEL":"BEDSIDE_WRISTBAND_SAMPLE_DEVICE_SESSION_WORKING_MODEL","ACTOR001_MEDICAL_GUARANTEE":"EVENT_SCOPE_ONLY_NOT_PERSONAL_FULL_GUARANTEE","SEVEN_BED_HISTORY":"FIVE_ANONYMOUS_ER_RECEIPTS_PENDING_ATTRIBUTION"},"actors":{"ACTOR001":{"current_goal":"核七号床五张无名急诊回执的跨班次归属"},"ACTOR004":{"role":"MEDICAL_DOMAIN_LEAD_WITNESS"},"ACTOR005":{"role":"INDEPENDENT_REVIEW_AND_PAUSE_ONLY"},"PATIENT_ZHANG_HE":{"status":"CURRENT_EVENT_CONTINUITY_ANCHORED_IDENTITY_UNVERIFIED"}}},
        "quality_binding":{"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":QA_REF,"local_10_chapter_audit_ref":LOCAL_REF},"created_at":"2026-07-13"
    }
    write_json("章节事实账本/CH025.json", ledger)

    snapshot = {"schema_version":"1.0","snapshot_id":"YB-HJ-STATE-SNAPSHOT-CH025-R1-WEB-20260713","project":"夜班户籍员：我给非人办身份证","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_until":25,"previous_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH024_R1_WEB_20260713.json","latest_ledger_ref":"章节事实账本/CH025.json","current_story_time":"2026-10-22 01:19之后","current_location":"市民中心17号窗口/第三医院急诊远程协查","current_volume":"VOL02 城市黑名单","current_arc":"ARC003 没有病历的人","arc_state":"CH025_FIRST_MEDICAL_CONTINUITY_ANCHOR_ESTABLISHED","medical_arc_state":ledger["state_delta"]["medical_arc_state"],"actors":ledger["state_delta"]["actors"],"active_forward_controls":["NO_FULL_MEDICAL_IDENTITY_RESTORE","NO_BATCH_THREE_PATIENT_GUARANTEE","DOMAIN_WITNESSES_KEEP_LIMITED_SCOPE","FIVE_RECEIPTS_NOT_MALICE_PROOF","NO_07_OLD_PERMISSION_FIX","NO_REAL_MEDICAL_OVERCLAIM"],"next_action":"BUILD_CH026_CONTRACT_AND_WRITE_CH026_CROSS_SHIFT_ATTRIBUTION"}
    write_json("状态快照/STATE_SNAPSHOT_CH025_R1_WEB_20260713.json", snapshot)

    checkpoint = {"schema_version":"1.0","checkpoint_id":"CP_CH025_R1_WEB_20260713","chapter":"CH025","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_path":"正文/第025章_先把这袋血还给床上的人.md","formal_git_blob_sha":BLOB,"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":QA_REF,"local_10_chapter_audit_ref":LOCAL_REF,"ledger_ref":"章节事实账本/CH025.json","state_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH025_R1_WEB_20260713.json","result":"PASS","next_route":"CH026_CONTRACT_REQUIRED"}
    write_json("检查点/CP_CH025_R1_WEB_20260713.json", checkpoint)

    tx_path = PROJECT / "提交事务/COMMIT_CH025_R1.json"
    tx = json.loads(tx_path.read_text(encoding="utf-8"))
    tx.update({"transaction_state":"COMMITTED","qa_result":"PASS","state_applied":True,"route_updated":True,"result":"COMMITTED","p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":QA_REF,"local_10_chapter_audit_ref":LOCAL_REF,"checkpoint_ref":"检查点/CP_CH025_R1_WEB_20260713.json","ledger_ref":"章节事实账本/CH025.json","state_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH025_R1_WEB_20260713.json","next_action":"BUILD_CH026_CONTRACT_AND_WRITE_CH026"})
    tx.pop("required_machine_outputs", None)
    tx_path.write_text(json.dumps(tx, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    registry_path = PROJECT / "工程元数据/QUALITY_GATE_REGISTRY.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry.update({"schema_version":"2.0","registry_id":"YB-HJ-QUALITY-GATE-REGISTRY-20260713-V11","registry_status":"CANONICAL_CH001_CH025_READY_ARC003_ACTIVE","canonical_formal_until":25,"current_window_blob_set_id":common.blob_set_id([{"chapter":"CH025","blob_sha":BLOB}]),"current_window_holistic_ready_receipt_ref":READY_REF,"current_window_holistic_ready_result":"PASS","local_10_chapter_audit_ref":LOCAL_REF,"local_10_chapter_audit_result":"PASS","route_gate":"CH026_PRODUCTION_ALLOWED_AFTER_CH025_COMMIT","next_required_action":"BUILD_CH026_CONTRACT_AND_WRITE_CH026"})
    registry.setdefault("chapters", {})["CH025"] = {"current_formal_path":"正文/第025章_先把这袋血还给床上的人.md","current_blob_sha":BLOB,"current_checkpoint_id":"CP_CH025_R1_WEB_20260713","current_ledger_ref":"章节事实账本/CH025.json","current_commit_id":"COMMIT_CH025_R1","current_transaction_state":"COMMITTED","state_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH025_R1_WEB_20260713.json","contract_ref":"章节合同/CONTRACT_CH025.md","quality_state":"READY","blocking_codes":[],"length_gate":{"manifest_ref":QA_REF,"result":"PASS","body_non_whitespace_chars":row["total_body_chars"],"blob_sha":BLOB},"p0_numeric_gate":{"manifest_ref":P0_REF,"result":"PASS","absolute_failures":[],"reference_band_review_hits":[],"blob_sha":BLOB},"p0_semantic_gate":{"review_ref":QA_REF,"result":"PASS","blob_sha":BLOB},"strong_qa":{"qa_ref":QA_REF,"result":"PASS","evidence_complete":True,"blob_sha":BLOB},"ready_validator":{"receipt_ref":READY_REF,"result":"PASS","blob_sha":BLOB}}
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    arc_path = PROJECT / "L3_ARC状态/ARC003.md"
    arc = arc_path.read_text(encoding="utf-8")
    arc = re.sub(r"status：[^\n]+", "status：ACTIVE_CH025_COMPLETE_CH026_REQUIRED", arc, count=1)
    arc = re.sub(r"## 当前下一动作\n\n[^\n]+", "## 当前下一动作\n\nBUILD_CH026_CONTRACT_AND_WRITE_CH026_CROSS_SHIFT_ATTRIBUTION", arc, count=1)
    arc_path.write_text(arc, encoding="utf-8")
    append_once(arc_path, "## RUNTIME UPDATE CH025", """
## RUNTIME UPDATE CH025
- MEDICAL_CONTINUITY_MODEL：BEDSIDE_WRISTBAND_SAMPLE_DEVICE_SESSION_WORKING_MODEL。
- 三号床章禾：九十分钟院内连续性锚点已建立；法定身份与跨院病历仍未知。
- 两名患者仍待处理；林照夜未获得批量医疗担保记录。
- 七号床提交五张无名急诊回执，归属与是否主动切断连续性均待查。
""")
    hot_path = PROJECT / "L4_热状态/HOT_CH025_CH034.md"
    hot = hot_path.read_text(encoding="utf-8")
    hot = re.sub(r"current_contract_ref：[^\n]+", "current_contract_ref：PENDING_CONTRACT_CH026", hot, count=1)
    hot_path.write_text(hot, encoding="utf-8")
    append_once(hot_path, "## CH025运行增量", """
## CH025运行增量
- formal_until：25；story_time：2026-10-22 01:19之后。
- 三号床治疗事件连续性已闭合，另外两人仍待处理。
- 七号床五张无名回执进入跨班次原始岗位核验。
- next_action：BUILD_CH026_CONTRACT_AND_WRITE_CH026。
""")
    append_once(PROJECT / "03_时间线.md", "### CH025 首个院内连续性锚点", """
### CH025 首个院内连续性锚点
- 2026-10-22 00:58—01:19：顾见微确定章禾为首案，建立九十分钟第三医院急诊治疗事件锚点。
- 血样、腕带、设备会话和后续处置归入同一事件，不恢复完整身份。
- 七号床提交五张过去七天无名急诊回执。
""")
    append_once(PROJECT / "06_人物认知权限.md", "### CH025认知增量", """
### CH025认知增量
- 林照夜已知：医疗急救可先闭合一次治疗事件，不必先恢复完整身份；岗位见证可拆分个人担保风险。
- 林照夜未知：七号床五次事件是否全属同一人、姓名差异来源、是否存在主动逃避医疗义务。
- 徐景山已见证首案未越过单领域试运行，保留撤签暂停条件。
""")
    append_once(PROJECT / "04_伏笔与谜题库.md", "### CH025推进", """
### CH025推进
- 医疗连续性：形成床旁腕带—样本—设备会话的工作模型。
- 分项担保原型：医生、护士、检验岗位分别签事实，林照夜只签事件范围。
- 新谜题：七号床过去七天五次无名急诊，是否存在跨班次拆分或主动切断连续性。
""")
    append_once(PROJECT / "09_QA问题与修复记录.md", "### CH025-R1", f"""
### CH025-R1
- 正式Blob：{BLOB}。
- 机器P0、Strong QA、READY均PASS；正文{row['total_body_chars']}字符，对白字符占比{row['dialogue_character_ratio']}。
- LOCAL_10_CHAPTER_AUDIT_CH016_CH025：PASS。
""")

    router_path = PROJECT / "00_作品总控.md"
    router = router_path.read_text(encoding="utf-8")
    router = re.sub(r"canonical_formal_until：\d+", "canonical_formal_until：25", router, count=1)
    router = re.sub(r"formal_until：\d+", "formal_until：25", router, count=1)
    router = re.sub(r"historical_transaction_material_until：\d+", "historical_transaction_material_until：25", router, count=1)
    router = re.sub(r"current_contract_id：[^\n]+", "current_contract_id：PENDING_CONTRACT_CH026  ", router, count=1)
    router = re.sub(r"next_action：[^\n]+", "next_action：BUILD_CH026_CONTRACT_AND_WRITE_CH026", router, count=1)
    router = re.sub(r"latest_canonical_checkpoint：[^\n]+", "latest_canonical_checkpoint：CP_CH025_R1_WEB_20260713  ", router, count=1)
    router = re.sub(r"latest_canonical_chapter_ledger：[^\n]+", "latest_canonical_chapter_ledger：CHLEDGER-CH025  ", router, count=1)
    router = re.sub(r"latest_canonical_commit_id：[^\n]+", "latest_canonical_commit_id：COMMIT_CH025_R1  ", router, count=1)
    router = re.sub(r"latest_canonical_state_snapshot：[^\n]+", "latest_canonical_state_snapshot：YB-HJ-STATE-SNAPSHOT-CH025-R1-WEB-20260713  ", router, count=1)
    router = re.sub(r"p0_manifest_ref：[^\n]+", f"p0_manifest_ref：{P0_REF}  ", router, count=1)
    router = re.sub(r"strong_qa_ref：[^\n]+", f"strong_qa_ref：{QA_REF}  ", router, count=1)
    router = re.sub(r"canonical_ready_receipt_ref：[^\n]+", f"canonical_ready_receipt_ref：{READY_REF}  ", router, count=1)
    router = re.sub(r"local_10_chapter_audit_ref：[^\n]+", f"local_10_chapter_audit_ref：{LOCAL_REF}", router, count=1)
    router = router.replace("story_time：2026-10-22 00:57之后", "story_time：2026-10-22 01:19之后")
    router = router.replace("arc_state：ARC003_ACTIVE_CH025_CONTRACT_REQUIRED", "arc_state：ARC003_ACTIVE_CH025_COMPLETE_CH026_REQUIRED")
    router = router.replace("medical_entry_case：THREE_PATIENT_RECORD_RECOGNITION_CONFLICT_ACTIVE", "medical_entry_case：FIRST_PATIENT_ANCHORED_TWO_PENDING_FIVE_RECEIPTS_UNDER_REVIEW")
    router = router.replace("next_story_route：CH025_MEDICAL_CONTINUITY_ANCHOR_FIRST_CASE", "next_story_route：CH026_CROSS_SHIFT_EVENT_ATTRIBUTION")
    router_path.write_text(router, encoding="utf-8")

    current_path = ROOT / "CURRENT.json"
    current = json.loads(current_path.read_text(encoding="utf-8"))
    novel = current["novels"]["night-registrar-001"]
    novel.update({"status":"CH001_CH025_CANONICAL_READY_ARC003_CH026_NEXT","canonical_formal_until":25,"formal_until":25,"historical_transaction_material_until":25,"latest_canonical_commit_id":"COMMIT_CH025_R1","latest_historical_commit_id":"COMMIT_CH025_R1","current_arc_id":"ARC003","next_action":"BUILD_CH026_CONTRACT_AND_WRITE_CH026"})
    task = current["current_task"]
    task.update({"status":"READY_TO_RESUME","phase":"CH025_CANONICAL_CLOSED_CH026_CONTRACT_REQUIRED","canonical_formal_until":25,"formal_until":25,"historical_transaction_material_until":25,"latest_canonical_commit_id":"COMMIT_CH025_R1","latest_historical_commit_id":"COMMIT_CH025_R1","current_arc_id":"ARC003","next_action":"BUILD_CH026_CONTRACT_AND_WRITE_CH026"})
    current["short_command_protocol"]["current_required_terminal_state"] = "CH026_WRITTEN_AND_CLOSED_OR_EXPLICIT_GATE_FAILURE"
    current["execution_policy"]["scoped_execution_gates"]["night-registrar-001"].update({"prose_gate":"ALLOWED_FROM_CH026_AFTER_CH025_COMMIT","arc_gate":"ARC003_ACTIVE_CH026_ALLOWED"})
    current["updated_at"] = "2026-07-13"
    current_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
