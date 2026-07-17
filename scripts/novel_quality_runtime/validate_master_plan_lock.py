#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail-closed validator for the human-confirmed full-book master-plan lock."""
from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_chapters(path: Path) -> dict[int, dict[str, Any]]:
    out = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        m = re.search(r"CH(\d{3})(?:｜(\d+)[—-](\d+)(?:字|个中文字符))?[^：:]*[：:]\s*(.+)$", line)
        if not m:
            m2 = re.search(r"CH(\d{3})[^：:]*[：:]\s*(.+)$", line)
            if m2:
                out[int(m2.group(1))] = {"summary": m2.group(2).strip(), "min": None, "max": None}
            continue
        out[int(m.group(1))] = {"summary": m.group(4).strip(), "min": int(m.group(2)) if m.group(2) else None, "max": int(m.group(3)) if m.group(3) else None}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project-dir", required=True)
    ap.add_argument("--output-json")
    ap.add_argument("--chapter-contract")
    args = ap.parse_args()
    root = Path(__file__).resolve().parents[2]
    project = root / args.project_dir
    lock_path = project / "工程元数据/MASTER_PLAN_LOCK.json"
    checks, blockers = [], []
    def add(code: str, ok: bool, evidence: Any = None):
        checks.append({"code": code, "result": "PASS" if ok else "FAIL", "evidence": evidence})
        if not ok: blockers.append(code)
    lock = read_json(lock_path) if lock_path.exists() else {}
    add("MASTER_PLAN_LOCK_EXISTS", bool(lock), str(lock_path))
    add("HUMAN_CONFIRMED_LOCKED", lock.get("status") == "HUMAN_CONFIRMED_LOCKED", lock.get("status"))
    decision = project / str(lock.get("decision_ref", ""))
    add("HUMAN_DECISION_RECEIPT_EXISTS", decision.is_file(), str(decision))
    outline = project / str(lock.get("master_outline_ref", ""))
    add("MASTER_OUTLINE_EXISTS", outline.is_file(), str(outline))
    refs = lock.get("volume_plan_refs") or []
    add("VOLUME_REF_COUNT", isinstance(refs, list) and len(refs) == int(lock.get("planned_total_volumes", -1)), refs)
    chapters = {}
    for ref in refs if isinstance(refs, list) else []:
        p = project / ref
        add(f"VOLUME_EXISTS:{ref}", p.is_file(), str(p))
        if p.is_file():
            for ch, row in parse_chapters(p).items():
                if ch in chapters:
                    add(f"DUPLICATE_CHAPTER:{ch}", False, ref)
                chapters[ch] = {**row, "volume_ref": ref}
    total = int(lock.get("planned_total_chapters", 0) or 0)
    add("CHAPTER_COVERAGE_CONTINUOUS", sorted(chapters) == list(range(1, total + 1)), {"planned": total, "found": len(chapters), "first": min(chapters) if chapters else None, "last": max(chapters) if chapters else None})
    add("TARGET_LENGTH_COMPLETE", bool(chapters) and all(v.get("min") and v.get("max") for v in chapters.values()), [ch for ch,v in chapters.items() if not v.get("min") or not v.get("max")][:20])
    locked = lock.get("locked_file_sha256") or {}
    for ref in [lock.get("master_outline_ref"), *refs]:
        if not ref: continue
        p = project / str(ref)
        add(f"LOCKED_SHA:{ref}", p.is_file() and locked.get(ref) == sha256(p), {"expected": locked.get(ref), "actual": sha256(p) if p.is_file() else None})
    if args.chapter_contract:
        cp = project / args.chapter_contract
        contract = read_json(cp) if cp.is_file() else {}
        req = ["master_plan_lock_ref","volume_plan_ref","planned_chapter_id","planned_chapter_summary","planned_target_length","plan_alignment_status"]
        add("CONTRACT_PLAN_FIELDS", all(k in contract for k in req), req)
        cid = str(contract.get("planned_chapter_id", contract.get("chapter_id", "")))
        m = re.fullmatch(r"CH(\d{3})", cid)
        ch = int(m.group(1)) if m else 0
        planned = chapters.get(ch)
        add("CONTRACT_CHAPTER_IN_PLAN", planned is not None, cid)
        if planned:
            add("CONTRACT_VOLUME_MATCH", contract.get("volume_plan_ref") == planned["volume_ref"], {"contract": contract.get("volume_plan_ref"), "plan": planned["volume_ref"]})
            add("CONTRACT_ALIGNMENT_STATUS", contract.get("plan_alignment_status") == "PASS", contract.get("plan_alignment_status"))
    payload = {"gate": "MASTER_PLAN_LOCK_GATE_V1", "project": project.name, "checked_at": __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(), "result": "PASS" if not blockers else "BLOCKED", "checks": checks, "blocking_codes": blockers}
    if args.output_json:
        out = root / args.output_json
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not blockers else 1
if __name__ == "__main__": raise SystemExit(main())
