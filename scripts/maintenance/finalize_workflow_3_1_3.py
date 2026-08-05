#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET_VERSION = "3.1.3"
TARGET_RULESET_ID = "NOVEL_WORKFLOW_3_1_3_EFFECTIVE_RULESET_20260805"

CURRENT_POLICY_FILES = [
    "workflow/current/ACTIVE_WORKFLOW_ALLOWLIST.json",
    "workflow/current/LONG_BATCH_EXECUTION_POLICY.json",
    "workflow/current/LONGFORM_OPENING_TRACTION_POLICY.json",
    "workflow/current/MACHINE_GATES.json",
    "workflow/current/SYNOPSIS_GATE.json",
    "workflow/current/CHAPTER_PIPELINE.json",
    "workflow/current/QUALITY_CYCLE_POLICY.json",
    "workflow/current/AI_TEXTURE_SCAN_POLICY.json",
    "workflow/current/WORKFLOW_STATE_MACHINE.json",
    "workflow/current/ISOLATED_CODEX_REVIEW_POLICY.json",
    "workflow/current/NUMERIC_AND_PUBLICATION_INTEGRITY_POLICY.json",
    "workflow/current/ENGLISH_NATIVE_REVIEW_POLICY.json",
    "workflow/current/RELIABILITY_HARDENING_POLICY.json",
    "workflow/current/WORKFLOW_MIGRATION_POLICY.json",
    "workflow/current/PROJECT_LAYOUT_STANDARD.json",
]


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_unique(values: list, item: str) -> list:
    return values if item in values else [*values, item]


def add_migration_path(policy: dict, from_version: str) -> None:
    catalog = policy.setdefault("migration_catalog", [])
    if any(row.get("from") == from_version and row.get("to") == TARGET_VERSION for row in catalog if isinstance(row, dict)):
        return
    catalog.append({
        "from": from_version,
        "to": TARGET_VERSION,
        "scope": "ACTIVE_PROJECT_ON_NEXT_TOUCH",
        "actions": [
            "verify_current_layout_and_integrity",
            "verify_promotion_derived_evidence_consistency",
            "write_workflow_migration_receipt",
            "rerun_project_layout_validation",
            "rerun_full_workflow_validation"
        ],
        "preserve": [
            "project_workflow_version",
            "immutable_prewrite_contracts_and_authorizations",
            "historical_prose_evidence",
            "master_plan_lock",
            "publication_lock"
        ]
    })


def update_schema_enums(path: Path) -> None:
    payload = load(path)

    def walk(value):
        if isinstance(value, dict):
            enum = value.get("enum")
            if isinstance(enum, list) and any(str(item).startswith("3.1.") for item in enum):
                value["enum"] = append_unique(enum, TARGET_VERSION)
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(payload)
    write(path, payload)


