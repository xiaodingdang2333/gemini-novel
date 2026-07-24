#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

PROTOCOL = "SAMPLE_SELECTION_5N_MACHINE_GATE"
REQUIRED_RULES = {PROTOCOL, "RESEARCH_RISK_POLICY", "EFFECTIVE_RULESET"}
ROOT = Path(__file__).resolve().parents[2]


def norm(value):
    return " ".join(str(value or "").strip().casefold().split())


def current_context():
    version = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8-sig"))
    ruleset_path = ROOT / version["effective_ruleset_manifest"]
    raw = ruleset_path.read_bytes()
    ruleset = json.loads(raw)
    return version["canonical_workflow_version"], ruleset["ruleset_id"], hashlib.sha256(raw).hexdigest(), version["effective_ruleset_manifest"]


def validate(data, path, digest, context=None):
    workflow_version, ruleset_id, manifest_sha, manifest_ref = context or current_context()
    errors, results, global_keys, global_owner = [], [], set(), {}

    def fail(code, **detail):
        errors.append({"code": code, **detail})

    if data.get("workflow_version") != workflow_version:
        fail("WORKFLOW_VERSION_MISMATCH", expected=workflow_version, actual=data.get("workflow_version"))
    if data.get("protocol_id") != PROTOCOL:
        fail("PROTOCOL_ID_MISMATCH")
    if data.get("candidate_multiplier") != 5:
        fail("CANDIDATE_MULTIPLIER_INVALID")
    load = data.get("ruleset_load_receipt")
    if not isinstance(load, dict) or load.get("status") != "PASS":
        fail("RULESET_LOAD_RECEIPT_INVALID")
    else:
        if load.get("ruleset_id") != ruleset_id:
            fail("RULESET_ID_MISMATCH", expected=ruleset_id, actual=load.get("ruleset_id"))
        if load.get("ruleset_manifest_sha256") != manifest_sha:
            fail("RULESET_MANIFEST_SHA_MISMATCH", expected=manifest_sha, actual=load.get("ruleset_manifest_sha256"))
        missing = sorted(REQUIRED_RULES - set(load.get("loaded_rules") or []))
        if missing:
            fail("REQUIRED_RULES_NOT_LOADED", missing=missing)
        files = load.get("ruleset_files") or []
        file_map = {norm((item or {}).get("path")): str((item or {}).get("sha256", "")) for item in files}
        if norm(manifest_ref) not in file_map or file_map.get(norm(manifest_ref)) != manifest_sha:
            fail("RULESET_MANIFEST_FILE_EVIDENCE_INVALID")
        for index, item in enumerate(files):
            sha = str((item or {}).get("sha256", ""))
            if not norm((item or {}).get("path")) or len(sha) != 64:
                fail("RULESET_FILE_EVIDENCE_INVALID", index=index)

    directions = data.get("directions")
    if not isinstance(directions, list) or not directions:
        fail("DIRECTIONS_MISSING")
        directions = []
    expected_total = actual_total = required_total = 0
    seen_ids = set()
    for index, direction in enumerate(directions):
        if not isinstance(direction, dict):
            fail("DIRECTION_INVALID", index=index)
            continue
        direction_id = str(direction.get("direction_id") or f"INDEX_{index}")
        if direction_id in seen_ids:
            fail("DIRECTION_ID_DUPLICATE", direction_id=direction_id)
        seen_ids.add(direction_id)
        if not norm(direction.get("direction_name")):
            fail("DIRECTION_NAME_MISSING", direction_id=direction_id)
        required = direction.get("required_samples")
        if not isinstance(required, int) or isinstance(required, bool) or required < 1:
            fail("REQUIRED_SAMPLES_INVALID", direction_id=direction_id)
            required = 0
        expected = required * 5
        if direction.get("required_candidate_count") != expected:
            fail("DIRECTION_EXPECTED_COUNT_MISMATCH", direction_id=direction_id, expected=expected)
        candidates = direction.get("candidates")
        if not isinstance(candidates, list):
            fail("CANDIDATES_INVALID", direction_id=direction_id)
            candidates = []
        keys = set()
        for candidate_index, candidate in enumerate(candidates):
            if not isinstance(candidate, dict):
                fail("CANDIDATE_INVALID", direction_id=direction_id, index=candidate_index)
                continue
            title, author = norm(candidate.get("title")), norm(candidate.get("author"))
            if not title:
                fail("CANDIDATE_TITLE_MISSING", direction_id=direction_id, index=candidate_index)
            if not author:
                fail("CANDIDATE_AUTHOR_MISSING", direction_id=direction_id, index=candidate_index)
            if not norm(candidate.get("selection_reason")):
                fail("SELECTION_REASON_MISSING", direction_id=direction_id, index=candidate_index)
            if not norm(candidate.get("legal_access_basis")):
                fail("LEGAL_ACCESS_BASIS_MISSING", direction_id=direction_id, index=candidate_index)
            if candidate.get("dedup_status") not in {"CHECKED", "PASS"}:
                fail("DEDUP_STATUS_INVALID", direction_id=direction_id, index=candidate_index)
            if title and author:
                key = (title, author)
                if key in keys:
                    fail("DIRECTION_CANDIDATE_DUPLICATE", direction_id=direction_id, title=title, author=author)
                elif key in global_owner and global_owner[key] != direction_id:
                    fail("CROSS_DIRECTION_CANDIDATE_DUPLICATE", direction_id=direction_id, first_direction_id=global_owner[key], title=title, author=author)
                keys.add(key)
                global_keys.add(key)
                global_owner.setdefault(key, direction_id)
        actual = len(keys)
        if actual < expected:
            fail("SAMPLE_SELECTION_CANDIDATE_POOL_INSUFFICIENT", direction_id=direction_id, expected=expected, actual=actual)
        results.append({"direction_id": direction_id, "required_samples": required, "expected_candidates": expected, "actual_candidates": len(candidates), "actual_unique_candidates": actual, "status": "PASS" if actual >= expected else "FAIL"})
        required_total += required
        expected_total += expected
        actual_total += actual
    if data.get("declared_total_required_samples") != required_total:
        fail("TOTAL_REQUIRED_SAMPLES_MISMATCH", expected=required_total)
    if data.get("declared_total_required_candidates") != expected_total:
        fail("TOTAL_REQUIRED_CANDIDATES_MISMATCH", expected=expected_total)
    if len(global_keys) < expected_total:
        fail("GLOBAL_UNIQUE_CANDIDATE_POOL_INSUFFICIENT", expected=expected_total, actual=len(global_keys))
    return {
        "status": "PASS" if not errors else "FAIL",
        "protocol_id": PROTOCOL,
        "workflow_version": workflow_version,
        "ruleset_id": ruleset_id,
        "input_path": path,
        "input_sha256": digest,
        "expected_total_candidates": expected_total,
        "actual_total_candidates": actual_total,
        "actual_global_unique_candidates": len(global_keys),
        "direction_results": results,
        "errors": errors,
        "validated_at": datetime.now(timezone.utc).isoformat(),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    raw = args.input.read_bytes()
    receipt = validate(json.loads(raw), str(args.input), hashlib.sha256(raw).hexdigest())
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, ensure_ascii=False))
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
