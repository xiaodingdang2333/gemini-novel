#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generic chapter-length and P0 numeric metrics gate candidate."""
from __future__ import annotations

import argparse
from typing import Any

from common import blob_set_id, load_project_layout, measure_chapter, repo_root_from_script, resolve_chapter_file, write_json

MODES = {"ABSOLUTE_ONLY_BOOTSTRAP", "PROJECT_REFERENCE_BAND"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--from-chapter", type=int, required=True)
    parser.add_argument("--to-chapter", type=int, required=True)
    parser.add_argument("--p0-mode", choices=sorted(MODES), required=True)
    parser.add_argument("--reference-from", type=int)
    parser.add_argument("--reference-to", type=int)
    parser.add_argument("--output-json", required=True)
    return parser.parse_args()


def evaluate_absolute(row: dict[str, Any]) -> dict[str, Any]:
    hard = []
    if row["dialogue_character_ratio"] > 0.45:
        hard.append("DIALOGUE_PAGE_DOMINANCE:dialogue_character_ratio>0.45")
    if row["dialogue_only_paragraph_ratio"] > 0.55:
        hard.append("CHAT_LOG_PAGE_TEXTURE:dialogue_only_paragraph_ratio>0.55")
    if row["max_dialogue_only_run"] >= 10:
        hard.append("SERIAL_DIALOGUE_ABSOLUTE_FAIL:max_dialogue_only_run>=10")
    if row["short_paragraph_le20_ratio"] > 0.90 and row["single_sentence_paragraph_ratio"] > 0.60:
        hard.append("SAWTOOTH_SHORT_PARAGRAPH_PAGE:short20>0.90_and_one_sentence>0.60")
    if row["max_short_paragraph_le40_run"] >= 24:
        hard.append("SAWTOOTH_SHORT_PARAGRAPH_PAGE:max_short40_run>=24")
    if row["max_sawtooth_run"] >= 20:
        hard.append("SAWTOOTH_SHORT_PARAGRAPH_PAGE:max_sawtooth_run>=20")
    return {"absolute_failures": hard}


def reference_hits(row: dict[str, Any], refs: list[dict[str, Any]]) -> list[str]:
    if not refs:
        return []
    hits = []
    if row["dialogue_character_ratio"] > max(r["dialogue_character_ratio"] for r in refs) + 0.08:
        hits.append("REFERENCE_DRIFT:dialogue_character_ratio")
    if row["dialogue_only_paragraph_ratio"] > max(r["dialogue_only_paragraph_ratio"] for r in refs) + 0.10:
        hits.append("REFERENCE_DRIFT:dialogue_only_paragraph_ratio")
    if row["short_paragraph_le20_ratio"] > max(r["short_paragraph_le20_ratio"] for r in refs) + 0.12:
        hits.append("REFERENCE_DRIFT:short20_ratio")
    if row["max_dialogue_only_run"] > max(r["max_dialogue_only_run"] for r in refs) + 2:
        hits.append("REFERENCE_DRIFT:max_dialogue_only_run")
    if row["max_sawtooth_run"] > max(r["max_sawtooth_run"] for r in refs) + 4:
        hits.append("REFERENCE_DRIFT:max_sawtooth_run")
    return hits


def main() -> None:
    args = parse_args()
    root = repo_root_from_script(__file__)
    project = root / args.project_dir
    layout = load_project_layout(project)

    refs: list[dict[str, Any]] = []
    if args.p0_mode == "PROJECT_REFERENCE_BAND":
        if args.reference_from is None or args.reference_to is None:
            raise SystemExit("PROJECT_REFERENCE_BAND requires --reference-from and --reference-to")
        for n in range(args.reference_from, args.reference_to + 1):
            row = measure_chapter(resolve_chapter_file(project, layout, n), root, layout)
            row["chapter"] = f"CH{n:03d}"
            refs.append(row)

    rows = []
    for n in range(args.from_chapter, args.to_chapter + 1):
        row = measure_chapter(resolve_chapter_file(project, layout, n), root, layout)
        row["chapter"] = f"CH{n:03d}"
        row.update(evaluate_absolute(row))
        row["reference_band_review_hits"] = reference_hits(row, refs)
        row["semantic_review_required"] = True
        row["numeric_p0_result"] = "FAIL" if row["absolute_failures"] else (
            "MANDATORY_BODY_REVIEW" if row["reference_band_review_hits"] else "PASS_NUMERIC"
        )
        rows.append(row)

    absolute = [row["chapter"] for row in rows if row["absolute_failures"]]
    mandatory_review = [row["chapter"] for row in rows if row["reference_band_review_hits"]]
    payload = {
        "gate": "GENERIC_CHAPTER_METRICS_GATE_CANDIDATE_V1",
        "input_scope": {
            "project_dir": args.project_dir,
            "from_chapter": args.from_chapter,
            "to_chapter": args.to_chapter,
            "p0_mode": args.p0_mode,
            "reference_from": args.reference_from,
            "reference_to": args.reference_to
        },
        "check_method": "layout-driven current git blobs; shared title/body extraction; NON_WHITESPACE_BODY_CHARACTERS; spoken dialogue separated from 【interface messages】; short/sawtooth metrics include interface blocks",
        "blob_set_id": blob_set_id(rows),
        "reference_metrics": refs,
        "chapters": rows,
        "core_metrics": {
            "absolute_failures": absolute,
            "mandatory_body_review_chapters": mandatory_review,
            "semantic_review_required_chapters": [row["chapter"] for row in rows]
        },
        "p0_numeric_manifest_result": "FAIL" if absolute else (
            "MANDATORY_BODY_REVIEW" if mandatory_review else "PASS_NUMERIC_ONLY"
        ),
        "semantic_pass_claimed": False,
        "post_fix_recalculation": "REQUIRED" if absolute or mandatory_review else "REQUIRED_AFTER_ANY_BODY_EDIT"
    }
    write_json(root / args.output_json, payload)
    if absolute:
        raise SystemExit(f"P0 numeric hard gate failed: {absolute}")
    if mandatory_review:
        raise SystemExit(f"Reference-band body review required: {mandatory_review}")


if __name__ == "__main__":
    main()