def update_human_entry() -> None:
    path = ROOT / "workflow/current/WORKFLOW_CURRENT.md"
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        "# 小说生产流程 3.1.2（当前唯一人类入口）",
        "# 小说生产流程 3.1.3（当前唯一人类入口）",
        1,
    )
    marker = "## 3.1.3 晋升原子性与兼容证据"
    if marker not in text:
        text = text.rstrip() + "\n\n" + marker + "\n\n" + (
            "- 兼容 PATCH 不得要求历史不可变章节合同或写作授权伪装成当前 runtime 版本。合同/授权继续绑定项目自身 workflow authority；后置 evidence/transaction 允许绑定兼容 runtime patch，但必须保持精确章节、哈希和来源绑定。\n"
            "- 正式晋升只有在正文复制、PROJECT_STATE 全部游标推进、故事阶段 rollover、单章 ledger/transaction、due-cycle review 绑定、evidence index、continuity、numeric integrity 以及 post-promotion validators 全部 PASS 后，才允许形成远端提交。任一步失败必须恢复晋升前项目目录并禁止 push/main fast-forward。\n"
            "- 每5章、卷末、每100章的语义复核不得由确定性 promotion 代码伪造。应由 Web/人工审稿提前形成真实回执，promotion 只负责验证并绑定。\n"
            "- evidence bundle 同时保留历史 `quality_extension_evidence` 字段，并写入 canonical `quality_extension` 别名；历史文件不因字段统一而删除旧字段。\n"
        )
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def main() -> int:
    version_path = ROOT / "VERSION.json"
    version = load(version_path)
    version["canonical_workflow_version"] = TARGET_VERSION
    version["release_type"] = "PATCH"
    version["released_at"] = "2026-08-05"
    version["effective_ruleset_id"] = TARGET_RULESET_ID
    version["previous_canonical_version"] = "3.1.2"
    version["compatibility"] = "BACKWARD_COMPATIBLE_RELIABILITY_HARDENING"
    version.setdefault("intent_routing", {}).setdefault("long_novel", {})["workflow_version"] = TARGET_VERSION
    version["compatible_project_workflow_versions"] = append_unique(list(version.get("compatible_project_workflow_versions") or []), TARGET_VERSION)
    version["new_project_quality_workflow_versions"] = append_unique(list(version.get("new_project_quality_workflow_versions") or []), TARGET_VERSION)
    version["compatible_project_ruleset_ids"] = append_unique(list(version.get("compatible_project_ruleset_ids") or []), TARGET_RULESET_ID)
    for feature in [
        "validate immutable prewrite artifacts against project authority instead of forcing the active runtime patch onto historical evidence",
        "make formal promotion remote-atomic across project cursors, story-stage rollover, evidence bundle completion, ledgers, transactions, evidence index, continuity, numeric integrity and post-validation",
        "require real due-cycle semantic review receipts before a promotion commit and never synthesize semantic review PASS claims in deterministic code",
        "restore a project cache worktree to its exact pre-promotion project tree whenever post-promotion finalization fails"
    ]:
        version["patch_features"] = append_unique(list(version.get("patch_features") or []), feature)
    version["workflow_family_rule"] = "Only one active version is allowed inside each workflow family. Long-novel 3.1.3 and short-story 1.0 are separate intent-routed workflow families."
    version["project_compatibility_policy"] = "3.0.1 historical evidence remains valid; projects created under 3.1.0, 3.1.1 or 3.1.2 retain their project workflow authority under 3.1.3. Immutable prewrite artifacts are never rewritten only to match a runtime patch; compatible post-write evidence may record the runtime patch while preserving exact content bindings."
    write(version_path, version)

    current_path = ROOT / "CURRENT.json"
    current = load(current_path)
    current.setdefault("system", {})["workflow_version"] = TARGET_VERSION
    hardening = current.setdefault("reliability_hardening", {})
    hardening["promotion_remote_atomicity"] = "REQUIRED"
    hardening["promotion_post_validation"] = "PROJECT_STATE_CHAPTER_PIPELINE_AND_INTEGRITY_REQUIRED"
    hardening["promotion_failure_cache_policy"] = "RESTORE_PROJECT_TREE_BEFORE_RETURNING_ERROR"
    current["updated_at"] = datetime.now(timezone.utc).isoformat()
    write(current_path, current)

    machine_path = ROOT / "workflow/current/WORKFLOW_CURRENT.json"
    machine = load(machine_path)
    machine["workflow_version"] = TARGET_VERSION
    project_requirements = machine.setdefault("project_requirements", {})
    project_requirements["new_project_quality_family"] = append_unique(list(project_requirements.get("new_project_quality_family") or []), TARGET_VERSION)
    reliability = machine.setdefault("reliability_hardening", {})
    reliability["promotion_remote_atomicity"] = True
    reliability["promotion_story_stage_rollover"] = True
    reliability["promotion_post_validation"] = True
    reliability["immutable_artifact_patch_compatibility"] = True
    write(machine_path, machine)

    registry_path = ROOT / "workflow/PROJECT_REGISTRY.json"
    registry = load(registry_path)
    registry["workflow_version"] = TARGET_VERSION
    write(registry_path, registry)

    migration_path = ROOT / "workflow/current/WORKFLOW_MIGRATION_POLICY.json"
    migration = load(migration_path)
    migration["workflow_version"] = TARGET_VERSION
    migration["policy_id"] = "WORKFLOW_MIGRATION_POLICY_CURRENT_20260805_313"
    for source in ["3.0.1", "3.1.0", "3.1.1", "3.1.2"]:
        add_migration_path(migration, source)
    write(migration_path, migration)

    pipeline_path = ROOT / "workflow/current/CHAPTER_PIPELINE.json"
    pipeline = load(pipeline_path)
    pipeline["workflow_version"] = TARGET_VERSION
    pipeline["pipeline_id"] = "SINGLE_STATE_IMMUTABLE_TASK_ATOMIC_PROMOTION_POST_VALIDATION"
    steps = list(pipeline.get("steps") or [])
    if "VERIFY_DUE_CYCLE_REVIEW_WHEN_DUE" not in steps:
        try:
            idx = steps.index("ATOMIC_PROMOTION")
        except ValueError:
            idx = len(steps)
        steps.insert(idx, "VERIFY_DUE_CYCLE_REVIEW_WHEN_DUE")
    steps = ["ATOMIC_PROMOTION_WITH_POST_VALIDATION" if step == "ATOMIC_PROMOTION" else step for step in steps]
    steps = [step for step in steps if step != "DISPATCH_DUE_CYCLE_REVIEW"]
    pipeline["steps"] = steps
    rules = list(pipeline.get("current_chapter_binding_rules") or [])
    for rule in [
        "immutable_task_and_authorization_match_project_workflow_authority_not_runtime_patch",
        "post_write_evidence_and_transaction_runtime_authority_must_be_in_VERSION_compatible_sets",
        "due_cycle_semantic_review_receipts_exist_before_remote_promotion_commit",
        "promotion_post_validation_failure_restores_pre_promotion_project_tree"
    ]:
        rules = append_unique(rules, rule)
    pipeline["current_chapter_binding_rules"] = rules
    write(pipeline_path, pipeline)

    quality_path = ROOT / "workflow/current/QUALITY_CYCLE_POLICY.json"
    quality = load(quality_path)
    quality["workflow_version"] = TARGET_VERSION
    quality["due_review_timing"] = "WEB_OR_HUMAN_RECEIPT_REQUIRED_BEFORE_REMOTE_PROMOTION_COMMIT"
    quality["deterministic_promotion_may_fabricate_due_review"] = False
    write(quality_path, quality)

    reliability_path = ROOT / "workflow/current/RELIABILITY_HARDENING_POLICY.json"
    reliability_policy = load(reliability_path)
    reliability_policy["workflow_version"] = TARGET_VERSION
    reliability_policy["promotion_atomicity"] = {
        "remote_commit_only_after_full_finalize": True,
        "project_tree_rollback_on_failure": True,
        "state_stage_evidence_transaction_integrity_postcheck_required": True
    }
    write(reliability_path, reliability_policy)

    for ref in CURRENT_POLICY_FILES:
        path = ROOT / ref
        payload = load(path)
        if "workflow_version" in payload:
            payload["workflow_version"] = TARGET_VERSION
            write(path, payload)

    update_schema_enums(ROOT / "workflow/current/PROJECT_STATE.schema.json")
    update_schema_enums(ROOT / "server-integration/schemas/server-write-request.schema.json")
    server_schema_path = ROOT / "server-integration/schemas/server-write-request.schema.json"
    server_schema = load(server_schema_path)
    server_schema.setdefault("properties", {}).setdefault("workflow_version", {})["const"] = TARGET_VERSION
    server_schema["properties"].setdefault("quality_profile", {})["const"] = f"workflow-{TARGET_VERSION}-current"
    write(server_schema_path, server_schema)

    service_path = ROOT / "server-integration/systemd/novel-production-dispatcher.service"
    service = service_path.read_text(encoding="utf-8")
    service = service.replace("NOVEL_DISPATCHER_UNIT_CONTRACT=3.1.2", "NOVEL_DISPATCHER_UNIT_CONTRACT=3.1.3")
    service_path.write_text(service, encoding="utf-8")

    update_human_entry()

    subprocess.check_call([
        sys.executable,
        str(ROOT / "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"),
        "--root", str(ROOT),
    ], cwd=ROOT)

    ruleset = load(ROOT / "workflow/current/EFFECTIVE_RULESET.json")
    if ruleset.get("workflow_version") != TARGET_VERSION or ruleset.get("ruleset_id") != TARGET_RULESET_ID:
        raise SystemExit("effective ruleset was not rebuilt as 3.1.3")

    print(json.dumps({
        "result": "PASS",
        "workflow_version": TARGET_VERSION,
        "effective_ruleset_id": TARGET_RULESET_ID,
        "required_rule_file_count": ruleset["required_rule_file_count"]
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
