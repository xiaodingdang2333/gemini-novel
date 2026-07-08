from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOVEL = ROOT / "novels" / "六零边疆：我把荒漠修成粮仓"
FORMAL = NOVEL / "formal"
AUDITS = NOVEL / "audits"
AUDITS.mkdir(parents=True, exist_ok=True)

hard_min = 2200
normal_min = 2400
normal_max = 3300
soft_max = 3900

rows = []
failures = []
for path in sorted(FORMAL.glob("CH*.md")):
    m = re.match(r"CH(\d{3})_", path.name)
    if not m:
        continue
    ch = int(m.group(1))
    if not 1 <= ch <= 10:
        continue
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    body = "\n".join(text.splitlines()[1:])
    body_chars = len(re.sub(r"\s", "", body))
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    short = [p for p in paras if len(re.sub(r"\s", "", p)) <= 20]
    dialogue_only = [p for p in paras if re.fullmatch(r"[“\"].+[”\"]", p, flags=re.S)]
    max_short_run = 0
    run = 0
    max_dialogue_run = 0
    drun = 0
    for p in paras:
        plen = len(re.sub(r"\s", "", p))
        if plen <= 20:
            run += 1
            max_short_run = max(max_short_run, run)
        else:
            run = 0
        if re.fullmatch(r"[“\"].+[”\"]", p, flags=re.S) and plen <= 30:
            drun += 1
            max_dialogue_run = max(max_dialogue_run, drun)
        else:
            drun = 0
    status = "PASS"
    errs = []
    if body_chars < hard_min:
        errs.append("CHAPTER_LENGTH_BELOW_HARD_MIN")
    if max_dialogue_run >= 8:
        errs.append("DIALOGUE_FRAGMENTATION")
    if max_short_run >= 12:
        errs.append("VISUAL_PAGE_FRAGMENTATION")
    if body_chars > soft_max:
        errs.append("CHAPTER_LENGTH_OVERLOAD_REVIEW")
    if errs:
        status = "REVIEW" if errs == ["CHAPTER_LENGTH_OVERLOAD_REVIEW"] else "FAIL"
        failures.append({"chapter": ch, "errors": errs})
    rows.append({
        "chapter": ch,
        "path": str(path.relative_to(ROOT)),
        "body_chars": body_chars,
        "paragraphs": len(paras),
        "short_paragraphs": len(short),
        "dialogue_only_paragraphs": len(dialogue_only),
        "max_all_short_paragraph_run": max_short_run,
        "max_dialogue_only_short_run": max_dialogue_run,
        "status": status,
        "errors": errs,
    })

lengths = [r["body_chars"] for r in rows]
summary = {
    "audit_id": "LL-BJ-CH001-CH010-AUTO-AUDIT-001",
    "chapter_length_contract_ref": "LL-BJ-WATER-001",
    "count_method": "NON_WHITESPACE_BODY_CHARACTERS",
    "chapters_found": len(rows),
    "chapter_body_chars": {f"CH{r['chapter']:03d}": r["body_chars"] for r in rows},
    "below_hard_min_chapters": [r["chapter"] for r in rows if r["body_chars"] < hard_min],
    "normal_range_hit_rate": round(sum(normal_min <= n <= normal_max for n in lengths) / len(lengths), 4) if lengths else 0,
    "mean_body_chars": round(sum(lengths) / len(lengths), 1) if lengths else 0,
    "median_body_chars": sorted(lengths)[len(lengths)//2] if lengths else 0,
    "rows": rows,
    "automatic_gate": "PASS" if len(rows) == 10 and not failures else "FAIL_OR_REVIEW",
    "failures": failures,
    "semantic_qa_note": "Automatic structural gate does not replace CRITIC, continuity, professional plausibility, hook, or manual prose authenticity review."
}
(AUDITS / "AUTO_STRUCTURAL_AUDIT_CH001_CH010.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(summary, ensure_ascii=False))
