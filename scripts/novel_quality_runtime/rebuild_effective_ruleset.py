#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

CURRENT_ADDITIONS = {
    "workflow/current/DUAL_ENDPOINT_TEN_CHAPTER_POLICY.json": "machine_policy",
    "workflow/current/LONG_TERM_MEMORY.schema.json": "schema",
    "workflow/current/BATCH_WORKING_MEMORY.schema.json": "schema",
    "workflow/current/GIT_REVIEW_RECEIPT.schema.json": "schema",
    "workflow/current/AUTOMATION_MANIFEST.schema.json": "schema",
    "workflow/current/AUTOMATION_STATUS.schema.json": "schema",
    "scripts/novel_automation/workflow_400_cycle.py": "runtime",
    "scripts/novel_automation/promotion.py": "runtime",
    "scripts/novel_quality_runtime/apply_four_zero_project_migration.py": "runtime",
    "tests/novel_automation/test_workflow_400_explicit_migration.py": "test",
    "tests/novel_automation/test_workflow_400_dual_endpoint.py": "test",
    "scripts/novel_quality_runtime/review_evidence.py": "runtime",
    "scripts/novel_quality_runtime/validate_quality_authority.py": "runtime",
    "scripts/novel_automation/semantic_evidence.py": "runtime",
    "tests/novel_automation/test_workflow_314_quality_convergence.py": "test",
    "scripts/market_kb_retrieval.py": "runtime",
    "scripts/novel_quality_runtime/market_kb_retrieval_common.py": "runtime",
    "scripts/novel_quality_runtime/validate_market_kb_reuse_gate.py": "runtime",
    "scripts/novel_quality_runtime/validate_market_kb_structured_teardowns.py": "runtime",
    "tests/novel_automation/test_workflow_314_market_kb_retrieval_reuse_gate.py": "test",
    "workflow/current/MARKET_KB_RETRIEVAL_AND_REUSE_GATE.json": "machine_gate",
    "workflow/current/MARKET_KB_RETRIEVAL_AND_REUSE_POLICY.md": "human_policy",
    "workflow/current/KB_RETRIEVAL_RECEIPT.schema.json": "schema",
    "workflow/current/KB_REUSE_OR_GAP_DECISION.schema.json": "schema",
    "workflow/current/KB_CONSUMPTION_RECEIPT.schema.json": "schema",
    "market-kb/BOOK_TEARDOWN.schema.json": "schema",
    "market-kb/SOURCE_QUALITY_MAP.schema.json": "schema",
    "market-kb/README.md": "human_market_kb_entry",
    "market-kb/01_SAMPLE_REGISTRY.json": "market_kb_foundation_registry",
    "market-kb/13_INCREMENTAL_SAMPLE_REGISTRY.json": "market_kb_incremental_registry",
    "workflow/current/STORY_STAGE_READER_EXPERIENCE.schema.json": "schema",
    "workflow/current/STORY_STAGE_READER_EXPERIENCE_POLICY.md": "human_policy",
    "scripts/novel_quality_runtime/reader_experience.py": "runtime",
    "tests/novel_automation/test_workflow_410_reader_experience.py": "test",
    "workflow/current/CHAPTER_TITLE_GATE.json": "machine_policy",
    "workflow/current/CHAPTER_TITLE_REVIEW.schema.json": "schema",
    "scripts/novel_automation/chapter_title_gate.py": "runtime",
    "tests/novel_automation/test_chapter_title_gate.py": "test",
    "tests/novel_automation/test_migrated_validator_compat.py": "test",
    "workflow/current/CHARACTER_NAME_GATE.json": "machine_gate",
    "workflow/current/CHARACTER_NAME_DECISION.schema.json": "schema",
    "workflow/current/CURRENT_CANONICAL_POLICY.json": "machine_policy",
    "scripts/novel_quality_runtime/validate_character_name_gate.py": "runtime",
    "tests/novel_automation/test_workflow_314_character_name_gate.py": "test",

    # Systemic promotion-guard closure. These files directly decide whether a
    # candidate chapter can advance, which review evidence is due, and whether a
    # promotion failure is visible to operators. They must therefore remain
    # cryptographically bound to the active canonical ruleset.
    "scripts/novel_automation/novel_dispatcher.py": "runtime",
    "scripts/novel_automation/prewrite_integrity.py": "runtime",
    "scripts/novel_automation/historical_contract_hash.py": "runtime",
    "scripts/novel_automation/promotion_preflight.py": "runtime",
    "scripts/novel_automation/validate_and_promote_project.py": "runtime",
    "tests/novel_automation/test_candidate_due_review_regressions.py": "test",
    "tests/novel_automation/test_preflight_status_regression.py": "test",
    "tests/novel_automation/test_prewrite_integrity_regressions.py": "test",
    "tests/novel_automation/test_promotion_preflight.py": "test",
    "tests/novel_automation/test_promotion_preflight_diagnostics.py": "test",

    # Semantic receipt authority closure. This validator decides whether Web
    # semantic evidence is admissible; its implementation and regression suite
    # are production gates and must not drift outside the effective ruleset.
    "scripts/novel_automation/git_review_receipt.py": "runtime",
    "tests/novel_automation/test_git_review_receipt.py": "test",

    # Explicit legacy-state safety migration. The transaction implementation,
    # receipt schema and regressions are part of the production gate itself.
    "scripts/novel_automation/project_state_publication_migration.py": "runtime",
    "workflow/current/PROJECT_STATE_PUBLICATION_MIGRATION.schema.json": "schema",
    "tests/novel_automation/test_project_state_publication_migration.py": "test",
    "tests/novel_automation/test_publication_package_compatibility.py": "test",

    # Complexity-convergence contract. These files define the Web/server split,
    # the derived user-visible state and the receipt writer that materializes it.
    # They are production authority and must never drift outside exact ruleset
    # closure simply because they are human-facing or orchestration helpers.
    "scripts/novel_automation/receipts.py": "runtime",
    "workflow/current/当前流程.md": "human_workflow_entry",
    "server-integration/README.md": "server_contract_human",
    "server-integration/SERVER_WORKER_RUNBOOK.md": "server_runbook",

    # P7 production-control-plane activation gate. The policy, validator, and
    # regressions decide whether a newly activated production project may enter
    # chapter production, so they are part of the canonical exact-blob closure.
    "workflow/current/PRODUCTION_CONTROL_PLANE_ACTIVATION_POLICY.json": "machine_policy",
    "workflow/current/PRODUCTION_CONTROL_PLANE_ACTIVATION_POLICY.md": "human_policy",
    "scripts/novel_automation/production_control_plane_activation.py": "runtime",
    "tests/novel_automation/test_production_control_plane_activation.py": "test",

    # Story-length decoupling and first-100k traction authority. These replace
    # total word/volume/chapter hard gates with an event-density and story-engine
    # planning gate for the opening 100k words.
    "workflow/current/FIRST_100K_STORY_ENGINE_POLICY.json": "machine_policy",
    "workflow/current/FIRST_100K_STORY_ENGINE.schema.json": "schema",
    "scripts/novel_quality_runtime/first_100k_story_engine.py": "runtime",
    "scripts/novel_quality_runtime/validate_first_100k_story_engine.py": "runtime",
    "tests/novel_automation/test_first_100k_story_engine.py": "test",

    # 2026-09-24 structural-quality hardening. These files close the exact
    # defects that allowed production metadata, stale formal-edit evidence,
    # policy-stale PASS receipts, and macro report/casebook/dossier repetition.
    "scripts/novel_automation/formal_change_gate.py": "runtime",
    "scripts/novel_automation/formal_edit_revalidation.py": "runtime",
    "scripts/novel_automation/quality_policy_rebaseline.py": "runtime",
    "workflow/current/FORMAL_EDIT_APPROVAL.schema.json": "schema",
    "workflow/current/FORMAL_EDIT_REVALIDATION.schema.json": "schema",
    "workflow/current/QUALITY_POLICY_REBASELINE.schema.json": "schema",
    "tests/novel_automation/test_formal_change_gate.py": "test",
    "tests/novel_automation/test_isolated_structural_audit.py": "test",
    "tests/novel_automation/test_quality_policy_rebaseline.py": "test",
    "tests/novel_automation/test_isolated_codex_cli.py": "test",
    "tests/novel_automation/test_isolated_review_resilience.py": "test",
    "tests/novel_automation/test_quality_extensions.py": "test",

    # Fresh 4.2.0 server-local native agy author and independent reviewer.
    "workflow/current/TARGET_EXECUTION_AUTHORITY.json": "machine_policy",
    "requirements-agy.txt": "runtime_dependency_contract",
    "scripts/novel_quality_runtime/validate_target_execution_authority.py": "runtime",
    "tests/novel_automation/test_target_execution_authority.py": "test",
    "workflow/current/ISOLATED_AGY_REVIEW_POLICY.json": "machine_policy",
    "workflow/current/ISOLATED_AGY_REVIEW_RECEIPT.schema.json": "schema",
    "workflow/current/AGY_SERVER_BATCH_POLICY.json": "machine_policy",
    "workflow/current/AGY_BATCH_PACKAGE.schema.json": "schema",
    ".agents/agents/novel-author.md": "agent_contract",
    ".agents/agents/novel-planner.md": "agent_contract",
    "scripts/novel_automation/agy_author_session.py": "runtime",
    "scripts/novel_automation/agy_author_transport.py": "runtime",
    "tests/novel_automation/test_agy_author_transport.py": "test",
    "scripts/novel_automation/agy_batch_intake.py": "runtime",
    "scripts/novel_automation/agy_batch_evidence.py": "runtime",
    "scripts/novel_automation/agy_calibration_archive.py": "runtime",
    "tests/novel_automation/test_agy_calibration_archive.py": "test",
    "tests/novel_automation/test_agy_batch_evidence.py": "test",
    "scripts/novel_quality_runtime/agy_isolated_process.py": "runtime",
    "scripts/novel_quality_runtime/isolated_agy_cli.py": "runtime",
    "tests/novel_automation/test_agy_author_contract.py": "test",
    "tests/novel_automation/test_agy_isolated_process.py": "test",

    # 4.2.0 direct Web-to-server five-chapter intake. These files are the
    # current candidate transport, authoritative server review/publish runtime,
    # input/output schemas and its end-to-end regression suite.
    "workflow/current/AGY_SERVER_BATCH_POLICY.json": "machine_policy",
    "workflow/current/AGY_BATCH_PACKAGE.schema.json": "schema",
    "workflow/current/SERVER_BATCH_REVIEW_RESULT.schema.json": "schema",
    "scripts/novel_automation/server_batch_intake.py": "runtime",
    "tests/novel_automation/test_server_batch_intake.py": "test",
    "scripts/novel_quality_runtime/pre_push_human_approval_gate.py": "runtime",
    "tests/novel_automation/test_pre_push_human_approval_gate.py": "test",
    "tests/novel_automation/test_human_approved_freeze.py": "test",
    "migration/OWNER_OPERATOR_DELEGATION.json": "owner_authority",
    "scripts/novel_quality_runtime/pin_agy_runtime.py": "runtime",
    "scripts/novel_automation/project_registry_lifecycle.py": "runtime",
    "tests/novel_automation/test_project_registry_lifecycle.py": "test",
    ".githooks/pre-push": "git_hook",
}
HISTORICAL_RELEASE_RE = re.compile(r"^scripts/maintenance/(?:finalize_workflow_3_1_|apply_workflow_3_1_)")
MUTABLE_OPERATIONAL_REFS = {
    "CURRENT.json",
    "workflow/CHARACTER_NAME_REGISTRY.json",
}


