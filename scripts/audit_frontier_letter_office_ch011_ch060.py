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
EXCEPTION_REGISTRY = BOOK / "audits" / "QUALITY_PRIORITY_LENGTH_EXCEPTIONS_CH011_CH060.json"
TARGET_MIN = 2800
TARGET_MAX = 3300
SEVERE_SHORT_THRESHOLD = 2000


def body_text(raw: str) -> str:
    lines = raw.splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        lines = lines[1:]
    return "\n".join(lines)


def measure(raw: str) -> int:
    return len(re.sub(r"\s+", "", body_text(raw)))


def content_sha256(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def git_blob_sha(raw: str) -> str:
    data = raw.encode("utf-8")
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def load_exceptions() -> dict[str, dict]:
    if not EXCEPTION_REGISTRY.exists():
        return {}
    payload = json.loads(EXCEPTION_REGISTRY.read_text(encoding="utf-8"))
    return {
        item["chapter_id"]: item
        for item in payload.get("exceptions", [])
        if item.get("decision") == "QUALITY_PRIORITY_LENGTH_EXCEPTION"
    }


exceptions = load_exceptions()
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
            "length_gate": "FAIL_MISSING_OR_DUPLICATE",
        })
        continue

    path = matches[0]
    raw = path.read_text(encoding="utf-8")
    count = measure(raw)
    blob_sha = git_blob_sha(raw)
    exception = exceptions.get(cid)
    exception_valid = bool(
        exception
        and exception.get("formal_path") == str(path.relative_to(BOOK))
        and exception.get("git_blob_sha") == blob_sha
        and exception.get("measured_body_chars") == count
        and exception.get("semantic_quality_review") == "PASS"
        and exception.get("padding_risk_review") == "EXPANSION_WOULD_LOWER_QUALITY"
    )

    if TARGET_MIN <= count <= TARGET_MAX:
        gate = "PASS_TARGET_BAND"
    elif count < SEVERE_SHORT_THRESHOLD:
        gate = "FAIL_SEVERE_SHORT_REQUIRES_REMEDIATION"
    elif count < TARGET_MIN and exception_valid:
        gate = "PASS_QUALITY_PRIORITY_LENGTH_EXCEPTION"
    elif count < TARGET_MIN:
        gate = "REVIEW_REQUIRED_QUALITY_PRIORITY_ZONE"
    else:
        gate = "REVIEW_REQUIRED_OVER_TARGET_MAX"

    records.append({
        "chapter_id": cid,
        "status": "PRESENT",
        "path": str(path.relative_to(BOOK)),
        "count": count,
        "severe_short": count < SEVERE_SHORT_THRESHOLD,
        "target_band_pass": TARGET_MIN <= count <= TARGET_MAX,
        "quality_priority_exception_valid": exception_valid,
        "length_gate": gate,
        "git_blob_sha": blob_sha,
        "sha256": content_sha256(raw),
    })

present = [r for r in records if r["status"] == "PRESENT"]
accepted = [r for r in present if r["length_gate"].startswith("PASS_")]
severe_short = [r for r in present if r["length_gate"] == "FAIL_SEVERE_SHORT_REQUIRES_REMEDIATION"]
review_required = [r for r in present if r["length_gate"].startswith("REVIEW_REQUIRED_")]
missing_or_duplicate = [r for r in records if r["length_gate"] == "FAIL_MISSING_OR_DUPLICATE"]

payload = {
    "schema_version": "2.0",
    "audit_id": "FRONTIER_LETTER_OFFICE_LENGTH_QUALITY_PRIORITY_CH011_CH060",
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "policy_ref": "workflow/creative-craft/CHAPTER_LENGTH_QUALITY_PRIORITY_POLICY.md",
    "measurement": "body_non_whitespace_characters_excluding_markdown_heading",
    "thresholds": {
        "severe_short_below": SEVERE_SHORT_THRESHOLD,
        "target_min": TARGET_MIN,
        "target_max": TARGET_MAX,
    },
    "summary": {
        "range": "CH011_CH060",
        "expected": 50,
        "present": len(present),
        "accepted": len(accepted),
        "target_band_pass": sum(r["length_gate"] == "PASS_TARGET_BAND" for r in present),
        "quality_priority_exception_pass": sum(
            r["length_gate"] == "PASS_QUALITY_PRIORITY_LENGTH_EXCEPTION" for r in present
        ),
        "severe_short_requires_remediation": len(severe_short),
        "semantic_review_required": len(review_required),
        "missing_or_duplicate": len(missing_or_duplicate),
        "result": "PASS" if len(accepted) == 50 else "FAIL_CLOSED_PENDING_REMEDIATION_OR_REVIEW",
    },
    "chapters": records,
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(payload["summary"], ensure_ascii=False))
