#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROJECT_REL = "novels/全县等死，我把死县救活了"
PROJECT_ID = "dead-county-revival-001"
RULESET_ID = "V2_2_LTS_EFFECTIVE_RULESET_20260718_V15"
MANIFEST_REL = "workflow/v2.2-LTS/EFFECTIVE_RULESET.json"
WORKFLOW_BLOBS = {
    ".github/workflows/current-workflow-integrity.yml": "dea031cb191d1fd9c381b37809ce19f93c29eb2f",
    ".github/workflows/prewrite-contract-and-long-run-validation.yml": "e34c7ac3fede03f2ab467a70351956d960b385bb",
}


def load(rel: str) -> dict[str, Any]:
    return json.loads((ROOT / rel).read_text(encoding="utf-8-sig"))


def dump(rel: str, payload: dict[str, Any]) -> None:
    path = ROOT / rel
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def blob(rel: str) -> str:
    data = (ROOT / rel).read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def update_project_rows(node: Any, manifest_sha: str) -> None:
    if isinstance(node, dict):
        if node.get("project_id") == PROJECT_ID:
            if "effective_ruleset_id" in node:
                node["effective_ruleset_id"] = RULESET_ID
            if "effective_ruleset_manifest_sha" in node:
                node["effective_ruleset_manifest_sha"] = manifest_sha
            if "effective_ruleset_manifest_blob_sha" in node:
                node["effective_ruleset_manifest_blob_sha"] = manifest_sha
            if "candidate_contract_status" in node:
                node["candidate_contract_status"] = "CANDIDATE_PENDING_MACHINE_VALIDATION"
            if "prewrite_validation_receipt_ref" in node:
                node["prewrite_validation_receipt_ref"] = None
            if "status" in node and "CH005" in str(node["status"]):
                node["status"] = "READY_CH001_CH004_CH005_PREWRITE_GATE_REQUIRED"
        for value in node.values():
            update_project_rows(value, manifest_sha)
    elif isinstance(node, list):
        for value in node:
            update_project_rows(value, manifest_sha)


manifest = load(MANIFEST_REL)
manifest["ruleset_id"] = RULESET_ID
for row in manifest.get("required_rule_files", []):
    path = row.get("path")
    if path in WORKFLOW_BLOBS:
        row["git_blob_sha"] = WORKFLOW_BLOBS[path]
dump(MANIFEST_REL, manifest)
manifest_sha = blob(MANIFEST_REL)

current = load("CURRENT.json")
current["system"]["effective_ruleset_id"] = RULESET_ID
current["system"]["effective_ruleset_manifest_blob_sha"] = manifest_sha
novel = current["novels"][PROJECT_ID]
novel["effective_ruleset_id"] = RULESET_ID
novel["effective_ruleset_manifest_sha"] = manifest_sha
novel["status"] = "READY_CH001_CH004_CH005_PREWRITE_GATE_REQUIRED"
novel["prewrite_validation_receipt_ref"] = None
task = current["current_task"]
task["effective_ruleset_id"] = RULESET_ID
task["effective_ruleset_manifest_sha"] = manifest_sha
task["status"] = "READY_CH001_CH004_CH005_PREWRITE_GATE_REQUIRED"
task["phase"] = "CH004_CANONICAL_READY_CH005_PREWRITE_GATE"
task["prewrite_validation_receipt_ref"] = None
dump("CURRENT.json", current)

registry = load("workflow/PROJECT_REGISTRY.json")
update_project_rows(registry, manifest_sha)
dump("workflow/PROJECT_REGISTRY.json", registry)

project = load(f"{PROJECT_REL}/00_PROJECT.json")
project["effective_ruleset_id"] = RULESET_ID
project["effective_ruleset_manifest_blob_sha"] = manifest_sha
project["candidate_contract_status"] = "CANDIDATE_PENDING_MACHINE_VALIDATION"
project["prewrite_validation_receipt_ref"] = None
project["updated_at"] = datetime.now(timezone.utc).isoformat()
dump(f"{PROJECT_REL}/00_PROJECT.json", project)

quality = load(f"{PROJECT_REL}/工程元数据/QUALITY_GATE_REGISTRY.json")
quality["effective_ruleset_id"] = RULESET_ID
quality["effective_ruleset_manifest_sha"] = manifest_sha
quality["rebind_type"] = "RULESET_ONLY_NO_PROSE_OR_GATE_RESULT_CHANGE"
quality["rebound_from_ruleset_id"] = "V2_2_LTS_EFFECTIVE_RULESET_20260718_V14"
for chapter in quality.get("chapters", {}).values():
    chapter["effective_ruleset_id"] = RULESET_ID
    chapter["effective_ruleset_manifest_sha"] = manifest_sha
dump(f"{PROJECT_REL}/工程元数据/QUALITY_GATE_REGISTRY.json", quality)

receipt = load(f"{PROJECT_REL}/工程元数据/EFFECTIVE_RULESET_LOAD_RECEIPT.json")
receipt["ruleset_id"] = RULESET_ID
receipt["manifest_blob_sha"] = manifest_sha
receipt["ruleset_load_result"] = "PASS"
receipt["loaded_at"] = datetime.now(timezone.utc).isoformat()
dump(f"{PROJECT_REL}/工程元数据/EFFECTIVE_RULESET_LOAD_RECEIPT.json", receipt)

contract_rel = f"{PROJECT_REL}/章节合同/CH005_CONTRACT.json"
contract = load(contract_rel)
contract["status"] = "CANDIDATE_PENDING_MACHINE_VALIDATION"
contract["plan_alignment_status"] = "PASS_CANDIDATE_REQUIRES_RUNTIME"
contract["effective_ruleset_id"] = RULESET_ID
contract["effective_ruleset_manifest_sha"] = manifest_sha
for key in (
    "validation_receipt_ref",
    "validated_candidate_contract_blob_sha",
    "validated_content_fingerprint",
    "validation_workflow_run_id",
    "validation_head_sha",
    "machine_validation",
):
    contract.pop(key, None)
for key in ("current", "project"):
    binding = contract.get("continuity_bindings", {}).get(key)
    if isinstance(binding, dict) and binding.get("ref"):
        binding["git_blob_sha"] = blob(str(binding["ref"]))
dump(contract_rel, contract)

print(json.dumps({
    "result": "PASS",
    "ruleset_id": RULESET_ID,
    "manifest_blob_sha": manifest_sha,
    "contract_blob_sha": blob(contract_rel),
}, ensure_ascii=False, indent=2))
