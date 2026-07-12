#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate exact effective-ruleset closure from a candidate manifest."""
from __future__ import annotations

import argparse

from common import git_blob_sha, read_json, repo_root_from_script, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output-json", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = repo_root_from_script(__file__)
    manifest_path = root / args.manifest
    manifest = read_json(manifest_path)
    resolved = []
    missing = []
    stale = []

    for entry in manifest.get("required_rule_files", []):
        path = root / entry["path"]
        expected = entry.get("git_blob_sha")
        if not path.exists():
            missing.append(entry["path"])
            continue
        actual = git_blob_sha(path, root)
        resolved.append({"path": entry["path"], "expected_blob_sha": expected, "actual_blob_sha": actual})
        if expected and actual != expected:
            stale.append({"path": entry["path"], "expected_blob_sha": expected, "actual_blob_sha": actual})

    result = "PASS" if not missing and not stale and len(resolved) == manifest.get("required_rule_file_count") else "FAIL"
    payload = {
        "gate": "EFFECTIVE_RULESET_CLOSURE_PREFLIGHT_CANDIDATE_V1",
        "ruleset_id": manifest.get("ruleset_id"),
        "manifest_ref": args.manifest,
        "manifest_blob_sha": git_blob_sha(manifest_path, root),
        "expected_rule_file_count": manifest.get("required_rule_file_count"),
        "resolved_rule_file_count": len(resolved),
        "resolved_rule_files": resolved,
        "missing_rule_files": missing,
        "stale_rule_files": stale,
        "ruleset_load_result": result,
        "production_gate": "OPEN_FOR_NEXT_PREFLIGHT" if result == "PASS" else "BLOCKED",
    }
    write_json(root / args.output_json, payload)
    if result != "PASS":
        raise SystemExit(f"Effective ruleset closure failed: missing={missing}, stale={stale}")


if __name__ == "__main__":
    main()
