#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regression tests for prewrite authorization and long-run continuity gates.

Runs without pytest so GitHub Actions can execute it directly. The synthetic
fixtures cover candidate validation, exact receipt promotion, stable routing,
ruleset binding, stale authority bindings, forgotten open debts, unregistered
foreshadowing, and periodic gates at 10 chapters, a volume boundary, 100
chapters, and 300 chapters.
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from validate_prewrite_contract_gate import git_blob_sha, validate_prewrite

PROJECT_REL = "novels/测试长篇"
CONTRACT_REL = "章节合同/CH{chapter:03d}_CONTRACT.json"
VOLUME_ENDS = [35, 70, 108, 145, 185, 225, 265, 310]
OPEN_DEBT = "前章留下的未结证据必须在下一章合同中显式继承。"
RULESET_ID = "TEST_RULESET_V14"
RULESET_SHA = "0123456789abcdef0123456789abcdef01234567"


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def volume_for(chapter: int) -> tuple[int, int, int]:
    start = 1
    for index, end in enumerate(VOLUME_ENDS, start=1):
        if chapter <= end:
            return index, start, end
        start = end + 1
    raise AssertionError(chapter)


def make_cycle_registry(root: Path, project: Path, formal_until: int, evidence_keys: list[str]) -> None:
    evidence: dict[str, Any] = {}
    for key in evidence_keys:
        path = project / f"检查点/LONG_RUN_{formal_until:03d}_{key}.json"
        write_json(path, {"gate": key, "through_chapter": formal_until, "result": "PASS"})
        evidence[key] = {"ref": str(path.relative_to(root)), "git_blob_sha": git_blob_sha(path)}
    records = []
    if evidence:
        records.append({"through_chapter": formal_until, "evidence": evidence})
    write_json(
        project / "工程元数据/LONG_RUN_CHECKPOINT_REGISTRY.json",
        {
            "schema_version": "1.0",
            "registry_id": "SYNTHETIC_LONG_RUN_REGISTRY",
            "project_id": "synthetic-long-run-001",
            "formal_until": formal_until,
            "records": records,
        },
    )


def required_cycle_evidence(formal_until: int) -> list[str]:
    keys: list[str] = []
    if formal_until and formal_until % 10 == 0:
        keys.append("local_audit")
    if formal_until and formal_until % 100 == 0:
        keys.append("global_audit")
    if formal_until in VOLUME_ENDS:
        keys.append("volume_convergence")
    if formal_until == 310:
        keys.append("final_book_audit")
    if formal_until:
        if formal_until % 100 == 0 or formal_until in VOLUME_ENDS or formal_until == 310:
            keys.append("full_recovery")
        elif formal_until % 10 == 0:
            keys.append("state_snapshot")
        elif formal_until % 5 == 0:
            keys.append("light_checkpoint")
    return keys


