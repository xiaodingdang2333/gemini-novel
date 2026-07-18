#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT_REL = "novels/全县等死，我把死县救活了"
CURRENT_PATH = ROOT / "CURRENT.json"
CONTRACT_PATH = ROOT / PROJECT_REL / "章节合同/CH006_CONTRACT.json"


def git_blob(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


current = json.loads(CURRENT_PATH.read_text(encoding="utf-8-sig"))
novel = current["novels"]["dead-county-revival-001"]
novel.update({
    "canonical_formal_until": 5,
    "formal_until": 5,
    "latest_chapter_ledger_ref": f"{PROJECT_REL}/章节事实账本/CH005.json",
    "latest_state_snapshot_ref": f"{PROJECT_REL}/状态快照/CH005_POST_STATE_20260718.md",
    "prose_production_status": "CH006_CONTRACT_CANDIDATE_REQUIRES_EXACT_MACHINE_AUTHORIZATION_BEFORE_DRAFT",
})

task = current["current_task"]
task.update({
    "canonical_formal_until": 5,
    "formal_until": 5,
    "prose_production_status": "CH006_CONTRACT_CANDIDATE_REQUIRES_EXACT_MACHINE_AUTHORIZATION_BEFORE_DRAFT",
})

protocol = current["short_command_protocol"]
protocol["current_required_terminal_state"] = "CH006_CONTRACT_AUTHORIZATION_OR_EXPLICIT_GATE_FAILURE"
write_json(CURRENT_PATH, current)

contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8-sig"))
contract["continuity_bindings"]["current"] = {
    "ref": "CURRENT.json",
    "git_blob_sha": git_blob(CURRENT_PATH),
}
write_json(CONTRACT_PATH, contract)

print(json.dumps({
    "result": "PASS",
    "current_blob_sha": git_blob(CURRENT_PATH),
    "contract_blob_sha": git_blob(CONTRACT_PATH),
}, ensure_ascii=False, indent=2))
