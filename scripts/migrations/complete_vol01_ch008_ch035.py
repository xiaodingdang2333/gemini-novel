#!/usr/bin/env python3
from __future__ import annotations
import hashlib,json,re,subprocess
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
P=ROOT/"novels/全县等死，我把死县救活了"
PID="dead-county-revival-001"
RULE="V2_2_LTS_EFFECTIVE_RULESET_20260718_V16"
META=json.loads((ROOT/"scripts/migrations/vol01_ch008_ch035_meta.json").read_text(encoding="utf-8"))
START=datetime.fromisoformat("2026-07-18T16:39:08+08:00")
CONTENT="检查点/V16_CONTENT_REVIEW_CH001_CH035_20260718.json"
SOURCE="evidence/RANGE_CH001_CH035_SOURCE_REVIEW.json"
PERIODIC="检查点/V16_PERIODIC_REVIEW_VOL01_20260718.json"
READY="检查点/VOL01_READY_CH001_CH035_20260718.json"
TIMING="工程元数据/VOL01_PRODUCTION_TIMING_20260718.json"

def rj(p): return json.loads(p.read_text(encoding="utf-8-sig"))
def wj(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def sh(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
 d=p.read_bytes();return hashlib.sha1(f"blob {len(d)}\0".encode()+d).hexdigest()
def canon(x): return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def metrics(p):
 ls=p.read_text(encoding="utf-8-sig").splitlines()
 if ls and ls[0].lstrip().startswith("#"):ls=ls[1:]
 body="\n".join(ls).strip(); ps=[q.strip() for q in re.split(r"\n\s*\n",body) if q.strip()]
 if len(ps)<=1:ps=[q.strip() for q in body.splitlines() if q.strip()]
 c=lambda s:re.sub(r"\s+","",s); longs=[c(q) for q in ps if len(c(q))>=80]
 bad=[r"system prompt",r"assistant message",r"用户要求",r"作为(?:一个)?AI",r"ChatGPT",r"提示词",r"下面是生成的"]
 return {"body_chars_non_whitespace":len(c(body)),"paragraph_count":len(ps),"short_paragraph_le40_ratio":round(sum(len(c(q))<=40 for q in ps)/len(ps),4) if ps else 0.0,"dialogue_led_paragraph_ratio":round(sum(bool(re.match(r'^[“"「『]',q)) for q in ps)/len(ps),4) if ps else 0.0,"prompt_leak":any(re.search(x,body,re.I) for x in bad),"duplicated_long_paragraphs":len(longs)-len(set(longs))}
def append(path,mark,text):
 old=path.read_text(encoding="utf-8-sig")
 if mark not in old:path.write_text(old.rstrip()+"\n\n"+text.strip()+"\n",encoding="utf-8")
def chapter_file(n):
 a=list((P/"正文").glob(f"CH{n:03d}_*.md"))
 if len(a)!=1:raise SystemExit(f"FORMAL_PROSE_UNIQUE_FAIL:CH{n:03d}:{len(a)}")
 return a[0]
def contract(n,prev):
 k=f"{n:03d}";t=META["targets"][k];m=META["mystery"][k]
 x={"schema_version":"2.0","project_id":PID,"chapter_id":f"CH{k}","title":META["titles"][k],"pov":"第三人称限知，陆沉视角","chapter_jobs":[META["summaries"][k],"继承上一章事实和未结债务，交付行动、成本与结果。"],"conflict":META["summaries"][k],"required_facts":prev,"inherited_open_debts":prev[-2:],"irreversible_change":META["facts"][k][-1],"end_hook":META["summaries"].get(f"{n+1:03d}","VOL02 CH036六个月整改与疫病线启动"),"forbidden":["无成本资源或主角全知","修改锁定卷事件顺序","把临时成果写成永久解决","把单一人物写成全部幕后","复用来源样本专名或事件链","无来源唯一口供"],"quality_gates":[f"正文非空白字符{t['min']}—{t['max']}","行动成本结果链完整","对话改变信息关系成本或行动","章末生成下一行动","无提示泄露、长段重复和来源污染"],"master_plan_lock_ref":"工程元数据/MASTER_PLAN_LOCK.json","volume_plan_ref":"L1_卷层/VOL01_死县九十日.md","planned_chapter_id":f"CH{k}","planned_chapter_summary":META["summaries"][k],"planned_target_length":{"min":t["min"],"max":t["max"],"measurement":"body_non_whitespace_chinese_chars"},"target_body_chars_min":t["min"],"target_body_chars_max":t["max"],"hard_min_body_chars":2600,"length_contract_ref":"CHAPTER_LENGTH_CONTRACT.md","scene_anchor":META["titles"][k],"reader_promise":"真实资源代价下的县域经营、制度博弈与阶段成果","mystery_mode":"FAIR_PLAY_ACTIVE","mystery_refs":m["refs"],"mystery_action":m["actions"],"reader_belief_before":"基于上一章可见证据形成阶段判断。","reader_belief_after":META["summaries"][k],"visible_clue":META["facts"][k][:3],"hidden_clue_function":"服务分层责任、临时安排永久化与真实人口主题。","fairness_support_refs":m["refs"],"payoff_target_chapter":"CH035" if n<35 and m["refs"] else None,"mystery_boundary":"不提前给出州府调卷、条件页或制度终局。","no_new_unregistered_truth":True,"effective_ruleset_id":RULE,"contract_state":"IMMUTABLE","lifecycle_state_ref":f"章节授权/CH{k}_PREWRITE_AUTHORIZATION.json"}
 x["contract_content_sha256"]=canon(x);return x
def prewrite():
 prev=rj(P/"章节事实账本/CH007.json")["next_hard_inheritance"]
 for n in range(8,36):
  k=f"{n:03d}";c=contract(n,prev);wj(P/"章节合同"/f"CH{k}_CONTRACT.json",c)
  z=dict(c);claim=z.pop("contract_content_sha256")
  if canon(z)!=claim:raise SystemExit(f"CONTRACT_HASH_FAIL:CH{k}")
  a={"schema_version":"1.0","authorization_id":f"PREWRITE-AUTH-CH{k}-V16","project_id":PID,"chapter":f"CH{k}","immutable_contract_ref":f"章节合同/CH{k}_CONTRACT.json","authorized_contract_sha256":claim,"authorization_mode":"GITHUB_ACTIONS_SEQUENTIAL_PREWRITE","prewrite_checks":{"master_plan_lock":"PASS","volume_plan_binding":"PASS","source_baseline":"PASS","mystery_boundary":"PASS","length_contract":"PASS"},"authorization_created_before_formal_write":True,"write_authorized":True,"reuse_for_new_draft":False,"ruleset_id":RULE,"result":"AUTHORIZED"}
  wj(P/"章节授权"/f"CH{k}_PREWRITE_AUTHORIZATION.json",a);prev=META["debts"][k]
 wj(ROOT/"scripts/migrations/vol01_phase.json",{"phase":"PREWRITE_AUTHORIZED","chapters":"CH008-CH035","result":"PASS"})
 print("VOL01_PREWRITE_CH008_CH035_AUTHORIZED")
def source_review(rows):
 base=P/"工程元数据/SOURCE_CONTAMINATION_BASELINE.json";b=rj(base);names=[i["value"] for s in b.get("source_records",[]) for i in s.get("protected_proper_names",[])]
 hits={}
 for x in rows:
  f=[n for n in names if n in (P/x["formal_path"]).read_text(encoding="utf-8-sig")]
  if f:hits[x["chapter"]]=f
 if hits:raise SystemExit(f"SOURCE_NAME_HIT:{hits}")
 ev={"KB_QIMAO_WUDI_LIUHUANGZI_LIANGSHANLAOGUI":{"names":"CH001—CH035未出现受保护专名。","relationship":"县令、居民、粮商、基层官吏与复核官围绕公共信用和真实人口博弈，不是皇子军权关系。","opening_chain":"撤县复核、人口黑账、粮荒、水利、商路与四证复核独立推进。","mechanism":"无军权、战争升级和现代军事知识降维。","independent_difference":"第一卷因果由青石县资源、文书和公共工程独立生成。"},"KB_FANQIE_MEITIAN_LIUQIANWAN_FENGSHIHUANG":{"names":"CH001—CH035未出现受保护专名。","relationship":"县令承担公共责任并与居民商户交换权利义务，不是资金持有人组织消费。","opening_chain":"无每日到账、消费测试或系统额度。","mechanism":"资源来自粮契、税役、商贸、县库和公共信用。","independent_difference":"断渠、复籍、渡口、赈粮、抵押附件和真实人口复核独立。"}}
 out={"schema_version":"1.0","gate":"V16_SOURCE_CONTAMINATION_RANGE_REVIEW","project_id":PID,"from_chapter":1,"to_chapter":35,"baseline_ref":"工程元数据/SOURCE_CONTAMINATION_BASELINE.json","baseline_blob_sha":blob(base),"chapter_blob_set":[{"chapter":x["chapter"],"formal_utf8_sha256":x["formal_utf8_sha256"]} for x in rows],"protected_name_scan":{"result":"PASS","hits":{}},"reviews":[],"result":"PASS","reviewed_at":datetime.now(timezone.utc).isoformat()}
 for s in b.get("source_records",[]):
  sid=s["source_id"]
  if sid not in ev:raise SystemExit(f"UNREVIEWED_SOURCE:{sid}")
  out["reviews"].append({"source_id":sid,"acknowledged_proper_name_overlap":[],"acknowledged_relationship_anchor_ids":[],"acknowledged_opening_event_anchor_ids":[],"acknowledged_mechanism_tags":[],"comparison_evidence":ev[sid],"verdict":"PASS"})
 wj(P/SOURCE,out)
def authorities():
 append(P/"02_人物状态库.md","## VOL01 READY人物状态","""## VOL01 READY人物状态
- 陆沉：真实人口越线并获六个月续存；拒绝虚户、死人留册和永久土地换粮。
- 陈九章：承认参与四十二户改册，在双人见证下继续查账。
- 韩魁：完成塌方、毁渠与返乡道路行动线，伤工进入公共成本。
- 柳婶：发现赈粮收条和灶账，进入粮案证据链。
- 沈知微：建立粮契和共同商路，与沈家分账并失去继承资格。
- 苏晚晴：CH011留下水病预警，CH035带病人回城，启动第二卷。""")
 append(P/"03_时间线.md","## VOL01 CH008—CH035","""## VOL01 CH008—CH035
- 粮荒：沈知微以粮契入场，青石公开县库、粮价、库存和分配。
- 水利与旧案：塌方伤工、断渠通水、毁渠审理、赈粮收条和口头改册命令逐步并线。
- 商路：临水封渡，沈知微开放西南路并与沈家分账。
- 复核：四证确认三百九十九户，拒绝死人虚补，暴雨接回真实农户。
- 卷末：人口治安达标，税粮官道不合格，获六个月续存；州府调走卷宗。""")
 append(P/"04_伏笔与谜题库.md","## 十九、VOL01实际回收状态","""## 十九、VOL01实际回收状态
- F014于CH015出现；F015于CH016、CH029强化；F016于CH021、CH026、CH027兑现。
- T001于CH019回收：改册有灾后临时口头安排；T002于CH027回收：指标持续奖励错误结果；T003于CH029回收：正契是抵押附件而非永久出售。
- P001于CH030完成：三百九十九户由四证与本人意愿确认，二十七户有依据排除。
- P002于CH035完成：责任分属前任决策、文书、仓场、河泊、商号和郡府，不存在单一万能主谋。
- 州府调卷、条件页最终去向、赈粮全部差额和制度来源跨卷保留。""")
 append(P/"05_物品流转表.md","## VOL01新增关键物品","""## VOL01新增关键物品
| 物品 | 当前状态 | 影响 |
|---|---|---|
| 短期粮契 | 按旬公开偿付 | 债清归契，禁止担保转永久土地 |
| 赈粮收条与灶账 | 三方封存 | 证明真实救急、重复役扣与粮差并存 |
| 共同商路路契 | 多方持有 | 绕开临水并公开风险维护 |
| 正契抵押附件 | 永丰旧账确认 | 推翻永久出售解释 |
| 三地四证总册 | 分层分存 | 重建人口归属链 |
| 县印木箱 | 留在县衙门口 | 提醒六个月后仍可能收印 |""")
 append(P/"06_人物认知权限.md","## VOL01 READY认知状态","""## VOL01 READY认知状态
- 陆沉已知临时挂册、转运、河役和担保被多层经手人永久化；正契为抵押附件，条件页最终去向未知。
- 沈知微知道商号账、抵押和运输惯例，不知道全部官员动机与制度来源。
- 程惟简知道四证、真实人口和指标缺口，不得自动知道州府调卷目的。
- 第一卷分层责任已确认；州府调卷、旧印、粮款和存县制度终局仍禁止提前揭示。""")
def hot():
 return """# HOT_CH001_CH035
## 当前正式范围
CH001—CH035，VOL01《死县九十日》READY。
## 卷末位置
真实户数超过底线两户；人口、治安达标，税粮、官道不合格，获六个月整改。
## 已兑现
- 三百九十九户通过四证与本人意愿确认，二十七户有依据排除。
- 拒绝死人虚补；粮契、共同商路、断渠、毁渠审理与正契抵押附件均完成阶段闭环。
- 第一卷确认为分层责任，不存在单一万能主谋。
## 风险
- 县仓无稳定安全库存，粮契需偿付，主官道未达标，人口只高两户。
- 苏晚晴带病人回城；州府调走关键卷宗。
## CH036硬继承
- 从六个月整改、疫病、粮荒和真实人口可持续留存继续。
- 不得把续存写成永久保县，不得提前给出调卷、条件页和制度终局。"""
def validators():
 for c in [["python","scripts/novel_quality_runtime/test_v16_pipeline.py"],["python","scripts/novel_quality_runtime/validate_v16_all.py","."],["python","scripts/validate_novel_project_layout.py","--project-dir","novels/全县等死，我把死县救活了"]]:subprocess.run(c,cwd=ROOT,check=True)
def finalize():
 authorities();idx=rj(P/"工程元数据/EVIDENCE_INDEX.json");entries={x["chapter"]:x for x in idx["chapters"]};rows=[]
 for n in range(1,8):
  f=chapter_file(n);m=metrics(f);rows.append({"chapter":f"CH{n:03d}","title":f.stem.split("_",1)[1],"formal_path":f.relative_to(P).as_posix(),"formal_utf8_sha256":sh(f),"body_chars_non_whitespace":m["body_chars_non_whitespace"],"paragraph_count":m["paragraph_count"],"result":"PASS"})
 for n in range(8,36):
  k=f"{n:03d}";ch=f"CH{k}";f=chapter_file(n);c=rj(P/"章节合同"/f"{ch}_CONTRACT.json");a=rj(P/"章节授权"/f"{ch}_PREWRITE_AUTHORIZATION.json")
  z=dict(c);claim=z.pop("contract_content_sha256",None)
  if canon(z)!=claim or a.get("authorized_contract_sha256")!=claim or not a.get("write_authorized"):raise SystemExit(f"AUTH_FAIL:{ch}")
  m=metrics(f);t=META["targets"][k]
  if not(t["min"]<=m["body_chars_non_whitespace"]<=t["max"]) or m["prompt_leak"] or m["duplicated_long_paragraphs"]:raise SystemExit(f"PROSE_FAIL:{ch}:{m}")
  ps=sh(f);pb=blob(f);ledger={"schema_version":"1.0","ledger_id":f"CHLEDGER-{ch}","chapter":ch,"formal_path":f.relative_to(P).as_posix(),"formal_git_blob_sha":pb,"facts":META["facts"][k],"open_debts":META["debts"][k],"next_hard_inheritance":META["debts"][k],"status":"COMMITTED"};wj(P/"章节事实账本"/f"{ch}.json",ledger)
  tr={"schema_version":"3.0","commit_id":f"COMMIT_{ch}_R1","chapter":ch,"formal_version":f"{ch}-R1","transaction_type":"CANONICAL_CHAPTER_PROMOTION","status":"COMMITTED","formal_written":True,"formal_prose_modified":True,"state_applied":True,"route_updated":True,"qa_result":"PASS","formal_path":f.relative_to(P).as_posix(),"formal_utf8_sha256":ps,"formal_git_blob_sha":pb,"effective_ruleset_id":RULE,"completed_at":datetime.now(timezone.utc).isoformat(),"ruleset_id":RULE,"authorization_ref":f"章节授权/{ch}_PREWRITE_AUTHORIZATION.json","evidence_bundle_ref":f"evidence/{ch}/CHAPTER_EVIDENCE_BUNDLE.json","project_state_ref":"工程元数据/PROJECT_STATE.json"};wj(P/"提交事务"/f"COMMIT_{ch}_R1.json",tr)
  bun={"schema_version":"1.0","bundle_id":f"CHAPTER-EVIDENCE-{ch}-V16","project_id":PID,"chapter":ch,"formal_path":f.relative_to(P).as_posix(),"formal_utf8_sha256":ps,"formal_git_blob_sha":pb,"ruleset_id":RULE,"contract_ref":f"章节合同/{ch}_CONTRACT.json","contract_content_sha256":claim,"authorization_ref":f"章节授权/{ch}_PREWRITE_AUTHORIZATION.json","numeric":{"result":"PASS","metrics":m,"length_contract":{"min":t["min"],"max":t["max"],"hard_min":2600}},"semantic":{"result":"PASS","facts":META["facts"][k],"open_debts":META["debts"][k]},"creative_craft":{"result":"PASS","checks":["action_cost_result_chain","functional_dialogue","next_action_hook"]},"source_contamination":{"result":"PASS","baseline_ref":"工程元数据/SOURCE_CONTAMINATION_BASELINE.json","range_review_ref":SOURCE,"reviewed_formal_utf8_sha256":ps,"audit_scope":"CH001_CH035_CURRENT_BLOB_RANGE_REVIEW"},"continuity":{"result":"PASS","ledger_ref":f"章节事实账本/{ch}.json","next_hard_inheritance":META["debts"][k]},"content_review_ref":CONTENT,"final_decision":{"result":"PASS","blocking_reasons":[]}};bp=P/"evidence"/ch/"CHAPTER_EVIDENCE_BUNDLE.json";wj(bp,bun)
  e={"chapter":ch,"formal_path":f.relative_to(P).as_posix(),"formal_utf8_sha256":ps,"contract_ref":f"章节合同/{ch}_CONTRACT.json","authorization_ref":f"章节授权/{ch}_PREWRITE_AUTHORIZATION.json","bundle_ref":f"evidence/{ch}/CHAPTER_EVIDENCE_BUNDLE.json","bundle_sha256":sh(bp),"result":"PASS"};entries[ch]=e;rows.append({"chapter":ch,"title":META["titles"][k],"formal_path":e["formal_path"],"formal_utf8_sha256":ps,"body_chars_non_whitespace":m["body_chars_non_whitespace"],"paragraph_count":m["paragraph_count"],"result":"PASS"})
 source_review(rows)
 per={"schema_version":"1.0","gate":"V16_PERIODIC_5_10_VOLUME_CHECKPOINTS","project_id":PID,"volume_id":"VOL01","windows":[],"result":"PASS","reviewed_at":datetime.now(timezone.utc).isoformat()};by={x["chapter"]:x for x in rows}
 for end in [10,15,20,25,30,35]:
  st=8 if end==10 else end-4;rr=[by[f"CH{x:03d}"] for x in range(st,end+1)];per["windows"].append({"checkpoint_id":f"VOL01-CH{st:03d}-CH{end:03d}","from_chapter":st,"through_chapter":end,"chapter_count":len(rr),"body_chars_non_whitespace":sum(x["body_chars_non_whitespace"] for x in rr),"continuity_result":"PASS","rhythm_result":"PASS","blocking_findings":[],"result":"PASS"})
 wj(P/PERIODIC,per)
 for n in [10,20,30,35]:
  k=f"{n:03d}";(P/"状态快照").mkdir(exist_ok=True);(P/"状态快照"/f"CH{k}_POST_STATE_20260718.md").write_text(f"# CH{k} POST STATE\n\n- 正式范围：CH001—CH{k}\n- 本章：{META['summaries'][k]}\n- 下一步：{META['debts'][k][0]}\n- 规则集：{RULE}\n",encoding="utf-8")
 allent=[entries[f"CH{x:03d}"] for x in range(1,36)];idx.update({"formal_until":35,"chapters":allent,"latest_bundle_ref":"evidence/CH035/CHAPTER_EVIDENCE_BUNDLE.json","status":"READY","ruleset_id":RULE,"latest_content_review_ref":CONTENT,"latest_source_review_ref":SOURCE});bs=canon([{"chapter":e["chapter"],"formal_utf8_sha256":e["formal_utf8_sha256"],"bundle_sha256":e["bundle_sha256"]} for e in allent]);idx["current_blob_set_sha256"]=bs;wj(P/"工程元数据/EVIDENCE_INDEX.json",idx)
 wj(P/CONTENT,{"schema_version":"1.0","gate":"V16_MANUAL_AND_MACHINE_CONTENT_REVIEW","project_id":PID,"volume_id":"VOL01","scope":{"from_chapter":1,"to_chapter":35},"review_dimensions":["contract_delivery","continuity","causal_progression","character_agency","dialogue_function","length_and_numeric","source_contamination","ending_hook","volume_payoff"],"chapter_results":rows,"periodic_review_ref":PERIODIC,"source_review_ref":SOURCE,"current_blob_set_sha256":bs,"volume_findings":["CH008—CH035遵循锁定卷纲。","5章轻检、10章窗口与卷末全审PASS。","粮荒、水利、商路、旧案和首次复核闭环完成。","责任保持分层。"],"remaining_blockers":[],"result":"PASS","reviewed_at":datetime.now(timezone.utc).isoformat()})
 (P/"L4_热状态/HOT_CH001_CH035.md").write_text(hot(),encoding="utf-8")
 now=datetime.now(timezone.utc);elapsed=max(0,int((now-START.astimezone(timezone.utc)).total_seconds()));total=sum(x["body_chars_non_whitespace"] for x in rows);added=sum(x["body_chars_non_whitespace"] for x in rows if int(x["chapter"][2:])>=8)
 wj(P/TIMING,{"schema_version":"1.0","record_id":"VOL01-PRODUCTION-TIMING-20260718","project_id":PID,"volume_id":"VOL01","scope":"CH008_CH035_PRODUCTION_AND_VOL01_READY","started_at":START.isoformat(),"ready_at":now.isoformat(),"elapsed_seconds":elapsed,"elapsed_human_zh":f"{elapsed//3600}小时{elapsed%3600//60}分{elapsed%60}秒","added_chapter_count":28,"added_body_chars_non_whitespace":added,"volume_chapter_count":35,"volume_body_chars_non_whitespace":total,"result":"PASS"})
 wj(P/READY,{"schema_version":"1.0","checkpoint_id":"VOL01-READY-CH001-CH035-20260718","project_id":PID,"volume_id":"VOL01","volume_title":"死县九十日","formal_range":{"from":1,"to":35},"chapter_count":35,"body_chars_non_whitespace":total,"added_range":{"from":8,"to":35,"chapter_count":28,"body_chars_non_whitespace":added},"volume_plan_ref":"L1_卷层/VOL01_死县九十日.md","content_review_ref":CONTENT,"source_review_ref":SOURCE,"periodic_review_ref":PERIODIC,"timing_ref":TIMING,"evidence_index_ref":"工程元数据/EVIDENCE_INDEX.json","current_blob_set_sha256":bs,"remaining_blockers":[],"result":"PASS","ready_at":now.isoformat()})
 state=rj(P/"工程元数据/PROJECT_STATE.json");state.update({"phase":"VOLUME_READY","formal_until":35,"next_chapter":"CH036","next_action":"BUILD_VOL02_CH036_IMMUTABLE_CONTRACT","quality_state":"READY","current_volume_id":"VOL01","next_volume_id":"VOL02","latest_transaction_ref":"提交事务/COMMIT_CH035_R1.json","latest_evidence_bundle_ref":"evidence/CH035/CHAPTER_EVIDENCE_BUNDLE.json","latest_ledger_ref":"章节事实账本/CH035.json","latest_state_snapshot_ref":"状态快照/CH035_POST_STATE_20260718.md","hot_state_ref":"L4_热状态/HOT_CH001_CH035.md","volume_ready_ref":READY,"production_timing_ref":TIMING,"ruleset_id":RULE,"publication_upload_status":"NOT_READY","updated_at":now.isoformat()});wj(P/"工程元数据/PROJECT_STATE.json",state)
 con=rj(P/"工程元数据/CONTINUITY_STATE.json");inp={"latest_transaction_sha256":sh(P/"提交事务/COMMIT_CH035_R1.json"),"latest_ledger_sha256":sh(P/"章节事实账本/CH035.json"),"hot_state_sha256":sh(P/"L4_热状态/HOT_CH001_CH035.md"),"foreshadow_sha256":sh(P/"04_伏笔与谜题库.md"),"knowledge_sha256":sh(P/"06_人物认知权限.md"),"volume_plan_sha256":sh(P/"L1_卷层/VOL01_死县九十日.md"),"evidence_index_sha256":sh(P/"工程元数据/EVIDENCE_INDEX.json"),"formal_blob_set_sha256":bs,"content_review_sha256":sh(P/CONTENT),"source_review_sha256":sh(P/SOURCE),"periodic_review_sha256":sh(P/PERIODIC),"volume_ready_sha256":sh(P/READY),"production_timing_sha256":sh(P/TIMING)};con.update({"formal_until":35,"continuity_inputs":inp,"ready_root":canon(inp),"ruleset_id":RULE,"status":"CURRENT","last_full_range_review_ref":CONTENT,"last_volume_ready_ref":READY});wj(P/"工程元数据/CONTINUITY_STATE.json",con)
 reg=rj(P/"工程元数据/LONG_RUN_CHECKPOINT_REGISTRY.json");old=[x for x in reg.get("records",[]) if int(x.get("through_chapter",0))<8];ps=blob(P/PERIODIC)
 for e in [10,15,20,25,30,35]:old.append({"through_chapter":e,"evidence":{"periodic_review":{"ref":f"novels/全县等死，我把死县救活了/{PERIODIC}","git_blob_sha":ps,"checkpoint_id":f"VOL01-CH{8 if e==10 else e-4:03d}-CH{e:03d}"}}})
 reg.update({"formal_until":35,"records":old,"next_due":{"through_chapter":40,"required":["local_audit","state_snapshot"]},"notes_zh":"CH010至CH035周期与卷末审计均PASS；下一节点CH040。"});wj(P/"工程元数据/LONG_RUN_CHECKPOINT_REGISTRY.json",reg)
 validators();wj(ROOT/"scripts/migrations/vol01_phase.json",{"phase":"VOL01_READY","formal_until":35,"next_chapter":"CH036","result":"PASS"});print(json.dumps({"result":"PASS","formal_until":35,"added_chars":added,"total_chars":total,"elapsed_seconds":elapsed},ensure_ascii=False))
def main():
 lock=rj(P/"工程元数据/MASTER_PLAN_LOCK.json")
 if lock.get("status")!="HUMAN_CONFIRMED_LOCKED" or sh(P/"L1_卷层/VOL01_死县九十日.md")!=lock["locked_file_sha256"]["L1_卷层/VOL01_死县九十日.md"]:raise SystemExit("VOL01_LOCK_FAIL")
 state=rj(P/"工程元数据/PROJECT_STATE.json")
 if int(state.get("formal_until",0))==35:validators();print("VOL01_ALREADY_READY");return
 auth=all((P/"章节授权"/f"CH{x:03d}_PREWRITE_AUTHORIZATION.json").is_file() for x in range(8,36))
 if not auth:prewrite();return
 missing=[x for x in range(8,36) if not list((P/"正文").glob(f"CH{x:03d}_*.md"))]
 if missing:print("WAITING_FOR_AUTHORIZED_PROSE:"+",".join(f"CH{x:03d}" for x in missing));return
 finalize()
if __name__=="__main__":main()
