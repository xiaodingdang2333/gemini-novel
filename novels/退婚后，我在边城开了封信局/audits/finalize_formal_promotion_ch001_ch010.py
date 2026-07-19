#!/usr/bin/env python3
"""Close the CH001—CH010 formal-promotion transaction after exact-blob READY."""
from __future__ import annotations

import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DATE = "20260719"
P0_REF = f"audits/P0_NUMERIC_FORMAL_CH001_CH010_{DATE}.json"
SOURCE_REF = f"audits/SOURCE_CONTAMINATION_FORMAL_CH001_CH010_{DATE}.json"
SOURCE_RANGE_REVIEW_REF = f"audits/SOURCE_CONTAMINATION_RANGE_REVIEW_CH001_CH010_{DATE}.json"
STRONG_REF = f"audits/CHAPTER_STRONG_QA_CANDIDATE_CH001_CH010_{DATE}.json"
WINDOW_REF = f"检查点/LOCAL_10_CHAPTER_AUDIT_CANDIDATE_CH001_CH010_{DATE}.json"
READY_REF = f"检查点/HOLISTIC_READY_FORMAL_CH001_CH010_{DATE}.json"


def read(rel: str) -> dict:
    return json.loads((PROJECT / rel).read_text(encoding="utf-8"))


def write(rel: str, payload: dict) -> None:
    path = PROJECT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ready = read(READY_REF)
    p0 = read(P0_REF)
    source = read(SOURCE_REF)
    if ready.get("promotion_result") != "PASS" or source.get("result") != "PASS" or p0.get("p0_numeric_manifest_result") != "PASS_NUMERIC_ONLY":
        raise SystemExit("formal evidence is not all PASS")
    rows = {row["chapter"]: row for row in p0["chapters"]}
    registry = read("工程元数据/QUALITY_GATE_REGISTRY.json")
    for number in range(1, 11):
        chapter = f"CH{number:03d}"
        row = rows[chapter]
        blob = row["blob_sha"]
        filename = Path(row["path"]).name
        if not (PROJECT / "正文" / filename).is_file():
            raise SystemExit(f"missing formal chapter {filename}")
        contract_ref = f"章节合同/{chapter}_CONTRACT.json"
        contract = read(contract_ref)
        contract["status"] = "COMMITTED"
        contract["formal_path"] = f"正文/{filename}"
        contract["formal_blob_sha"] = blob
        write(contract_ref, contract)
        ledger_ref = f"章节事实账本/{chapter}.json"
        write(ledger_ref, {
            "schema_version": "1.0", "ledger_id": f"FRONTIER-LETTER-{chapter}-R1", "chapter": chapter,
            "formal_path": f"正文/{filename}", "formal_git_blob_sha": blob, "title": row["extracted_title"],
            "chapter_function": contract.get("planned_chapter_summary"), "qa_result": "PASS",
            "quality_binding": {"p0_ref": P0_REF, "source_ref": SOURCE_REF, "strong_qa_ref": STRONG_REF, "ready_ref": READY_REF},
            "state_delta_summary": "见时间线、人物状态库与伏笔库的 CH001—CH010 条目。",
        })
        entry = registry["chapters"][chapter]
        entry.update({
            "current_formal_path": f"正文/{filename}", "current_blob_sha": blob, "quality_state": "READY", "blocking_codes": [],
            "length_gate": {"manifest_ref": P0_REF, "result": "PASS", "body_non_whitespace_chars": row["total_body_chars"], "blob_sha": blob},
            "p0_numeric_gate": {"manifest_ref": P0_REF, "result": "PASS", "absolute_failures": [], "blob_sha": blob},
            "p0_semantic_gate": {"review_ref": STRONG_REF, "result": "PASS", "blob_sha": blob},
            "surface_gate": {"review_ref": STRONG_REF, "result": "PASS", "blob_sha": blob},
            "strong_qa": {"qa_ref": STRONG_REF, "result": "PASS", "evidence_complete": True, "blob_sha": blob},
            "source_contamination_range_review": {"review_ref": SOURCE_REF, "result": "PASS", "blob_sha": blob},
            "local_window_audit": {"audit_ref": WINDOW_REF, "result": "PASS", "blob_sha": blob},
            "holistic_ready": {"receipt_ref": READY_REF, "result": "PASS", "blob_sha": blob},
            "current_ledger_ref": ledger_ref,
        })
    registry.update({"formal_until": 10, "status": "CH001_CH010_CANONICAL_READY", "current_window_holistic_ready_receipt_ref": READY_REF, "current_window_holistic_ready_result": "PASS"})
    write("工程元数据/QUALITY_GATE_REGISTRY.json", registry)
    source_registry = read("工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json")
    for item in source_registry.get("range_reviews", []):
        if item.get("from_chapter") == 1 and item.get("to_chapter") == 10:
            item["review_ref"] = SOURCE_RANGE_REVIEW_REF
            item["result"] = "PASS"
    write("工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json", source_registry)
    snapshot_ref = f"状态快照/STATE_SNAPSHOT_CH010_R1_{DATE}.json"
    write(snapshot_ref, {
        "schema_version": "1.0", "project": PROJECT.name, "formal_until": 10,
        "latest_ledger_ref": "章节事实账本/CH010.json", "current_story_time": "雪路抵达烽堡外哨、军信待核验",
        "current_location": "烽堡外哨", "current_volume": "VOL01 三百封无人敢送的信",
        "arc_state": "ARC001_ACTIVE_MILITARY_LETTER_VERIFICATION", "next_action": "CH011_BEGIN_FORTRESS_VERIFICATION_AFTER_DRAFT_UPLOAD",
        "quality_state": "CH001_CH010_READY",
    })
    write(f"提交事务/COMMIT_CH001_CH010_R1_{DATE}.json", {
        "schema_version": "1.0", "transaction_id": f"FRONTIER-LETTER-CH001-CH010-R1-{DATE}",
        "scope": "CH001-CH010", "candidate_source": "草稿/", "formal_target": "正文/", "result": "COMMITTED",
        "ready_ref": READY_REF, "p0_ref": P0_REF, "source_ref": SOURCE_REF, "creative_ref": f"audits/CREATIVE_CRAFT_FORMAL_VALIDATION_CH001_CH010_{DATE}.json",
        "state_snapshot_ref": snapshot_ref, "formal_until": 10,
    })
    project_json = read("00_PROJECT.json")
    project_json.update({"status": "CH001_CH010_CANONICAL_READY_PENDING_DRAFT_UPLOAD", "formal_until": 10, "prose_production_status": "CH001_CH010_LOCAL_FORMAL_READY", "publication_upload_status": "LOCAL_READY_PENDING_ACCOUNT_BROWSER_RECOVERY", "next_action": "VERIFY_ACCOUNT_A_THEN_UPLOAD_CH001_CH010_TO_PLATFORM_DRAFTS"})
    write("00_PROJECT.json", project_json)
    write("工程元数据/PROJECT_STATE.json", {"status": "CH001_CH010_CANONICAL_READY_PENDING_DRAFT_UPLOAD", "selected_direction": "A", "formal_until": 10, "fanqie_book_id": "7660787631877278744", "next_action": "VERIFY_ACCOUNT_A_THEN_UPLOAD_CH001_CH010_TO_PLATFORM_DRAFTS", "local_formal_status": "READY", "creative_craft_qa": "PASS", "platform_upload_status": "PENDING_ACCOUNT_BROWSER_RECOVERY"})


if __name__ == "__main__":
    main()
