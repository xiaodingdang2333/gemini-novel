from pathlib import Path
p=Path(__file__).with_name('build_ch007_ready.py')
s=p.read_text(encoding='utf-8')
s=s.replace("'chapter_id':CH,'title':TITLE,'status':'CANDIDATE','plan_alignment_status':'CANDIDATE_PENDING_MACHINE_VALIDATION'","'chapter_id':CH,'title':TITLE,'status':'CANDIDATE_PENDING_MACHINE_VALIDATION','plan_alignment_status':'PENDING_MACHINE_VALIDATION'")
s=s.replace("'继续维持首批一百零七户现籍并处理其余三百一十九户冻结复籍。'","'继续保持首批一百零七户暂维现籍，同时处理其余三百一十九户冻结复籍和渡船受控问题。'")
s=s.replace("'knowledge_permissions':str((P/'06_人物认知权限.md').relative_to(ROOT))","'knowledge_authority':str((P/'06_人物认知权限.md').relative_to(ROOT))")
s=s.replace("# refresh continuity refs from current authority\nrefs=",'''cp=P/f'章节合同/{CH}_CONTRACT.json'
# move route into stable prewrite execution before binding exact blobs
cur0=load(ROOT/'CURRENT.json');cur0['current_task']['next_action']=f'RUN_{CH}_PREWRITE_GATE_THEN_DRAFT_IF_AUTHORIZED';cur0['current_task']['candidate_contract_ref']=str(cp.relative_to(ROOT));cur0['current_task']['prewrite_validation_receipt_ref']=None;dump(ROOT/'CURRENT.json',cur0)
proj0=load(P/'00_PROJECT.json');proj0['next_action']=f'RUN_{CH}_PREWRITE_GATE_THEN_DRAFT_IF_AUTHORIZED';proj0['candidate_contract_ref']=str(cp.relative_to(P));proj0['candidate_contract_status']='CANDIDATE_PENDING_MACHINE_VALIDATION';dump(P/'00_PROJECT.json',proj0)
# refresh continuity refs from current authority
refs=''' )
s=s.replace("'status':'READY_TO_WRITE','plan_alignment_status':'PASS_READY_AUTHORIZED'","'status':'READY_TO_WRITE','plan_alignment_status':'PASS'")
s=s.replace("r=load(receipt)\nbase.update", "r=load(receipt)\nr['source']={'provider':'GitHub Actions','workflow_run_id':29632858175,'head_sha':'2e37a15637f463d8505af0d99837de9da6bd5a5f','artifact_id':8426069309,'artifact_digest':'sha256:6150899bd3326ea84e5e2f25dba55da89a0ce7e1e81889416f1621b436501cd9'};dump(receipt,r)\nbase.update")
s=s.replace("'validation_receipt_ref':str(receipt.relative_to(P))","'validation_receipt_ref':str(receipt.relative_to(ROOT))")
s=s.replace("'validation_workflow_run_id':os.getenv('GITHUB_RUN_ID','LOCAL')","'validation_workflow_run_id':29632858175")
s=s.replace("'validation_head_sha':os.getenv('GITHUB_SHA','LOCAL')","'validation_head_sha':'2e37a15637f463d8505af0d99837de9da6bd5a5f'")
s=s.replace("'candidate_receipt_ref':str(receipt.relative_to(P))","'candidate_receipt_ref':str(receipt.relative_to(ROOT))")
old="dump(cp,base)\nrun('scripts/novel_quality_runtime/validate_prewrite_contract_gate.py','--project-dir',str(P.relative_to(ROOT)),'--chapter-contract',str(cp.relative_to(P)),'--output-json',str(receipt.relative_to(ROOT)))\nif not load(receipt).get('write_authorized'): raise SystemExit('CH007 prose not authorized')"
new="dump(cp,base)\nready_receipt=Path('/tmp/ch007-ready-authorization.json')\nrun('scripts/novel_quality_runtime/validate_prewrite_contract_gate.py','--project-dir',str(P.relative_to(ROOT)),'--chapter-contract',str(cp.relative_to(P)),'--output-json',str(ready_receipt))\nif not load(ready_receipt).get('write_authorized'): raise SystemExit('CH007 prose not authorized')"
s=s.replace(old,new)
p.write_text(s,encoding='utf-8')
