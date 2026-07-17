#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate atomic synchronization after chapter promotion."""
from __future__ import annotations
import argparse, json, re
from pathlib import Path
from typing import Any

def read_json(p: Path): return json.loads(p.read_text(encoding="utf-8-sig"))
def main() -> int:
    ap=argparse.ArgumentParser(); ap.add_argument("--project-dir",required=True); ap.add_argument("--chapter",type=int,required=True); ap.add_argument("--output-json"); a=ap.parse_args()
    root=Path(__file__).resolve().parents[2]; project=root/a.project_dir; ch=a.chapter; cid=f"CH{ch:03d}"; checks=[]; blockers=[]
    def add(code,ok,e=None): checks.append({"code":code,"result":"PASS" if ok else "FAIL","evidence":e}); blockers.extend([] if ok else [code])
    formal=list((project/"正文").glob(f"{cid}_*.md")); add("FORMAL_FILE_UNIQUE",len(formal)==1,[str(x) for x in formal])
    commit=list((project/"提交事务").glob(f"COMMIT_{cid}_R*.json")); add("COMMIT_TRANSACTION_EXISTS",bool(commit),[str(x) for x in commit])
    ledger=project/"章节事实账本"/f"{cid}.json"; add("SHARDED_LEDGER_EXISTS",ledger.is_file(),str(ledger))
    control=(project/"00_作品总控.md").read_text(encoding="utf-8-sig") if (project/"00_作品总控.md").exists() else ""; add("CONTROL_FORMAL_RANGE_SYNC",f"CH001—{cid}" in control,cid)
    p=read_json(project/"00_PROJECT.json"); add("PROJECT_FORMAL_UNTIL_SYNC",int(p.get("formal_until",0))==ch,p.get("formal_until"))
    q=read_json(project/"工程元数据/QUALITY_GATE_REGISTRY.json"); add("QUALITY_REGISTRY_SYNC",q.get("formal_until")==ch or q.get("audited_chapters",{}).get(cid)=="PASS",q)
    s=read_json(project/"工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json"); add("SOURCE_REGISTRY_SYNC",s.get("audited_chapters",{}).get(cid)=="PASS",s.get("audited_chapters"))
    c=read_json(project/"工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json"); add("CRAFT_REGISTRY_SYNC",c.get("audited_chapters",{}).get(cid)=="PASS",c.get("audited_chapters"))
    hot='\n'.join(x.read_text(encoding="utf-8-sig") for x in (project/"L4_热状态").glob("*.md")); add("HOT_STATE_SYNC",f"CH001—{cid}" in hot,cid)
    payload={"gate":"ATOMIC_CHAPTER_PROMOTION_STATE_V1","project":project.name,"chapter":cid,"result":"PASS" if not blockers else "BLOCKED","checks":checks,"blocking_codes":blockers}
    if a.output_json:
        out=root/a.output_json; out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(payload,ensure_ascii=False,indent=2)); return 0 if not blockers else 1
if __name__=="__main__": raise SystemExit(main())
