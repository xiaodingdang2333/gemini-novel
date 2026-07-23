#!/usr/bin/env python3
"""Validate SAMPLE_SELECTION_REQUEST candidate pools with a fail-closed 5N rule."""
from __future__ import annotations
import argparse, hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path

PROTOCOL = "SAMPLE_SELECTION_5N_MACHINE_GATE"
REQUIRED_RULES = {PROTOCOL, "SAMPLE_SELECTION_REQUEST", "PROTOCOL_INDEX", "EFFECTIVE_RULESET"}


def norm(v):
    return " ".join(str(v or "").strip().casefold().split())


def validate(data, path, digest):
    errors, results, global_keys, global_owner = [], [], set(), {}
    def fail(code, **detail): errors.append({"code": code, **detail})
    if data.get("protocol_id") != PROTOCOL: fail("PROTOCOL_ID_MISMATCH")
    if data.get("candidate_multiplier") != 5: fail("CANDIDATE_MULTIPLIER_INVALID")
    load = data.get("ruleset_load_receipt")
    if not isinstance(load, dict) or load.get("status") != "PASS":
        fail("RULESET_LOAD_RECEIPT_INVALID")
    else:
        missing = sorted(REQUIRED_RULES - set(load.get("loaded_rules") or []))
        if missing: fail("REQUIRED_RULES_NOT_LOADED", missing=missing)
        files = load.get("ruleset_files") or []
        if not files: fail("RULESET_FILES_MISSING")
        for i, item in enumerate(files):
            sha = str((item or {}).get("sha256", ""))
            if not norm((item or {}).get("path")) or len(sha) != 64: fail("RULESET_FILE_EVIDENCE_INVALID", index=i)
    directions = data.get("directions")
    if not isinstance(directions, list) or not directions: fail("DIRECTIONS_MISSING"); directions = []
    expected_total = actual_total = required_total = 0
    seen_ids = set()
    for i, d in enumerate(directions):
        if not isinstance(d, dict): fail("DIRECTION_INVALID", index=i); continue
        did = str(d.get("direction_id") or f"INDEX_{i}")
        if did in seen_ids: fail("DIRECTION_ID_DUPLICATE", direction_id=did)
        seen_ids.add(did)
        if not norm(d.get("direction_name")): fail("DIRECTION_NAME_MISSING", direction_id=did)
        n = d.get("required_samples")
        if not isinstance(n, int) or isinstance(n, bool) or n < 0: fail("REQUIRED_SAMPLES_INVALID", direction_id=did); n = 0
        expected = n * 5
        if d.get("required_candidate_count") != expected: fail("DIRECTION_EXPECTED_COUNT_MISMATCH", direction_id=did, expected=expected)
        candidates = d.get("candidates")
        if not isinstance(candidates, list): fail("CANDIDATES_INVALID", direction_id=did); candidates = []
        keys = set()
        for j, c in enumerate(candidates):
            if not isinstance(c, dict): fail("CANDIDATE_INVALID", direction_id=did, index=j); continue
            title, author = norm(c.get("title")), norm(c.get("author"))
            if not title: fail("CANDIDATE_TITLE_MISSING", direction_id=did, index=j)
            if not author: fail("CANDIDATE_AUTHOR_MISSING", direction_id=did, index=j)
            if not norm(c.get("selection_reason")): fail("SELECTION_REASON_MISSING", direction_id=did, index=j)
            if c.get("dedup_status") not in {"CHECKED", "PASS"}: fail("DEDUP_STATUS_INVALID", direction_id=did, index=j)
            if title and author:
                key = (title, author)
                if key in keys: fail("DIRECTION_CANDIDATE_DUPLICATE", direction_id=did, title=title, author=author)
                elif key in global_owner and global_owner[key] != did:
                    fail("CROSS_DIRECTION_CANDIDATE_DUPLICATE", direction_id=did, first_direction_id=global_owner[key], title=title, author=author)
                keys.add(key); global_keys.add(key); global_owner.setdefault(key, did)
        actual = len(keys)
        if actual < expected: fail("SAMPLE_SELECTION_CANDIDATE_POOL_INSUFFICIENT", direction_id=did, expected=expected, actual=actual)
        results.append({"direction_id":did,"required_samples":n,"expected_candidates":expected,"actual_candidates":len(candidates),"actual_unique_candidates":actual,"status":"PASS" if actual >= expected else "FAIL"})
        required_total += n; expected_total += expected; actual_total += actual
    if data.get("declared_total_required_samples") != required_total: fail("TOTAL_REQUIRED_SAMPLES_MISMATCH", expected=required_total)
    if data.get("declared_total_required_candidates") != expected_total: fail("TOTAL_REQUIRED_CANDIDATES_MISMATCH", expected=expected_total)
    if len(global_keys) < expected_total: fail("GLOBAL_UNIQUE_CANDIDATE_POOL_INSUFFICIENT", expected=expected_total, actual=len(global_keys))
    return {"status":"PASS" if not errors else "FAIL","protocol_id":PROTOCOL,"input_path":path,"input_sha256":digest,"expected_total_candidates":expected_total,"actual_total_candidates":actual_total,"actual_global_unique_candidates":len(global_keys),"direction_results":results,"errors":errors,"validated_at":datetime.now(timezone.utc).isoformat()}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("input", type=Path); ap.add_argument("--receipt", type=Path, required=True); a = ap.parse_args()
    raw = a.input.read_bytes(); receipt = validate(json.loads(raw), str(a.input), hashlib.sha256(raw).hexdigest())
    a.receipt.parent.mkdir(parents=True, exist_ok=True); a.receipt.write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(receipt, ensure_ascii=False)); return 0 if receipt["status"] == "PASS" else 1

if __name__ == "__main__": sys.exit(main())