def git_blob_sha(path: Path) -> str:
    raw = path.read_bytes()
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--manifest", default="workflow/current/EFFECTIVE_RULESET.json")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    manifest_path = root / args.manifest
    version = json.loads((root / "VERSION.json").read_text(encoding="utf-8-sig"))
    payload = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    existing = {
        row["path"]: row for row in payload.get("required_rule_files", [])
        if isinstance(row, dict) and isinstance(row.get("path"), str)
        and not HISTORICAL_RELEASE_RE.search(row["path"])
        and row["path"] not in MUTABLE_OPERATIONAL_REFS
    }
    for path, role in CURRENT_ADDITIONS.items():
        existing[path] = {"path": path, "role": role}
    rows = []
    missing = []
    for ref in sorted(existing):
        target = root / ref
        if not target.is_file():
            missing.append(ref)
            continue
        row = dict(existing[ref])
        row["git_blob_sha"] = git_blob_sha(target)
        rows.append(row)
    if missing:
        raise SystemExit("Missing ruleset files: " + ", ".join(missing))
    payload["schema_version"] = "6.0"
    payload["ruleset_id"] = version["effective_ruleset_id"]
    payload["workflow_version"] = version["canonical_workflow_version"]
    payload["required_rule_files"] = rows
    payload["required_rule_file_count"] = len(rows)
    manifest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "result": "PASS",
        "workflow_version": payload["workflow_version"],
        "ruleset_id": payload["ruleset_id"],
        "required_rule_file_count": len(rows),
        "manifest": args.manifest,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
