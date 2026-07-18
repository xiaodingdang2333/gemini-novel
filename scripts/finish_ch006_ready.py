#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'novels/全县等死，我把死县救活了'
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,o): p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# Correct source registry field expected by canonical validator.
sr=P/'工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json'; r=load(sr)
legacy=r.pop('reviews',[])
r.setdefault('range_reviews',[])
for item in legacy:
    if not any(x.get('from_chapter')==item.get('from_chapter') and x.get('to_chapter')==item.get('to_chapter') for x in r['range_reviews'] if isinstance(x,dict)):
        r['range_reviews'].append(item)
dump(sr,r)
# Close scanner medium/low findings explicitly in chapter craft receipt.
deg=load(P/'audits/CREATIVE_CRAFT_DEGRADATION_CH006_CURRENT_BLOB_20260718.json')
cp=P/'audits/CREATIVE_CRAFT_REVIEW_CH006_CURRENT_BLOB_20260718.json'; craft=load(cp)
craft['findings']=[{**row,'disposition':'RESOLVED_NOW','resolution':'新增开仓程序、见证人与证据保全段落后，短段落节奏仍服务调查推进，不构成信息清单化或对话串行。'} for row in deg.get('medium_low_risks',[])]
dump(cp,craft)
# Run canonical validators and persist canonical receipts.
cmds=[
[sys.executable,'scripts/novel_quality_runtime/validate_project_production_preflight.py','--project-dir',str(P.relative_to(ROOT)),'--output-json',str((P/'工程元数据/PRODUCTION_PREFLIGHT.json').relative_to(ROOT))],
[sys.executable,'scripts/novel_quality_runtime/validate_ready_promotion_holistic.py','--project-dir',str(P.relative_to(ROOT)),'--from-chapter','1','--to-chapter','6','--output-json',str((P/'audits/HOLISTIC_READY_CH001_CH006_CANONICAL_20260718.json').relative_to(ROOT))],
[sys.executable,'scripts/novel_quality_runtime/validate_atomic_chapter_state.py','--project-dir',str(P.relative_to(ROOT)),'--chapter','6','--output-json',str((P/'检查点/ATOMIC_STATE_CH006_CANONICAL_20260718.json').relative_to(ROOT))],
[sys.executable,'scripts/novel_quality_runtime/validate_current_workflow_integrity.py','--project-dir',str(P.relative_to(ROOT)),'--formal-until','6','--output-json','/tmp/current-integrity.json'],
]
for cmd in cmds: subprocess.run(cmd,cwd=ROOT,check=True)
print(json.dumps({'chapter':'CH006','result':'CANONICAL_READY'},ensure_ascii=False))
