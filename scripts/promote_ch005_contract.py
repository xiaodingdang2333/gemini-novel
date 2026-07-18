#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_REL = "novels/全县等死，我把死县救活了/章节合同/CH005_CONTRACT.json"
RECEIPT_REL = "novels/全县等死，我把死县救活了/audits/CONTRACT_PREWRITE_VALIDATION_CH005_V15_CANDIDATE_20260718.json"
CANDIDATE_BLOB = "0e8c95490aa6bb6d83833f4a55fccbeebd09903b"
CONTENT_FINGERPRINT = "ca8a762cfd704003a0afd6a806dd0198b81b9be677366e5d61067939f0458d86"
RUN_ID = 29628461479
HEAD_SHA = "7a9c5bda099b718cb54a9803ae2f830183026311"
ARTIFACT_ID = 8424645611
ARTIFACT_DIGEST = "sha256:93fe5f2da804295bdad723b932af8d2f5246783b1ac01bd8a5a7172ef75e716a"
DYNAMIC_FIELDS = {
    "status",
    "plan_alignment_status",
    "validation_receipt_ref",
    "validated_candidate_contract_blob_sha",
    "validated_content_fingerprint",
    "validation_workflow_run_id",
    "validation_head_sha",
    "machine_validation",
}


def git_blob(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def fingerprint(payload: dict) -> str:
    stable = {key: value for key, value in payload.items() if key not in DYNAMIC_FIELDS}
    raw = json.dumps(stable, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


contract_path = ROOT / CONTRACT_REL
contract = json.loads(contract_path.read_text(encoding="utf-8-sig"))
if git_blob(contract_path) != CANDIDATE_BLOB:
    raise SystemExit("candidate contract blob changed")
if fingerprint(contract) != CONTENT_FINGERPRINT:
    raise SystemExit("candidate contract fingerprint changed")

receipt = {
    "schema_version": "1.1",
    "gate": "PREWRITE_CONTRACT_AND_LONG_RUN_CONTINUITY_V1",
    "checked_at": "2026-07-18T03:14:19+00:00",
    "project_id": "dead-county-revival-001",
    "project_dir": "novels/全县等死，我把死县救活了",
    "contract_ref": CONTRACT_REL,
    "chapter_id": "CH005",
    "formal_until": 4,
    "mode": "CANDIDATE_VALIDATION",
    "contract_blob_sha": CANDIDATE_BLOB,
    "content_fingerprint": CONTENT_FINGERPRINT,
    "result": "PASS",
    "write_authorized": False,
    "blocking_codes": [],
    "source": {
        "provider": "GitHub Actions",
        "workflow_name": "Prewrite Contract and Long-Run Validation",
        "workflow_run_id": RUN_ID,
        "head_sha": HEAD_SHA,
        "artifact_id": ARTIFACT_ID,
        "artifact_name": "prewrite-CH005",
        "artifact_digest": ARTIFACT_DIGEST
    }
}
receipt_path = ROOT / RECEIPT_REL
receipt_path.parent.mkdir(parents=True, exist_ok=True)
receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

contract.update({
    "status": "READY_TO_WRITE",
    "plan_alignment_status": "PASS",
    "validation_receipt_ref": RECEIPT_REL,
    "validated_candidate_contract_blob_sha": CANDIDATE_BLOB,
    "validated_content_fingerprint": CONTENT_FINGERPRINT,
    "validation_workflow_run_id": RUN_ID,
    "validation_head_sha": HEAD_SHA,
    "machine_validation": {
        "result": "PASS",
        "mode": "CANDIDATE_VALIDATION",
        "write_authorized": False,
        "source_receipt_ref": RECEIPT_REL
    }
})
contract_path.write_text(json.dumps(contract, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"result": "PASS", "receipt_ref": RECEIPT_REL, "status": contract["status"]}, ensure_ascii=False, indent=2))
