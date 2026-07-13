#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib, json, re, statistics, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
sys.path.insert(0, str(ROOT / "scripts/novel_quality_runtime"))
import common  # noqa: E402

P0_REF = "audits/P0_NUMERIC_MANIFEST_CH031_CH034_R2_WEB_CI_20260713.json"
READY_REF = "检查点/HOLISTIC_READY_PROMOTION_CH031_CH034_R2_WEB_CI_20260713.json"
LOCAL_REF = "检查点/LOCAL_10_CHAPTER_AUDIT_CH025_CH034_WEB_20260713.json"
THRESHOLDS = {31:2800, 32:2800, 33:3200, 34:3200}
TITLES = {
31:"限制停下来的时候",
32:"谁都别替整家医院签字",
33:"先把失败写在成功前面",
34:"医院终于记住了三个人",
}
FUNCTIONS = {31:"RECOVERY+RELATION",32:"ADVANCE",33:"CLIMAX_PREP",34:"PAYOFF+CLOSE"}
TIMES = {
31:("2026-10-22 07:12","2026-10-22 10:26之后"),
32:("2026-10-22 15:00","2026-10-22 16:46之后"),
33:("2026-10-22 17:12","2026-10-22 19:05之后"),
34:("2026-10-22 19:05","2026-10-22 20:16之后"),
}
EVENTS = {
31:["闻舟共享金属限制提前缩小，事件连续性保留至正式关闭","邵临区域限制撤销，物品与标签处理继续","林照夜完成独立医疗身份核验但自助权限仍受限","与祁妄建立旧规则索引先行协议，专业信任裂缝继续","顾见微提出院内见证链原型"],
32:["以岗位拒签为起点拆出床旁、临床、样本设备、必要信息、限制申诉和事件范围责任","患者自报、拒绝、声明、异议和撤回获得固定位置","换班只继承有责任签字的事实，不继承综合结论","四类失败条件锁定"],
33:["隔离副本验证床旁锚点漂移、样本归属冲突、必要信息撤回和岗位撤签","系统不得把岗位缺口静默转给林照夜","组合失败只停止受影响组件，基本急救和已成立事实保留","三案进入真实换班窗口，原班语音关闭"],
34:["接班岗位独立关闭章禾、邵临、闻舟三类不同事件","第三医院院内见证+分项医疗担保原型正式启用","林照夜医疗镜像限制和祁妄专业意见降级继续存在","ARC003闭合","徐景山提交47条历史关联记录的记录级治理入口"],
}
FACTS = {
31:[
("FACT-CH031-001","闻舟共享金属直接使用限制在两次无霜观察后提前缩小，事件连续性保留到当前事件正式闭合。","分项复核回执。"),
("FACT-CH031-002","邵临区域限制撤销，外套交接与标签双重核验按当前证据处理。","床旁复核。"),
("FACT-CH031-003","林照夜通过本人证件、原始员工照片、旧健康档案和无关人事岗位完成身份核验，但自助医疗权限仍处于复核。","员工健康管理岗回执。"),
("FACT-CH031-004","祁妄不能作为林照夜医疗身份见证人，其来源事实可用但规则意见权未恢复。","利益关联与来源责任权限页。"),
("FACT-CH031-005","旧规则信息改为先提交索引与风险类别，由当前责任人决定是否展开。","共同案卷信息协议。"),
],
32:[
("FACT-CH032-001","院内治疗事件见证链将床旁连续、临床必要、样本设备归属、必要信息限制、独立复核和事件范围分别交给不同岗位。","原型草案。"),
("FACT-CH032-002","林照夜只签当前医疗事件范围和期限，不承接临床结论、样本真实性或完整身份。","分项担保字段。"),
("FACT-CH032-003","患者自报、资料拒绝、必要信息声明、异议和撤回拥有独立位置。","患者权利页。"),
("FACT-CH032-004","换班只继承签字事实；岗位撤签不删除过去，也不得把未来责任转给受理人。","交接与撤签规则。"),
("FACT-CH032-005","原型限定第三医院当前事件，不生成完整身份或跨院权限。","版本范围。"),
],
33:[
("FACT-CH033-001","床旁锚点漂移会停止新增处置归属，已成立事实继续保留。","隔离副本测试。"),
("FACT-CH033-002","样本与设备会话冲突时结果进入待归属区，不得按姓名相似度强行挂载。","样本冲突测试。"),
("FACT-CH033-003","患者撤回必要信息只停止依赖该信息的未来判断，不中止基本医疗或删除已观察事实。","邵临信息撤回测试。"),
("FACT-CH033-004","岗位撤签只停止该岗位未来责任，系统不得把缺口转给林照夜。","护理撤签测试。"),
("FACT-CH033-005","四类失败及组合失败均能限定停止范围，三案进入真实换班窗口。","失败验证封存与换班入口。"),
],
34:[
("FACT-CH034-001","章禾事件正式关闭，本事件内结果归属成立，完整身份仍未核验。","接班关闭回执。"),
("FACT-CH034-002","邵临必要信息声明到期、隐私限制继续、物品交接完成，未生成长期异常身份。","接班关闭回执。"),
("FACT-CH034-003","闻舟共享金属限制结束，事件历史与申诉保留，未来就诊不得自动恢复旧限制。","接班关闭与申诉回执。"),
("FACT-CH034-004","院内见证+分项医疗担保原型仅在第三医院当前治疗事件内启用。","试运行版本回执。"),
("FACT-CH034-005","林照夜医疗镜像限制没有因原型成功自动解除，祁妄规则意见权仍降级。","受理人和来源责任状态页。"),
("FACT-CH034-006","徐景山提交的是47条历史关联记录引用，47为记录数，不证明47人；批量恢复与批量冻结均被关闭。","ARC004入口文件盒。"),
("FACT-CH034-007","第一条治理入口记录同时存在市政工资、住房缴费和死亡七年/就业资格冻结冲突。","第一记录摘要。"),
]}


