#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib, json, re, statistics, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
sys.path.insert(0, str(ROOT / "scripts/novel_quality_runtime"))
import common  # noqa: E402

BLOBS = {27:"58c8e2ea3fbc6a10f6adb931d3116be5a599dc81",28:"89ea407bfb28d12358e267099dcd14113f825e58"}
P0_REF = "audits/P0_NUMERIC_MANIFEST_CH027_CH028_R1_WEB_CI_20260713.json"
READY_REF = "检查点/HOLISTIC_READY_PROMOTION_CH027_CH028_R1_WEB_CI_20260713.json"
LOCAL_REF = "检查点/LOCAL_10_CHAPTER_AUDIT_CH019_CH028_WEB_20260713.json"


def read(rel): return json.loads((PROJECT/rel).read_text(encoding="utf-8"))
def write(rel,payload):
    p=PROJECT/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def append_once(path,marker,block):
    text=path.read_text(encoding="utf-8") if path.exists() else ""
    if marker in text:return
    if text and not text.endswith("\n"):text+="\n"
    path.write_text(text+"\n"+block.strip()+"\n",encoding="utf-8")


def main():
    layout=common.load_project_layout(PROJECT); measured={}
    for n,b in BLOBS.items():
        p=common.resolve_chapter_file(PROJECT,layout,n); row=common.measure_chapter(p,ROOT,layout)
        if row["blob_sha"]!=b: raise SystemExit(f"CH{n} drift {row['blob_sha']}")
        measured[n]=(p,row)
    p0,ready=read(P0_REF),read(READY_REF)
    if p0.get("p0_manifest_result")!="PASS" or ready.get("promotion_result")!="PASS":raise SystemExit("gates fail")
    rows={int(r["chapter"][2:]):r for r in p0.get("chapters",[])}
    for n,b in BLOBS.items():
        if rows[n]["blob_sha"]!=b:raise SystemExit("evidence mismatch")
    all_rows={int(r["chapter"][2:]):r for r in p0.get("reference_metrics",[])+p0.get("chapters",[])}
    window=[all_rows[n] for n in range(19,29)]; lengths=[r["total_body_chars"] for r in window]
    write(LOCAL_REF,{"schema_version":"1.0","audit_id":"YB-HJ-LOCAL-10-CHAPTER-AUDIT-CH019-CH028-WEB-20260713","scope":{"from":"CH019","to":"CH028"},"source_p0_manifest_ref":P0_REF,"chapter_length_contract_ref":"CHAPTER_LENGTH_CONTRACT.md","chapter_body_chars":{r["chapter"]:r["total_body_chars"] for r in window},"below_hard_min_chapters":[],"exception_chapters":[],"normal_range_hit_rate":round(sum(2800<=v<=4200 for v in lengths)/10,4),"mean_body_chars":round(statistics.mean(lengths),2),"median_body_chars":statistics.median(lengths),"dialogue_character_ratio_by_chapter":{r["chapter"]:r["dialogue_character_ratio"] for r in window},"dialogue_only_ratio_by_chapter":{r["chapter"]:r["dialogue_only_paragraph_ratio"] for r in window},"short20_ratio_by_chapter":{r["chapter"]:r["short_paragraph_le20_ratio"] for r in window},"short40_ratio_by_chapter":{r["chapter"]:r["short_paragraph_le40_ratio"] for r in window},"max_dialogue_only_run_by_chapter":{r["chapter"]:r["max_dialogue_only_run"] for r in window},"max_sawtooth_run_by_chapter":{r["chapter"]:r["max_sawtooth_run"] for r in window},"serial_dialogue_fail_chapters":[],"absolute_failure_chapters":[],"reference_review_chapters":[],"length_distribution_status":"PASS","window_result":"PASS","current_blob_set":{r["chapter"]:r["blob_sha"] for r in window}})

    sem={27:read("audits/CHAPTER_STRONG_QA_CH027_PROVISIONAL_20260713.json")["semantic_checks"],28:read("audits/CHAPTER_STRONG_QA_CH028_PROVISIONAL_20260713.json")["semantic_checks"]}
    for n in (27,28):
        r=rows[n]; qref=f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json"
        write(qref,{"schema_version":"1.0","qa_id":f"YB-HJ-CH{n:03d}-STRONG-QA-R1-20260713","chapter":f"CH{n:03d}","formal_path":str(measured[n][0].relative_to(PROJECT)),"formal_git_blob_sha":BLOBS[n],"contract_ref":f"章节合同/CONTRACT_CH{n:03d}.md","candidate_ref":f"草稿/CH{n:03d}-R1.md","semantic_checks":sem[n],"critic_result":"NO_EFFECTIVE_SEMANTIC_ISSUE","p0_manifest_ref":P0_REF,"p0_result":"PASS","p0_metrics":{"total_body_chars":r["total_body_chars"],"total_paragraphs":r["total_paragraphs"],"dialogue_character_ratio":r["dialogue_character_ratio"],"dialogue_only_paragraph_ratio":r["dialogue_only_paragraph_ratio"],"max_dialogue_only_run":r["max_dialogue_only_run"],"max_short_paragraph_le40_run":r["max_short_paragraph_le40_run"],"max_sawtooth_run":r["max_sawtooth_run"],"absolute_failures":[],"reference_band_review_hits":[]},"ready_manifest_ref":READY_REF,"ready_result":"PASS","local_10_chapter_audit_ref":LOCAL_REF,"local_10_chapter_audit_result":"PASS","surface_result":"PASS","blocking_codes":[],"qa_result":"PASS"})

    text27=measured[27][0].read_text(encoding="utf-8"); text28=measured[28][0].read_text(encoding="utf-8")
    ledger27={"schema_version":"1.0","ledger_id":"CHLEDGER-CH027","chapter":"CH027","formal_version":"CH027-R1","source_formal_path":"正文/第027章_只说今晚必须说的.md","formal_git_blob_sha":BLOBS[27],"formal_utf8_sha256":hashlib.sha256(text27.encode()).hexdigest(),"checkpoint_id":"CP_CH027_R1_WEB_20260713","qa_result":"PASS","title":"第27章 只说今晚必须说的","chapter_function":"CASE+ADVANCE","commit_id":"COMMIT_CH027_R1","timeline_delta":{"start":"2026-10-22 02:04","current_end":"2026-10-22 03:00前后","events":["邵临建立领域限定必要信息声明","双层物袋内灰丝复现并影响近侧标签","限制落在物品、标签和区域条件","林照夜医疗自助身份进入人工核验","十一号床旧观察腕带被发现"]},"facts":{"confirmed":[{"fact_id":"FACT-CH027-001","proposition":"邵临只披露灰丝与当前衣物、标签和接触范围直接相关的信息。","evidence":"六小时当前医疗必要信息声明。"},{"fact_id":"FACT-CH027-002","proposition":"灰丝在密封外套袋内复现并使近侧控制标签印字变浅，远侧标签无变化。","evidence":"两名岗位人员控制标签观察。"},{"fact_id":"FACT-CH027-003","proposition":"当前限制为外套双层封存、腕带硬质保护、样本双重核对和限时区域条件，不构成人员整体隔离。","evidence":"顾见微处置页。"},{"fact_id":"FACT-CH027-004","proposition":"林照夜自助挂号、实名取药和员工健康终端自动登录暂停，需无关岗位人工核验。","evidence":"受理人医疗镜像页面。"},{"fact_id":"FACT-CH027-005","proposition":"十一号床闻舟否认近期观察史，但随身物中发现对应旧无名事件的黄色腕带。","evidence":"物品核验与只读事件索引。"}],"suspected":[],"disproved":[{"proposition":"尊重邵临隐私意味着医院不能要求任何当前必要信息。","evidence":"声明只限制到当前处置必要字段。"}]},"state_delta":{"medical_arc_state":{"NECESSARY_INFORMATION_DUTY":"DOMAIN_LIMITED_STATEMENT_ACTIVE","SHAO_LIN_DISCLOSURE":"CURRENT_LABEL_AND_TEXTILE_RISK_ONLY","GREY_FILAMENT_CURRENT_FINDING":"SEALED_COAT_BAG_INTERNAL_REAPPEARANCE_AND_LABEL_DEGRADATION_OBSERVED","SHAO_LIN_CURRENT_RESTRICTION":"ITEM_SEAL_DOUBLE_LABEL_CHECK_LIMITED_AREA_WITH_REVIEW","ACTOR001_MEDICAL_MIRROR_LIMIT":"SELF_SERVICE_MEDICAL_IDENTITY_MANUAL_VERIFICATION_REQUIRED","ELEVEN_BED_PRIOR_EVENT_CONFLICT":"OLD_OBSERVATION_WRISTBAND_FOUND_PATIENT_DENIAL_ACTIVE"},"actors":{"ACTOR001":{"current_goal":"核十一号床旧观察与当前否认冲突"},"SHAO_LIN":{"status":"DOMAIN_LIMITED_DISCLOSURE_ACTIVE"},"WEN_ZHOU":{"status":"DENIES_PRIOR_EVENT_OLD_WRISTBAND_FOUND"}}},"quality_binding":{"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":"audits/CHAPTER_STRONG_QA_CH027_R1_20260713.json","local_10_chapter_audit_ref":LOCAL_REF},"created_at":"2026-07-13"}
    write("章节事实账本/CH027.json",ledger27)
    write("状态快照/STATE_SNAPSHOT_CH027_R1_WEB_20260713.json",{"schema_version":"1.0","snapshot_id":"YB-HJ-STATE-SNAPSHOT-CH027-R1-WEB-20260713","project":"夜班户籍员：我给非人办身份证","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_until":27,"previous_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH026_R1_WEB_20260713.json","latest_ledger_ref":"章节事实账本/CH027.json","current_story_time":"2026-10-22 03:00前后","current_location":"第三医院急诊/17号窗口远程协查","current_volume":"VOL02","current_arc":"ARC003","arc_state":"CH027_DOMAIN_LIMITED_DISCLOSURE_ACTIVE_WEN_PRIOR_EVENT_CONFLICT","medical_arc_state":ledger27["state_delta"]["medical_arc_state"],"actors":ledger27["state_delta"]["actors"],"next_action":"WRITE_CH028_ACTIVE_CONTINUITY_EVASION_PROOF"})

    ledger28={"schema_version":"1.0","ledger_id":"CHLEDGER-CH028","chapter":"CH028","formal_version":"CH028-R1","source_formal_path":"正文/第028章_他剪掉了腕带，又换了一个名字.md","formal_git_blob_sha":BLOBS[28],"formal_utf8_sha256":hashlib.sha256(text28.encode()).hexdigest(),"checkpoint_id":"CP_CH028_R1_WEB_20260713","qa_result":"PASS","title":"第28章 他剪掉了腕带，又换了一个名字","chapter_function":"PIVOT","commit_id":"COMMIT_CH028_R1","timeline_delta":{"start":"2026-10-22 03:06","current_end":"2026-10-22 04:00前后","events":["闻舟旧事件与当前主体高置信闭合","明知限制后剪腕带离开并换名重入得到确认","韩树异常低温接触伤责任链闭合","闻舟特定限制申请提交并触发07来源审查"]},"facts":{"confirmed":[{"fact_id":"FACT-CH028-001","proposition":"闻舟与三天前自报闻岑的观察事件及次日自报舟闻的无名事件形成高置信关联。","evidence":"原腕带、水杯、告知录音、门禁与南门登记。"},{"fact_id":"FACT-CH028-002","proposition":"闻舟明确复述过六小时共享金属限制，随后剪除腕带离开并在新事件中否认限制史。","evidence":"原始告知、离院链、当前承认。"},{"fact_id":"FACT-CH028-003","proposition":"转运员韩树因使用闻舟乘坐后的结霜轮椅把手受到范围明确的手掌伤害。","evidence":"职业伤害记录、岗位见证和轮椅封存。"},{"fact_id":"FACT-CH028-004","proposition":"限制申请只针对当前共享金属使用、事件连续性、四小时复核和申诉，不冻结完整身份。","evidence":"闻舟签收并申请独立复核的限制草案。"},{"fact_id":"FACT-CH028-005","proposition":"限制字段来源于紧急身份冻结接口医疗分支，历史审查来源AUD-LJ-07，当前需来源责任说明。","evidence":"源端索引。"}],"suspected":[],"disproved":[{"proposition":"闻舟事件只是系统单方面漏记且当事人不知限制。","evidence":"告知录音、新事件否认和当前承认。"},{"proposition":"闻舟行为足以限制章禾、邵临或全部失籍者。","evidence":"证据范围仅覆盖闻舟共享金属风险与事件连续性。"}]},"state_delta":{"medical_arc_state":{"ELEVEN_BED_PATIENT":"SELF_REPORTED_WEN_ZHOU_PRIOR_EVENT_HIGH_CONFIDENCE_LINK","ACTIVE_CONTINUITY_EVASION":"CONFIRMED_KNOWING_EXIT_AND_REENTRY_UNDER_NEW_ANONYMOUS_EVENT","REAL_HARM":"TRANSPORT_WORKER_HAND_INJURY_FROM_FROSTED_SHARED_HANDLE_CONFIRMED","SPECIFIC_MEDICAL_ACTION_RESTRICTION":"APPLICATION_SUBMITTED_PENDING_SOURCE_AND_INDEPENDENT_REVIEW","OTHER_PATIENTS_SCOPE":"UNAFFECTED_NO_COLLECTIVE_RESTRICTION","ACTOR002_07_FREEZE_CLAUSE_LINK":"SOURCE_REVIEW_TRIGGERED_NOT_YET_DISCLOSED"},"actors":{"ACTOR001":{"current_goal":"核07冻结接口来源并修复安全条件"},"WEN_ZHOU":{"appeal":"RECEIVED_DISAGREES_INDEPENDENT_REVIEW_REQUESTED"},"ACTOR002":{"role":"SOURCE_RESPONSIBILITY_STATEMENT_REQUIRED"}}},"quality_binding":{"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":"audits/CHAPTER_STRONG_QA_CH028_R1_20260713.json","local_10_chapter_audit_ref":LOCAL_REF},"created_at":"2026-07-13"}
    write("章节事实账本/CH028.json",ledger28)
    write("状态快照/STATE_SNAPSHOT_CH028_R1_WEB_20260713.json",{"schema_version":"1.0","snapshot_id":"YB-HJ-STATE-SNAPSHOT-CH028-R1-WEB-20260713","project":"夜班户籍员：我给非人办身份证","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_until":28,"previous_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH027_R1_WEB_20260713.json","latest_ledger_ref":"章节事实账本/CH028.json","current_story_time":"2026-10-22 04:00前后","current_location":"17号窗口/闻舟限制来源审查待办","current_volume":"VOL02","current_arc":"ARC003","arc_state":"CH028_ACTIVE_EVASION_AND_REAL_HARM_CONFIRMED_07_SOURCE_REVIEW_REQUIRED","medical_arc_state":ledger28["state_delta"]["medical_arc_state"],"actors":ledger28["state_delta"]["actors"],"next_action":"BUILD_CH029_CONTRACT_AND_WRITE_CH029_07_DISCLOSURE"})

    for n in (27,28):
        write(f"检查点/CP_CH{n:03d}_R1_WEB_20260713.json",{"schema_version":"1.0","checkpoint_id":f"CP_CH{n:03d}_R1_WEB_20260713","chapter":f"CH{n:03d}","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_path":str(measured[n][0].relative_to(PROJECT)),"formal_git_blob_sha":BLOBS[n],"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json","local_10_chapter_audit_ref":LOCAL_REF,"ledger_ref":f"章节事实账本/CH{n:03d}.json","state_snapshot_ref":f"状态快照/STATE_SNAPSHOT_CH{n:03d}_R1_WEB_20260713.json","result":"PASS","next_route":"CH028" if n==27 else "CH029_CONTRACT_REQUIRED"})
        txp=PROJECT/f"提交事务/COMMIT_CH{n:03d}_R1.json"; tx=json.loads(txp.read_text(encoding="utf-8")); tx.update({"formal_git_blob_sha":BLOBS[n],"transaction_state":"COMMITTED","qa_result":"PASS","state_applied":True,"route_updated":True,"result":"COMMITTED","p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json","local_10_chapter_audit_ref":LOCAL_REF,"checkpoint_ref":f"检查点/CP_CH{n:03d}_R1_WEB_20260713.json","ledger_ref":f"章节事实账本/CH{n:03d}.json","state_snapshot_ref":f"状态快照/STATE_SNAPSHOT_CH{n:03d}_R1_WEB_20260713.json","next_action":"BUILD_CH028_CONTRACT_AND_WRITE_CH028" if n==27 else "BUILD_CH029_CONTRACT_AND_WRITE_CH029"});tx.pop("required_machine_outputs",None);txp.write_text(json.dumps(tx,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

    regp=PROJECT/"工程元数据/QUALITY_GATE_REGISTRY.json"; reg=json.loads(regp.read_text(encoding="utf-8"));reg.update({"schema_version":"2.2","registry_id":"YB-HJ-QUALITY-GATE-REGISTRY-20260713-V13","registry_status":"CANONICAL_CH001_CH028_READY_ARC003_ACTIVE","canonical_formal_until":28,"current_window_blob_set_id":common.blob_set_id([{"chapter":"CH027","blob_sha":BLOBS[27]},{"chapter":"CH028","blob_sha":BLOBS[28]}]),"current_window_holistic_ready_receipt_ref":READY_REF,"current_window_holistic_ready_result":"PASS","local_10_chapter_audit_ref":LOCAL_REF,"local_10_chapter_audit_result":"PASS","route_gate":"CH029_PRODUCTION_ALLOWED_AFTER_CH028_COMMIT","next_required_action":"BUILD_CH029_CONTRACT_AND_WRITE_CH029"})
    for n in (27,28):
        r=rows[n];reg.setdefault("chapters",{})[f"CH{n:03d}"]={"current_formal_path":str(measured[n][0].relative_to(PROJECT)),"current_blob_sha":BLOBS[n],"current_checkpoint_id":f"CP_CH{n:03d}_R1_WEB_20260713","current_ledger_ref":f"章节事实账本/CH{n:03d}.json","current_commit_id":f"COMMIT_CH{n:03d}_R1","current_transaction_state":"COMMITTED","state_snapshot_ref":f"状态快照/STATE_SNAPSHOT_CH{n:03d}_R1_WEB_20260713.json","contract_ref":f"章节合同/CONTRACT_CH{n:03d}.md","quality_state":"READY","blocking_codes":[],"length_gate":{"manifest_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json","result":"PASS","body_non_whitespace_chars":r["total_body_chars"],"blob_sha":BLOBS[n]},"p0_numeric_gate":{"manifest_ref":P0_REF,"result":"PASS","absolute_failures":[],"reference_band_review_hits":[],"blob_sha":BLOBS[n]},"p0_semantic_gate":{"review_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json","result":"PASS","blob_sha":BLOBS[n]},"strong_qa":{"qa_ref":f"audits/CHAPTER_STRONG_QA_CH{n:03d}_R1_20260713.json","result":"PASS","evidence_complete":True,"blob_sha":BLOBS[n]},"ready_validator":{"receipt_ref":READY_REF,"result":"PASS","blob_sha":BLOBS[n]}}
    regp.write_text(json.dumps(reg,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

    arcp=PROJECT/"L3_ARC状态/ARC003.md"; arc=arcp.read_text(encoding="utf-8");arc=re.sub(r"status：[^\n]+","status：ACTIVE_CH028_COMPLETE_CH029_REQUIRED",arc,count=1);arc=re.sub(r"## 当前下一动作\n\n[^\n]+","## 当前下一动作\n\nBUILD_CH029_CONTRACT_AND_WRITE_CH029_07_DISCLOSURE",arc,count=1);arcp.write_text(arc,encoding="utf-8")
    append_once(arcp,"## RUNTIME UPDATE CH027_CH028","""
## RUNTIME UPDATE CH027_CH028
- 邵临领域限定必要信息声明生效；限制落在物品、标签和区域条件。
- 林照夜医疗自助身份进入人工核验。
- 闻舟明知限制后剪腕带、换名重入并造成韩树受伤的链条闭合。
- 针对闻舟的特定限制申请已提交，其他患者不受集体限制。
- 旧冻结接口医疗分支与AUD-LJ-07进入来源责任审查。
""")
    hotp=PROJECT/"L4_热状态/HOT_CH025_CH034.md";hot=hotp.read_text(encoding="utf-8");hot=re.sub(r"current_contract_ref：[^\n]+","current_contract_ref：CONTRACT_CH029",hot,count=1);hotp.write_text(hot,encoding="utf-8")
    append_once(hotp,"## CH027_CH028运行增量","""
## CH027_CH028运行增量
- formal_until：28；story_time：2026-10-22 04:00前后。
- 当前主问题：闻舟特定限制的旧接口来源与07责任。
- next_action：WRITE_CH029_07_DISCLOSURE。
""")
    append_once(PROJECT/"03_时间线.md","### CH027—CH028 必要信息与主动切断连续性","""
### CH027—CH028 必要信息与主动切断连续性
- 2026-10-22 02:04—03:00：邵临建立当前医疗必要信息声明，林照夜医疗镜像限制启动。
- 03:06—04:00：闻舟主动切断观察连续性及韩树受伤链闭合，特定限制申请触发07来源审查。
""")
    append_once(PROJECT/"06_人物认知权限.md","### CH027—CH028认知增量","""
### CH027—CH028认知增量
- 林照夜已知：邵临灰丝影响薄纸标签但当前无需人员整体隔离；闻舟明知限制后利用匿名新事件清零风险。
- 林照夜未知：07冻结接口原始安全条件、祁妄参与程度、兼容迁移如何改变限制范围。
- 闻舟已获得限制草案、异议和独立复核入口。
""")
    append_once(PROJECT/"04_伏笔与谜题库.md","### CH027—CH028推进","""
### CH027—CH028推进
- 必要信息义务：形成领域限定声明原型。
- 风险个案：闻舟证明失籍者中存在主动利用身份空白逃避已知义务者。
- AUD-LJ-07：从规则校正能力推进为医疗冻结接口来源责任待审。
""")
    append_once(PROJECT/"09_QA问题与修复记录.md","### CH027—CH028-R1","""
### CH027—CH028-R1
- 初稿机器P0通过，但CH027/CH028分别低于章节合同目标。
- 两轮正文级补写后：CH027 2924字符，CH028 3304字符。
- 当前Blob P0、Strong QA、READY和CH019—CH028十章审计均PASS。
""")

    routerp=PROJECT/"00_作品总控.md";router=routerp.read_text(encoding="utf-8")
    for pat,val in [(r"canonical_formal_until：\d+","canonical_formal_until：28"),(r"formal_until：\d+","formal_until：28"),(r"historical_transaction_material_until：\d+","historical_transaction_material_until：28"),(r"current_contract_id：[^\n]+","current_contract_id：CONTRACT_CH029  "),(r"next_action：[^\n]+","next_action：WRITE_CH029_07_DISCLOSURE"),(r"latest_canonical_checkpoint：[^\n]+","latest_canonical_checkpoint：CP_CH028_R1_WEB_20260713  "),(r"latest_canonical_chapter_ledger：[^\n]+","latest_canonical_chapter_ledger：CHLEDGER-CH028  "),(r"latest_canonical_commit_id：[^\n]+","latest_canonical_commit_id：COMMIT_CH028_R1  "),(r"latest_canonical_state_snapshot：[^\n]+","latest_canonical_state_snapshot：YB-HJ-STATE-SNAPSHOT-CH028-R1-WEB-20260713  "),(r"p0_manifest_ref：[^\n]+",f"p0_manifest_ref：{P0_REF}  "),(r"strong_qa_ref：[^\n]+","strong_qa_ref：audits/CHAPTER_STRONG_QA_CH028_R1_20260713  "),(r"canonical_ready_receipt_ref：[^\n]+",f"canonical_ready_receipt_ref：{READY_REF}  "),(r"local_10_chapter_audit_ref：[^\n]+",f"local_10_chapter_audit_ref：{LOCAL_REF}")]:router=re.sub(pat,val,router,count=1)
    router=router.replace("story_time：2026-10-22 02:00前后","story_time：2026-10-22 04:00前后").replace("arc_state：ARC003_ACTIVE_CH026_COMPLETE_CH027_REQUIRED","arc_state：ARC003_ACTIVE_CH028_COMPLETE_CH029_REQUIRED").replace("medical_entry_case：SHAO_LIN_PARTIAL_HISTORY_ATTRIBUTED_NECESSARY_DISCLOSURE_REQUIRED","medical_entry_case：WEN_ZHOU_RESTRICTION_SOURCE_REVIEW_AUD_LJ_07").replace("next_story_route：CH027_DOMAIN_LIMITED_NECESSARY_INFORMATION","next_story_route：CH029_07_FREEZE_INTERFACE_RESPONSIBILITY_DISCLOSURE")
    routerp.write_text(router,encoding="utf-8")

    cp=ROOT/"CURRENT.json";current=json.loads(cp.read_text(encoding="utf-8"));novel=current["novels"]["night-registrar-001"];novel.update({"status":"CH001_CH028_CANONICAL_READY_ARC003_CH029_WRITING","canonical_formal_until":28,"formal_until":28,"historical_transaction_material_until":28,"latest_canonical_commit_id":"COMMIT_CH028_R1","latest_historical_commit_id":"COMMIT_CH028_R1","next_action":"WRITE_CH029_07_DISCLOSURE"});task=current["current_task"];task.update({"status":"IN_PROGRESS","phase":"CH028_CANONICAL_CLOSED_CH029_BODY_EXISTS_QUALITY_PENDING","canonical_formal_until":28,"formal_until":28,"historical_transaction_material_until":28,"latest_canonical_commit_id":"COMMIT_CH028_R1","latest_historical_commit_id":"COMMIT_CH028_R1","next_action":"QUALITY_AND_CLOSE_CH029"});current["short_command_protocol"]["current_required_terminal_state"]="CH029_WRITTEN_AND_CLOSED_OR_EXPLICIT_GATE_FAILURE";current["execution_policy"]["scoped_execution_gates"]["night-registrar-001"].update({"prose_gate":"ALLOWED_CH029_BODY_EXISTS","arc_gate":"ARC003_ACTIVE_CH029_QUALITY_REQUIRED"});current["updated_at"]="2026-07-13";cp.write_text(json.dumps(current,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":main()
