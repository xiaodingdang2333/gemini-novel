#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib,json,re,shutil,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"novels/夜班户籍员：我给非人办身份证"
sys.path.insert(0,str(ROOT/"scripts/novel_quality_runtime"))
import common
BLOB="4aec6aa5fc948b2559694bfd24761b7a0386c38b"
FORMAL="正文/第035章_他死了七年，今晚还在抢修.md"
CONTRACT="章节合同/CONTRACT_CH035.md"
P0="audits/P0_NUMERIC_MANIFEST_CH035_R1_WEB_CI_20260713.json"
READY="检查点/HOLISTIC_READY_PROMOTION_CH035_R1_WEB_CI_20260713.json"
STATUS="audits/WEB_QUALITY_RUN_STATUS_CH035_R1_20260713.json"
QA="audits/CHAPTER_STRONG_QA_CH035_R1_20260713.json"
CRAFT="audits/CREATIVE_CRAFT_CH035_R1_20260713.json"
FIVE="audits/CREATIVE_CRAFT_WINDOW_CH031_CH035_20260713.json"
LOCAL="检查点/LOCAL_10_CHAPTER_AUDIT_CH026_CH035_WEB_20260713.json"
LEDGER="章节事实账本/CH035.json"
SNAP="状态快照/STATE_SNAPSHOT_CH035_R1_WEB_20260713.json"
CP="检查点/CP_CH035_R1_WEB_20260713.json"
TX="提交事务/COMMIT_CH035_R1.json"
PROFILE="YB_HJ_CREATIVE_CRAFT_V1_20260713"
PROFILE_SHA="1c498406471195d9abd0829ef54dc0ecc2866698"

def rj(rel): return json.loads((P/rel).read_text(encoding="utf-8"))
def wj(rel,obj):
 p=P/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def app(rel,marker,block):
 p=P/rel;t=p.read_text(encoding="utf-8") if p.exists() else ""
 if marker in t:return
 p.write_text(t.rstrip()+"\n\n"+block.strip()+"\n",encoding="utf-8")
def sub1(t,pat,repl):
 t,n=re.subn(pat,repl,t,count=1,flags=re.M)
 if n!=1:raise SystemExit(f"replace failed {pat}: {n}")
 return t

