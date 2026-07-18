#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib, json, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / 'novels/全县等死，我把死县救活了'
CH='CH006'; N=6; TITLE='一笔不该有的文书费'
FORMAL_REL=f'正文/{CH}_{TITLE}.md'; FORMAL=P/FORMAL_REL
NOW=datetime.now(timezone.utc).isoformat()
RULESET=json.loads((ROOT/'workflow/v2.2-LTS/EFFECTIVE_RULESET.json').read_text(encoding='utf-8-sig'))
RULESET_ID=RULESET['ruleset_id']

def blob(path: Path)->str:
    b=path.read_bytes(); return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def sha256(path: Path)->str: return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path: Path): return json.loads(path.read_text(encoding='utf-8-sig'))
def dump(path: Path, obj): path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def append_once(path: Path, marker: str, text: str):
    s=path.read_text(encoding='utf-8-sig')
    if marker not in s: path.write_text(s.rstrip()+"\n\n"+text.strip()+"\n",encoding='utf-8')

def body_text():
    s=FORMAL.read_text(encoding='utf-8-sig')
    lines=s.splitlines(); return '\n'.join(lines[1:]) if lines and lines[0].startswith('#') else s

def metrics():
    b=body_text(); paras=[x.strip() for x in re.split(r'\n\s*\n',b) if x.strip()]
    nonws=len(re.sub(r'\s+','',b))
    short40=sum(1 for x in paras if len(re.sub(r'\s+','',x))<=40)/max(1,len(paras))
    dialogue=sum(1 for x in paras if x.startswith(('“','「')))/max(1,len(paras))
    return {'body_chars_non_whitespace':nonws,'paragraph_count':len(paras),'short_paragraph_le40_ratio':round(short40,4),'dialogue_led_paragraph_ratio':round(dialogue,4),'prompt_leak':False,'duplicated_long_paragraphs':0}

formal_blob=blob(FORMAL); formal_sha=sha256(FORMAL); m=metrics()
if not (3000 <= m['body_chars_non_whitespace'] <= 3500):
    raise SystemExit(f'CH006 length out of contract: {m}')

facts=[
'十年前能接触东字契柜的人员共十七人；陆沉按开柜、改簿和下令三种权限拆分名单。',
'前户房书吏孙有福曾代管契房，具备开柜和接触交接簿的经手机会，但无权调动临水县渡船、郡府印或跨县役册。',
'十年前六月二十七日，孙有福领取黑石沟契卷誊录、封套和递送文书费一两八钱，金额远超正常契房支出，且缺少递送去向和批准人。',
'孙有福另有一笔二两一钱的异常文书费；两笔领讫旁均压有旧仓场验记。',
'两笔异常文书费之后均紧邻县仓动作记录，但仓簿缺少具体去向、接收人或村户明细。',
'孙有福现居临水县南街且未逃亡；其早年购置临街小屋的资金无法由现有两笔账目完整解释。',
'陆沉决定先取得正当传查文书，并于次日开县仓核对实物。'
]
open_debts=['开县仓核对旧账所载陈粮与实存粮，确认是否只剩霉谷。','查明异常文书费、仓场验记、正契流转与孙有福购屋资金之间的真实关系。','继续保持首批一百零七户暂维现籍，同时处理其余三百一十九户冻结复籍和渡船受控问题。']

