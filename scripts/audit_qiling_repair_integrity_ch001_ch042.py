from __future__ import annotations

import difflib
import hashlib
import json
import re
from pathlib import Path

TITLE = "七零听声鉴宝：她靠收破烂掀翻全厂"
ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels" / TITLE
BODY = PROJECT / "正文"
AUDITS = PROJECT / "audits"
POLICY = json.loads((PROJECT / "工程元数据" / "CHAPTER_LENGTH_POLICY.json").read_text(encoding="utf-8"))
MIN_CJK = int(POLICY["hard_min_cjk_chars"])

FORBIDDEN = [
    re.compile(r"第一次补查"),
    re.compile(r"第二次复盘"),
    re.compile(r"在《[^》]+》这一轮的第.{0,12}次复查中"),
    re.compile(r"回到[^，。！？\n]{1,20}(?:核对|复核)[^，。！？\n]{1,24}时"),
]


def cjk(text: str) -> str:
    return "".join(re.findall(r"[\u3400-\u9fff]", text))


def paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", "\n".join(text.splitlines()[1:])) if p.strip()]

chapters = []
all_paras = []
errors = []

for n in range(1, 43):
    matches = list(BODY.glob(f"CH{n:03d}_*.md"))
    if len(matches) != 1:
        errors.append({"code": "CHAPTER_FILE_COUNT", "chapter": n, "count": len(matches)})
        continue
    path = matches[0]
    text = path.read_text(encoding="utf-8")
    body_cjk = cjk("\n".join(text.splitlines()[1:]))
    ps = paragraphs(text)
    ending = ps[-1] if ps else ""
    hits = [p.pattern for p in FORBIDDEN if p.search(text)]
    ending_issues = []
    if not ending:
        ending_issues.append("EMPTY_ENDING")
    if len(cjk(ending)) < 8:
        ending_issues.append("ENDING_TOO_SHORT")
    if ending.startswith("#") or "```" in ending:
        ending_issues.append("ENDING_FORMAT_BREAK")
    if any(p.search(ending) for p in FORBIDDEN):
        ending_issues.append("ENDING_TEMPLATE_HIT")
    if len(body_cjk) < MIN_CJK:
        errors.append({"code": "UNDER_LENGTH", "chapter": n, "count": len(body_cjk), "required": MIN_CJK})
    if hits:
        errors.append({"code": "FORBIDDEN_TEMPLATE", "chapter": n, "hits": hits})
    if ending_issues:
        errors.append({"code": "ENDING_INTEGRITY", "chapter": n, "issues": ending_issues})
    chapters.append({
        "chapter": n,
        "path": path.relative_to(ROOT).as_posix(),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "cjk_char_count": len(body_cjk),
        "ending_issues": ending_issues,
        "template_hits": hits,
    })
    for i, para in enumerate(ps):
        pc = cjk(para)
        if len(pc) >= 80:
            all_paras.append((n, i, pc, para[:120]))

similar_pairs = []
for i, left in enumerate(all_paras):
    for right in all_paras[i + 1:]:
        if left[0] == right[0]:
            continue
        # Very high threshold: catches template reuse while avoiding normal shared vocabulary.
        ratio = difflib.SequenceMatcher(None, left[2], right[2], autojunk=False).ratio()
        if ratio >= 0.84:
            similar_pairs.append({
                "left_chapter": left[0], "left_paragraph": left[1],
                "right_chapter": right[0], "right_paragraph": right[1],
                "similarity": round(ratio, 4),
                "left_sample": left[3], "right_sample": right[3],
            })

if similar_pairs:
    errors.append({"code": "CROSS_CHAPTER_HIGH_SIMILARITY", "pair_count": len(similar_pairs)})

report = {
    "schema_version": "1.0",
    "audit_id": "QILING_REPAIR_INTEGRITY_CH001_CH042_20260717",
    "range": {"from": 1, "to": 42},
    "hard_min_cjk_chars": MIN_CJK,
    "chapters": chapters,
    "cross_chapter_high_similarity_pairs": similar_pairs,
    "errors": errors,
    "result": "PASS" if not errors else "FAIL",
}
AUDITS.mkdir(parents=True, exist_ok=True)
out = AUDITS / "REPAIR_INTEGRITY_SEMANTIC_ENDING_CH001_CH042_20260717.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"result": report["result"], "errors": errors, "similar_pair_count": len(similar_pairs)}, ensure_ascii=False, indent=2))
if errors:
    raise SystemExit(2)
