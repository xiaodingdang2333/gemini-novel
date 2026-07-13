#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
p0 = json.loads((PROJECT / "audits/P0_NUMERIC_MANIFEST_CH031_CH034_R1_WEB_CI_20260713.json").read_text(encoding="utf-8"))
parts = []
for row in p0.get("chapters", []):
    parts.append(
        f"{row['chapter']}={row.get('total_body_chars')}/{row.get('total_paragraphs')}/D{row.get('dialogue_character_ratio')}/DO{row.get('dialogue_only_paragraph_ratio')}/R{row.get('max_dialogue_only_run')}/S{row.get('max_sawtooth_run')}/A{len(row.get('absolute_failures', []))}/V{len(row.get('reference_band_review_hits', []))}"
    )
text = f"P0={p0.get('p0_manifest_result')}|" + "|".join(parts)
(PROJECT / "audits/CH031_CH034_METRICS_COMPACT.txt").write_text(text + "\n", encoding="utf-8")