def build_fixture(formal_until: int, include_cycle_evidence: bool = True) -> tuple[Path, Path, str]:
    temp = Path(tempfile.mkdtemp(prefix="prewrite-long-run-"))
    root = temp
    project = root / PROJECT_REL
    next_chapter = formal_until + 1
    chapter_id = f"CH{next_chapter:03d}"
    contract_rel = CONTRACT_REL.format(chapter=next_chapter)
    stable_action = f"RUN_{chapter_id}_PREWRITE_GATE_THEN_DRAFT_IF_AUTHORIZED"

    config_path = root / "workflow/v2.2-LTS/PREWRITE_CONTRACT_AND_LONG_RUN_GATE.json"
    write_json(
        config_path,
        {
            "schema_version": "1.0",
            "gate_id": "PREWRITE_CONTRACT_AND_LONG_RUN_CONTINUITY_V1",
            "candidate_statuses": ["CANDIDATE_PENDING_MACHINE_VALIDATION"],
            "candidate_alignment_statuses": ["PENDING_MACHINE_VALIDATION", "PASS_CANDIDATE_REQUIRES_RUNTIME"],
            "ready_statuses": ["READY_TO_WRITE"],
            "required_continuity_bindings": [
                "current", "project", "router", "master_plan_lock", "volume_plan",
                "latest_commit", "latest_ledger", "latest_state_snapshot", "hot_state",
                "foreshadow_registry", "knowledge_authority", "long_run_checkpoint_registry",
            ],
        },
    )

    write_text(project / "00_作品总控.md", "# 测试长篇\n\n当前流程只认工程权威文件。\n")
    write_json(project / "工程元数据/PROJECT_LAYOUT.json", {"workflow_router_path": "00_作品总控.md"})

    volume_refs: list[str] = []
    start = 1
    for index, end in enumerate(VOLUME_ENDS, start=1):
        ref = f"L1_卷层/VOL{index:02d}_测试卷.md"
        volume_refs.append(ref)
        lines = [f"# VOL{index:02d} 测试卷", ""]
        for chapter in range(start, end + 1):
            lines.append(f"- CH{chapter:03d}｜3000—3500字：第{chapter}章锁定任务。")
        write_text(project / ref, "\n".join(lines) + "\n")
        start = end + 1

    write_json(
        project / "工程元数据/MASTER_PLAN_LOCK.json",
        {
            "schema_version": "1.0",
            "project_id": "synthetic-long-run-001",
            "status": "HUMAN_CONFIRMED_LOCKED",
            "volume_plan_refs": volume_refs,
            "planned_total_chapters": 310,
            "target_length_measurement": "body_non_whitespace_chinese_chars",
        },
    )
    write_json(
        project / "00_PROJECT.json",
        {
            "schema_version": "1.0",
            "project_id": "synthetic-long-run-001",
            "formal_until": formal_until,
            "next_action": stable_action,
            "master_plan_lock_ref": "工程元数据/MASTER_PLAN_LOCK.json",
            "effective_ruleset_id": RULESET_ID,
            "effective_ruleset_manifest_blob_sha": RULESET_SHA,
        },
    )

    latest = f"CH{formal_until:03d}"
    write_json(project / f"提交事务/COMMIT_{latest}_R1.json", {"chapter": latest, "status": "COMMITTED"})
    write_json(
        project / f"章节事实账本/{latest}.json",
        {"chapter": latest, "status": "COMMITTED", "open_debts": [OPEN_DEBT]},
    )
    write_text(project / f"状态快照/{latest}_POST.md", f"# {latest} 后状态\n")
    hot_start = ((next_chapter - 1) // 10) * 10 + 1
    hot_end = hot_start + 9
    hot_ref = f"L4_热状态/HOT_CH{hot_start:03d}_CH{hot_end:03d}.md"
    write_text(project / hot_ref, f"# HOT_CH{hot_start:03d}_CH{hot_end:03d}\n")
    write_text(project / "04_伏笔与谜题库.md", "# 伏笔库\n\nM001 F010 F011 F012 F013\n")
    write_text(project / "06_人物认知权限.md", "# 人物认知权限\n\n禁止角色越权知情。\n")

    evidence_keys = required_cycle_evidence(formal_until) if include_cycle_evidence else []
    make_cycle_registry(root, project, formal_until, evidence_keys)

    volume_index, _, _ = volume_for(next_chapter)
    volume_ref = f"L1_卷层/VOL{volume_index:02d}_测试卷.md"
    current = {
        "system": {
            "active_project_id": "synthetic-long-run-001",
            "active_project_path": PROJECT_REL,
            "effective_ruleset_id": RULESET_ID,
            "effective_ruleset_manifest_blob_sha": RULESET_SHA,
        },
        "current_task": {
            "project_id": "synthetic-long-run-001",
            "project_path": PROJECT_REL,
            "formal_until": formal_until,
            "next_action": stable_action,
            "effective_ruleset_id": RULESET_ID,
            "effective_ruleset_manifest_sha": RULESET_SHA,
            "latest_commit_ref": f"{PROJECT_REL}/提交事务/COMMIT_{latest}_R1.json",
            "latest_chapter_ledger_ref": f"{PROJECT_REL}/章节事实账本/{latest}.json",
            "latest_state_snapshot_ref": f"{PROJECT_REL}/状态快照/{latest}_POST.md",
            "latest_hot_state_ref": f"{PROJECT_REL}/{hot_ref}",
        },
    }
    write_json(root / "CURRENT.json", current)

    contract = {
        "schema_version": "1.0",
        "project_id": "synthetic-long-run-001",
        "chapter_id": chapter_id,
        "status": "CANDIDATE_PENDING_MACHINE_VALIDATION",
        "master_plan_lock_ref": "工程元数据/MASTER_PLAN_LOCK.json",
        "volume_plan_ref": volume_ref,
        "planned_chapter_id": chapter_id,
        "planned_chapter_summary": f"第{next_chapter}章锁定任务。",
        "planned_target_length": {"min": 3000, "max": 3500, "measurement": "body_non_whitespace_chinese_chars"},
        "plan_alignment_status": "PASS_CANDIDATE_REQUIRES_RUNTIME",
        "target_body_chars_min": 3000,
        "target_body_chars_max": 3500,
        "effective_ruleset_id": RULESET_ID,
        "effective_ruleset_manifest_sha": RULESET_SHA,
        "inherited_open_debts": [OPEN_DEBT],
        "mystery_mode": "FAIR_PLAY_ACTIVE",
        "mystery_refs": ["M001", "F010"],
        "fairness_support_refs": ["F011"],
        "no_new_unregistered_truth": True,
    }

    refs = {
        "current": root / "CURRENT.json",
        "project": project / "00_PROJECT.json",
        "router": project / "00_作品总控.md",
        "master_plan_lock": project / "工程元数据/MASTER_PLAN_LOCK.json",
        "volume_plan": project / volume_ref,
        "latest_commit": project / f"提交事务/COMMIT_{latest}_R1.json",
        "latest_ledger": project / f"章节事实账本/{latest}.json",
        "latest_state_snapshot": project / f"状态快照/{latest}_POST.md",
        "hot_state": project / hot_ref,
        "foreshadow_registry": project / "04_伏笔与谜题库.md",
        "knowledge_authority": project / "06_人物认知权限.md",
        "long_run_checkpoint_registry": project / "工程元数据/LONG_RUN_CHECKPOINT_REGISTRY.json",
    }
    contract["continuity_bindings"] = {
        key: {"ref": str(path.relative_to(root)), "git_blob_sha": git_blob_sha(path)}
        for key, path in refs.items()
    }
    write_json(project / contract_rel, contract)
    return root, project, contract_rel


def assert_pass_candidate(formal_until: int) -> None:
    root, _, contract_rel = build_fixture(formal_until)
    payload = validate_prewrite(root, PROJECT_REL, contract_rel)
    assert payload["result"] == "PASS", payload["blocking_codes"]
    assert payload["write_authorized"] is False


def test_exact_receipt_promotion() -> None:
    root, project, contract_rel = build_fixture(4)
    candidate = validate_prewrite(root, PROJECT_REL, contract_rel)
    assert candidate["result"] == "PASS"
    receipt = project / "audits/CONTRACT_PREWRITE_VALIDATION_CH005.json"
    candidate["source"] = {
        "provider": "GitHub Actions",
        "workflow_run_id": 12345,
        "head_sha": "a" * 40,
        "artifact_id": 67890,
        "artifact_digest": "sha256:" + "b" * 64,
    }
    write_json(receipt, candidate)
    contract_path = project / contract_rel
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    contract.update(
        {
            "status": "READY_TO_WRITE",
            "plan_alignment_status": "PASS",
            "validation_receipt_ref": str(receipt.relative_to(root)),
            "validated_candidate_contract_blob_sha": candidate["contract_blob_sha"],
            "validated_content_fingerprint": candidate["content_fingerprint"],
            "validation_workflow_run_id": 12345,
            "validation_head_sha": "a" * 40,
        }
    )
    write_json(contract_path, contract)
    ready = validate_prewrite(root, PROJECT_REL, contract_rel)
    assert ready["result"] == "PASS", ready["blocking_codes"]
    assert ready["write_authorized"] is True


def test_stale_hot_state_blocks() -> None:
    root, project, contract_rel = build_fixture(4)
    hot = next((project / "L4_热状态").glob("HOT_*.md"))
    hot.write_text(hot.read_text(encoding="utf-8") + "已变化\n", encoding="utf-8")
    payload = validate_prewrite(root, PROJECT_REL, contract_rel)
    assert payload["result"] == "BLOCKED"
    assert "CONTINUITY_BINDING:hot_state" in payload["blocking_codes"]


def test_forgotten_debt_blocks() -> None:
    root, project, contract_rel = build_fixture(4)
    path = project / contract_rel
    contract = json.loads(path.read_text(encoding="utf-8"))
    contract["inherited_open_debts"] = []
    write_json(path, contract)
    payload = validate_prewrite(root, PROJECT_REL, contract_rel)
    assert "OPEN_DEBTS_INHERITED" in payload["blocking_codes"]


def test_unregistered_foreshadow_blocks() -> None:
    root, project, contract_rel = build_fixture(4)
    path = project / contract_rel
    contract = json.loads(path.read_text(encoding="utf-8"))
    contract["mystery_refs"].append("F999")
    write_json(path, contract)
    payload = validate_prewrite(root, PROJECT_REL, contract_rel)
    assert "MYSTERY_REFS_REGISTERED" in payload["blocking_codes"]


def test_stale_route_blocks() -> None:
    root, _, contract_rel = build_fixture(4)
    current_path = root / "CURRENT.json"
    current = json.loads(current_path.read_text(encoding="utf-8"))
    current["current_task"]["next_action"] = "BUILD_CH005_CONTRACT_FROM_LOCKED_VOL01_PLAN"
    write_json(current_path, current)
    payload = validate_prewrite(root, PROJECT_REL, contract_rel)
    assert "STABLE_PREWRITE_ROUTE_MATCH" in payload["blocking_codes"]


def test_ruleset_mismatch_blocks() -> None:
    root, project, contract_rel = build_fixture(4)
    path = project / contract_rel
    contract = json.loads(path.read_text(encoding="utf-8"))
    contract["effective_ruleset_id"] = "STALE_RULESET"
    write_json(path, contract)
    payload = validate_prewrite(root, PROJECT_REL, contract_rel)
    assert "RULESET_ID_CONSISTENT" in payload["blocking_codes"]


def test_receipt_provenance_blocks() -> None:
    root, project, contract_rel = build_fixture(4)
    candidate = validate_prewrite(root, PROJECT_REL, contract_rel)
    receipt = project / "audits/CONTRACT_PREWRITE_VALIDATION_CH005.json"
    candidate["source"] = {"provider": "MANUAL", "workflow_run_id": 0}
    write_json(receipt, candidate)
    path = project / contract_rel
    contract = json.loads(path.read_text(encoding="utf-8"))
    contract.update(
        {
            "status": "READY_TO_WRITE",
            "plan_alignment_status": "PASS",
            "validation_receipt_ref": str(receipt.relative_to(root)),
            "validated_candidate_contract_blob_sha": candidate["contract_blob_sha"],
            "validated_content_fingerprint": candidate["content_fingerprint"],
            "validation_workflow_run_id": 0,
            "validation_head_sha": "",
        }
    )
    write_json(path, contract)
    payload = validate_prewrite(root, PROJECT_REL, contract_rel)
    assert "RECEIPT_SOURCE_GITHUB_ACTIONS" in payload["blocking_codes"]
    assert "RECEIPT_ARTIFACT_PROVENANCE" in payload["blocking_codes"]


def test_missing_cycle_evidence_blocks() -> None:
    for formal_until in (10, 35, 100, 300):
        root, _, contract_rel = build_fixture(formal_until, include_cycle_evidence=False)
        payload = validate_prewrite(root, PROJECT_REL, contract_rel)
        assert payload["result"] == "BLOCKED", formal_until
        assert "CURRENT_CYCLE_RECORD_EXISTS" in payload["blocking_codes"], (formal_until, payload["blocking_codes"])


def main() -> int:
    assert_pass_candidate(4)
    test_exact_receipt_promotion()
    test_stale_hot_state_blocks()
    test_forgotten_debt_blocks()
    test_unregistered_foreshadow_blocks()
    test_stale_route_blocks()
    test_ruleset_mismatch_blocks()
    test_receipt_provenance_blocks()
    for formal_until in (10, 35, 100, 300):
        assert_pass_candidate(formal_until)
    test_missing_cycle_evidence_blocks()
    print(
        json.dumps(
            {
                "result": "PASS",
                "scenarios": [
                    "candidate_validates_without_write_authorization",
                    "exact_github_actions_receipt_promotes_ready_to_write",
                    "stale_hot_state_blocks",
                    "forgotten_open_debt_blocks",
                    "unregistered_foreshadow_blocks",
                    "stale_route_blocks",
                    "ruleset_mismatch_blocks",
                    "manual_or_incomplete_receipt_provenance_blocks",
                    "chapter_10_cycle_enforced",
                    "volume_end_cycle_enforced",
                    "chapter_100_cycle_enforced",
                    "chapter_300_cycle_enforced"
                ]
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