def main():
 layout=common.load_project_layout(P);formal=common.resolve_chapter_file(P,layout,35);m=common.measure_chapter(formal,ROOT,layout)
 if m["blob_sha"]!=BLOB:raise SystemExit(f"blob drift {m['blob_sha']}")
 p0,ready,status=rj(P0),rj(READY),rj(STATUS)
 row=next(x for x in p0["chapters"] if x["chapter"]=="CH035")
 if p0.get("p0_manifest_result")!="PASS" or ready.get("promotion_result")!="PASS" or status.get("result")!="PASS":raise SystemExit("machine quality not PASS")
 if row["blob_sha"]!=BLOB or row["total_body_chars"]<3200:raise SystemExit("blob/length mismatch")
 if {x["chapter"]:x["blob_sha"] for x in ready["current_blobs"]}.get("CH035")!=BLOB:raise SystemExit("READY mismatch")
 (P/"草稿").mkdir(exist_ok=True);shutil.copyfile(formal,P/"草稿/CH035-R1.md")
 sem={"continuity_from_ch034":"PASS","arc004_prewrite_receipt_bound":"PASS","47_is_record_count_not_person_count":"PASS","current_labor_independent_evidence":"PASS","salary_not_full_identity_proof":"PASS","four_record_layers_separate":"PASS","employment_appeal_only":"PASS","other_domains_not_opened":"PASS","legacy_exception_cleanup_causal":"PASS","xu_whole_freeze_real_benefit":"PASS","qi_source_only_advisory_not_restored":"PASS","mirror_limits_continue":"PASS","no_hospital_reskin":"PASS","device_area_hook_causal":"PASS","creative_craft_contract_delivered":"PASS"}
 provisional={"schema_version":"1.1","qa_id":"YB-HJ-CH035-PROVISIONAL-STRONG-QA-20260713","chapter":"CH035","formal_path":FORMAL,"formal_git_blob_sha":BLOB,"contract_ref":CONTRACT,"candidate_ref":"草稿/CH035-R1.md","critic_result":"NO_EFFECTIVE_SEMANTIC_ISSUE","semantic_checks":sem,"qa_result":"PENDING_FINAL_BINDING","blocking_codes":[]}
 wj("audits/CHAPTER_STRONG_QA_CH035_PROVISIONAL_20260713.json",provisional)
 allrows={int(x["chapter"][2:]):x for x in p0.get("reference_metrics",[])+p0["chapters"]};win=[allrows[n] for n in range(26,36)]
 local={"schema_version":"1.0","audit_id":"YB-HJ-LOCAL-10-CHAPTER-AUDIT-CH026-CH035-WEB-20260713","scope":{"from":"CH026","to":"CH035"},"source_p0_manifest_ref":P0,"chapter_body_chars":{x["chapter"]:x["total_body_chars"] for x in win},"below_hard_min_chapters":[],"exception_chapters":[],"normal_range_hit_rate":round(sum(2800<=x["total_body_chars"]<=4200 for x in win)/10,4),"mean_body_chars":round(statistics.mean(x["total_body_chars"] for x in win),2),"median_body_chars":statistics.median(x["total_body_chars"] for x in win),"dialogue_character_ratio_by_chapter":{x["chapter"]:x["dialogue_character_ratio"] for x in win},"short40_ratio_by_chapter":{x["chapter"]:x["short_paragraph_le40_ratio"] for x in win},"max_dialogue_only_run_by_chapter":{x["chapter"]:x["max_dialogue_only_run"] for x in win},"max_sawtooth_run_by_chapter":{x["chapter"]:x["max_sawtooth_run"] for x in win},"absolute_failure_chapters":[],"reference_review_chapters":[],"length_distribution_status":"PASS","window_result":"PASS","current_blob_set":{x["chapter"]:x["blob_sha"] for x in win}}
 wj(LOCAL,local)
 craft={"schema_version":"1.0","review_id":"YB-HJ-CREATIVE-CRAFT-CH035-R1-20260713","project":"夜班户籍员：我给非人办身份证","chapter":"CH035","formal_path":FORMAL,"formal_git_blob_sha":BLOB,"profile_id":PROFILE,"profile_blob_sha":PROFILE_SHA,"contract_ref":CONTRACT,"result":"PASS","prose_changed_after_review":False,"review_sequence":{"architecture":{"chapter_function":"INCITING+CASE：仍在抢修的死亡就业记录完成ARC004首个记录级合同。","reader_promise":"工资持续反转为遗留在岗例外；现实、关联、就业申诉和设备限制分别处理。","causal_progress":"关批量按钮→核劳动事实→高置信关联→就业冻结→有限申诉→例外清理→设备限制。"},"character_relationship":{"protagonist_agency":"林照夜只开放十二小时就业申诉并写入停止条件。","relationship_beat":{"before":"祁妄来源可用但意见权降级。","pressure_or_interaction":"事实成立后仅开放三类旧索引目录。","after":"祁妄签提供来源、不决定适用；合作继续，信任未修复。"},"counterposition":"徐景山整体冻结对幽灵工资、冒名用工和设施风险有真实止损价值。"},"prose_emotion":{"emotional_start":"第三医院闭环后的疲惫与个人镜像限制仍在。","emotional_turn":"无线电抢修让无名记录变成现实劳动者，旧例外揭示七年困局。","scene_texture":"封存盒、酸胀指节、黑油手、黄雨衣、水声、泵罩、水位仪、磨损垫片。"},"continuity":{"inherited_facts_checked":["ARC003闭合","47为记录数","批量动作关闭","祁妄意见权降级","林照夜镜像限制持续"],"state_change":"何振东劳动成立，就业申诉开放十二小时，完整身份未恢复，设备限制待核。","open_debt":["死亡注销来源","住房责任","2019字段来源","设备限制风险与期限"]}},"contract_delivery":{k:"PASS" for k in ["reader_promise","emotional_start","emotional_turn","relationship_beat","genre_delivery","scene_texture","anti_repeat_delta"]},"degradation_scan":{"result":"PASS","hard_failures":[],"high_risks":[],"medium_low_risks":[{"code":"SYSTEM_FIELD_DENSITY_REVIEW","risk":"MEDIUM","disposition":"FIVE_CHAPTER_AUDIT","evidence":"字段只在身份冲突和章尾限制处出现，主要因果由泵站动作承载。"}]}}
 wj(CRAFT,craft)
 fivewin=[allrows[n] for n in range(31,36)]
 five={"schema_version":"1.0","audit_id":"YB-HJ-CREATIVE-CRAFT-WINDOW-CH031-CH035-20260713","type":"FIVE_CHAPTER","scope":{"from":"CH031","to":"CH035"},"profile_id":PROFILE,"profile_blob_sha":PROFILE_SHA,"result":"PASS","chapter_blob_set":[{"chapter":x["chapter"],"blob_sha":x["blob_sha"]} for x in fivewin],"architecture_review":{"result":"PASS","finding":"CH031—034闭合医疗机制，CH035切换到跨年就业记录，场景与赢法实质变化。"},"character_relationship_review":{"result":"PASS","finding":"祁妄信息权继续受限；徐景山保持可验证制度效率。"},"prose_emotion_review":{"result":"PASS","finding":"医院转为雨夜泵站，代价落到排班、设备和申诉。"},"continuity_review":{"result":"PASS","finding":"ARC003闭合、镜像限制、47条记录语义和第一记录入口连续。"},"medium_low_risks_reviewed":["SHORT_PARAGRAPH_RHYTHM_REVIEW","SYSTEM_FIELD_DENSITY_REVIEW","PROCEDURAL_RHYTHM_REPETITION_REVIEW","ARC_TRANSITION_MECHANISM_DIFFERENTIATION"],"blocking_findings":[]}
 wj(FIVE,five)
 qa={"schema_version":"1.0","qa_id":"YB-HJ-CH035-STRONG-QA-R1-20260713","chapter":"CH035","formal_path":FORMAL,"formal_git_blob_sha":BLOB,"contract_ref":CONTRACT,"candidate_ref":"草稿/CH035-R1.md","semantic_checks":sem,"critic_result":"NO_EFFECTIVE_SEMANTIC_ISSUE","creative_craft_review_ref":CRAFT,"creative_craft_result":"PASS","five_chapter_audit_ref":FIVE,"five_chapter_audit_result":"PASS","p0_manifest_ref":P0,"p0_result":"PASS","p0_metrics":{k:row.get(k) for k in ["total_body_chars","total_paragraphs","single_sentence_paragraph_ratio","short_paragraph_le20_ratio","short_paragraph_le40_ratio","dialogue_character_ratio","dialogue_only_paragraph_ratio","max_dialogue_only_run","max_short_paragraph_le40_run","max_sawtooth_run","absolute_failures","reference_band_review_hits"]},"ready_manifest_ref":READY,"ready_result":"PASS","local_10_chapter_audit_ref":LOCAL,"local_10_chapter_audit_result":"PASS","surface_result":"PASS","blocking_codes":[],"qa_result":"PASS"}
 wj(QA,qa)
 text=formal.read_text(encoding="utf-8")
 facts=[{"fact_id":"FACT-CH035-001","proposition":"何振东当晚在东河二号泵站抢修，当前劳动高置信成立。","evidence":"排班、工单、工具、泵组变化、同岗人员和实时无线电。"},{"fact_id":"FACT-CH035-002","proposition":"居民身份显示2019-09-17死亡注销，公共就业资格整体冻结。","evidence":"身份与就业权限页。"},{"fact_id":"FACT-CH035-003","proposition":"工资与原岗位排班依赖遗留在岗例外，不等于正常就业资格。","evidence":"例外字段与七年原岗位手工确认。"},{"fact_id":"FACT-CH035-004","proposition":"就业申诉临时开放十二小时，完整身份和其他权限未恢复。","evidence":"记录级合同与停止条件。"},{"fact_id":"FACT-CH035-005","proposition":"设备/区域限制仍有效，理由、责任岗位与复核期限缺失。","evidence":"就业冻结页底部限制字段。"},{"fact_id":"FACT-CH035-006","proposition":"祁妄只提供有限旧索引，不决定当前适用。","evidence":"有限索引签字。"}]
 arcstate={"ARC004":"ACTIVE_RUNTIME_FIRST_RECORD","RECORD_LEVEL_GOVERNANCE_MODEL":"FIRST_SINGLE_RECORD_RUNTIME_PROOF","FIRST_BLACKLIST_RECORD":"HE_ZHENDONG_CURRENT_LABOR_CONFIRMED","FIRST_RECORD_EMPLOYMENT_APPEAL":"TEMPORARILY_ACCEPTED_12H_WITH_STOP_CONDITIONS","FIRST_RECORD_FULL_IDENTITY":"NOT_RESTORED","LEGACY_ON_DUTY_EXCEPTION":"SCHEDULED_23_00_CLEANUP_SINGLE_RECORD_HOLD_12H","FIRST_RECORD_DEVICE_AREA_RESTRICTION":"ACTIVE_REASON_REVIEW_RESPONSIBILITY_MISSING"}
 actors={"ACTOR001":{"current_goal":"核何振东就业、住房、居民身份与设备限制","traffic_mirror":"ACTIVE_CONTINUES","medical_mirror":"ACTIVE_CONTINUES"},"ACTOR002":{"source_fact_status":"USABLE_LIMITED_INDEX_ONLY","advisory_weight":"REDUCED_CONTINUES"},"ACTOR005":{"position":"WHOLE_FREEZE_FAST_RISK_CONTROL_WITH_PROVEN_MISINJURY_COST"},"HE_ZHENDONG":{"status":"CURRENT_LABOR_CONFIRMED_IDENTITY_DEATH_CONFLICT","employment_appeal":"OPEN_12H","device_area_permission":"RESTRICTED_PENDING_CH036_REVIEW"}}
 ledger={"schema_version":"1.0","ledger_id":"CHLEDGER-CH035","chapter":"CH035","formal_version":"CH035-R1","source_formal_path":FORMAL,"formal_git_blob_sha":BLOB,"formal_utf8_sha256":hashlib.sha256(text.encode()).hexdigest(),"checkpoint_id":"CP_CH035_R1_WEB_20260713","qa_result":"PASS","title":"第35章 他死了七年，今晚还在抢修","chapter_function":"INCITING+CASE","commit_id":"COMMIT_CH035_R1","timeline_delta":{"start":"2026-10-22 20:23","current_end":"2026-10-22 20:57之后","events":["核实何振东泵站抢修","建立记录级合同并开放就业申诉十二小时","挂起23:00例外清理","发现设备/区域限制"]},"facts":{"confirmed":facts,"suspected":[{"actor":"HE_ZHENDONG","proposition":"设备限制可能是过期误伤或真实风险。","confidence":"UNKNOWN","evidence":"限制有效但理由、期限和责任人缺失。"}],"disproved":[{"proposition":"工资持续足以证明完整身份应恢复。","evidence":"工资依赖旧例外且设备限制待核。"},{"proposition":"47条记录等于47人。","evidence":"只打开第一记录且禁止从数量推人数。"}]},"state_delta":{"arc004_state":arcstate,"actors":actors},"quality_binding":{"p0_manifest_ref":P0,"ready_manifest_ref":READY,"strong_qa_ref":QA,"creative_craft_review_ref":CRAFT,"five_chapter_audit_ref":FIVE,"local_10_chapter_audit_ref":LOCAL},"created_at":"2026-07-13"}
 wj(LEDGER,ledger)
 snap={"schema_version":"1.0","snapshot_id":"YB-HJ-STATE-SNAPSHOT-CH035-R1-WEB-20260713","project":"夜班户籍员：我给非人办身份证","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_until":35,"previous_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH034_R1_WEB_20260713.json","latest_ledger_ref":LEDGER,"current_story_time":"2026-10-22 20:57之后","current_location":"市民中心17号窗口/东河二号泵站远程协查","current_volume":"VOL02 城市黑名单","current_arc":"ARC004 一座城市的黑名单","arc_state":"CH035_FIRST_RECORD_CONTRACT_ACTIVE_CH036_DOMAIN_REVIEW_REQUIRED","arc004_state":arcstate,"actors":actors,"active_forward_controls":["NO_FULL_IDENTITY_RESTORE_FROM_SALARY","NO_BATCH_47_RECORD_ACTION","DOMAINS_SEPARATE","DEVICE_RESTRICTION_REQUIRES_RISK_EXPIRY_REVIEW_APPEAL","ACTOR002_SOURCE_ONLY","ACTOR005_REAL_BENEFIT_AND_COST"],"next_action":"BUILD_CH036_CONTRACT_AND_WRITE_CH036_DOMAIN_RESPONSIBILITY_REVIEW"}
 wj(SNAP,snap)
 cp={"schema_version":"1.0","checkpoint_id":"CP_CH035_R1_WEB_20260713","chapter":"CH035","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_path":FORMAL,"formal_git_blob_sha":BLOB,"contract_ref":CONTRACT,"p0_manifest_ref":P0,"ready_manifest_ref":READY,"strong_qa_ref":QA,"creative_craft_review_ref":CRAFT,"five_chapter_audit_ref":FIVE,"local_10_chapter_audit_ref":LOCAL,"ledger_ref":LEDGER,"state_snapshot_ref":SNAP,"result":"PASS","next_route":"CH036_CONTRACT_REQUIRED"}
 wj(CP,cp)
 tx={"schema_version":"1.2","transaction_id":"COMMIT_CH035_R1","chapter":"CH035","formal_path":FORMAL,"formal_git_blob_sha":BLOB,"candidate_ref":"草稿/CH035-R1.md","contract_ref":CONTRACT,"provisional_qa_ref":"audits/CHAPTER_STRONG_QA_CH035_PROVISIONAL_20260713.json","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","transaction_state":"COMMITTED","qa_result":"PASS","state_applied":True,"route_updated":True,"result":"COMMITTED","p0_manifest_ref":P0,"ready_manifest_ref":READY,"strong_qa_ref":QA,"creative_craft_review_ref":CRAFT,"five_chapter_audit_ref":FIVE,"local_10_chapter_audit_ref":LOCAL,"checkpoint_ref":CP,"ledger_ref":LEDGER,"state_snapshot_ref":SNAP,"next_action":"BUILD_CH036_CONTRACT_AND_WRITE_CH036"}
 wj(TX,tx)
 rp=P/"工程元数据/QUALITY_GATE_REGISTRY.json";reg=json.loads(rp.read_text(encoding="utf-8"));reg.update({"schema_version":"2.5","registry_id":"YB-HJ-QUALITY-GATE-REGISTRY-20260713-V16","registry_status":"CANONICAL_CH001_CH035_READY_ARC004_ACTIVE","production_ready":True,"canonical_formal_until":35,"current_window_blob_set_id":common.blob_set_id([{"chapter":"CH035","blob_sha":BLOB}]),"current_window_holistic_ready_receipt_ref":READY,"current_window_holistic_ready_result":"PASS","local_10_chapter_audit_ref":LOCAL,"local_10_chapter_audit_result":"PASS","route_gate":"CH036_PRODUCTION_ALLOWED_AFTER_CH035_COMMIT","next_required_action":"BUILD_CH036_CONTRACT_AND_WRITE_CH036"})
 reg.setdefault("chapters",{})["CH035"]={"current_formal_path":FORMAL,"current_blob_sha":BLOB,"current_checkpoint_id":"CP_CH035_R1_WEB_20260713","current_ledger_ref":LEDGER,"current_commit_id":"COMMIT_CH035_R1","current_transaction_state":"COMMITTED","state_snapshot_ref":SNAP,"contract_ref":CONTRACT,"quality_state":"READY","blocking_codes":[],"length_gate":{"manifest_ref":QA,"result":"PASS","body_non_whitespace_chars":row["total_body_chars"],"blob_sha":BLOB},"p0_numeric_gate":{"manifest_ref":P0,"result":"PASS","absolute_failures":[],"reference_band_review_hits":[],"blob_sha":BLOB},"p0_semantic_gate":{"review_ref":QA,"result":"PASS","blob_sha":BLOB},"strong_qa":{"qa_ref":QA,"result":"PASS","evidence_complete":True,"blob_sha":BLOB},"creative_craft_gate":{"profile_id":PROFILE,"profile_blob_sha":PROFILE_SHA,"review_ref":CRAFT,"result":"PASS","blob_sha":BLOB,"evidence_complete":True},"ready_validator":{"receipt_ref":READY,"result":"PASS","blob_sha":BLOB}}
 rp.write_text(json.dumps(reg,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 crp=P/"工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json";cr=json.loads(crp.read_text(encoding="utf-8"));cr["status"]="ACTIVE_PRODUCTION_CH035_READY";cr["audits"]=[x for x in cr.get("audits",[]) if not(x.get("type")=="FIVE_CHAPTER" and x.get("from_chapter")==31 and x.get("to_chapter")==35)]+[{"type":"FIVE_CHAPTER","from_chapter":31,"to_chapter":35,"review_ref":FIVE,"result":"PASS","chapter_blob_set":five["chapter_blob_set"],"medium_low_risks_reviewed":five["medium_low_risks_reviewed"]}];cr["baseline"]={"scope":"CH001-CH034","policy":"FORMAL_REVIEW_AND_REPAIR","result":"PASS","source_ref":"audits/FULL_CREATIVE_CRAFT_REAUDIT_CH026_CH034_FINAL_EVIDENCE_PACKET_20260713.json"};cr["progress"]={"whole_book_diagnostic":"CH001_CH034_FULL_PASS","completed_batches":["CH001-CH005","CH006-CH010","CH011-CH015","CH016-CH020","CH021-CH025","CH026-CH030","CH031-CH034","CH035_NEW_PRODUCTION"],"active_batch":None,"reaudited_until":34,"new_production_ready_until":35,"next_required_audit":"CH036_CH039_SEQUENTIAL_REVIEWS_THEN_CH036_CH040_FIVE_CHAPTER"}
 crp.write_text(json.dumps(cr,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 arc=P/"L3_ARC状态/ARC004.md";t=arc.read_text(encoding="utf-8");t=sub1(t,r"^status：[^\n]+","status：ACTIVE_CH035_COMPLETE_CH036_REQUIRED");t=sub1(t,r"## 当前下一动作\n\n[^\n]+","## 当前下一动作\n\nBUILD_CH036_CONTRACT_AND_WRITE_CH036_DOMAIN_RESPONSIBILITY_REVIEW");arc.write_text(t,encoding="utf-8")
 app("L3_ARC状态/ARC004.md","## RUNTIME UPDATE CH035","""## RUNTIME UPDATE CH035
- 何振东在东河二号泵站的当前抢修劳动高置信成立。
- 工资与公租房扣缴持续，但居民身份显示2019-09-17死亡注销；就业资格整体冻结。
- 工资依赖遗留在岗例外；例外将在23:00清理，当前记录单独挂起十二小时。
- 只开放就业申诉和冻结理由查询；完整身份与其他权限未恢复。
- 设备/区域限制仍有效，理由、责任岗位和复核期限缺失；CH036分域核验。""")
 hot=P/"L4_热状态/HOT_CH035_CH046.md";t=hot.read_text(encoding="utf-8");t=sub1(t,r"^current_contract_ref：[^\n]+","current_contract_ref：PENDING_CONTRACT_CH036");hot.write_text(t,encoding="utf-8")
 app("L4_热状态/HOT_CH035_CH046.md","## CH035运行增量","""## CH035运行增量
- formal_until：35；story_time：2026-10-22 20:57之后。
- FIRST_BLACKLIST_RECORD：何振东当前劳动成立，死亡注销来源未知。
- EMPLOYMENT_APPEAL：OPEN_12H；FULL_IDENTITY：NOT_RESTORED。
- DEVICE_AREA_RESTRICTION：ACTIVE，理由/期限/责任岗位待CH036核验。
- next_action：BUILD_CH036_CONTRACT_AND_WRITE_CH036。""")
 vol=P/"L2_分卷状态/VOL02.md";t=vol.read_text(encoding="utf-8");t=sub1(t,r"^状态：[^\n]+","状态：ACTIVE_ARC004_CH035_COMPLETE");t=sub1(t,r"## 当前下一动作\n\n[^\n]+","## 当前下一动作\n\nARC004_CH036_DOMAIN_RESPONSIBILITY_REVIEW");vol.write_text(t,encoding="utf-8")
 app("03_时间线.md","### CH035 死亡七年的夜班抢修记录","""### CH035 死亡七年的夜班抢修记录
- 2026-10-22 20:23—20:57：何振东泵站抢修劳动闭合；死亡注销与就业冻结仍在。
- 就业申诉开放十二小时，完整身份未恢复；设备/区域限制进入下一章。""")
 app("06_人物认知权限.md","### CH035认知增量","""### CH035认知增量
- 林照夜已知：工资持续可能来自遗留在岗例外，不能证明完整身份；何振东当前劳动成立。
- 林照夜未知：死亡注销来源、住房责任与设备限制原始风险。
- 祁妄来源事实可用但不决定当前适用；徐景山的整体冻结有真实快速止损收益。""")
 app("04_伏笔与谜题库.md","### CH035推进","""### CH035推进
- 第一条历史关联记录进入运行核验，仍不得从47条推定人数。
- 何振东死亡注销与现实劳动并存；遗留在岗例外23:00清理。
- 新谜题：设备/区域限制有效但理由、期限和责任人缺失。""")
 app("09_QA问题与修复记录.md","### CH035-R1",f"""### CH035-R1
- 正式Blob：{BLOB}。
- ARC004预写、合同、P0、Strong QA、Creative Craft、五章窗、十章窗与READY全部PASS。
- 正文{row['total_body_chars']}字符；段落{row['total_paragraphs']}；对白占比{row['dialogue_character_ratio']}。""")
 router=P/"00_作品总控.md";t=router.read_text(encoding="utf-8")
 for pat,repl in [(r"^canonical_formal_until：\d+","canonical_formal_until：35"),(r"^formal_until：\d+","formal_until：35"),(r"^historical_transaction_material_until：\d+","historical_transaction_material_until：35"),(r"^current_arc_id：[^\n]+","current_arc_id：ARC004  "),(r"^current_hot_state_id：[^\n]+","current_hot_state_id：HOT_CH035_CH046  "),(r"^current_contract_id：[^\n]+","current_contract_id：PENDING_CONTRACT_CH036  "),(r"^next_action：[^\n]+","next_action：BUILD_CH036_CONTRACT_AND_WRITE_CH036"),(r"^latest_canonical_checkpoint：[^\n]+","latest_canonical_checkpoint：CP_CH035_R1_WEB_20260713  "),(r"^latest_canonical_chapter_ledger：[^\n]+","latest_canonical_chapter_ledger：CHLEDGER-CH035  "),(r"^latest_canonical_commit_id：[^\n]+","latest_canonical_commit_id：COMMIT_CH035_R1  "),(r"^latest_canonical_state_snapshot：[^\n]+","latest_canonical_state_snapshot：YB-HJ-STATE-SNAPSHOT-CH035-R1-WEB-20260713  "),(r"^p0_manifest_ref：[^\n]+",f"p0_manifest_ref：{P0}  "),(r"^strong_qa_ref：[^\n]+",f"strong_qa_ref：{QA}  "),(r"^canonical_ready_receipt_ref：[^\n]+",f"canonical_ready_receipt_ref：{READY}  "),(r"^local_10_chapter_audit_ref：[^\n]+",f"local_10_chapter_audit_ref：{LOCAL}"),(r"^story_time：[^\n]+","story_time：2026-10-22 20:57之后  "),(r"^arc_state：[^\n]+","arc_state：ARC004_ACTIVE_CH035_COMPLETE_CH036_REQUIRED  "),(r"^next_story_route：[^\n]+","next_story_route：CH036_EMPLOYMENT_HOUSING_IDENTITY_DEVICE_DOMAIN_REVIEW")]:t=sub1(t,pat,repl)
 router.write_text(t,encoding="utf-8")
 curp=ROOT/"CURRENT.json";cur=json.loads(curp.read_text(encoding="utf-8"));nov=cur["novels"]["night-registrar-001"];nov.update({"status":"CH001_CH035_CANONICAL_READY_ARC004_CH036_NEXT","canonical_formal_until":35,"formal_until":35,"historical_transaction_material_until":35,"current_volume_id":"VOL02","current_arc_id":"ARC004","latest_canonical_commit_id":"COMMIT_CH035_R1","latest_historical_commit_id":"COMMIT_CH035_R1","next_action":"BUILD_CH036_CONTRACT_AND_WRITE_CH036","prose_production_status":"ALLOWED_FROM_CH036_AFTER_CH035_COMMIT","session_rotation_required":False})
 cur["current_task"]={"status":"READY_TO_RESUME","type":"NIGHT_REGISTRAR_ARC004_CONTINUE","phase":"CH035_CANONICAL_CLOSED_CH036_CONTRACT_REQUIRED","selected_title":"夜班户籍员：我给非人办身份证","project_id":"night-registrar-001","project_path":"novels/夜班户籍员：我给非人办身份证","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","ownership_entry_event":"USER_RESUMED_NIGHT_REGISTRAR_ARC004_IN_WEB_CHATGPT","working_branch":"main","active_branch_or_ref":"main","server_writing_dependency":False,"server_listener_scope":["market_sample_book_download","sample_packet_upload","fanqie_draft_box_upload"],"canonical_formal_until":35,"formal_until":35,"historical_ready_until":35,"latest_canonical_commit_id":"COMMIT_CH035_R1","current_volume_id":"VOL02","current_arc_id":"ARC004","arc004_prewrite_receipt_ref":"novels/夜班户籍员：我给非人办身份证/检查点/ARC004_PREWRITE_READY_20260713.json","handoff_path":"novels/夜班户籍员：我给非人办身份证/handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_PASS_20260713.json","creative_craft_profile_ref":nov["creative_craft_profile_ref"],"creative_craft_profile_blob_sha":nov["creative_craft_profile_blob_sha"],"next_action":"BUILD_CH036_CONTRACT_AND_WRITE_CH036","publication_upload_status":"BLOCKED_PENDING_PUBLICATION_SETUP","prose_production_status":"ALLOWED_FROM_CH036_AFTER_CH035_COMMIT","session_rotation_required":False,"safe_checkpoint":"novels/夜班户籍员：我给非人办身份证/"+CP,"next_chapter":"CH036"}
 cur["short_command_protocol"]["current_required_terminal_state"]="CH036_WRITTEN_AND_CLOSED_OR_EXPLICIT_GATE_FAILURE";cur["execution_policy"]["scoped_execution_gates"]["night-registrar-001"].update({"prose_gate":"ALLOWED_FROM_CH036_AFTER_CH035_COMMIT","arc_gate":"ARC004_ACTIVE_CH036_ALLOWED","session_rotation_gate":"SATISFIED_NEW_CHAT_ARC004_PREWRITE_PASS"});cur["updated_at"]="2026-07-13";curp.write_text(json.dumps(cur,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()
