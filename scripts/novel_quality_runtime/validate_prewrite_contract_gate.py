#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail-closed prewrite contract and long-run continuity gate.

This gate validates the next chapter contract before prose may be drafted. It
separates candidate validation from READY_TO_WRITE authorization, binds the
contract to exact current authority-file blobs, carries unresolved debts
forward, and enforces 5/10/volume/100-chapter convergence evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DYNAMIC_PROMOTION_FIELDS = {
    "status",
    "plan_alignment_status",
    "validation_receipt_ref",
    "validated_candidate_contract_blob_sha",
    "validated_content_fingerprint",
    "validation_workflow_run_id",
    "validation_head_sha",
    "machine_validation",
}


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def git_blob_sha(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def contract_fingerprint(contract: dict[str, Any]) -> str:
    payload = {k: v for k, v in contract.items() if k not in DYNAMIC_PROMOTION_FIELDS}
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(raw)


def normalized(value: Any) -> str:
    return re.sub(r"\s+", "", str(value or "")).strip("。；;，, ")


def parse_chapters(path: Path) -> dict[int, dict[str, Any]]:
    rows: dict[int, dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = re.search(r"CH(\d{3})(?:｜(\d+)[—-](\d+)(?:字|个中文字符))?[^：:]*[：:]\s*(.+)$", line)
        if not match:
            fallback = re.search(r"CH(\d{3})[^：:]*[：:]\s*(.+)$", line)
            if fallback:
                rows[int(fallback.group(1))] = {
                    "summary": fallback.group(2).strip(),
                    "min": None,
                    "max": None,
                }
            continue
        rows[int(match.group(1))] = {
            "summary": match.group(4).strip(),
            "min": int(match.group(2)) if match.group(2) else None,
            "max": int(match.group(3)) if match.group(3) else None,
        }
    return rows


def parse_hot_window(path: Path) -> tuple[int, int] | None:
    match = re.search(r"HOT_CH(\d{3})_CH(\d{3})", path.name)
    if not match:
        match = re.search(r"HOT_CH(\d{3})_CH?(\d{3})", path.name)
    if not match:
        match = re.search(r"HOT_CH(\d{3})_(?:CH)?(\d{3})", path.name)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def markdown_ids(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    return set(re.findall(r"\b(?:M|F|R|T|P)\d{3}\b", path.read_text(encoding="utf-8-sig")))


def repo_rel(root: Path, path: Path) -> str:
    return str(path.resolve().relative_to(root.resolve()))


def validate_binding(
    root: Path,
    bindings: dict[str, Any],
    key: str,
    expected_ref: str | None,
) -> tuple[bool, dict[str, Any]]:
    row = bindings.get(key)
    if not isinstance(row, dict):
        return False, {"key": key, "error": "MISSING_BINDING"}
    ref = str(row.get("ref") or "")
    expected_blob = row.get("git_blob_sha")
    path = root / ref
    actual_blob = git_blob_sha(path) if path.is_file() else None
    ok = bool(ref) and path.is_file() and expected_blob == actual_blob
    if expected_ref is not None:
        ok = ok and ref == expected_ref
    return ok, {
        "key": key,
        "ref": ref,
        "expected_ref": expected_ref,
        "expected_blob": expected_blob,
        "actual_blob": actual_blob,
    }


def validate_prewrite(
    root: Path,
    project_rel: str,
    contract_rel: str,
    config_rel: str = "workflow/v2.2-LTS/PREWRITE_CONTRACT_AND_LONG_RUN_GATE.json",
) -> dict[str, Any]:
    project = root / project_rel
    contract_path = project / contract_rel
    config_path = root / config_rel
    checks: list[dict[str, Any]] = []
    blockers: list[str] = []

    def add(code: str, ok: bool, evidence: Any = None) -> None:
        checks.append({"code": code, "result": "PASS" if ok else "FAIL", "evidence": evidence})
        if not ok:
            blockers.append(code)

    current = read_json(root / "CURRENT.json")
    project_json = read_json(project / "00_PROJECT.json")
    contract = read_json(contract_path) if contract_path.is_file() else {}
    config = read_json(config_path) if config_path.is_file() else {}
    task = current.get("current_task") or {}
    system = current.get("system") or {}
    project_id = project_json.get("project_id", project_json.get("book_id"))
    formal_until = int(project_json.get("formal_until", 0) or 0)

    add("GATE_CONFIG_EXISTS", bool(config), repo_rel(root, config_path))
    add("CONTRACT_EXISTS", bool(contract), repo_rel(root, contract_path))
    add(
        "ACTIVE_PROJECT_ROUTE_MATCH",
        system.get("active_project_id") == project_id
        and system.get("active_project_path") == project_rel
        and task.get("project_id") == project_id
        and task.get("project_path") == project_rel,
        {
            "active_project_id": system.get("active_project_id"),
            "task_project_id": task.get("project_id"),
            "project_id": project_id,
        },
    )
    add(
        "FORMAL_UNTIL_ROUTE_MATCH",
        int(task.get("formal_until", formal_until) or 0) == formal_until,
        {"task": task.get("formal_until"), "project": formal_until},
    )

    chapter_id = str(contract.get("chapter_id") or "")
    match = re.fullmatch(r"CH(\d{3})", chapter_id)
    chapter_no = int(match.group(1)) if match else 0
    add("NEXT_CHAPTER_ID", chapter_no == formal_until + 1, {"chapter": chapter_no, "formal_until": formal_until})

    expected_next_action = f"RUN_{chapter_id}_PREWRITE_GATE_THEN_DRAFT_IF_AUTHORIZED" if chapter_id else ""
    add(
        "STABLE_PREWRITE_ROUTE_MATCH",
        bool(expected_next_action)
        and task.get("next_action") == expected_next_action
        and project_json.get("next_action") == expected_next_action,
        {
            "expected": expected_next_action,
            "task": task.get("next_action"),
            "project": project_json.get("next_action"),
        },
    )

    ruleset_id = system.get("effective_ruleset_id")
    manifest_sha = system.get("effective_ruleset_manifest_blob_sha")
    add(
        "RULESET_ID_CONSISTENT",
        bool(ruleset_id)
        and task.get("effective_ruleset_id") == ruleset_id
        and project_json.get("effective_ruleset_id") == ruleset_id
        and contract.get("effective_ruleset_id") == ruleset_id,
        {
            "system": ruleset_id,
            "task": task.get("effective_ruleset_id"),
            "project": project_json.get("effective_ruleset_id"),
            "contract": contract.get("effective_ruleset_id"),
        },
    )
    add(
        "RULESET_MANIFEST_SHA_CONSISTENT",
        bool(manifest_sha)
        and task.get("effective_ruleset_manifest_sha") == manifest_sha
        and project_json.get("effective_ruleset_manifest_blob_sha") == manifest_sha
        and contract.get("effective_ruleset_manifest_sha") == manifest_sha,
        {
            "system": manifest_sha,
            "task": task.get("effective_ruleset_manifest_sha"),
            "project": project_json.get("effective_ruleset_manifest_blob_sha"),
            "contract": contract.get("effective_ruleset_manifest_sha"),
        },
    )

    lock_ref = str(project_json.get("master_plan_lock_ref") or "工程元数据/MASTER_PLAN_LOCK.json")
    lock_path = project / lock_ref
    lock = read_json(lock_path) if lock_path.is_file() else {}
    add("MASTER_PLAN_LOCK_EXISTS", bool(lock), repo_rel(root, lock_path))
    add("MASTER_PLAN_LOCK_STATUS", lock.get("status") == "HUMAN_CONFIRMED_LOCKED", lock.get("status"))
    add("MASTER_PLAN_PROJECT_MATCH", lock.get("project_id") == project_id, lock.get("project_id"))

    planned: dict[int, dict[str, Any]] = {}
    volume_ends: set[int] = set()
    for ref in lock.get("volume_plan_refs") or []:
        path = project / str(ref)
        rows = parse_chapters(path) if path.is_file() else {}
        if rows:
            volume_ends.add(max(rows))
        for number, row in rows.items():
            planned[number] = {**row, "volume_ref": str(ref)}
    expected = planned.get(chapter_no)
    add("CHAPTER_IN_LOCKED_PLAN", expected is not None, chapter_id)
    if expected:
        add(
            "VOLUME_PLAN_MATCH",
            contract.get("volume_plan_ref") == expected["volume_ref"],
            {"contract": contract.get("volume_plan_ref"), "plan": expected["volume_ref"]},
        )
        add(
            "PLANNED_SUMMARY_EXACT_MATCH",
            normalized(contract.get("planned_chapter_summary")) == normalized(expected["summary"]),
            {"contract": contract.get("planned_chapter_summary"), "plan": expected["summary"]},
        )
        target = contract.get("planned_target_length") if isinstance(contract.get("planned_target_length"), dict) else {}
        add(
            "PLANNED_TARGET_LENGTH_MATCH",
            target.get("min") == expected["min"] and target.get("max") == expected["max"],
            {"contract": target, "plan": {"min": expected["min"], "max": expected["max"]}},
        )
        add(
            "BODY_TARGET_LENGTH_MATCH",
            contract.get("target_body_chars_min") == expected["min"]
            and contract.get("target_body_chars_max") == expected["max"],
            {
                "contract": [contract.get("target_body_chars_min"), contract.get("target_body_chars_max")],
                "plan": [expected["min"], expected["max"]],
            },
        )

    candidate_statuses = set(config.get("candidate_statuses") or ["CANDIDATE_PENDING_MACHINE_VALIDATION"])
    candidate_alignment = set(config.get("candidate_alignment_statuses") or ["PENDING_MACHINE_VALIDATION", "PASS_CANDIDATE_REQUIRES_RUNTIME"])
    ready_statuses = set(config.get("ready_statuses") or ["READY_TO_WRITE"])
    status = str(contract.get("status") or "")
    alignment = str(contract.get("plan_alignment_status") or "")
    mode = "UNKNOWN"
    if status in candidate_statuses and alignment in candidate_alignment:
        mode = "CANDIDATE_VALIDATION"
        add("CONTRACT_STATE_ALLOWED", True, {"status": status, "alignment": alignment, "mode": mode})
    elif status in ready_statuses and alignment == "PASS":
        mode = "READY_AUTHORIZATION"
        add("CONTRACT_STATE_ALLOWED", True, {"status": status, "alignment": alignment, "mode": mode})
    else:
        add("CONTRACT_STATE_ALLOWED", False, {"status": status, "alignment": alignment})

    bindings = contract.get("continuity_bindings")
    add("CONTINUITY_BINDINGS_OBJECT", isinstance(bindings, dict), type(bindings).__name__)
    bindings = bindings if isinstance(bindings, dict) else {}
    layout = read_json(project / "工程元数据/PROJECT_LAYOUT.json")
    expected_refs = {
        "current": "CURRENT.json",
        "project": f"{project_rel}/00_PROJECT.json",
        "router": f"{project_rel}/{layout.get('workflow_router_path', '00_作品总控.md')}",
        "master_plan_lock": f"{project_rel}/{lock_ref}",
        "volume_plan": f"{project_rel}/{contract.get('volume_plan_ref', '')}",
        "latest_commit": str(task.get("latest_commit_ref") or ""),
        "latest_ledger": str(task.get("latest_chapter_ledger_ref") or ""),
        "latest_state_snapshot": str(task.get("latest_state_snapshot_ref") or ""),
        "hot_state": str(task.get("latest_hot_state_ref") or ""),
        "foreshadow_registry": f"{project_rel}/04_伏笔与谜题库.md",
        "knowledge_authority": f"{project_rel}/06_人物认知权限.md",
        "long_run_checkpoint_registry": f"{project_rel}/工程元数据/LONG_RUN_CHECKPOINT_REGISTRY.json",
    }
    for key in config.get("required_continuity_bindings") or expected_refs:
        expected_ref = expected_refs.get(key)
        ok, evidence = validate_binding(root, bindings, key, expected_ref)
        add(f"CONTINUITY_BINDING:{key}", ok, evidence)

    hot_ref = str((bindings.get("hot_state") or {}).get("ref") or "")
    hot_path = root / hot_ref
    window = parse_hot_window(hot_path)
    add(
        "HOT_STATE_WINDOW_COVERS_CANDIDATE",
        bool(window) and window[0] <= chapter_no <= window[1],
        {"window": window, "chapter": chapter_no, "ref": hot_ref},
    )

    ledger_ref = str((bindings.get("latest_ledger") or {}).get("ref") or "")
    ledger_path = root / ledger_ref
    ledger = read_json(ledger_path) if ledger_path.is_file() else {}
    add("LATEST_LEDGER_CHAPTER_MATCH", ledger.get("chapter") == f"CH{formal_until:03d}", ledger.get("chapter"))
    add("LATEST_LEDGER_COMMITTED", ledger.get("status") == "COMMITTED", ledger.get("status"))
    open_debts = ledger.get("open_debts") if isinstance(ledger.get("open_debts"), list) else []
    inherited = contract.get("inherited_open_debts") if isinstance(contract.get("inherited_open_debts"), list) else []
    missing_debts = [item for item in open_debts if item not in inherited]
    add("OPEN_DEBTS_INHERITED", not missing_debts, {"open_debts": open_debts, "missing": missing_debts})

    mystery_mode = contract.get("mystery_mode")
    if mystery_mode == "FAIR_PLAY_ACTIVE":
        registry_ref = str((bindings.get("foreshadow_registry") or {}).get("ref") or "")
        registry_ids = markdown_ids(root / registry_ref)
        refs: list[str] = []
        for key in ("mystery_refs", "fairness_support_refs"):
            value = contract.get(key)
            if isinstance(value, list):
                refs.extend(str(item) for item in value)
        missing_ids = sorted(set(refs) - registry_ids)
        add("MYSTERY_REFS_REGISTERED", not missing_ids, {"missing": missing_ids, "registered_count": len(registry_ids)})
        add("NO_NEW_UNREGISTERED_TRUTH", contract.get("no_new_unregistered_truth") is True, contract.get("no_new_unregistered_truth"))

    long_run_ref = expected_refs["long_run_checkpoint_registry"]
    long_run_path = root / long_run_ref
    long_run = read_json(long_run_path) if long_run_path.is_file() else {}
    add("LONG_RUN_REGISTRY_EXISTS", bool(long_run), long_run_ref)
    add("LONG_RUN_REGISTRY_PROJECT_MATCH", long_run.get("project_id") == project_id, long_run.get("project_id"))
    records = long_run.get("records") if isinstance(long_run.get("records"), list) else []
    record_map: dict[int, dict[str, Any]] = {}
    duplicate_records: list[int] = []
    invalid_record_evidence: list[dict[str, Any]] = []
    for record in records:
        if not isinstance(record, dict):
            continue
        through = int(record.get("through_chapter", 0) or 0)
        if through in record_map:
            duplicate_records.append(through)
        record_map[through] = record
        evidence_rows = record.get("evidence") if isinstance(record.get("evidence"), dict) else {}
        for evidence_key, row in evidence_rows.items():
            if not isinstance(row, dict):
                invalid_record_evidence.append({"through": through, "key": evidence_key, "error": "NOT_OBJECT"})
                continue
            ref = str(row.get("ref") or "")
            path = root / ref
            actual = git_blob_sha(path) if path.is_file() else None
            if not path.is_file() or row.get("git_blob_sha") != actual:
                invalid_record_evidence.append({
                    "through": through,
                    "key": evidence_key,
                    "ref": ref,
                    "expected_blob": row.get("git_blob_sha"),
                    "actual_blob": actual,
                })
    add("LONG_RUN_REGISTRY_UNIQUE_RECORDS", not duplicate_records, duplicate_records)
    add("LONG_RUN_REGISTRY_EVIDENCE_CURRENT", not invalid_record_evidence, invalid_record_evidence)

    cycle_requirements: list[str] = []
    total_chapters = int(lock.get("planned_total_chapters", 0) or 0)
    if formal_until and formal_until % 10 == 0:
        cycle_requirements.append("local_audit")
    if formal_until and formal_until % 100 == 0:
        cycle_requirements.append("global_audit")
    if formal_until in volume_ends:
        cycle_requirements.append("volume_convergence")
    if formal_until == total_chapters and total_chapters:
        cycle_requirements.append("final_book_audit")
    if formal_until:
        if formal_until % 100 == 0 or formal_until in volume_ends or formal_until == total_chapters:
            cycle_requirements.append("full_recovery")
        elif formal_until % 10 == 0:
            cycle_requirements.append("state_snapshot")
        elif formal_until % 5 == 0:
            cycle_requirements.append("light_checkpoint")

    if cycle_requirements:
        record = record_map.get(formal_until)
        add("CURRENT_CYCLE_RECORD_EXISTS", isinstance(record, dict), {
            "formal_until": formal_until,
            "required": cycle_requirements,
            "available": sorted(record_map),
        })
        evidence_rows = record.get("evidence") if isinstance(record, dict) and isinstance(record.get("evidence"), dict) else {}
        for key in cycle_requirements:
            add(f"CURRENT_CYCLE_EVIDENCE:{key}", isinstance(evidence_rows.get(key), dict), evidence_rows.get(key))
    else:
        add("CURRENT_CYCLE_NOT_DUE", True, {"formal_until": formal_until})

    fingerprint = contract_fingerprint(contract)
    contract_blob = git_blob_sha(contract_path) if contract_path.is_file() else None
    write_authorized = False
    if mode == "READY_AUTHORIZATION":
        receipt_ref = str(contract.get("validation_receipt_ref") or "")
        receipt_path = root / receipt_ref
        receipt = read_json(receipt_path) if receipt_path.is_file() else {}
        source = receipt.get("source") if isinstance(receipt.get("source"), dict) else {}
        add("VALIDATION_RECEIPT_EXISTS", bool(receipt), receipt_ref)
        add("VALIDATION_RECEIPT_GATE", receipt.get("gate") == config.get("gate_id"), receipt.get("gate"))
        add("VALIDATION_RECEIPT_PASS", receipt.get("result") == "PASS", receipt.get("result"))
        add("VALIDATION_RECEIPT_CANDIDATE_ONLY", receipt.get("write_authorized") is False, receipt.get("write_authorized"))
        add(
            "VALIDATED_CANDIDATE_BLOB_MATCH",
            contract.get("validated_candidate_contract_blob_sha") == receipt.get("contract_blob_sha"),
            {
                "contract": contract.get("validated_candidate_contract_blob_sha"),
                "receipt": receipt.get("contract_blob_sha"),
            },
        )
        add(
            "VALIDATED_CONTENT_FINGERPRINT_MATCH",
            contract.get("validated_content_fingerprint") == receipt.get("content_fingerprint") == fingerprint,
            {
                "contract": contract.get("validated_content_fingerprint"),
                "receipt": receipt.get("content_fingerprint"),
                "current": fingerprint,
            },
        )
        add("RECEIPT_SOURCE_GITHUB_ACTIONS", source.get("provider") == "GitHub Actions", source.get("provider"))
        add(
            "RECEIPT_WORKFLOW_RUN_MATCH",
            isinstance(source.get("workflow_run_id"), int)
            and source.get("workflow_run_id") > 0
            and contract.get("validation_workflow_run_id") == source.get("workflow_run_id"),
            {
                "contract": contract.get("validation_workflow_run_id"),
                "receipt": source.get("workflow_run_id"),
            },
        )
        add(
            "RECEIPT_HEAD_SHA_MATCH",
            bool(source.get("head_sha")) and contract.get("validation_head_sha") == source.get("head_sha"),
            {"contract": contract.get("validation_head_sha"), "receipt": source.get("head_sha")},
        )
        add(
            "RECEIPT_ARTIFACT_PROVENANCE",
            isinstance(source.get("artifact_id"), int)
            and source.get("artifact_id") > 0
            and str(source.get("artifact_digest") or "").startswith("sha256:"),
            {"artifact_id": source.get("artifact_id"), "artifact_digest": source.get("artifact_digest")},
        )
        write_authorized = not blockers

    result = "PASS" if not blockers else "BLOCKED"
    return {
        "schema_version": "1.1",
        "gate": config.get("gate_id", "PREWRITE_CONTRACT_AND_LONG_RUN_CONTINUITY_V1"),
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "project_id": project_id,
        "project_dir": project_rel,
        "contract_ref": repo_rel(root, contract_path),
        "chapter_id": chapter_id,
        "formal_until": formal_until,
        "mode": mode,
        "contract_blob_sha": contract_blob,
        "content_fingerprint": fingerprint,
        "result": result,
        "write_authorized": write_authorized,
        "checks": checks,
        "blocking_codes": blockers,
        "promotion_requirements": {
            "candidate_pass_allows": "COMMIT_MACHINE_RECEIPT_AND_PROMOTE_CONTRACT_ONLY",
            "prose_requires": "READY_AUTHORIZATION_WITH_EXACT_RECEIPT_PROVENANCE_AND_UNCHANGED_CONTENT_FINGERPRINT",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--chapter-contract", required=True)
    parser.add_argument("--output-json", required=True)
    parser.add_argument(
        "--config",
        default="workflow/v2.2-LTS/PREWRITE_CONTRACT_AND_LONG_RUN_GATE.json",
    )
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    payload = validate_prewrite(root, args.project_dir, args.chapter_contract, args.config)
    output = root / args.output_json
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
