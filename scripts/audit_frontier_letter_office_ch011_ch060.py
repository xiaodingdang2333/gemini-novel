#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "novels" / "退婚后，我在边城开了封信局"
FORMAL = BOOK / "正文"
OUT = BOOK / "audits" / "AUTO_EXACT_LENGTH_AUDIT_CH011_CH060.json"
MIN_CHARS = 2800
MAX_CHARS = 3300
HARD_MIN = 2500


def chapter_id(path: Path) -> str | None:
    match = re.match(r"(CH\d{3})_", path.name)
    return match.group(1) if match else None


def body_text(raw: str) -> str:
    lines = raw.splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        lines = lines[1:]
    return "\n".join(lines)


def measure(raw: str) -> int:
    return len(re.sub(r"\s+", "", body_text(raw)))


def sha256(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


records = []
for number in range(11, 61):
    cid = f"CH{number:03d}"
    matches = sorted(FORMAL.glob(f"{cid}_*.md"))
    if len(matches) != 1:
        records.append({
            "chapter_id": cid,
            "status": "MISSING" if not matches else "DUPLICATE",
            "paths": [str(p.relative_to(BOOK)) for p in matches],
            "count": None,
            "length_gate": "FAIL",
        })
        continue
    path = matches[0]
    raw = path.read_text(encoding="utf-8")
    count = measure(raw)
    records.append({
        "chapter_id": cid,
        "status": "PRESENT",
        "path": str(path.relative_to(BOOK)),
        "count": count,
        "hard_min_pass": count >= HARD_MIN,
        "target_band_pass": MIN_CHARS <= count <= MAX_CHARS,
        "length_gate": "PASS" if MIN_CHARS <= count <= MAX_CHARS else "FAIL",
        "sha256": sha256(raw),
    })

present = [r for r in records if r["status"] == "PRESENT"]
passed = [r for r in present if r["length_gate"] == "PASS"]
failed = [r for r in records if r["length_gate"] != "PASS"]

payload = {
    "schema_version": "1.0",
    "audit_id": "FRONTIER_LETTER_OFFICE_EXACT_LENGTH_CH011_CH060",
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "measurement": "body_non_whitespace_characters_excluding_markdown_heading",
    "target_band": {"min": MIN_CHARS, "max": MAX_CHARS, "hard_min": HARD_MIN},
    "summary": {
        "range": "CH011_CH060",
        "expected": 50,
        "present": len(present),
        "target_band_pass": len(passed),
        "failed_or_missing": len(failed),
        "result": "PASS" if len(passed) == 50 else "FAIL_CLOSED",
    },
    "chapters": records,
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(payload["summary"], ensure_ascii=False))
