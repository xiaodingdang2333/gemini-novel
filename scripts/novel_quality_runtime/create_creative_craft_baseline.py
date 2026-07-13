#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Create a read-only Creative Craft diagnostic baseline for a project range."""
from __future__ import annotations

import argparse

from common import load_project_layout, repo_root_from_script, write_json
from creative_craft import profile_context, scan_degradation


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--from-chapter", type=int, required=True)
    parser.add_argument("--to-chapter", type=int, required=True)
    parser.add_argument("--output-json", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.from_chapter < 1 or args.to_chapter < args.from_chapter:
        raise SystemExit("Invalid chapter range")
    root = repo_root_from_script(__file__)
    project = root / args.project_dir
    layout = load_project_layout(project)
    context = profile_context(project, root, layout)
    if context["result"] != "PASS":
        raise SystemExit("Creative Craft profile is required before baseline generation")
    rows = [scan_degradation(project, root, layout, chapter) for chapter in range(args.from_chapter, args.to_chapter + 1)]
    payload = {
        "gate": "CREATIVE_CRAFT_BASELINE_V1",
        "mode": "DIAGNOSTIC_ONLY",
        "project": project.name,
        "scope": {"from_chapter": args.from_chapter, "to_chapter": args.to_chapter},
        "profile_id": context["profile"]["profile_id"],
        "profile_blob_sha": context["profile_blob_sha"],
        "rows": rows,
        "summary": {
            "hard_failure_chapters": [row["chapter"] for row in rows if row["hard_failures"]],
            "high_risk_chapters": [row["chapter"] for row in rows if row["high_risks"]],
            "medium_low_review_chapters": [row["chapter"] for row in rows if row["medium_low_risks"]],
        },
        "result": "NOT_RATED",
        "claim_limit": "This report is a deterministic baseline only. It does not certify historical prose and cannot prove that the profile improves future literary quality.",
    }
    write_json(root / args.output_json, payload)


if __name__ == "__main__":
    main()
