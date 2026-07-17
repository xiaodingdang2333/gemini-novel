#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate exact-blob atomic synchronization after chapter promotion."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def git_blob(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def latest_revision(paths: list[Path]) -> Path | None:
    def revision(path: Path) -> int:
        match = re.search(r"_R(\d+)\.json$", path.name)
        return int(match.group(1)) if match else -1
    return max(paths, key=revision) if paths else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--chapter", type=int, required=True)
    parser.add_argument("--output-json")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[2]
    project = root / args.project_dir
    chapter_no = args.chapter
    chapter_id = f"CH{chapter_no:03d}"
    checks: list[dict[str, Any]] = []
    blockers: list[str] = []

    def add(code: str, ok: bool, evidence: Any = None) -> None:
        checks.append({"code": code, "result": "PASS" if ok else "FAIL", "evidence": evidence})
        if not ok:
            blockers.append(code)

    formal_files = list((project / "正文").glob(f"{chapter_id}_*.md"))
    add("FORMAL_FILE_UNIQUE", len(formal_files) == 1, [str(path.relative_to(project)) for path in formal_files])
    formal = formal_files[0] if len(formal_files) == 1 else None
    blob_sha = git_blob(formal) if formal else None
    utf8_sha256 = sha256(formal) if formal else None
    formal_ref = str(formal.relative_to(project)) if formal else None

    transaction_paths = list((project / "提交事务").glob(f"COMMIT_{chapter_id}_R*.json"))
    transaction_path = latest_revision(transaction_paths)
    transaction = read_json(transaction_path) if transaction_path else {}
    add("COMMIT_TRANSACTION_EXISTS", transaction_path is not None, [str(path.relative_to(project)) for path in transaction_paths])
    add("COMMIT_TRANSACTION_STATUS", transaction.get("status") == "COMMITTED", transaction.get("status"))
    add("COMMIT_TRANSACTION_CHAPTER", transaction.get("chapter") == chapter_id, transaction.get("chapter"))
    add("COMMIT_TRANSACTION_FORMAL_PATH", transaction.get("formal_path") == formal_ref, {"transaction": transaction.get("formal_path"), "actual": formal_ref})
    add("COMMIT_TRANSACTION_BLOB", transaction.get("formal_git_blob_sha") == blob_sha and transaction.get("formal_utf8_sha256") == utf8_sha256, {
        "transaction_blob": transaction.get("formal_git_blob_sha"),
        "actual_blob": blob_sha,
        "transaction_sha256": transaction.get("formal_utf8_sha256"),
        "actual_sha256": utf8_sha256,
    })

    contract_path = project / "章节合同" / f"{chapter_id}_CONTRACT.json"
    contract = read_json(contract_path) if contract_path.is_file() else {}
    add("CONTRACT_COMMITTED", contract.get("chapter_id") == chapter_id and contract.get("status") == "COMMITTED", {"chapter_id": contract.get("chapter_id"), "status": contract.get("status")})
    add("CONTRACT_PLAN_ALIGNED", contract.get("plan_alignment_status") == "PASS", contract.get("plan_alignment_status"))

    ledger_path = project / "章节事实账本" / f"{chapter_id}.json"
    ledger = read_json(ledger_path) if ledger_path.is_file() else {}
    add("SHARDED_LEDGER_COMMITTED", ledger.get("chapter") == chapter_id and ledger.get("status") == "COMMITTED", {"chapter": ledger.get("chapter"), "status": ledger.get("status")})
    add("LEDGER_BLOB_MATCH", ledger.get("formal_git_blob_sha") == blob_sha and ledger.get("formal_path") == formal_ref, {"ledger_blob": ledger.get("formal_git_blob_sha"), "actual": blob_sha})

    snapshot_paths = sorted((project / "状态快照").glob(f"{chapter_id}_POST_STATE_*.md"))
    snapshot_text = "\n".join(path.read_text(encoding="utf-8-sig") for path in snapshot_paths)
    add("POST_STATE_SNAPSHOT_EXISTS", bool(snapshot_paths), [str(path.relative_to(project)) for path in snapshot_paths])
    add("POST_STATE_SNAPSHOT_BLOB_MATCH", bool(blob_sha) and blob_sha in snapshot_text, blob_sha)
    add("POST_STATE_SNAPSHOT_RANGE_MATCH", f"CH001—{chapter_id}" in snapshot_text, chapter_id)

    control_path = project / "00_作品总控.md"
    control = control_path.read_text(encoding="utf-8-sig") if control_path.is_file() else ""
    add("CONTROL_FORMAL_RANGE_SYNC", f"CH001—{chapter_id}" in control, chapter_id)
    hot_text = "\n".join(path.read_text(encoding="utf-8-sig") for path in (project / "L4_热状态").glob("*.md"))
    add("HOT_STATE_SYNC", f"CH001—{chapter_id}" in hot_text, chapter_id)

    project_json = read_json(project / "00_PROJECT.json")
    project_id = project_json.get("project_id", project_json.get("book_id"))
    add("PROJECT_FORMAL_UNTIL_SYNC", int(project_json.get("formal_until", 0)) == chapter_no, project_json.get("formal_until"))

    quality = read_json(project / "工程元数据/QUALITY_GATE_REGISTRY.json")
    quality_entry = (quality.get("chapters") or {}).get(chapter_id)
    add("QUALITY_REGISTRY_ENTRY_CURRENT", isinstance(quality_entry, dict) and quality_entry.get("current_blob_sha") == blob_sha, quality_entry)
    add("QUALITY_REGISTRY_FORMAL_UNTIL", quality.get("formal_until") == chapter_no, quality.get("formal_until"))

    source = read_json(project / "工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json")
    range_reviews = source.get("range_reviews") if isinstance(source.get("range_reviews"), list) else []
    source_ok = any(
        isinstance(row, dict)
        and int(row.get("from_chapter", 0)) <= chapter_no <= int(row.get("to_chapter", 0))
        and row.get("result") == "PASS"
        and any(item.get("chapter") == chapter_id and item.get("blob_sha") == blob_sha for item in row.get("chapter_blob_set", []) if isinstance(item, dict))
        for row in range_reviews
    )
    add("SOURCE_REGISTRY_CURRENT_BLOB", source_ok, range_reviews)

    craft_gate = quality_entry.get("creative_craft_gate") if isinstance(quality_entry, dict) else None
    add("CRAFT_GATE_CURRENT_BLOB", isinstance(craft_gate, dict) and craft_gate.get("blob_sha") == blob_sha and craft_gate.get("result") == "PASS", craft_gate)

    required_targets = {
        f"章节事实账本/{chapter_id}.json",
        f"章节合同/{chapter_id}_CONTRACT.json",
        "00_作品总控.md",
        "00_PROJECT.json",
        "工程元数据/QUALITY_GATE_REGISTRY.json",
        "工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json",
        "工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json",
    }
    applied = set(transaction.get("state_targets_applied") or [])
    add("TRANSACTION_STATE_TARGETS_COMPLETE", required_targets.issubset(applied), {"missing": sorted(required_targets - applied), "applied": sorted(applied)})

    current = read_json(root / "CURRENT.json")
    current_entry = (current.get("novels") or {}).get(str(project_id), {})
    add("CURRENT_PROJECT_RANGE_SYNC", current_entry.get("formal_until") == chapter_no, current_entry.get("formal_until"))
    registry = read_json(root / "workflow/PROJECT_REGISTRY.json")
    registry_entry = next((row for row in registry.get("projects", []) if row.get("project_id") == project_id), None)
    add("PROJECT_REGISTRY_RANGE_SYNC", isinstance(registry_entry, dict) and registry_entry.get("formal_until") == chapter_no, registry_entry)

    payload = {
        "gate": "ATOMIC_CHAPTER_PROMOTION_STATE_V2",
        "project": project.name,
        "project_id": project_id,
        "chapter": chapter_id,
        "formal_path": formal_ref,
        "formal_git_blob_sha": blob_sha,
        "formal_utf8_sha256": utf8_sha256,
        "transaction_ref": str(transaction_path.relative_to(project)) if transaction_path else None,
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
