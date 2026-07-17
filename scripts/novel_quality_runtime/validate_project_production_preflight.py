#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Canonical fail-closed project production preflight for v2.2-LTS."""
from __future__ import annotations
import argparse, json, subprocess, sys
from pathlib import Path
from typing import Any
from common import git_blob_sha, load_project_layout, read_json, repo_root_from_script, write_json
from creative_craft import profile_context
from source_contamination import baseline_context

REQUIRED_CONTRACT_FIELDS={"prose_authenticity_priority","scene_anchor","environment_or_background_function","third_person_narrative_carrier","interiority_target","expression_behavior_detail_target","dialogue_scene_function","dialogue_density_risk","transcript_mode_risk","prose_reference_band_ref","serial_dialogue_absolute_prohibition","expected_dialogue_scene_function","dense_dialogue_exception","length_contract_ref","target_body_chars_min","target_body_chars_max","hard_min_body_chars","short_chapter_exception","short_exception_reason","hook_type","hook_type_zh","hook_source","hook_source_zh","hook_target","hook_target_zh","hook_causal_link","hook_causal_link_zh","master_plan_lock_ref","volume_plan_ref","planned_chapter_id","planned_chapter_summary","planned_target_length","plan_alignment_status"}

def main()->None:
 ap=argparse.ArgumentParser(); ap.add_argument("--project-dir",required=True); ap.add_argument("--output-json",required=True); a=ap.parse_args(); root=repo_root_from_script(__file__); project=root/a.project_dir; checks=[]; pb=[]; ub=[]
 def add(code,ok,e,scope="PRODUCTION"):
  checks.append({"code":code,"scope":scope,"result":"PASS" if ok else "FAIL","evidence":e}); (pb if scope=="PRODUCTION" else ub).extend([] if ok else [code])
 receipt_path=project/"工程元数据/EFFECTIVE_RULESET_LOAD_RECEIPT.json"; receipt=read_json(receipt_path) if receipt_path.exists() else {}; current=read_json(root/"CURRENT.json"); syscfg=current.get("system",{})
 add("EFFECTIVE_RULESET_LOAD_RECEIPT_PASS",receipt.get("ruleset_load_result")=="PASS" and receipt.get("ruleset_id")==syscfg.get("effective_ruleset_id") and receipt.get("manifest_blob_sha")==syscfg.get("effective_ruleset_manifest_blob_sha"),str(receipt_path))
 try: layout=load_project_layout(project); add("PROJECT_LAYOUT_MANIFEST_PASS",True,str(project/"工程元数据/PROJECT_LAYOUT.json"))
 except Exception as exc: layout={}; add("PROJECT_LAYOUT_MANIFEST_PASS",False,str(exc))
 craft=profile_context(project,root,layout) if layout else {"result":"FAIL","blockers":["PROJECT_LAYOUT"]}; add("CREATIVE_CRAFT_PROFILE_VALID",craft.get("result")=="PASS",craft)
 source=baseline_context(project,root,layout) if layout else {"result":"FAIL","blockers":["PROJECT_LAYOUT"]}; add("SOURCE_CONTAMINATION_BASELINE_PASS",source.get("result")=="PASS",source)
 market=project/"工程元数据/市场引用/PROJECT_MARKET_SLICE.json"; mj=read_json(market) if market.exists() else {}; add("PROJECT_MARKET_SLICE_EXISTS",bool(mj),str(market)); add("PROJECT_CHAPTER_LENGTH_RECOMMENDATION_PRESENT",isinstance(mj.get("PROJECT_CHAPTER_LENGTH_RECOMMENDATION") or mj.get("project_chapter_length_recommendation"),dict),mj)
 length=project/"CHAPTER_LENGTH_CONTRACT.md"; lt=length.read_text(encoding="utf-8-sig") if length.exists() else ""; add("CHAPTER_LENGTH_CONTRACT_EXISTS",length.exists(),str(length)); add("CHAPTER_LENGTH_CONTRACT_LOCKED","LOCKED" in lt,str(length))
 add("QUALITY_GATE_REGISTRY_EXISTS",(project/"工程元数据/QUALITY_GATE_REGISTRY.json").exists(),str(project/"工程元数据/QUALITY_GATE_REGISTRY.json")); add("P0_REFERENCE_POLICY_DECLARED",layout.get("p0_reference_policy") in {"ABSOLUTE_ONLY_BOOTSTRAP","PROVISIONAL_REFERENCE","PROJECT_REFERENCE_BAND"},layout.get("p0_reference_policy"))
 contract=project/"07_章节功能与合同协议.md"; ct=contract.read_text(encoding="utf-8-sig") if contract.exists() else ""; missing=sorted(x for x in REQUIRED_CONTRACT_FIELDS if x not in ct); add("ACTIVE_CONTRACT_MERGED_SCHEMA_FIELDS_PRESENT",not missing,{"missing":missing})
 add("WORKFLOW_ROUTER_EXISTS",(project/str(layout.get("workflow_router_path","00_作品总控.md"))).exists(),layout.get("workflow_router_path"))
 for d,code in [("L0_永久圣经","L0_EXISTS"),("L1_卷层","L1_EXISTS"),("L2_线路层","L2_EXISTS"),("L3_章层","L3_EXISTS"),("L4_热状态","L4_EXISTS")]:
  p=project/d; add(code,p.is_dir() and any(p.iterdir()),str(p))
 mp_out=project/"工程元数据/MASTER_PLAN_PREFLIGHT.json"; cp=subprocess.run([sys.executable,str(root/"scripts/novel_quality_runtime/validate_master_plan_lock.py"),"--project-dir",a.project_dir,"--output-json",str(mp_out.relative_to(root))],cwd=root,text=True,capture_output=True); add("MASTER_PLAN_LOCK_GATE_PASS",cp.returncode==0,{"stdout":cp.stdout[-2000:],"stderr":cp.stderr[-1000:]})
 pub_candidates=[project/"工程元数据/PUBLICATION_SETUP_RECEIPT.json",root/"publication-setup"/project.name/"PUBLICATION_SETUP_RECEIPT.json"]; pr=next((p for p in pub_candidates if p.exists()),None); pj=read_json(pr) if pr else {}; add("PUBLICATION_SETUP_RECEIPT_PASS",pj.get("publication_setup_result")=="PASS",str(pr) if pr else None,"PUBLICATION")
 router=project/str(layout.get("workflow_router_path","00_作品总控.md")); payload={"gate":"PROJECT_PRODUCTION_PREFLIGHT_V1_2","project":project.name,"project_dir":a.project_dir,"input_router_blob_sha":git_blob_sha(router,root) if router.exists() else None,"checks":checks,"production_blocking_codes":pb,"publication_blocking_codes":ub,"production_preflight_result":"PASS" if not pb else "BLOCKED","publication_preflight_result":"PASS" if not ub else "BLOCKED","candidate_drafting_allowed":not pb,"publication_or_upload_allowed":not ub}
 write_json(root/a.output_json,payload)
 if pb: raise SystemExit("Project production preflight blocked: "+", ".join(pb))
if __name__=="__main__": main()
