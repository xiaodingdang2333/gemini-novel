#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
PATH = PROJECT / "正文/第028章_他剪掉了腕带，又换了一个名字.md"
MARKER = "徐景山没有要求把范围扩大到交通或居住。"
ADDITION = """
提交前，闻舟本人收到一份不含韩树隐私细节的限制草案。他不同意“主动规避”这一表述，要求改成“明知既有告知后，以新匿名事件重新进入并否认限制史”；前者替他推定动机，后者只写已经闭合的行为。林照夜接受修改，但没有删除新事件页询问限制史时他回答“没有”的录音。

闻舟还确认，签收草案不代表承认限制合法。他可以在限制生效前提出事件关联错误、旧告知不充分或四小时范围过宽；即使他再次选择离院，当前事件也只保留未完成状态，不把离开本身写成犯罪或永久危险。闻舟最终在“已收到、不同意、申请独立复核”三项上签字。限制程序因此多了一名反对者，却没有因为反对而失去可追踪责任。
""".strip()

text = PATH.read_text(encoding="utf-8")
if ADDITION not in text:
    if MARKER not in text:
        raise SystemExit("marker not found")
    text = text.replace(MARKER, ADDITION + "\n\n" + MARKER, 1)
    PATH.write_text(text, encoding="utf-8")

data = PATH.read_bytes()
blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
for rel in ["audits/CHAPTER_STRONG_QA_CH028_PROVISIONAL_20260713.json", "提交事务/COMMIT_CH028_R1.json"]:
    p = PROJECT / rel
    payload = json.loads(p.read_text(encoding="utf-8"))
    payload["formal_git_blob_sha"] = blob
    payload["length_repair_round"] = 2
    if "提交事务" in rel:
        payload.update({"transaction_state":"PENDING_MACHINE_QUALITY_AFTER_LENGTH_REPAIR_R2","qa_result":"PENDING","state_applied":False,"route_updated":False,"result":"PENDING"})
    else:
        payload["qa_result"] = "PENDING_MACHINE_P0_AND_READY"
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
