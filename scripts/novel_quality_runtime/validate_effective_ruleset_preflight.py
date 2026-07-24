#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from workflow_common import git_blob_sha_file, read_json, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output-json", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = Path(__file__).resolve().parents[2]
    manifest_path = root / args.manifest
    manifest = read_json(manifest_path)
    required = manifest.get("required_rule_files") or []
    resolved = []
    missing = []
    stale = []

    for entry in required:
        path = root / str(entry.get("path") or "")
        expected = entry.get("git_blob_sha")
        if not path.is_file():
            missing.append(entry.get("path"))
            continue
        actual = git_blob_sha_file(path)
        resolved.append({"path": entry.get("path"), "expected_blob_sha": expected, "actual_blob_sha": actual})
        if not expected or actual != expected:
            stale.append({"path": entry.get("path"), "expected_blob_sha": expected, "actual_blob_sha": actual})

    expected_count = manifest.get("required_rule_file_count")
    result = "PASS" if required and not missing and not stale and len(resolved) == expected_count == len(required) else "FAIL"
    payload = {
        "gate": "EFFECTIVE_RULESET_CLOSURE_PREFLIGHT",
        "workflow_version": manifest.get("workflow_version"),
        "ruleset_id": manifest.get("ruleset_id"),
        "manifest_ref": args.manifest,
        "manifest_blob_sha": git_blob_sha_file(manifest_path),
        "expected_rule_file_count": expected_count,
        "resolved_rule_file_count": len(resolved),
        "resolved_rule_files": resolved,
        "missing_rule_files": missing,
        "stale_rule_files": stale,
        "ruleset_load_result": result,
        "production_gate": "OPEN_FOR_NEXT_PREFLIGHT" if result == "PASS" else "BLOCKED",
    }
    output = Path(args.output_json)
    if not output.is_absolute():
        output = root / output
    write_json(output, payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if result != "PASS":
        raise SystemExit(f"Effective ruleset closure failed: missing={missing}, stale={stale}")


if __name__ == "__main__":
    main()
