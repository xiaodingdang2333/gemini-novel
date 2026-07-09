#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "novels" / "离婚当天我接手了他的烂尾楼"
FORMAL = BOOK / "formal"
AUDITS = BOOK / "audits"
OUT = AUDITS / "DIALOGUE_VISUAL_DENSITY_AUDIT_CH011_CH040_20260709.json"

QUOTE_RE = re.compile(r"^[“‘].*[”’。？！?!]?$", re.S)
SENTENCE_SPLIT = re.compile(r"[。？！?!]+")


def body_paragraphs(text: str) -> list[str]:
    lines = text.splitlines()
    if lines and lines[0].lstrip().startswith("# "):
        lines = lines[1:]
    body = "\n".join(lines)
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip() and not p.strip().startswith("<!--")]
    return paras


def is_dialogue_only(p: str) -> bool:
    p = p.strip()
    return bool(QUOTE_RE.match(p)) and not re.search(r"[”’](?:[^“‘”’]{2,})", p)


def sentence_count(p: str) -> int:
    return len([x for x in SENTENCE_SPLIT.split(p) if x.strip()])


def longest_run(flags: list[bool]) -> int:
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return best


def main() -> None:
    rows = []
    for n in range(11, 41):
        paths = sorted(FORMAL.glob(f"CH{n:03d}_*.md"))
        if len(paths) != 1:
            raise SystemExit(f"chapter file mismatch CH{n:03d}: {paths}")
        path = paths[0]
        text = path.read_text(encoding="utf-8")
        paras = body_paragraphs(text)
        flags = [is_dialogue_only(p) for p in paras]
        dialogue_only = sum(flags)
        short_paras = sum(len(re.sub(r"\s+", "", p)) <= 20 for p in paras)
        one_sentence = sum(sentence_count(p) <= 1 for p in paras)
        dialogue_chars = sum(len(re.sub(r"\s+", "", p)) for p, f in zip(paras, flags) if f)
        total_chars = sum(len(re.sub(r"\s+", "", p)) for p in paras)
        rows.append({
            "chapter": f"CH{n:03d}",
            "path": str(path.relative_to(ROOT)),
            "paragraphs": len(paras),
            "dialogue_only_paragraphs": dialogue_only,
            "dialogue_only_ratio": round(dialogue_only / len(paras), 4) if paras else 0,
            "dialogue_char_ratio": round(dialogue_chars / total_chars, 4) if total_chars else 0,
            "short_paragraphs_le20": short_paras,
            "short_paragraph_ratio": round(short_paras / len(paras), 4) if paras else 0,
            "one_sentence_paragraphs": one_sentence,
            "one_sentence_paragraph_ratio": round(one_sentence / len(paras), 4) if paras else 0,
            "longest_dialogue_only_run": longest_run(flags),
        })
    payload = {
        "scope": "CH011-CH040",
        "method_note": "paragraphs split by blank lines; dialogue-only paragraph heuristic starts with Chinese quote and contains no post-quote narrative carrier; short paragraph <=20 non-whitespace chars",
        "chapters": rows,
        "rank_dialogue_only_ratio": sorted(rows, key=lambda x: x["dialogue_only_ratio"], reverse=True),
        "rank_dialogue_run": sorted(rows, key=lambda x: x["longest_dialogue_only_run"], reverse=True),
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
