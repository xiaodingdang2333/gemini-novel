#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Exact LTL CH011-CH040 current-blob recount.

Read-only for formal prose. Calculates NON_WHITESPACE_BODY_CHARACTERS after
removing the first markdown title line. Emits auditable JSON/Markdown evidence.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "novels" / "离婚当天我接手了他的烂尾楼"
FORMAL = BOOK / "formal"
AUDITS = BOOK / "audits"
OUT_JSON = AUDITS / "CH011_CH040_EXACT_LENGTH_RECOUNT_CURRENT_BLOBS_20260709.json"
OUT_MD = AUDITS / "CH011_CH040_EXACT_LENGTH_RECOUNT_CURRENT_BLOBS_20260709.md"


def body_from_text(text: str) -> str:
    lines = text.splitlines()
    if lines and lines[0].lstrip().startswith("# "):
        return "\n".join(lines[1:])
    return text


def count_non_whitespace_body(text: str) -> int:
    return len(re.sub(r"\s+", "", body_from_text(text)))


def git_blob_sha(path: Path) -> str:
    try:
        return subprocess.check_output(
            ["git", "hash-object", str(path.relative_to(ROOT))],
            cwd=ROOT,
            text=True,
        ).strip()
    except Exception:
        # Deterministic fallback clearly labeled as content SHA-1, though Actions has git.
        header = f"blob {path.stat().st_size}\0".encode("utf-8")
        data = path.read_bytes()
        return hashlib.sha1(header + data).hexdigest()


def classify(n: int) -> str:
    if n < 3000:
        return "FAIL_BELOW_HARD_MIN"
    if n < 3500:
        return "PASS_HARD_MIN_BELOW_NORMAL_TARGET"
    if n <= 4500:
        return "PASS_NORMAL_TARGET"
    return "PASS_ABOVE_NORMAL_TARGET"


def main() -> None:
    AUDITS.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in range(11, 41):
        matches = sorted(FORMAL.glob(f"CH{n:03d}_*.md"))
        if len(matches) != 1:
            raise SystemExit(f"Expected exactly one CH{n:03d} file, got {[p.name for p in matches]}")
        path = matches[0]
        text = path.read_text(encoding="utf-8")
        chars = count_non_whitespace_body(text)
        rows.append({
            "chapter": f"CH{n:03d}",
            "path": str(path.relative_to(ROOT)),
            "blob_sha": git_blob_sha(path),
            "body_chars": chars,
            "length_gate": classify(chars),
        })

    below_hard_min = [r["chapter"] for r in rows if r["body_chars"] < 3000]
    below_normal_target = [r["chapter"] for r in rows if r["body_chars"] < 3500]
    payload = {
        "result": "PASS" if not below_hard_min else "FAIL",
        "scope": "CH011-CH040",
        "workflow": "v2.2-LTS",
        "audit_date": "2026-07-09",
        "input_scope": "latest checked-out main formal CH011-CH040 at workflow execution",
        "check_method": "remove first markdown title line; remove all whitespace with regex \\s+; len(remaining Unicode text)",
        "count_method": "NON_WHITESPACE_BODY_CHARACTERS",
        "contract": {"hard_min": 3000, "normal_target_min": 3500, "normal_target_max": 4500},
        "chapters": rows,
        "chapter_count": len(rows),
        "total_body_chars": sum(r["body_chars"] for r in rows),
        "below_hard_min": below_hard_min,
        "below_normal_target": below_normal_target,
        "hit_locations": [r["path"] for r in rows if r["body_chars"] < 3000],
        "post_fix_recalculation": "NOT_REQUIRED" if not below_hard_min else "REQUIRED_AFTER_FAILED_CHAPTER_REMEDIATION",
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    md = [
        "# CH011—CH040 EXACT LENGTH RECOUNT CURRENT BLOBS",
        "",
        f"result: {payload['result']}",
        "scope: CH011-CH040",
        "workflow: v2.2-LTS",
        "count_method: NON_WHITESPACE_BODY_CHARACTERS",
        "check_method: remove first markdown title line; remove all whitespace with regex `\\s+`; count remaining Unicode characters",
        "hard_min: 3000",
        "normal_target: 3500—4500",
        "",
        "| CH | body_chars | length_gate | blob_sha | path |",
        "|---|---:|---|---|---|",
    ]
    for r in rows:
        md.append(f"| {r['chapter']} | {r['body_chars']} | {r['length_gate']} | `{r['blob_sha']}` | `{r['path']}` |")
    md += [
        "",
        "## Core metrics",
        "",
        f"chapter_count: {payload['chapter_count']}",
        f"total_body_chars: {payload['total_body_chars']}",
        f"below_hard_min: {below_hard_min}",
        f"below_normal_target: {below_normal_target}",
        f"hit_locations: {payload['hit_locations']}",
        f"post_fix_recalculation: {payload['post_fix_recalculation']}",
        "",
        "## Evidence rule",
        "",
        "This recount is calculable-gate evidence only. It does not replace the already completed P0, CRITIC, Strong QA non-length categories or 10-chapter audits.",
    ]
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")

    if below_hard_min:
        raise SystemExit(f"Length gate failed: {below_hard_min}")


if __name__ == "__main__":
    main()