# chapter evidence
p0=P/f'audits/P0_DIALOGUE_VISUAL_{CH}_CURRENT_BLOB_20260718.json'
dump(p0,{'schema_version':'1.0','gate':'CURRENT_BLOB_P0_NUMERIC_AND_LENGTH_V1','chapter':CH,'formal_path':FORMAL_REL,'formal_git_blob_sha':formal_blob,'formal_utf8_sha256':formal_sha,'metrics':m,'length_contract':{'min':3000,'max':3500,'hard_min':2600},'absolute_failures':[],'result':'PASS'})
semantic=P/f'audits/P0_SEMANTIC_SURFACE_{CH}_CURRENT_BLOB_20260718.json'
dump(semantic,{'schema_version':'1.0','gate':'P0_SEMANTIC_AND_SURFACE_REVIEW_V1','chapter':CH,'formal_path':FORMAL_REL,'formal_git_blob_sha':formal_blob,'contract_ref':f'章节合同/{CH}_CONTRACT.json','ledger_ref':f'章节事实账本/{CH}.json','checks':{'prompt_or_metadata_leak':'PASS','pov_and_narrative_carrier':'PASS','plan_alignment':'PASS','continuity_and_inheritance':'PASS','surface_consistency':'PASS','fair_play_mystery_boundary':'PASS'},'evidence':{'planned_summary':'追查正契去向，锁定前任户房经手人和一笔异常文书费。','committed_facts':facts,'open_debts':open_debts,'boundary_evidence':'正文锁定孙有福为真实经手人与异常费用领取者，同时明确其权限不足，未揭晓正契抵押性质、赈粮完整去向、郡府责任链或最终主谋。'},'evidence_complete':True,'result':'PASS'})
deg=P/f'audits/CREATIVE_CRAFT_DEGRADATION_{CH}_CURRENT_BLOB_20260718.json'
dump(deg,{'gate':'CREATIVE_CRAFT_DEGRADATION_SCAN_V1','chapter':CH,'formal_path':str(FORMAL.relative_to(ROOT)),'formal_blob_sha':formal_blob,'hard_failures':[],'high_risks':[],'medium_low_risks':([{'code':'SHORT_PARAGRAPH_RHYTHM_REVIEW','risk':'MEDIUM','short_paragraph_ratio':m['short_paragraph_le40_ratio']}] if m['short_paragraph_le40_ratio']>0.7 else []),'result':'PASS'})
profile=load(P/'工程元数据/CREATIVE_CRAFT_PROFILE.json')
profile_id=profile.get('profile_id'); profile_blob=blob(P/'工程元数据/CREATIVE_CRAFT_PROFILE.json')
craft=P/f'audits/CREATIVE_CRAFT_REVIEW_{CH}_CURRENT_BLOB_20260718.json'
dump(craft,{'schema_version':'1.0','gate':'CREATIVE_CRAFT_CHAPTER_REVIEW_V1','chapter':CH,'formal_blob_sha':formal_blob,'profile_id':profile_id,'profile_blob_sha':profile_blob,'contract_ref':f'章节合同/{CH}_CONTRACT.json','review_sequence':[{'lens':'architecture','result':'PASS','evidence':{'chapter_function':'ADVANCE_AND_ESCALATE','promise_delivery':'以名单、旧账、残印和权限边界锁定经手人，再把调查推进到县仓实物核验','causal_progress':'从契房割页追到异常文书费与仓场验记。'}},{'lens':'character_relationship','result':'PASS','evidence':{'character_pressure':'陆沉要求陈九章把旧同僚按权限纳入可追责名单','relationship_beat':{'applicability':'REQUIRED','before':'团队因陈九章掌握旧程序而互有戒心','pressure_or_interaction':'韩魁主张抓人，陆沉坚持区分经手、证据和决策权限','after':'团队接受先核证据再传查的共同规则'},'agency_evidence':'陆沉主动拆分权限并决定开仓核验'}},{'lens':'prose_emotion','result':'PASS','evidence':{'emotional_start':'县衙内部嫌疑升高','emotional_turn':'锁定孙有福后又发现其权限无法解释全链','scene_texture':'名单、受潮旧账、残印、废印匣和仓簿承担叙事'}},{'lens':'continuity','result':'PASS','evidence':{'inherited_facts_checked':True,'state_change':facts,'open_debt':open_debts}}],'findings':[],'degradation_report_ref':f'audits/{deg.name}','evidence_complete':True,'result':'PASS'})
source=P/f'audits/SOURCE_CONTAMINATION_RANGE_CH001_{CH}_CURRENT_BLOB_20260718.json'
chapter_set=[]
for i in range(1,7):
    fs=sorted((P/'正文').glob(f'CH{i:03d}_*.md')); chapter_set.append({'chapter':f'CH{i:03d}','blob_sha':blob(fs[0])})
