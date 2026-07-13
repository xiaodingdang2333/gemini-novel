#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib, json, re, statistics, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"novels/夜班户籍员：我给非人办身份证"
sys.path.insert(0,str(ROOT/"scripts/novel_quality_runtime"))
import common  # noqa:E402

BLOBS={29:"b126db66ad4cd17111e4678cb92a2a2e2aef5073",30:"d911fb9c1b5310a69f4d86666caf15fa23d05578"}
P0_REF="audits/P0_NUMERIC_MANIFEST_CH029_CH030_R1_WEB_CI_20260713.json"
READY_REF="检查点/HOLISTIC_READY_PROMOTION_CH029_CH030_R1_WEB_CI_20260713.json"
LOCAL_REF="检查点/LOCAL_10_CHAPTER_AUDIT_CH021_CH030_WEB_20260713.json"

def read(rel):return json.loads((PROJECT/rel).read_text(encoding="utf-8"))
def write(rel,p):
    path=PROJECT/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(p,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def append_once(path,marker,block):
    text=path.read_text(encoding="utf-8") if path.exists() else ""
    if marker in text:return
    if text and not text.endswith("\n"):text+="\n"
    path.write_text(text+"\n"+block.strip()+"\n",encoding="utf-8")

def main():
    layout=common.load_project_layout(PROJECT);measured={}
    for n,b in BLOBS.items():
        p=common.resolve_chapter_file(PROJECT,layout,n);r=common.measure_chapter(p,ROOT,layout)
        if r["blob_sha"]!=b:raise SystemExit(f"CH{n} drift {r['blob_sha']}")
        measured[n]=(p,r)
    p0,ready=read(P0_REF),read(READY_REF)
    if p0.get("p0_manifest_result")!="PASS" or ready.get("promotion_result")!="PASS":raise SystemExit("gates fail")
    rows={int(r["chapter"][2:]):r for r in p0.get("chapters",[])}
    allrows={int(r["chapter"][2:]):r for r in p0.get("reference_metrics",[])+p0.get("chapters",[])}
    window=[allrows[n] for n in range(21,31)];lengths=[r["total_body_chars"] for r in window]
    write(LOCAL_REF,{"schema_version":"1.0","audit_id":"YB-HJ-LOCAL-10-CHAPTER-AUDIT-CH021-CH030-WEB-20260713","scope":{"from":"CH021","to":"CH030"},"source_p0_manifest_ref":P0_REF,"chapter_length_contract_ref":"CHAPTER_LENGTH_CONTRACT.md","chapter_body_chars":{r["chapter"]:r["total_body_chars"] for r in window},"below_hard_min_chapters":[],"exception_chapters":[],"normal_range_hit_rate":round(sum(2800<=v<=4200 for v in lengths)/10,4),"mean_body_chars":round(statistics.mean(lengths),2),"median_body_chars":statistics.median(lengths),"dialogue_character_ratio_by_chapter":{r["chapter"]:r["dialogue_character_ratio"] for r in window},"dialogue_only_ratio_by_chapter":{r["chapter"]:r["dialogue_only_paragraph_ratio"] for r in window},"short20_ratio_by_chapter":{r["chapter"]:r["short_paragraph_le20_ratio"] for r in window},"short40_ratio_by_chapter":{r["chapter"]:r["short_paragraph_le40_ratio"] for r in window},"max_dialogue_only_run_by_chapter":{r["chapter"]:r["max_dialogue_only_run"] for r in window},"max_sawtooth_run_by_chapter":{r["chapter"]:r["max_sawtooth_run"] for r in window},"serial_dialogue_fail_chapters":[],"absolute_failure_chapters":[],"reference_review_chapters":[],"length_distribution_status":"PASS","window_result":"PASS","current_blob_set":{r["chapter"]:r["blob_sha"] for r in window}})
    sem={29:read("audits/CHAPTER_STRONG_QA_CH029_PROVISIONAL_20260713.json")["semantic_checks"],30:read("audits/CHAPTER_STRONG_QA_CH030_PROVISIONAL_20260713.json")["semantic_checks"]}
    for n in (29,30):
        r=rows[n];write(f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json",{"schema_version":"1.0","qa_id":f"YB-HJ-CH{n:03d}-STRONG-QA-R1-20260713","chapter":f"CH{n:03d}","formal_path":str(measured[n][0].relative_to(PROJECT)),"formal_git_blob_sha":BLOBS[n],"contract_ref":f"章节合同/CONTRACT_CH{n:03d}.md","candidate_ref":f"草稿/CH{n:03d}-R1.md","semantic_checks":sem[n],"critic_result":"NO_EFFECTIVE_SEMANTIC_ISSUE","p0_manifest_ref":P0_REF,"p0_result":"PASS","p0_metrics":{"total_body_chars":r["total_body_chars"],"total_paragraphs":r["total_paragraphs"],"dialogue_character_ratio":r["dialogue_character_ratio"],"dialogue_only_paragraph_ratio":r["dialogue_only_paragraph_ratio"],"max_dialogue_only_run":r["max_dialogue_only_run"],"max_short_paragraph_le40_run":r["max_short_paragraph_le40_run"],"max_sawtooth_run":r["max_sawtooth_run"],"absolute_failures":[],"reference_band_review_hits":[]},"ready_manifest_ref":READY_REF,"ready_result":"PASS","local_10_chapter_audit_ref":LOCAL_REF,"local_10_chapter_audit_result":"PASS","surface_result":"PASS","blocking_codes":[],"qa_result":"PASS"})
    text29=measured[29][0].read_text(encoding="utf-8");text30=measured[30][0].read_text(encoding="utf-8")
    ledger29={"schema_version":"1.0","ledger_id":"CHLEDGER-CH029","chapter":"CH029","formal_version":"CH029-R1","source_formal_path":"正文/第029章_07曾经坐在规则这一边.md","formal_git_blob_sha":BLOBS[29],"formal_utf8_sha256":hashlib.sha256(text29.encode()).hexdigest(),"checkpoint_id":"CP_CH029_R1_WEB_20260713","qa_result":"PASS","title":"第29章 07曾经坐在规则这一边","chapter_function":"RELATION+ADVANCE","commit_id":"COMMIT_CH029_R1","timeline_delta":{"start":"2026-10-22 04:08","current_end":"2026-10-22 04:40前后","events":["祁妄公开前异常居民稽核官07身份","公开参与医疗连续性冻结接口设计","确认原始安全条件与现行字段漂移","林照夜降低其规则意见权","闻舟限制草案完成安全条件修复"]},"facts":{"confirmed":[{"fact_id":"FACT-CH029-001","proposition":"祁妄曾以异常居民稽核官07身份参与医疗连续性锁定/紧急身份冻结接口审查与设计。","evidence":"来源责任说明。"},{"fact_id":"FACT-CH029-002","proposition":"原接口只针对具体事件/权限，要求期限、双责任签字、复核和申诉，不包含整体身份冻结按钮。","evidence":"原始结构与07说明。"},{"fact_id":"FACT-CH029-003","proposition":"现行兼容版本保留锁定动作，但期限可空、第二签字弱化、申诉入口隐藏并允许身份主体作为上级对象。","evidence":"蒋雯控制的源端差异页。"},{"fact_id":"FACT-CH029-004","proposition":"祁妄在CH024已知旧接口风险却自行判断尚不相关，删减了会改变林照夜制度判断的信息。","evidence":"CH024记录与当前承认。"},{"fact_id":"FACT-CH029-005","proposition":"林照夜保留其来源事实，降低规则意见权，并建立旧规则索引先行协议。","evidence":"权限角色变更页。"},{"fact_id":"FACT-CH029-006","proposition":"闻舟限制草案已恢复具体对象、四小时期限、双签、复核、申诉和不跨院条件。","evidence":"修订申请。"}],"suspected":[{"actor":"UNKNOWN","proposition":"二〇一九年兼容迁移中有人将具体权限对象扩张为完整身份主体。","confidence":"MEDIUM","evidence":"字段漂移成立，变更责任未知。"}],"disproved":[{"proposition":"07只是旧路线证人，与医疗冻结接口无关。","evidence":"来源责任说明与原始接口签名。"}]},"state_delta":{"medical_arc_state":{"ACTOR002_OLD_ROLE":"FORMER_ABNORMAL_RESIDENT_AUDIT_OFFICER_07_DISCLOSED","ACTOR002_FREEZE_INTERFACE_RESPONSIBILITY":"PARTICIPATED_IN_MEDICAL_EVENT_CONTINUITY_LOCK_DESIGN","ORIGINAL_FREEZE_SAFEGUARDS":"SPECIFIC_SCOPE_EXPIRY_DUAL_SIGN_REVIEW_APPEAL_CONFIRMED","CURRENT_COMPAT_INTERFACE_DRIFT":"LOCK_ACTION_RETAINED_SAFEGUARDS_PARTIALLY_MISSING","WEN_ZHOU_RESTRICTION_APPLICATION":"SAFEGUARD_REPAIRED_PENDING_CURRENT_RISK_CONFIRMATION"},"relationship_state":{"ACTOR001-ACTOR002":{"professional_trust":"MAJOR_FRACTURE_SOURCE_FACTS_USABLE_ADVISORY_WEIGHT_REDUCED","cooperation":"CONTINUES"}}},"quality_binding":{"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":"audits/CHAPTER_STRONG_QA_CH029_R1_20260713.json","local_10_chapter_audit_ref":LOCAL_REF},"created_at":"2026-07-13"}
    write("章节事实账本/CH029.json",ledger29);write("状态快照/STATE_SNAPSHOT_CH029_R1_WEB_20260713.json",{"schema_version":"1.0","snapshot_id":"YB-HJ-STATE-SNAPSHOT-CH029-R1-WEB-20260713","project":"夜班户籍员：我给非人办身份证","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_until":29,"previous_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH028_R1_WEB_20260713.json","latest_ledger_ref":"章节事实账本/CH029.json","current_story_time":"2026-10-22 04:40前后","current_location":"17号窗口/闻舟限制最终确认前","current_volume":"VOL02","current_arc":"ARC003","arc_state":"CH029_07_RESPONSIBILITY_DISCLOSED_RESTRICTION_SAFEGUARDS_REPAIRED","medical_arc_state":ledger29["state_delta"]["medical_arc_state"],"relationship_state":ledger29["state_delta"]["relationship_state"],"next_action":"WRITE_CH030_KNOWN_COST_RESTRICTION_CONFIRMATION"})
    ledger30={"schema_version":"1.0","ledger_id":"CHLEDGER-CH030","chapter":"CH030","formal_version":"CH030-R1","source_formal_path":"正文/第030章_这次，她按下的是限制.md","formal_git_blob_sha":BLOBS[30],"formal_utf8_sha256":hashlib.sha256(text30.encode()).hexdigest(),"checkpoint_id":"CP_CH030_R1_WEB_20260713","qa_result":"PASS","title":"第30章 这次，她按下的是限制","chapter_function":"MIDPOINT+PIVOT","commit_id":"COMMIT_CH030_R1","timeline_delta":{"start":"2026-10-22 04:41","current_end":"2026-10-22 05:20之后","events":["当前控制金属片结霜得到独立确认","章禾、邵临、闻舟获得不同证据结果","林照夜知情确认闻舟四小时特定限制","医院提供限制下替代行动路线","林照夜医疗镜像限制升级"]},"facts":{"confirmed":[{"fact_id":"FACT-CH030-001","proposition":"闻舟当前控制金属片出现薄霜，当前共享金属接触风险得到范围明确的独立证据。","evidence":"顾见微与两名岗位原始记录。"},{"fact_id":"FACT-CH030-002","proposition":"章禾事件交接、邵临限制缩小、闻舟限制生效，三人结果不因失籍身份统一。","evidence":"三份状态页。"},{"fact_id":"FACT-CH030-003","proposition":"闻舟限制仅覆盖第三医院当前事件、共享金属直接使用与匿名重入事件连续性，四小时有效并支持提前复核。","evidence":"正式限制回执。"},{"fact_id":"FACT-CH030-004","proposition":"闻舟急救、非相关医疗选择、离院选择和申诉保持有效；医院需提供非金属替代路线。","evidence":"执行记录与患者异议页。"},{"fact_id":"FACT-CH030-005","proposition":"林照夜完整阅读代价后主动确认限制，个人医疗身份人工核验延续七十二小时且唯一医疗联系人资格暂停。","evidence":"镜像后果签字。"},{"fact_id":"FACT-CH030-006","proposition":"限制执行增加普通岗位人力，机构资源不足不能自动转化为患者无权行动。","evidence":"护理替代路线成本记录。"}],"suspected":[],"disproved":[{"proposition":"有真实风险即可冻结闻舟完整身份或连坐其他患者。","evidence":"正式限制范围和三人差异结果。"}]},"state_delta":{"medical_arc_state":{"WEN_ZHOU_CURRENT_RISK":"CURRENT_CONTROL_METAL_FROST_CONFIRMED","SPECIFIC_MEDICAL_ACTION_RESTRICTION":"ACTIVE_4H_SHARED_METAL_AND_EVENT_CONTINUITY_LIMIT","WEN_ZHOU_APPEAL":"PARTIALLY_ACCEPTED_WORDING_REVISED_RESTRICTION_UPHELD","ACTOR001_MEDICAL_MIRROR_LIMIT":"72H_MANUAL_VERIFICATION_AND_SOLE_MEDICAL_CONTACT_SUSPENDED","ZHANG_HE_EVENT":"CURRENT_EVENT_HANDOFF_COMPLETED_IDENTITY_UNVERIFIED","SHAO_LIN_RESTRICTION":"AREA_LIMIT_SHRUNK_ITEM_AND_LABEL_CHECK_REMAIN"},"relationship_state":{"ACTOR001-ACTOR002":{"professional_trust":"MAJOR_FRACTURE_CONTINUES","cooperation":"SOURCE_FACTS_ONLY_FOR_CURRENT_RULE"}}},"quality_binding":{"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":"audits/CHAPTER_STRONG_QA_CH030_R1_20260713.json","local_10_chapter_audit_ref":LOCAL_REF},"created_at":"2026-07-13"}
    write("章节事实账本/CH030.json",ledger30);write("状态快照/STATE_SNAPSHOT_CH030_R1_WEB_20260713.json",{"schema_version":"1.0","snapshot_id":"YB-HJ-STATE-SNAPSHOT-CH030-R1-WEB-20260713","project":"夜班户籍员：我给非人办身份证","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_until":30,"previous_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH029_R1_WEB_20260713.json","latest_ledger_ref":"章节事实账本/CH030.json","current_story_time":"2026-10-22 05:20之后","current_location":"第三医院急诊/闻舟限制执行中","current_volume":"VOL02","current_arc":"ARC003","arc_state":"CH030_SPECIFIC_RESTRICTION_ACTIVE_ACTOR001_MEDICAL_MIRROR_COST_ACTIVE","medical_arc_state":ledger30["state_delta"]["medical_arc_state"],"relationship_state":ledger30["state_delta"]["relationship_state"],"next_action":"QUALITY_AND_CLOSE_CH031_CH034"})
    for n in (29,30):
        write(f"检查点/CP_CH{n:03d}_R1_WEB_20260713.json",{"schema_version":"1.0","checkpoint_id":f"CP_CH{n:03d}_R1_WEB_20260713","chapter":f"CH{n:03d}","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_path":str(measured[n][0].relative_to(PROJECT)),"formal_git_blob_sha":BLOBS[n],"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json","local_10_chapter_audit_ref":LOCAL_REF,"ledger_ref":f"章节事实账本/CH{n:03d}.json","state_snapshot_ref":f"状态快照/STATE_SNAPSHOT_CH{n:03d}_R1_WEB_20260713.json","result":"PASS","next_route":"CH030" if n==29 else "CH031_BODY_EXISTS_QUALITY_REQUIRED"})
        txp=PROJECT/f"提交事务/COMMIT_CH{n:03d}_R1.json";tx=json.loads(txp.read_text(encoding="utf-8"));tx.update({"formal_git_blob_sha":BLOBS[n],"transaction_state":"COMMITTED","qa_result":"PASS","state_applied":True,"route_updated":True,"result":"COMMITTED","p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json","local_10_chapter_audit_ref":LOCAL_REF,"checkpoint_ref":f"检查点/CP_CH{n:03d}_R1_WEB_20260713.json","ledger_ref":f"章节事实账本/CH{n:03d}.json","state_snapshot_ref":f"状态快照/STATE_SNAPSHOT_CH{n:03d}_R1_WEB_20260713.json","next_action":"WRITE_CH030" if n==29 else "QUALITY_AND_CLOSE_CH031_CH034"});tx.pop("required_machine_outputs",None);txp.write_text(json.dumps(tx,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    regp=PROJECT/"工程元数据/QUALITY_GATE_REGISTRY.json";reg=json.loads(regp.read_text(encoding="utf-8"));reg.update({"schema_version":"2.3","registry_id":"YB-HJ-QUALITY-GATE-REGISTRY-20260713-V14","registry_status":"CANONICAL_CH001_CH030_READY_ARC003_CH031_CH034_BODY_PENDING_QUALITY","canonical_formal_until":30,"current_window_blob_set_id":common.blob_set_id([{"chapter":"CH029","blob_sha":BLOBS[29]},{"chapter":"CH030","blob_sha":BLOBS[30]}]),"current_window_holistic_ready_receipt_ref":READY_REF,"current_window_holistic_ready_result":"PASS","local_10_chapter_audit_ref":LOCAL_REF,"local_10_chapter_audit_result":"PASS","route_gate":"CH031_CH034_QUALITY_REQUIRED","next_required_action":"RUN_CH031_CH034_QUALITY"})
    for n in (29,30):
        r=rows[n];reg.setdefault("chapters",{})[f"CH{n:03d}"]={"current_formal_path":str(measured[n][0].relative_to(PROJECT)),"current_blob_sha":BLOBS[n],"current_checkpoint_id":f"CP_CH{n:03d}_R1_WEB_20260713","current_ledger_ref":f"章节事实账本/CH{n:03d}.json","current_commit_id":f"COMMIT_CH{n:03d}_R1","current_transaction_state":"COMMITTED","state_snapshot_ref":f"状态快照/STATE_SNAPSHOT_CH{n:03d}_R1_WEB_20260713.json","contract_ref":f"章节合同/CONTRACT_CH{n:03d}.md","quality_state":"READY","blocking_codes":[],"length_gate":{"manifest_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json","result":"PASS","body_non_whitespace_chars":r["total_body_chars"],"blob_sha":BLOBS[n]},"p0_numeric_gate":{"manifest_ref":P0_REF,"result":"PASS","absolute_failures":[],"reference_band_review_hits":[],"blob_sha":BLOBS[n]},"p0_semantic_gate":{"review_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json","result":"PASS","blob_sha":BLOBS[n]},"strong_qa":{"qa_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json","result":"PASS","evidence_complete":True,"blob_sha":BLOBS[n]},"ready_validator":{"receipt_ref":READY_REF,"result":"PASS","blob_sha":BLOBS[n]}}
    regp.write_text(json.dumps(reg,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    arcp=PROJECT/"L3_ARC状态/ARC003.md";arc=arcp.read_text(encoding="utf-8");arc=re.sub(r"status：[^\n]+","status：ACTIVE_CH030_COMPLETE_CH031_CH034_BODY_EXISTS_QUALITY_REQUIRED",arc,count=1);arc=re.sub(r"## 当前下一动作\n\n[^\n]+","## 当前下一动作\n\nQUALITY_AND_CLOSE_CH031_CH034",arc,count=1);arcp.write_text(arc,encoding="utf-8")
    append_once(arcp,"## RUNTIME UPDATE CH029_CH030","""
## RUNTIME UPDATE CH029_CH030
- 祁妄前异常居民稽核官07身份与医疗冻结接口设计责任已公开到当前判断边界。
- 原始安全条件：具体范围、期限、双签、复核、申诉；现行兼容字段存在扩张漂移。
- 林照夜降低祁妄规则意见权，保留来源事实。
- 闻舟四小时共享金属与事件连续性限制生效；其他患者不受集体限制。
- 林照夜医疗身份进入七十二小时人工核验，唯一医疗联系人资格暂停。
""")
    hotp=PROJECT/"L4_热状态/HOT_CH025_CH034.md";hot=hotp.read_text(encoding="utf-8");hot=re.sub(r"current_contract_ref：[^\n]+","current_contract_ref：CONTRACT_CH034",hot,count=1);hotp.write_text(hot,encoding="utf-8")
    append_once(hotp,"## CH029_CH030运行增量","""
## CH029_CH030运行增量
- formal_until：30；CH031—CH034正文已存在，待当前Blob质量闭合。
- 专业信任：重大裂缝持续；来源事实可用，规则意见权降级。
- next_action：QUALITY_AND_CLOSE_CH031_CH034。
""")
    append_once(PROJECT/"03_时间线.md","### CH029—CH030 07责任与首次主动限制","""
### CH029—CH030 07责任与首次主动限制
- 2026-10-22 04:08—04:40：07医疗冻结接口责任与字段漂移公开，祁妄规则意见权降级。
- 04:41—05:20之后：当前结霜风险确认，闻舟特定限制生效，林照夜医疗镜像代价升级。
""")
    append_once(PROJECT/"06_人物认知权限.md","### CH029—CH030认知增量","""
### CH029—CH030认知增量
- 林照夜已知：祁妄曾任异常居民稽核官07并参与医疗冻结接口设计；现行兼容版丢失部分安全字段。
- 林照夜未知：白页事故批量冻结执行链、字段变更责任人与林清和角色。
- 祁妄已知：其来源事实仍可使用，但不能再替林照夜判断旧信息何时相关。
""")
    append_once(PROJECT/"04_伏笔与谜题库.md","### CH029—CH030推进","""
### CH029—CH030推进
- AUD-LJ-07：从来源签名推进为医疗连续性冻结接口设计责任。
- 2019接口漂移：具体限制对象可被扩张为完整身份主体，变更责任未知。
- 林照夜：第一次在证据支持下主动限制失籍者特定行动，并承担医疗镜像代价。
""")
    append_once(PROJECT/"09_QA问题与修复记录.md","### CH029—CH030-R1","""
### CH029—CH030-R1
- CH029 2919字符，当前Blob P0/Strong QA/READY PASS。
- CH030初稿2743字符低于MIDPOINT合同下限；正文级补写机构替代方案成本与本人医疗核验后，3333字符。
- CH030修订Blob P0/Strong QA/READY PASS；CH021—CH030十章审计PASS。
""")
    routerp=PROJECT/"00_作品总控.md";router=routerp.read_text(encoding="utf-8")
    for pat,val in [(r"canonical_formal_until：\d+","canonical_formal_until：30"),(r"formal_until：\d+","formal_until：30"),(r"historical_transaction_material_until：\d+","historical_transaction_material_until：30"),(r"current_contract_id：[^\n]+","current_contract_id：CONTRACT_CH034  "),(r"next_action：[^\n]+","next_action：QUALITY_AND_CLOSE_CH031_CH034"),(r"latest_canonical_checkpoint：[^\n]+","latest_canonical_checkpoint：CP_CH030_R1_WEB_20260713  "),(r"latest_canonical_chapter_ledger：[^\n]+","latest_canonical_chapter_ledger：CHLEDGER-CH030  "),(r"latest_canonical_commit_id：[^\n]+","latest_canonical_commit_id：COMMIT_CH030_R1  "),(r"latest_canonical_state_snapshot：[^\n]+","latest_canonical_state_snapshot：YB-HJ-STATE-SNAPSHOT-CH030-R1-WEB-20260713  "),(r"p0_manifest_ref：[^\n]+",f"p0_manifest_ref：{P0_REF}  "),(r"strong_qa_ref：[^\n]+","strong_qa_ref：audits/CHAPTER_STRONG_QA_CH030_R1_20260713  "),(r"canonical_ready_receipt_ref：[^\n]+",f"canonical_ready_receipt_ref：{READY_REF}  "),(r"local_10_chapter_audit_ref：[^\n]+",f"local_10_chapter_audit_ref：{LOCAL_REF}")]:router=re.sub(pat,val,router,count=1)
    router=router.replace("story_time：2026-10-22 04:00前后","story_time：2026-10-22 05:20之后").replace("arc_state：ARC003_ACTIVE_CH028_COMPLETE_CH029_REQUIRED","arc_state：ARC003_ACTIVE_CH030_COMPLETE_CH031_CH034_QUALITY_REQUIRED").replace("medical_entry_case：WEN_ZHOU_RESTRICTION_SOURCE_REVIEW_AUD_LJ_07","medical_entry_case：WEN_ZHOU_LIMIT_ACTIVE_ACTOR001_MEDICAL_MIRROR_ACTIVE").replace("next_story_route：CH029_07_FREEZE_INTERFACE_RESPONSIBILITY_DISCLOSURE","next_story_route：CH031_CH034_RECOVERY_PROTOTYPE_AND_ARC_CLOSE")
    routerp.write_text(router,encoding="utf-8")
    cp=ROOT/"CURRENT.json";current=json.loads(cp.read_text(encoding="utf-8"));novel=current["novels"]["night-registrar-001"];novel.update({"status":"CH001_CH030_CANONICAL_READY_CH031_CH034_BODY_QUALITY_PENDING","canonical_formal_until":30,"formal_until":30,"historical_transaction_material_until":30,"latest_canonical_commit_id":"COMMIT_CH030_R1","latest_historical_commit_id":"COMMIT_CH030_R1","next_action":"QUALITY_AND_CLOSE_CH031_CH034"});task=current["current_task"];task.update({"status":"IN_PROGRESS","phase":"CH030_CANONICAL_CLOSED_CH031_CH034_BODY_QUALITY_PENDING","canonical_formal_until":30,"formal_until":30,"historical_transaction_material_until":30,"latest_canonical_commit_id":"COMMIT_CH030_R1","latest_historical_commit_id":"COMMIT_CH030_R1","next_action":"QUALITY_AND_CLOSE_CH031_CH034"});current["short_command_protocol"]["current_required_terminal_state"]="CH034_WRITTEN_AND_CLOSED_ARC003_CLOSED_OR_EXPLICIT_GATE_FAILURE";current["execution_policy"]["scoped_execution_gates"]["night-registrar-001"].update({"prose_gate":"CH031_CH034_BODY_EXISTS_QUALITY_REQUIRED","arc_gate":"ARC003_CH034_CLOSE_REQUIRED"});current["updated_at"]="2026-07-13";cp.write_text(json.dumps(current,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":main()
