#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

TARGET_VERSION = "3.1.3"
TARGET_RULESET_ID = "NOVEL_WORKFLOW_3_1_3_EFFECTIVE_RULESET_20260805"

ADDITIONS = {
    "workflow/current/AI_TEXTURE_SCAN_POLICY.json": "policy",
    "workflow/current/ISOLATED_CODEX_REVIEW_POLICY.json": "policy",
    "workflow/current/ISOLATED_CODEX_REVIEW_RECEIPT.schema.json": "schema",
    "workflow/current/WEB_ISOLATED_REVIEW_AUTHORIZATION.schema.json": "schema",
    "workflow/current/ISOLATED_WEB_REVIEW_RECEIPT.schema.json": "schema",
    "workflow/current/PROJECT_REQUIREMENTS_POLICY.md": "policy",
    "workflow/current/PROJECT_REQUIREMENTS.schema.json": "schema",
    "workflow/current/PROJECT_REQUIREMENTS_COMPLIANCE.schema.json": "schema",
    "workflow/current/QUALITY_EXTENSION_RESULT.schema.json": "schema",
    "workflow/current/CREATIVE_CORE.schema.json": "schema",
    "workflow/current/BOOK_VOICE_CARD.schema.json": "schema",
    "workflow/current/WEB_SESSION_HANDOFF.schema.json": "schema",
    "workflow/current/NEWS_CREATIVE_SEEDS.schema.json": "schema",
    "workflow/current/EDITORIAL_READINESS_REVIEW.schema.json": "schema",
    "workflow/current/NEW_PROJECT_AUTOMATION_MANIFEST.template.json": "template",
    "workflow/current/RELIABILITY_HARDENING_POLICY.json": "policy",
    "workflow/current/WORKFLOW_MIGRATION_POLICY.json": "policy",
    "workflow/current/MIGRATION_RECEIPT.schema.json": "schema",
    "scripts/maintenance/finalize_workflow_3_1_1.py": "release_runtime",
    "scripts/maintenance/finalize_workflow_3_1_2.py": "release_runtime",
    "scripts/maintenance/finalize_workflow_3_1_3.py": "release_runtime",
    "scripts/maintenance/apply_workflow_3_1_3_source_patch.py": "release_runtime",
    "scripts/maintenance/apply_workflow_3_1_3_followup_patch.py": "release_runtime",
    "scripts/maintenance/apply_workflow_3_1_3_snapshot_compat_patch.py": "release_runtime",
    "scripts/maintenance/apply_workflow_3_1_3_snapshot_identity_followup.py": "release_runtime",
    "scripts/maintenance/cleanup_remote_branches.py": "runtime",
    "scripts/novel_automation/quality_extension_common.py": "runtime",
    "scripts/novel_automation/ai_texture.py": "runtime",
    "scripts/novel_automation/project_requirements.py": "runtime",
    "scripts/novel_automation/isolated_review.py": "runtime",
    "scripts/novel_automation/isolated_review_resilience.py": "runtime",
    "scripts/novel_automation/quality_extensions.py": "runtime",
    "scripts/novel_automation/promotion_finalize.py": "runtime",
    "scripts/novel_automation/server_git_backend.py": "runtime",
    "scripts/novel_automation/server_entrypoint.py": "runtime",
    "scripts/novel_automation/server_preflight.py": "runtime",
    "scripts/novel_automation/batch_artifacts.py": "runtime",
    "scripts/novel_quality_runtime/scan_ai_texture.py": "runtime",
    "scripts/novel_quality_runtime/isolated_codex_cli.py": "runtime",
    "scripts/novel_quality_runtime/calibrate_isolated_reviewer.py": "runtime",
    "scripts/novel_quality_runtime/rebuild_effective_ruleset.py": "runtime",
    "scripts/novel_quality_runtime/run_editorial_readiness_review.py": "runtime",
    "scripts/novel_quality_runtime/validate_editorial_readiness_for_upload.py": "runtime",
    "scripts/novel_quality_runtime/validate_workflow.py": "runtime",
    "scripts/novel_quality_runtime/validate_workflow_structure.py": "runtime",
    "scripts/novel_quality_runtime/validate_project_state.py": "runtime",
    "scripts/novel_quality_runtime/validate_master_plan_lock.py": "runtime",
    "scripts/novel_quality_runtime/validate_longform_opening_traction.py": "runtime",
    "scripts/novel_quality_runtime/validate_long_batch_execution_policy.py": "runtime",
    "scripts/novel_quality_runtime/workflow_common.py": "runtime",
    "scripts/novel_quality_runtime/workflow_migration_check.py": "runtime",
    "scripts/novel_quality_runtime/apply_workflow_migration.py": "runtime",
    "scripts/validate_novel_project_layout.py": "runtime",
    "scripts/validate_server_integration_contracts_v31.py": "runtime",
    ".github/workflows/remote-branch-lifecycle.yml": "infrastructure_workflow",
    "server-integration/systemd/novel-production-dispatcher.service": "server_runtime",
    "server-integration/systemd/novel-production-dispatcher.env": "server_runtime",
    "tests/novel_automation/test_quality_extensions.py": "test",
    "tests/novel_automation/test_isolated_review_resilience.py": "test",
    "tests/novel_automation/test_quality_backend_paths.py": "test",
    "tests/novel_automation/test_quality_promotion.py": "test",
    "tests/novel_automation/test_editorial_readiness.py": "test",
    "tests/novel_automation/test_isolated_codex_cli.py": "test",
    "tests/novel_automation/test_locking_and_git_contract.py": "test",
    "tests/novel_automation/test_batch_artifacts.py": "test",
    "tests/novel_automation/test_server_preflight.py": "test",
    "tests/novel_automation/test_remote_branch_cleanup.py": "test",
    "tests/novel_automation/test_workflow_migration.py": "test",
    "tests/novel_automation/test_promotion_finalize.py": "test",
    "tests/novel_automation/test_workflow_313_snapshot_compatibility.py": "test"
}


def git_blob_sha(path: Path) -> str:
    raw = path.read_bytes()
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--manifest", default="workflow/current/EFFECTIVE_RULESET.json")
    args = parser.parse_args()
    root = Path(args.root).resolve(); manifest_path = root / args.manifest
    payload = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    existing = {row["path"]: row for row in payload.get("required_rule_files", []) if isinstance(row, dict) and isinstance(row.get("path"), str)}
    for path, role in ADDITIONS.items(): existing.setdefault(path, {"path": path, "role": role})
    rows = []; missing = []
    for path in sorted(existing):
        target = root / path
        if not target.is_file(): missing.append(path); continue
        row = dict(existing[path]); row["git_blob_sha"] = git_blob_sha(target); rows.append(row)
    if missing: raise SystemExit("Missing ruleset files: " + ", ".join(missing))
    payload["schema_version"] = "5.9"
    payload["ruleset_id"] = TARGET_RULESET_ID
    payload["workflow_version"] = TARGET_VERSION
    payload["required_rule_files"] = rows; payload["required_rule_file_count"] = len(rows)
    manifest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"result":"PASS","workflow_version":TARGET_VERSION,"ruleset_id":payload["ruleset_id"],"required_rule_file_count":len(rows),"manifest":args.manifest}, ensure_ascii=False))
    return 0


if __name__ == "__main__": raise SystemExit(main())