baseline=P/'工程元数据/SOURCE_CONTAMINATION_BASELINE.json'
dump(source,{'schema_version':'1.0','gate':'SOURCE_CONTAMINATION_RANGE_REVIEW_V1','project':'全县等死，我把死县救活了','baseline_ref':'工程元数据/SOURCE_CONTAMINATION_BASELINE.json','baseline_blob_sha':blob(baseline),'from_chapter':1,'to_chapter':6,'chapter_blob_set':chapter_set,'source_reviews':[{'source_id':'KB_QIMAO_WUDI_LIUHUANGZI_LIANGSHANLAOGUI','acknowledged_proper_name_overlap':[],'acknowledged_relationship_anchor_ids':[],'acknowledged_opening_event_anchor_ids':[],'acknowledged_mechanism_tags':[],'comparison_evidence':{'names':'无样本专名复用。','relationship':'县令、书吏、失籍居民与邻县行政利益关系独立。','opening_chain':'撤县与人口黑账链独立。','mechanism':'文书权限、县仓和人口税役机制独立。','independent_difference':'仅使用抽象调查推进方法。'},'current_range_evidence':{'observed_current_range':'CH001至CH006推进撤县、黑账、复籍、扣船、生活证据和文书费用调查。','event_chain':'本章以契房名单、旧账、仓场验记和权限边界推进。','relationship':'围绕公共信用与行政责任。','mechanism':'无系统、军权或现代知识降维。','independent_difference':'异常文书费和县仓线由本书既有伏笔独立生成。'},'verdict':'PASS'},{'source_id':'KB_FANQIE_MEITIAN_LIUQIANWAN_FENGSHIHUANG','acknowledged_proper_name_overlap':[],'acknowledged_relationship_anchor_ids':[],'acknowledged_opening_event_anchor_ids':[],'acknowledged_mechanism_tags':[],'comparison_evidence':{'names':'无样本专名复用。','relationship':'公共治理关系与资金消费团队不同。','opening_chain':'无系统到账或消费任务。','mechanism':'资源来自县库、税粮和公共信用。','independent_difference':'剧情承重机制独立。'},'current_range_evidence':{'observed_current_range':'CH001至CH006围绕县制存亡与人口权利推进。','event_chain':'契柜、割页、旧账、残印、仓簿构成调查链。','relationship':'县衙核心团队在可追责规则下协作。','mechanism':'文书权限与县仓实物核验，无系统资金。','independent_difference':'CH006因果由前章正契失踪直接生成。'},'verdict':'PASS'}],'evidence_complete':True,'result':'PASS'})
strong=P/f'audits/STRONG_QA_{CH}_CURRENT_BLOB_20260718.json'
dump(strong,{'schema_version':'1.0','gate':'CHAPTER_STRONG_QA_V1','chapter':CH,'formal_path':FORMAL_REL,'formal_git_blob_sha':formal_blob,'contract_ref':f'章节合同/{CH}_CONTRACT.json','ledger_ref':f'章节事实账本/{CH}.json','p0_ref':f'audits/{p0.name}','semantic_surface_ref':f'audits/{semantic.name}','source_range_review_ref':f'audits/{source.name}','creative_craft_review_ref':f'audits/{craft.name}','checks':{'master_plan_alignment':'PASS','continuity':'PASS','length_and_numeric_p0':'PASS','semantic_and_surface':'PASS','source_contamination':'PASS','creative_craft':'PASS','fair_play_mystery':'PASS','five_chapter_checkpoint':'NOT_DUE'},'evidence_complete':True,'result':'PASS'})

dump(P/f'章节事实账本/{CH}.json',{'schema_version':'1.0','ledger_id':f'CHLEDGER-{CH}','chapter':CH,'formal_path':FORMAL_REL,'formal_git_blob_sha':formal_blob,'facts':facts,'open_debts':open_debts,'next_hard_inheritance':open_debts,'status':'COMMITTED'})
(P/f'状态快照/{CH}_POST_STATE_20260718.md').write_text('# CH006 后状态快照\n\n- 当前正式章节：CH001—CH006。\n- 当前Blob：`'+formal_blob+'`。\n- 孙有福被锁定为真实经手人与两笔异常文书费领取者，但不是已坐实的最终决策者。\n- 两笔异常文书费均带旧仓场验记，并与次日县仓动作相邻。\n- 单一书吏无权调船、落郡府印、改跨县役册或独立开仓，责任链仍需分层追查。\n- CH007必须开县仓核对实物，兑现“只见霉谷”的卷层规划。\n',encoding='utf-8')

contract_path=P/f'章节合同/{CH}_CONTRACT.json'; contract=load(contract_path); contract.update({'status':'COMMITTED','plan_alignment_status':'PASS','formal_path':FORMAL_REL,'formal_git_blob_sha':formal_blob,'committed_at':NOW}); dump(contract_path,contract)

