#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run the canonical source-contamination gate for a project or formal range."""
from __future__ import annotations

import argparse

from common import repo_root_from_script, write_json
from source_contamination import baseline_context, load_source_contamination_layout, validate_range


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--mode", required=True, choices=("baseline", "range"))
    parser.add_argument("--from-chapter", type=int)
    parser.add_argument("--to-chapter", type=int)
    parser.add_argument("--output-json", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = repo_root_from_script(__file__)
    project = root / args.project_dir
    if args.mode == "baseline":
        payload = baseline_context(project, root, load_source_contamination_layout(project))
        payload["gate"] = "SOURCE_CONTAMINATION_BASELINE_VALIDATOR_V1"
    else:
        if not isinstance(args.from_chapter, int) or not isinstance(args.to_chapter, int) or args.from_chapter < 1 or args.to_chapter < args.from_chapter:
            raise SystemExit("range mode requires a valid --from-chapter and --to-chapter")
        payload = validate_range(project, root, args.from_chapter, args.to_chapter)
    write_json(root / args.output_json, payload)
    if payload.get("result") != "PASS":
        raise SystemExit("Source-contamination gate blocked: " + "; ".join(payload.get("blockers", payload.get("blocking_reasons", []))))


if __name__ == "__main__":
    main()
