#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail-closed validator for a human-confirmed full-book plan and chapter contract."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalized(value: Any) -> str:
    return re.sub(r"\s+", "", str(value or "")).strip("。；;，, ")


def parse_chapters(path: Path) -> dict[int, dict[str, Any]]:
    rows: dict[int, dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = re.search(r"CH(\d{3})(?:｜(\d+)[—-](\d+)(?:字|个中文字符))?[^：:]*[：:]\s*(.+)$", line)
        if not match:
            fallback = re.search(r"CH(\d{3})[^：:]*[：:]\s*(.+)$", line)
            if fallback:
                rows[int(fallback.group(1))] = {"summary": fallback.group(2).strip(), "min": None, "max": None}
            continue
        rows[int(match.group(1))] = {
            "summary": match.group(4).strip(),
            "min": int(match.group(2)) if match.group(2) else None,
            "max": int(match.group(3)) if match.group(3) else None,
        }
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--output-json")
    parser.add_argument("--chapter-contract")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[2]
    project = root / args.project_dir
    lock_path = project / "工程元数据/MASTER_PLAN_LOCK.json"
    checks: list[dict[str, Any]] = []
    blockers: list[str] = []

    def add(code: str, ok: bool, evidence: Any = None) -> None:
        checks.append({"code": code, "result": "PASS" if ok else "FAIL", "evidence": evidence})
        if not ok:
            blockers.append(code)

    lock = read_json(lock_path) if lock_path.is_file() else {}
    project_json_path = project / "00_PROJECT.json"
    project_json = read_json(project_json_path) if project_json_path.is_file() else {}
    project_id = project_json.get("project_id", project_json.get("book_id"))

    add("MASTER_PLAN_LOCK_EXISTS", bool(lock), str(lock_path.relative_to(root)))
    add("MASTER_PLAN_LOCK_SCHEMA", lock.get("schema_version") == "1.0", lock.get("schema_version"))
    add("MASTER_PLAN_PROJECT_MATCH", bool(lock) and lock.get("project_id") == project_id, {"lock": lock.get("project_id"), "project": project_id})
    add("HUMAN_CONFIRMED_LOCKED", lock.get("status") == "HUMAN_CONFIRMED_LOCKED", lock.get("status"))

    decision_path = project / str(lock.get("decision_ref") or "")
    decision = read_json(decision_path) if decision_path.is_file() else {}
    add("HUMAN_DECISION_RECEIPT_EXISTS", decision_path.is_file(), str(decision_path))
    add("HUMAN_DECISION_PROJECT_MATCH", decision_path.is_file() and decision.get("project_id") == lock.get("project_id"), decision.get("project_id"))
    if decision:
        selected = decision.get("selected_plan_id") or (decision.get("decision") or {}).get("selected_plan_id")
        add("HUMAN_DECISION_PLAN_MATCH", selected in {None, lock.get("selected_plan_id")}, {"decision": selected, "lock": lock.get("selected_plan_id")})

    latest_change_ref = lock.get("latest_human_change_ref")
    if latest_change_ref:
        latest_change_path = project / str(latest_change_ref)
        latest_change = read_json(latest_change_path) if latest_change_path.is_file() else {}
        add("LATEST_HUMAN_CHANGE_EXISTS", latest_change_path.is_file(), str(latest_change_path))
        add("LATEST_HUMAN_CHANGE_PROJECT_MATCH", latest_change_path.is_file() and latest_change.get("project_id") == lock.get("project_id"), latest_change.get("project_id"))

    outline = project / str(lock.get("master_outline_ref") or "")
    add("MASTER_OUTLINE_EXISTS", outline.is_file(), str(outline))
    refs = lock.get("volume_plan_refs") or []
    add("VOLUME_REF_COUNT", isinstance(refs, list) and len(refs) == int(lock.get("planned_total_volumes", -1)), refs)

    chapters: dict[int, dict[str, Any]] = {}
    for ref in refs if isinstance(refs, list) else []:
        path = project / ref
        add(f"VOLUME_EXISTS:{ref}", path.is_file(), str(path))
        if not path.is_file():
            continue
        for chapter_no, row in parse_chapters(path).items():
            if chapter_no in chapters:
                add(f"DUPLICATE_CHAPTER:{chapter_no}", False, ref)
            chapters[chapter_no] = {**row, "volume_ref": ref}

    total = int(lock.get("planned_total_chapters", 0) or 0)
    add("CHAPTER_COVERAGE_CONTINUOUS", sorted(chapters) == list(range(1, total + 1)), {
        "planned": total,
        "found": len(chapters),
        "first": min(chapters) if chapters else None,
        "last": max(chapters) if chapters else None,
    })
    add("TARGET_LENGTH_COMPLETE", bool(chapters) and all(row.get("min") and row.get("max") for row in chapters.values()), [
        chapter_no for chapter_no, row in chapters.items() if not row.get("min") or not row.get("max")
    ][:20])

    locked = lock.get("locked_file_sha256") or {}
    expected_refs = [lock.get("master_outline_ref"), *refs]
    for ref in expected_refs:
        if not ref:
            continue
        path = project / str(ref)
        add(f"LOCKED_SHA:{ref}", path.is_file() and locked.get(ref) == sha256(path), {
            "expected": locked.get(ref),
            "actual": sha256(path) if path.is_file() else None,
        })
    add("LOCKED_SHA_SET_EXACT", set(locked) == {str(ref) for ref in expected_refs if ref}, {
        "expected": sorted(str(ref) for ref in expected_refs if ref),
        "actual": sorted(locked),
    })

    if args.chapter_contract:
        contract_path = project / args.chapter_contract
        contract = read_json(contract_path) if contract_path.is_file() else {}
        add("CONTRACT_EXISTS", contract_path.is_file(), str(contract_path))
        required = [
            "master_plan_lock_ref", "volume_plan_ref", "planned_chapter_id",
            "planned_chapter_summary", "planned_target_length", "plan_alignment_status",
        ]
        add("CONTRACT_PLAN_FIELDS", all(key in contract for key in required), required)
        add("CONTRACT_LOCK_REF", contract.get("master_plan_lock_ref") == "工程元数据/MASTER_PLAN_LOCK.json", contract.get("master_plan_lock_ref"))
        chapter_id = str(contract.get("planned_chapter_id") or "")
        add("CONTRACT_CHAPTER_ID_MATCH", contract.get("chapter_id") == chapter_id, {"chapter_id": contract.get("chapter_id"), "planned": chapter_id})
        match = re.fullmatch(r"CH(\d{3})", chapter_id)
        chapter_no = int(match.group(1)) if match else 0
        planned = chapters.get(chapter_no)
        add("CONTRACT_CHAPTER_IN_PLAN", planned is not None, chapter_id)
        if planned:
            add("CONTRACT_VOLUME_MATCH", contract.get("volume_plan_ref") == planned["volume_ref"], {"contract": contract.get("volume_plan_ref"), "plan": planned["volume_ref"]})
            add("CONTRACT_SUMMARY_EXACT_MATCH", normalized(contract.get("planned_chapter_summary")) == normalized(planned["summary"]), {"contract": contract.get("planned_chapter_summary"), "plan": planned["summary"]})
            target = contract.get("planned_target_length") if isinstance(contract.get("planned_target_length"), dict) else {}
            add("CONTRACT_TARGET_LENGTH_MATCH", target.get("min") == planned["min"] and target.get("max") == planned["max"], {"contract": target, "plan": {"min": planned["min"], "max": planned["max"]}})
            add("CONTRACT_BODY_RANGE_MATCH", contract.get("target_body_chars_min") == planned["min"] and contract.get("target_body_chars_max") == planned["max"], {"min": contract.get("target_body_chars_min"), "max": contract.get("target_body_chars_max")})
            add("CONTRACT_MEASUREMENT_MATCH", target.get("measurement") == lock.get("target_length_measurement"), {"contract": target.get("measurement"), "lock": lock.get("target_length_measurement")})
        add("CONTRACT_ALIGNMENT_STATUS", contract.get("plan_alignment_status") == "PASS", contract.get("plan_alignment_status"))
        add("CONTRACT_STATUS_VALID", contract.get("status") in {"READY_TO_WRITE", "COMMITTED"}, contract.get("status"))

    payload = {
        "gate": "MASTER_PLAN_LOCK_GATE_V2",
        "project": project.name,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "result": "PASS" if not blockers else "BLOCKED",
        "checks": checks,
        "blocking_codes": blockers,
    }
    if args.output_json:
        output = root / args.output_json
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not blockers else 1


if __name__ == "__main__":
    raise SystemExit(main())
