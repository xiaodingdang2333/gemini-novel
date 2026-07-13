#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate Creative Craft Profile evidence for an exact formal chapter range."""
from __future__ import annotations

import argparse

from common import repo_root_from_script, write_json
from creative_craft import validate_range


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--from-chapter", type=int, required=True)
    parser.add_argument("--to-chapter", type=int, required=True)
    parser.add_argument("--output-json", required=True)
    parser.add_argument("--skip-scheduled-audit-check", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.from_chapter < 1 or args.to_chapter < args.from_chapter:
        raise SystemExit("Invalid chapter range")
    root = repo_root_from_script(__file__)
    payload = validate_range(
        root / args.project_dir,
        root,
        args.from_chapter,
        args.to_chapter,
        require_scheduled_audits=not args.skip_scheduled_audit_check,
    )
    write_json(root / args.output_json, payload)
    if payload["result"] != "PASS":
        raise SystemExit("Creative Craft validation blocked: " + "; ".join(payload["blocking_reasons"]))


if __name__ == "__main__":
    main()
