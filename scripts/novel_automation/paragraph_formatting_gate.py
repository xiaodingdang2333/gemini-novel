#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Paragraph Formatting and Reading Rhythm Gate."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


def check_paragraph_formatting(text: str, *, chapter_num: int = 1) -> dict[str, Any]:
    lines = text.splitlines()
    # Strip frontmatter or markdown heading
    body_lines: list[str] = []
    found_heading = False
    for line in lines:
        if not found_heading and line.lstrip().startswith("#"):
            found_heading = True
            continue
        if found_heading:
            body_lines.append(line)

    if not body_lines:
        return {
            "result": "FAIL",
            "blocking_reasons": ["EMPTY_CHAPTER_BODY"],
            "metrics": {},
        }

    # 1. Check double newline separation
    # Count transitions from non-empty to non-empty without a blank line
    non_blank_runs = 0
    single_newline_glues = 0
    prev_was_non_blank = False

    for line in body_lines:
        stripped = line.strip()
        if stripped:
            if prev_was_non_blank:
                single_newline_glues += 1
            prev_was_non_blank = True
        else:
            prev_was_non_blank = False

    total_non_blank_lines = sum(1 for line in body_lines if line.strip())
    glue_ratio = single_newline_glues / max(1, total_non_blank_lines)

    # 2. Extract actual paragraphs (split by blank lines)
    raw_paragraphs = [
        re.sub(r"\s+", " ", p.strip())
        for p in re.split(r"\n\s*\n", "\n".join(body_lines))
        if p.strip()
    ]

    paragraph_lengths = [len(p) for p in raw_paragraphs]
    total_paragraphs = len(paragraph_lengths)
    total_chars = sum(paragraph_lengths)
    avg_length = total_chars / max(1, total_paragraphs)
    max_length = max(paragraph_lengths) if paragraph_lengths else 0

    blocking_reasons: list[str] = []
    warnings: list[str] = []

    # Rule 1: NO_DOUBLE_NEWLINE_SEPARATION
    # If more than 15% of non-blank lines are glued together without blank lines
    if glue_ratio > 0.15:
        blocking_reasons.append(
            f"NO_DOUBLE_NEWLINE_SEPARATION:glue_ratio={glue_ratio:.2f}>0.15"
        )

    # Rule 2: OVERSIZED_PARAGRAPH_BLOCK
    # Max paragraph length <= 180 characters
    oversized = [p for p in raw_paragraphs if len(p) > 180]
    if oversized:
        blocking_reasons.append(
            f"OVERSIZED_PARAGRAPH_BLOCK:max={max_length}>180:count={len(oversized)}"
        )

    # Rule 3: AVERAGE_PARAGRAPH_LENGTH
    # Average paragraph length <= 90 characters
    if avg_length > 90.0:
        blocking_reasons.append(
            f"AVERAGE_PARAGRAPH_TOO_LONG:avg={avg_length:.1f}>90"
        )
    elif avg_length < 15.0:
        warnings.append(
            f"AVERAGE_PARAGRAPH_TOO_SHORT:avg={avg_length:.1f}<15"
        )

    return {
        "result": "FAIL" if blocking_reasons else "PASS",
        "blocking_reasons": blocking_reasons,
        "warnings": warnings,
        "metrics": {
            "total_paragraphs": total_paragraphs,
            "total_chars": total_chars,
            "avg_paragraph_length": round(avg_length, 1),
            "max_paragraph_length": max_length,
            "single_newline_glue_ratio": round(glue_ratio, 3),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check paragraph formatting for novel chapter.")
    parser.add_argument("file", help="Path to chapter markdown file")
    args = parser.parse_args()

    path = Path(args.file)
    if not path.is_file():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 1

    text = path.read_text(encoding="utf-8-sig")
    res = check_paragraph_formatting(text)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
