#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
p0 = json.loads((PROJECT / "audits/P0_NUMERIC_MANIFEST_CH031_CH034_R1_WEB_CI_20260713.json").read_text(encoding="utf-8"))
ready = json.loads((PROJECT / "检查点/HOLISTIC_READY_PROMOTION_CH031_CH034_R1_WEB_CI_20260713.json").read_text(encoding="utf-8"))
summary = {
    "schema_version": "1.0",
    "p0_result": p0.get("p0_manifest_result"),
    "ready_result": ready.get("promotion_result"),
    "chapters": {}
}
for row in p0.get("chapters", []):
    summary["chapters"][row["chapter"]] = {
        "blob_sha": row.get("blob_sha"),
        "total_body_chars": row.get("total_body_chars"),
        "total_paragraphs": row.get("total_paragraphs"),
        "dialogue_character_ratio": row.get("dialogue_character_ratio"),
        "dialogue_only_paragraph_ratio": row.get("dialogue_only_paragraph_ratio"),
        "short20_ratio": row.get("short_paragraph_le20_ratio"),
        "short40_ratio": row.get("short_paragraph_le40_ratio"),
        "max_dialogue_only_run": row.get("max_dialogue_only_run"),
        "max_short40_run": row.get("max_short_paragraph_le40_run"),
        "max_sawtooth_run": row.get("max_sawtooth_run"),
        "absolute_failures": row.get("absolute_failures", []),
        "reference_review_hits": row.get("reference_band_review_hits", [])
    }
(PROJECT / "audits/CH031_CH034_METRIC_SUMMARY_20260713.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