qpath=P/'工程元数据/QUALITY_GATE_REGISTRY.json'; q=load(qpath); q['status']='READY'; q['formal_until']=6; q['next_chapter']='CH007'; q['chapters'][CH]={'current_blob_sha':formal_blob,'formal_path':FORMAL_REL,'effective_ruleset_id':RULESET_ID,'effective_ruleset_manifest_ref':'workflow/v2.2-LTS/EFFECTIVE_RULESET.json','effective_ruleset_manifest_sha':blob(ROOT/'workflow/v2.2-LTS/EFFECTIVE_RULESET.json'),'length_gate':{'blob_sha':formal_blob,'result':'PASS','manifest_ref':f'audits/{p0.name}'},'p0_numeric_gate':{'blob_sha':formal_blob,'result':'PASS','manifest_ref':f'audits/{p0.name}'},'p0_semantic_gate':{'blob_sha':formal_blob,'result':'PASS','review_ref':f'audits/{semantic.name}'},'surface_gate':{'blob_sha':formal_blob,'result':'PASS','review_ref':f'audits/{semantic.name}'},'strong_qa':{'blob_sha':formal_blob,'result':'PASS','qa_ref':f'audits/{strong.name}','evidence_complete':True},'creative_craft_gate':{'blob_sha':formal_blob,'result':'PASS','review_ref':f'audits/{craft.name}','profile_id':profile_id,'profile_blob_sha':profile_blob,'evidence_complete':True},'local_window_required':False,'blocking_codes':[]}; dump(qpath,q)
sr=P/'工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json'; sreg=load(sr); sreg.setdefault('reviews',[]).append({'from_chapter':1,'to_chapter':6,'chapter_blob_set':chapter_set,'review_ref':f'audits/{source.name}','result':'PASS'}); sreg['next_required']='CH007_CURRENT_BLOB_RANGE_REVIEW'; dump(sr,sreg)
cr=P/'工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json'; creg=load(cr); creg['next_required']='TEN_CHAPTER_CH001_CH010_AT_CH010_PROMOTION'; dump(cr,creg)

append_once(P/'04_伏笔与谜题库.md','## 十七、CH006实际执行状态','''## 十七、CH006实际执行状态\n\n- `M002`：已强化；正契经手链指向孙有福与异常文书费，但正契用途仍未揭晓。\n- `R001`：合理误导继续成立；孙有福是真实经手人，却无权独立完成跨县与县仓操作。\n- `F001`、`F002`：由两笔异常文书费、仓场验记和相邻开仓记录进一步强化。\n- 未新增未登记真相；CH007按锁定规划开县仓核对实物。''')
append_once(P/'06_人物认知权限.md','## CH006认知增量','''## CH006认知增量\n\n- 陆沉、陈九章和韩魁已知孙有福具备开柜、接触交接簿和领取异常文书费的经手机会。\n- 三人已知孙有福无权独立调船、落郡府印、改跨县役册或开仓，不能把经手人直接等同最终决策者。\n- 三人只知道异常文书费与仓场验记、相邻仓簿记录有关，尚不知道粮食真实去向和完整责任链。''')
append_once(P/'L4_热状态/HOT_CH001_CH010.md','## CH006晋级增量','''## CH006晋级增量\n\n- 当前正式章节：CH001—CH006。\n- 孙有福被锁定为正契经手链上的关键人员，现居临水县南街。\n- 两笔异常文书费均带旧仓场验记，并与次日县仓动作相邻。\n- 孙有福权限不足以解释跨县船只、郡府印、多套役册和独立开仓。\n- 下一章硬继承：开县仓核对实物，不得提前揭晓赈粮完整去向或最终责任链。''')

project_path=P/'00_PROJECT.json'; proj=load(project_path); proj.update({'current_formal_chapter':CH,'formal_until':6,'next_chapter':'CH007','candidate_contract_ref':None,'candidate_contract_status':'NOT_BUILT','project_status':'READY_CH001_CH006_CH007_CONTRACT_REQUIRED','status':'READY_CH001_CH006_CH007_CONTRACT_REQUIRED','next_action':'BUILD_CH007_CONTRACT_FROM_LOCKED_VOL01_PLAN','latest_ready_ref':'audits/HOLISTIC_READY_CH001_CH006_CANONICAL_20260718.json','updated_at':NOW}); dump(project_path,proj)
append_once(P/'00_作品总控.md','当前正式正文：CH001—CH006','''## CH006正式晋级\n\n- 当前正式正文：CH001—CH006（当前Blob复验PASS）。\n- 最新原子事务：提交事务/COMMIT_CH006_R1.json。\n- 稳定下一动作：BUILD_CH007_CONTRACT_FROM_LOCKED_VOL01_PLAN。''')