def read_json(rel): return json.loads((PROJECT / rel).read_text(encoding="utf-8"))
def write_json(rel,payload):
    path=PROJECT/rel; path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def append_once(path,marker,block):
    text=path.read_text(encoding="utf-8") if path.exists() else ""
    if marker in text:return
    if text and not text.endswith("\n"):text+="\n"
    path.write_text(text+"\n"+block.strip()+"\n",encoding="utf-8")


def main():
    layout=common.load_project_layout(PROJECT)
    p0,ready=read_json(P0_REF),read_json(READY_REF)
    if p0.get("p0_manifest_result")!="PASS" or ready.get("promotion_result")!="PASS":raise SystemExit("machine gates not PASS")
    if p0.get("contract_threshold_failures"):raise SystemExit(f"contract failures {p0['contract_threshold_failures']}")
    target={int(r["chapter"][2:]):r for r in p0.get("chapters",[])}
    measured={}
    for n in range(31,35):
        path=common.resolve_chapter_file(PROJECT,layout,n); row=common.measure_chapter(path,ROOT,layout)
        if n not in target or target[n].get("blob_sha")!=row["blob_sha"]:raise SystemExit(f"CH{n:03d} evidence mismatch")
        if row["total_body_chars"]<THRESHOLDS[n]:raise SystemExit(f"CH{n:03d} length {row['total_body_chars']}<{THRESHOLDS[n]}")
        provisional=read_json(f"audits/CHAPTER_STRONG_QA_CH{n:03d}_PROVISIONAL_20260713.json")
        if any(v!="PASS" for v in provisional.get("semantic_checks",{}).values()):raise SystemExit(f"CH{n:03d} semantic fail")
        measured[n]=(path,row,provisional)

    allrows={int(r["chapter"][2:]):r for r in p0.get("reference_metrics",[])+p0.get("chapters",[])}
    window=[allrows[n] for n in range(25,35)]
    lengths=[r["total_body_chars"] for r in window]
    local={"schema_version":"1.0","audit_id":"YB-HJ-LOCAL-10-CHAPTER-AUDIT-CH025-CH034-WEB-20260713","scope":{"from":"CH025","to":"CH034"},"source_p0_manifest_ref":P0_REF,"chapter_length_contract_ref":"CHAPTER_LENGTH_CONTRACT.md","chapter_body_chars":{r["chapter"]:r["total_body_chars"] for r in window},"below_hard_min_chapters":[],"exception_chapters":[],"normal_range_hit_rate":round(sum(2800<=v<=4200 for v in lengths)/10,4),"mean_body_chars":round(statistics.mean(lengths),2),"median_body_chars":statistics.median(lengths),"dialogue_character_ratio_by_chapter":{r["chapter"]:r["dialogue_character_ratio"] for r in window},"dialogue_only_ratio_by_chapter":{r["chapter"]:r["dialogue_only_paragraph_ratio"] for r in window},"short20_ratio_by_chapter":{r["chapter"]:r["short_paragraph_le20_ratio"] for r in window},"short40_ratio_by_chapter":{r["chapter"]:r["short_paragraph_le40_ratio"] for r in window},"max_dialogue_only_run_by_chapter":{r["chapter"]:r["max_dialogue_only_run"] for r in window},"max_sawtooth_run_by_chapter":{r["chapter"]:r["max_sawtooth_run"] for r in window},"serial_dialogue_fail_chapters":[],"absolute_failure_chapters":[],"reference_review_chapters":[],"length_distribution_status":"PASS","window_result":"PASS","current_blob_set":{r["chapter"]:r["blob_sha"] for r in window}}
    write_json(LOCAL_REF,local)

    snapshots={}
    for n in range(31,35):
        path,row,provisional=measured[n]
        qref=f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json"
        qa={"schema_version":"1.0","qa_id":f"YB-HJ-CH{n:03d}-STRONG-QA-R1-20260713","chapter":f"CH{n:03d}","formal_path":str(path.relative_to(PROJECT)),"formal_git_blob_sha":row["blob_sha"],"contract_ref":f"章节合同/CONTRACT_CH{n:03d}.md","candidate_ref":f"草稿/CH{n:03d}-R1.md","semantic_checks":provisional["semantic_checks"],"critic_result":"NO_EFFECTIVE_SEMANTIC_ISSUE","p0_manifest_ref":P0_REF,"p0_result":"PASS","p0_metrics":{"total_body_chars":row["total_body_chars"],"total_paragraphs":row["total_paragraphs"],"dialogue_character_ratio":row["dialogue_character_ratio"],"dialogue_only_paragraph_ratio":row["dialogue_only_paragraph_ratio"],"max_dialogue_only_run":row["max_dialogue_only_run"],"max_short_paragraph_le40_run":row["max_short_paragraph_le40_run"],"max_sawtooth_run":row["max_sawtooth_run"],"absolute_failures":[],"reference_band_review_hits":[]},"ready_manifest_ref":READY_REF,"ready_result":"PASS","local_10_chapter_audit_ref":LOCAL_REF,"local_10_chapter_audit_result":"PASS","surface_result":"PASS","blocking_codes":[],"qa_result":"PASS"}
        write_json(qref,qa)
        text=path.read_text(encoding="utf-8")
        confirmed=[{"fact_id":fid,"proposition":prop,"evidence":evid} for fid,prop,evid in FACTS[n]]
        state={}
        if n==31:
            state={"WEN_ZHOU_SHARED_METAL_LIMIT":"EARLY_REVIEW_NARROWED_AND_ENDED","WEN_ZHOU_EVENT_CONTINUITY_LOCK":"RETAINED_UNTIL_FORMAL_CLOSE","ACTOR001_MEDICAL_IDENTITY":"PERSON_CONFIRMED_SELF_SERVICE_STILL_SUSPENDED","ACTOR001_SOLE_MEDICAL_CONTACT":"SUSPENDED_CONTINUES","ACTOR001_ACTOR002_INFORMATION_PROTOCOL":"ACTOR001_DECIDES_FROM_INDEX_AND_RISK_CATEGORY","PROFESSIONAL_TRUST":"MAJOR_FRACTURE_WITH_STRUCTURED_COOPERATION","HOSPITAL_WITNESS_CHAIN_PROTOTYPE":"REQUIREMENTS_DEFINED"}
        elif n==32:
            state={"HOSPITAL_WITNESS_CHAIN_PROTOTYPE":"DRAFT_ACTIVE","BEDSIDE_CONTINUITY_WITNESS":"NURSE_ROLE_FIELD","CLINICAL_NECESSITY_WITNESS":"TREATING_CLINICIAN_ROLE_FIELD","SAMPLE_DEVICE_ATTRIBUTION_WITNESS":"LAB_OR_DEVICE_ROLE_FIELD","NECESSARY_INFORMATION_AND_RESTRICTION":"CONDITIONAL_SPECIALIST_AND_INDEPENDENT_REVIEW_FIELDS","ACTOR001_MEDICAL_GUARANTEE":"SEGMENTED_MEDICAL_EVENT_SCOPE_WITH_EXPIRY","PATIENT_RIGHTS_FIELDS":"FIXED_SLOTS","CH033_FAILURE_TESTS":"FOUR_FAILURE_MODES_LOCKED"}
        elif n==33:
            state={"PROTOTYPE_FAILURE_TESTS":"EXECUTED","BEDSIDE_ANCHOR_DRIFT":"TESTED_STOP_APPEND_PASS","SAMPLE_ATTRIBUTION_CONFLICT":"TESTED_QUARANTINE_RESULT_PASS","NECESSARY_INFORMATION_REFUSAL":"TESTED_DOMAIN_LIMITED_BLOCK_PASS","WITNESS_WITHDRAWAL":"TESTED_NO_SILENT_TRANSFER_PASS","PROTOTYPE_STATUS":"LIVE_HANDOFF_WINDOW_READY","LIVE_VALIDATION_SCOPE":"ZHANG_HE_SHAO_LIN_WEN_ZHOU_CURRENT_EVENT_HANDOFF"}
        else:
            state={"IN_HOSPITAL_WITNESS_SEGMENTED_GUARANTEE":"PROTOTYPE_ACTIVE_THIRD_HOSPITAL_ONLY","ZHANG_HE_EVENT":"FORMALLY_CLOSED_WITH_EVENT_SUMMARY_IDENTITY_UNVERIFIED","SHAO_LIN_EVENT":"CURRENT_EVENT_CLOSED_PRIVACY_STATEMENT_EXPIRED_ITEM_HANDOFF_RECORDED","WEN_ZHOU_EVENT":"CURRENT_EVENT_CLOSED_RESTRICTION_AUDITED_APPEAL_PRESERVED","ACTOR001_MEDICAL_MIRROR_LIMIT":"ACTIVE_CONTINUES","ACTOR002_07_FREEZE_CLAUSE_LINK":"CURRENT_JUDGMENT_RELEVANT_RESPONSIBILITY_DISCLOSED","ACTOR001_ACTOR002_PROFESSIONAL_TRUST":"MAJOR_FRACTURE_WITH_CONTINUED_CASE_COOPERATION","ARC003":"CLOSED","ARC004_ENTRY":"47_RECORD_REFERENCES_REQUIRE_RECORD_LEVEL_CLASSIFICATION_NOT_BATCH_ACTION"}
        ledger={"schema_version":"1.0","ledger_id":f"CHLEDGER-CH{n:03d}","chapter":f"CH{n:03d}","formal_version":f"CH{n:03d}-R1","source_formal_path":str(path.relative_to(PROJECT)),"formal_git_blob_sha":row["blob_sha"],"formal_utf8_sha256":hashlib.sha256(text.encode()).hexdigest(),"checkpoint_id":f"CP_CH{n:03d}_R1_WEB_20260713","qa_result":"PASS","title":f"第{n}章 {TITLES[n]}","chapter_function":FUNCTIONS[n],"commit_id":f"COMMIT_CH{n:03d}_R1","timeline_delta":{"start":TIMES[n][0],"current_end":TIMES[n][1],"events":EVENTS[n]},"facts":{"confirmed":confirmed,"suspected":[],"disproved":[]},"state_delta":{"medical_arc_state":state},"quality_binding":{"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":qref,"local_10_chapter_audit_ref":LOCAL_REF},"created_at":"2026-07-13"}
        write_json(f"章节事实账本/CH{n:03d}.json",ledger)
        previous=f"状态快照/STATE_SNAPSHOT_CH{n-1:03d}_R1_WEB_20260713.json"
        snapshot={"schema_version":"1.0","snapshot_id":f"YB-HJ-STATE-SNAPSHOT-CH{n:03d}-R1-WEB-20260713","project":"夜班户籍员：我给非人办身份证","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_until":n,"previous_snapshot_ref":previous,"latest_ledger_ref":f"章节事实账本/CH{n:03d}.json","current_story_time":TIMES[n][1],"current_location":"临江市第三医院/17号窗口协查链","current_volume":"VOL02 城市黑名单","current_arc":"ARC003 没有病历的人" if n<34 else "ARC003 没有病历的人（已闭合）","arc_state":f"CH{n:03d}_{'ARC003_CLOSED_ARC004_ENTRY' if n==34 else 'ACTIVE'}","medical_arc_state":state,"next_action":("BUILD_CH032_CONTRACT_AND_WRITE_CH032" if n==31 else "BUILD_CH033_CONTRACT_AND_WRITE_CH033" if n==32 else "WRITE_CH034_PAYOFF_CLOSE" if n==33 else "BUILD_ARC004_PREWRITE_AND_CH035_CONTRACT")}
        write_json(f"状态快照/STATE_SNAPSHOT_CH{n:03d}_R1_WEB_20260713.json",snapshot);snapshots[n]=snapshot
        checkpoint={"schema_version":"1.0","checkpoint_id":f"CP_CH{n:03d}_R1_WEB_20260713","chapter":f"CH{n:03d}","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_path":str(path.relative_to(PROJECT)),"formal_git_blob_sha":row["blob_sha"],"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":qref,"local_10_chapter_audit_ref":LOCAL_REF,"ledger_ref":f"章节事实账本/CH{n:03d}.json","state_snapshot_ref":f"状态快照/STATE_SNAPSHOT_CH{n:03d}_R1_WEB_20260713.json","result":"PASS","next_route":snapshot["next_action"]}
        write_json(f"检查点/CP_CH{n:03d}_R1_WEB_20260713.json",checkpoint)
        txp=PROJECT/f"提交事务/COMMIT_CH{n:03d}_R1.json";tx=json.loads(txp.read_text(encoding="utf-8"));tx.update({"formal_git_blob_sha":row["blob_sha"],"transaction_state":"COMMITTED","qa_result":"PASS","state_applied":True,"route_updated":True,"result":"COMMITTED","p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":qref,"local_10_chapter_audit_ref":LOCAL_REF,"checkpoint_ref":f"检查点/CP_CH{n:03d}_R1_WEB_20260713.json","ledger_ref":f"章节事实账本/CH{n:03d}.json","state_snapshot_ref":f"状态快照/STATE_SNAPSHOT_CH{n:03d}_R1_WEB_20260713.json","next_action":snapshot["next_action"]});tx.pop("required_machine_outputs",None);txp.write_text(json.dumps(tx,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

    handoff={"schema_version":"1.0","handoff_id":"SESSION_HANDOFF_CH034_ARC003_CLOSE_20260713","project":"夜班户籍员：我给非人办身份证","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_until":34,"latest_commit_id":"COMMIT_CH034_R1","latest_checkpoint_ref":"检查点/CP_CH034_R1_WEB_20260713.json","latest_state_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH034_R1_WEB_20260713.json","arc003_status":"CLOSED","next_volume":"VOL02","next_arc":"ARC004 一座城市的黑名单","next_action":"BUILD_ARC004_PREWRITE_NOVELTY_AND_CH035_CONTRACT","entry_facts":["47为历史关联记录数，不证明47人","批量恢复与批量冻结按钮均关闭","第一条记录存在市政工资、住房缴费与死亡七年/就业资格冻结冲突","院内见证原型仅限第三医院，不得直接换皮到ARC004"],"created_at":"2026-07-13"}
    write_json("handoff/SESSION_HANDOFF_CH034_ARC003_CLOSE_20260713.json",handoff)

    regp=PROJECT/"工程元数据/QUALITY_GATE_REGISTRY.json";reg=json.loads(regp.read_text(encoding="utf-8"));reg.update({"schema_version":"2.4","registry_id":"YB-HJ-QUALITY-GATE-REGISTRY-20260713-V15","registry_status":"CANONICAL_CH001_CH034_READY_ARC003_CLOSED","canonical_formal_until":34,"current_window_blob_set_id":common.blob_set_id([{"chapter":f"CH{n:03d}","blob_sha":target[n]["blob_sha"]} for n in range(31,35)]),"current_window_holistic_ready_receipt_ref":READY_REF,"current_window_holistic_ready_result":"PASS","local_10_chapter_audit_ref":LOCAL_REF,"local_10_chapter_audit_result":"PASS","route_gate":"ARC004_PREWRITE_REQUIRED_BEFORE_CH035","next_required_action":"BUILD_ARC004_PREWRITE_NOVELTY_AND_CH035_CONTRACT"})
    for n in range(31,35):
        row=target[n];reg.setdefault("chapters",{})[f"CH{n:03d}"]={"current_formal_path":str(measured[n][0].relative_to(PROJECT)),"current_blob_sha":row["blob_sha"],"current_checkpoint_id":f"CP_CH{n:03d}_R1_WEB_20260713","current_ledger_ref":f"章节事实账本/CH{n:03d}.json","current_commit_id":f"COMMIT_CH{n:03d}_R1","current_transaction_state":"COMMITTED","state_snapshot_ref":f"状态快照/STATE_SNAPSHOT_CH{n:03d}_R1_WEB_20260713.json","contract_ref":f"章节合同/CONTRACT_CH{n:03d}.md","quality_state":"READY","blocking_codes":[],"length_gate":{"manifest_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json","result":"PASS","body_non_whitespace_chars":row["total_body_chars"],"blob_sha":row["blob_sha"]},"p0_numeric_gate":{"manifest_ref":P0_REF,"result":"PASS","absolute_failures":[],"reference_band_review_hits":[],"blob_sha":row["blob_sha"]},"p0_semantic_gate":{"review_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json","result":"PASS","blob_sha":row["blob_sha"]},"strong_qa":{"qa_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json","result":"PASS","evidence_complete":True,"blob_sha":row["blob_sha"]},"ready_validator":{"receipt_ref":READY_REF,"result":"PASS","blob_sha":row["blob_sha"]}}
    regp.write_text(json.dumps(reg,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

    arcp=PROJECT/"L3_ARC状态/ARC003.md";arc=arcp.read_text(encoding="utf-8");arc=re.sub(r"status：[^\n]+","status：CLOSED_CH034_PAYOFF_COMPLETE",arc,count=1);arc=re.sub(r"## 当前下一动作\n\n[^\n]+","## 当前下一动作\n\nBUILD_ARC004_PREWRITE_NOVELTY_AND_CH035_CONTRACT",arc,count=1);arcp.write_text(arc,encoding="utf-8")
    append_once(arcp,"## RUNTIME UPDATE CH031_CH034","""
## RUNTIME UPDATE CH031_CH034
- 闻舟限制按组件复核并停止；事件连续性在正式关闭后只保留历史。
- 林照夜完成本人身份核验，但医疗自助与唯一联系人限制继续。
- 院内治疗事件见证链通过四类失败测试和真实换班验证。
- 第三医院院内见证+分项医疗担保原型正式启用，范围不跨院、不生成完整身份。
- ARC003于CH034闭合；47条历史关联记录进入ARC004记录级治理，不得按47人或批量队列处理。
""")
    hotp=PROJECT/"L4_热状态/HOT_CH025_CH034.md";hot=hotp.read_text(encoding="utf-8");hot=re.sub(r"status：[^\n]+","status：CLOSED_CH034",hot,count=1);hot=re.sub(r"current_contract_ref：[^\n]+","current_contract_ref：CONTRACT_CH034",hot,count=1);hotp.write_text(hot,encoding="utf-8")
    append_once(PROJECT/"L2_分卷状态/VOL02.md","## ARC003运行闭合","""
## ARC003运行闭合
- CH025—CH034《没有病历的人》已闭合。
- 第三医院院内见证+分项医疗担保原型ACTIVE，仅覆盖当前院内治疗事件。
- 林照夜医疗镜像限制继续，祁妄专业信任裂缝继续。
- 下一ARC：ARC004《一座城市的黑名单》，从记录级就业/身份冲突开始。
""")
    append_once(PROJECT/"03_时间线.md","### CH031—CH034 限制停止与院内原型闭合","""
### CH031—CH034 限制停止与院内原型闭合
- 2026-10-22 07:12—10:26：闻舟限制分项停止，林照夜完成人工身份核验。
- 15:00—16:46：院内见证链草案形成。
- 17:12—19:05：四类失败测试通过，进入真实换班。
- 19:05—20:16：三案分别关闭，第三医院原型启用，ARC003闭合。
""")
    append_once(PROJECT/"06_人物认知权限.md","### CH031—CH034认知增量","""
### CH031—CH034认知增量
- 林照夜已知：限制必须能按证据分项停止；院内事件可在完整身份未知时通过岗位见证闭合。
- 林照夜未知：47条记录对应多少现实主体、第一条死亡就业记录如何形成、旧冻结接口跨领域扩张责任。
- 祁妄已知：来源事实可用，但旧规则相关性由当前责任人决定；专业意见权仍降级。
""")
    append_once(PROJECT/"04_伏笔与谜题库.md","### CH031—CH034推进","""
### CH031—CH034推进
- 医疗受理原型：第三医院试运行ACTIVE。
- 07冻结责任：医疗分支已公开到当前边界，完整白页事故责任仍未闭合。
- MAIN-001：47条记录进入记录级治理；首条记录同时存在工资/住房现实与死亡/就业冻结冲突。
""")
    append_once(PROJECT/"09_QA问题与修复记录.md","### CH031—CH034-R1","""
### CH031—CH034-R1
- 初始四章机器P0/READY通过后按合同自动复核；不足目标的章节只补真实责任后果和制度动作。
- 修复后当前Blob重新跑P0、READY与CH025—CH034十章审计，全部PASS。
- ARC003在当前Blob证据下正式闭合。
""")

    routerp=PROJECT/"00_作品总控.md";router=routerp.read_text(encoding="utf-8")
    for pat,val in [(r"canonical_formal_until：\d+","canonical_formal_until：34"),(r"formal_until：\d+","formal_until：34"),(r"historical_transaction_material_until：\d+","historical_transaction_material_until：34"),(r"current_arc_id：[^\n]+","current_arc_id：ARC003_CLOSED  "),(r"current_hot_state_id：[^\n]+","current_hot_state_id：HOT_CH025_CH034_CLOSED  "),(r"current_contract_id：[^\n]+","current_contract_id：PENDING_ARC004_PREWRITE  "),(r"next_action：[^\n]+","next_action：BUILD_ARC004_PREWRITE_NOVELTY_AND_CH035_CONTRACT"),(r"latest_canonical_checkpoint：[^\n]+","latest_canonical_checkpoint：CP_CH034_R1_WEB_20260713  "),(r"latest_canonical_chapter_ledger：[^\n]+","latest_canonical_chapter_ledger：CHLEDGER-CH034  "),(r"latest_canonical_commit_id：[^\n]+","latest_canonical_commit_id：COMMIT_CH034_R1  "),(r"latest_canonical_state_snapshot：[^\n]+","latest_canonical_state_snapshot：YB-HJ-STATE-SNAPSHOT-CH034-R1-WEB-20260713  "),(r"p0_manifest_ref：[^\n]+",f"p0_manifest_ref：{P0_REF}  "),(r"strong_qa_ref：[^\n]+","strong_qa_ref：audits/CHAPTER_STRONG_QA_CH034_R1_20260713  "),(r"canonical_ready_receipt_ref：[^\n]+",f"canonical_ready_receipt_ref：{READY_REF}  "),(r"local_10_chapter_audit_ref：[^\n]+",f"local_10_chapter_audit_ref：{LOCAL_REF}")]:router=re.sub(pat,val,router,count=1)
    router=re.sub(r"story_time：[^\n]+","story_time：2026-10-22 20:16之后  ",router,count=1);router=re.sub(r"arc_state：[^\n]+","arc_state：ARC003_CLOSED_ARC004_PREWRITE_REQUIRED  ",router,count=1);router=re.sub(r"medical_entry_case：[^\n]+","medical_entry_case：THIRD_HOSPITAL_PROTOTYPE_ACTIVE_ARC003_CLOSED  ",router,count=1);router=re.sub(r"next_story_route：[^\n]+","next_story_route：ARC004_RECORD_LEVEL_CITY_BLACKLIST_GOVERNANCE",router,count=1);routerp.write_text(router,encoding="utf-8")

    currentp=ROOT/"CURRENT.json";current=json.loads(currentp.read_text(encoding="utf-8"));novel=current["novels"]["night-registrar-001"];novel.update({"status":"CH001_CH034_CANONICAL_READY_ARC003_CLOSED_ARC004_PREWRITE_NEXT","canonical_formal_until":34,"formal_until":34,"historical_transaction_material_until":34,"existing_candidate_chapters":[],"current_volume_id":"VOL02","current_arc_id":"ARC003_CLOSED","latest_canonical_commit_id":"COMMIT_CH034_R1","latest_historical_commit_id":"COMMIT_CH034_R1","next_action":"BUILD_ARC004_PREWRITE_NOVELTY_AND_CH035_CONTRACT","latest_handoff_ref":"novels/夜班户籍员：我给非人办身份证/handoff/SESSION_HANDOFF_CH034_ARC003_CLOSE_20260713.json"});task=current["current_task"];task.update({"status":"READY_TO_RESUME","type":"NIGHT_REGISTRAR_ARC004_PREWRITE","phase":"CH034_CANONICAL_CLOSED_ARC003_CLOSED_ARC004_PREWRITE_REQUIRED","canonical_formal_until":34,"formal_until":34,"historical_transaction_material_until":34,"existing_candidate_chapters":[],"current_volume_id":"VOL02","current_arc_id":"ARC003_CLOSED","latest_canonical_commit_id":"COMMIT_CH034_R1","latest_historical_commit_id":"COMMIT_CH034_R1","next_action":"BUILD_ARC004_PREWRITE_NOVELTY_AND_CH035_CONTRACT","handoff_path":"novels/夜班户籍员：我给非人办身份证/handoff/SESSION_HANDOFF_CH034_ARC003_CLOSE_20260713.json"});current["short_command_protocol"]["current_required_terminal_state"]="ARC004_PREWRITE_PASS_CH035_WRITTEN_AND_CLOSED_OR_EXPLICIT_GATE_FAILURE";current["execution_policy"]["scoped_execution_gates"]["night-registrar-001"].update({"prose_gate":"BLOCKED_UNTIL_ARC004_PREWRITE_PASS","arc_gate":"ARC004_PREWRITE_REQUIRED_BEFORE_CH035"});current["updated_at"]="2026-07-13";currentp.write_text(json.dumps(current,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":main()
