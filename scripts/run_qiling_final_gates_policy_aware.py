from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TITLE = "七零听声鉴宝：她靠收破烂掀翻全厂"
POLICY = json.loads((ROOT / "novels" / TITLE / "工程元数据" / "CHAPTER_LENGTH_POLICY.json").read_text(encoding="utf-8"))
minimum = int(POLICY["hard_min_cjk_chars"])
source_path = ROOT / "scripts" / "finalize_qiling_gates.py"
source = source_path.read_text(encoding="utf-8")

replacements = {
    'NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()': 'NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()\nMIN_CJK = ' + str(minimum),
    '    n = int(m.group(1) or m.group(2))\n    if n in chapter_map:': '    n = int(m.group(1) or m.group(2))\n    if not 1 <= n <= 42:\n        continue\n    if n in chapter_map:',
    '"hard_length_pass": 2000 <= chars <= 3800,': '"hard_length_pass": MIN_CJK <= chars <= 3800,',
    '"target_band": "PASS" if 2200 <= chars <= 3000 else "OUTSIDE_TARGET_BUT_WITHIN_HARD_LIMIT" if 2000 <= chars <= 3800 else "FAIL",': '"target_band": "PASS" if 2200 <= chars <= 3000 else "OUTSIDE_TARGET_BUT_WITHIN_HARD_LIMIT" if MIN_CJK <= chars <= 3800 else "FAIL",',
    '"hard_rule": "CJK_BODY_CHAR_COUNT_2000_TO_3800; TARGET_2200_TO_3000",': '"hard_rule": f"CJK_BODY_CHAR_COUNT_{MIN_CJK}_TO_3800; TARGET_2200_TO_3000",',
}
for old, new in replacements.items():
    if old not in source:
        raise SystemExit(f"finalizer patch anchor missing: {old[:80]}")
    source = source.replace(old, new, 1)

exec(compile(source, str(source_path), "exec"), {"__name__": "__main__", "__file__": str(source_path)})