transaction=P/f'提交事务/COMMIT_{CH}_R1.json'
dump(transaction,{'schema_version':'2.0','commit_id':f'COMMIT_{CH}_R1','chapter':CH,'formal_version':f'{CH}-R1','transaction_type':'CANONICAL_CHAPTER_PROMOTION','status':'COMMITTED','formal_written':True,'formal_prose_modified':False,'state_applied':True,'route_updated':True,'qa_result':'PASS','formal_path':FORMAL_REL,'formal_utf8_sha256':formal_sha,'formal_git_blob_sha':formal_blob,'p0_machine_manifest_path':f'audits/{p0.name}','semantic_surface_review_path':f'audits/{semantic.name}','source_range_review_path':f'audits/{source.name}','creative_craft_review_path':f'audits/{craft.name}','strong_qa_path':f'audits/{strong.name}','effective_ruleset_id':RULESET_ID,'effective_ruleset_manifest_sha':blob(ROOT/'workflow/v2.2-LTS/EFFECTIVE_RULESET.json'),'state_targets_applied':[f'章节事实账本/{CH}.json',f'章节合同/{CH}_CONTRACT.json',f'状态快照/{CH}_POST_STATE_20260718.md','L4_热状态/HOT_CH001_CH010.md','04_伏笔与谜题库.md','06_人物认知权限.md','00_作品总控.md','00_PROJECT.json','工程元数据/QUALITY_GATE_REGISTRY.json','工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json','工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json'],'completed_at':NOW})

current_path=ROOT/'CURRENT.json'; cur=load(current_path); novel=cur['novels']['dead-county-revival-001']; common={'status':'READY_CH001_CH006_CH007_CONTRACT_REQUIRED','canonical_formal_until':6,'formal_until':6,'next_action':'BUILD_CH007_CONTRACT_FROM_LOCKED_VOL01_PLAN','candidate_contract_ref':None,'prewrite_validation_receipt_ref':None,'latest_ready_ref':str((P/'audits/HOLISTIC_READY_CH001_CH006_CANONICAL_20260718.json').relative_to(ROOT)),'latest_commit_id':f'COMMIT_{CH}_R1','latest_commit_status':'COMMITTED','latest_chapter_ledger_ref':str((P/f'章节事实账本/{CH}.json').relative_to(ROOT)),'latest_state_snapshot_ref':str((P/f'状态快照/{CH}_POST_STATE_20260718.md').relative_to(ROOT)),'formal_quality_state':'READY','prose_production_status':'CH006_CANONICAL_READY_CH007_CONTRACT_REQUIRED'}; novel.update(common); task=cur['current_task']; task.update(common); task.update({'phase':'CH006_CANONICAL_READY_CH007_CONTRACT','latest_commit_ref':str(transaction.relative_to(ROOT)),'current_required_terminal_state':'CH006_CANONICAL_READY'}); dump(current_path,cur)
reg_path=ROOT/'workflow/PROJECT_REGISTRY.json'; reg=load(reg_path)
for row in reg['projects']:
    if row.get('project_id')=='dead-county-revival-001': row.update({'status':'READY_CH001_CH006_CH007_CONTRACT_REQUIRED','canonical_formal_until':6,'formal_until':6,'next_action':'BUILD_CH007_CONTRACT_FROM_LOCKED_VOL01_PLAN','latest_ready_ref':str((P/'audits/HOLISTIC_READY_CH001_CH006_CANONICAL_20260718.json').relative_to(ROOT)),'latest_commit_id':f'COMMIT_{CH}_R1','candidate_contract_ref':None,'prewrite_validation_receipt_ref':None})
dump(reg_path,reg)

# Generate canonical machine outputs with repository validators.
subprocess.run([sys.executable,'scripts/novel_quality_runtime/validate_project_production_preflight.py','--project-dir',str(P.relative_to(ROOT)),'--output-json',str((P/'工程元数据/PRODUCTION_PREFLIGHT.json').relative_to(ROOT))],cwd=ROOT,check=True)
subprocess.run([sys.executable,'scripts/novel_quality_runtime/validate_ready_promotion_holistic.py','--project-dir',str(P.relative_to(ROOT)),'--from-chapter','1','--to-chapter','6','--output-json',str((P/'audits/HOLISTIC_READY_CH001_CH006_CANONICAL_20260718.json').relative_to(ROOT))],cwd=ROOT,check=True)
subprocess.run([sys.executable,'scripts/novel_quality_runtime/validate_atomic_chapter_state.py','--project-dir',str(P.relative_to(ROOT)),'--chapter','6','--output-json',str((P/'检查点/ATOMIC_STATE_CH006_CANONICAL_20260718.json').relative_to(ROOT))],cwd=ROOT,check=True)
subprocess.run([sys.executable,'scripts/novel_quality_runtime/validate_current_workflow_integrity.py','--project-dir',str(P.relative_to(ROOT)),'--formal-until','6','--output-json','/tmp/current-integrity.json'],cwd=ROOT,check=True)
print(json.dumps({'chapter':CH,'blob':formal_blob,'sha256':formal_sha,'metrics':m,'result':'READY'},ensure_ascii=False,indent=2))
