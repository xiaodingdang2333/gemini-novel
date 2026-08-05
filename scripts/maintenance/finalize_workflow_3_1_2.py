#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET_VERSION = "3.1.2"
TARGET_RULESET_ID = "NOVEL_WORKFLOW_3_1_2_EFFECTIVE_RULESET_20260805"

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


def update_human_entry() -> bool:
    path = ROOT / "workflow/current/WORKFLOW_CURRENT.md"
    text = path.read_text(encoding="utf-8")
    original = text
    text = text.replace(
        "# 小说生产流程 3.1.1（当前唯一人类入口）",
        "# 小说生产流程 3.1.2（当前唯一人类入口）",
        1,
    )
    text = text.replace(
        "历史流程、旧脚本和历史回执只用于核对，不得覆盖当前权威。3.1.1 是 3.1.0 的兼容可靠性补丁；3.1.0 新建项目继续保留全部新项目质量门禁，不因补丁升级降级为旧项目。",
        "历史流程、旧脚本和历史回执只用于核对，不得覆盖当前权威。3.1.2 是兼容可靠性补丁；3.1.0、3.1.1 新建项目继续保留全部新项目质量门禁，不因补丁升级降级为旧项目。",
        1,
    )
    marker = "## 3.1.2 外部审稿依赖与维护边界"
    if marker not in text:
        text = text.rstrip() + "\n\n" + marker + "\n\n" + (
            "- 稀疏隔离审稿仍优先使用经过校准的服务器 Codex。若同一候选正文和审稿命令出现执行器依赖失败，服务器本地熔断器立即打开；在人工重置前，同一指纹不得再次调用模型。\n"
            "- 只有存在真实 Codex 依赖失败码、用户对精确候选范围与哈希作出明确授权时，才允许 Web ChatGPT 完成同六维度降级审稿。该回执必须标明 `WEB_CHATGPT_APPROVED_FALLBACK`、`context_isolation=false`、`repository_access=true`，不得冒充 Codex 或声称上下文隔离。\n"
            "- Web fallback 授权和审稿回执都绑定 review reason、章节 SHA256、批次 SHA256、项目要求 SHA256；审稿回执还必须绑定授权文件 SHA256。正文或授权发生变化后旧证据失效。\n"
            "- 正常章节生产不得自行修改 canonical workflow、运行时或测试来修复未知故障。已知基础设施问题只走既定确定性恢复路径；未知流程或基础设施缺陷返回 `MAINTENANCE_REQUIRED` 并停止生产，维护工作必须在独立分支或明确维护会话中完成和验证后再恢复。\n"
        )
    if text != original:
        path.write_text(text.rstrip() + "\n", encoding="utf-8")
        return True
    return False


def main() -> int:
    updated: list[str] = []

    version_path = ROOT / "VERSION.json"
    version = load(version_path)
    version["canonical_workflow_version"] = TARGET_VERSION
    version["release_type"] = "PATCH"
    version["released_at"] = "2026-08-05"
    version["effective_ruleset_id"] = TARGET_RULESET_ID
    version["previous_canonical_version"] = "3.1.1"
    version["compatibility"] = "BACKWARD_COMPATIBLE_RELIABILITY_HARDENING"
    version.setdefault("intent_routing", {}).setdefault("long_novel", {})["workflow_version"] = TARGET_VERSION
    version["compatible_project_workflow_versions"] = append_unique(list(version.get("compatible_project_workflow_versions") or []), TARGET_VERSION)
    version["new_project_quality_workflow_versions"] = append_unique(list(version.get("new_project_quality_workflow_versions") or []), TARGET_VERSION)
    version["compatible_project_ruleset_ids"] = append_unique(list(version.get("compatible_project_ruleset_ids") or []), TARGET_RULESET_ID)
    patch_features = list(version.get("patch_features") or [])
    for feature in [
        "open a server-local circuit breaker after isolated-review executor dependency failures so the same candidate does not repeatedly consume model quota",
        "allow an explicitly owner-approved hash-bound Web ChatGPT sparse-review fallback while truthfully recording that it is not context-isolated and is not Codex",
        "separate chapter production recovery from canonical workflow maintenance so unknown defects fail closed with maintenance-required status instead of expanding into open-ended self-repair",
    ]:
        patch_features = append_unique(patch_features, feature)
    version["patch_features"] = patch_features
    version["project_compatibility_policy"] = "3.0.1 historical evidence remains valid; projects created under 3.1.0 or 3.1.1 retain all new-project quality gates under 3.1.2; 3.1.2 changes external-review resilience and production-maintenance isolation without retroactively invalidating valid prose evidence."
    write(version_path, version); updated.append("VERSION.json")

    current_path = ROOT / "CURRENT.json"
    current = load(current_path)
    current.setdefault("system", {})["workflow_version"] = TARGET_VERSION
    current.setdefault("quality_extension", {})["owner_approved_web_review_fallback"] = True
    current["quality_extension"]["web_fallback_context_isolated"] = False
    current["quality_extension"]["isolated_review_circuit_breaker"] = "MANUAL_RESET_AFTER_DEPENDENCY_FAILURE"
    current.setdefault("reliability_hardening", {})["production_maintenance_boundary"] = "FAIL_CLOSED_TO_MAINTENANCE_REQUIRED_STATUS"
    current["reliability_hardening"]["same_candidate_model_retry_after_dependency_failure"] = "FORBIDDEN_UNTIL_BREAKER_RESET"
    current["updated_at"] = datetime.now(timezone.utc).isoformat()
    write(current_path, current); updated.append("CURRENT.json")

    machine_path = ROOT / "workflow/current/WORKFLOW_CURRENT.json"
    machine = load(machine_path)
    machine["workflow_version"] = TARGET_VERSION
    project_requirements = machine.setdefault("project_requirements", {})
    project_requirements["new_project_quality_family"] = append_unique(list(project_requirements.get("new_project_quality_family") or []), TARGET_VERSION)
    isolated = machine.setdefault("quality_extension", {}).setdefault("isolated_codex_review", {})
    isolated["owner_approved_web_chatgpt_fallback"] = True
    isolated["web_fallback_context_isolated"] = False
    isolated["external_dependency_circuit_breaker"] = "MANUAL_RESET_REQUIRED"
    reliability = machine.setdefault("reliability_hardening", {})
    reliability["isolated_review_circuit_breaker"] = True
    reliability["production_maintenance_boundary"] = "MAINTENANCE_REQUIRED_STATUS"
    write(machine_path, machine); updated.append("workflow/current/WORKFLOW_CURRENT.json")

    registry_path = ROOT / "workflow/PROJECT_REGISTRY.json"
    registry = load(registry_path)
    registry["workflow_version"] = TARGET_VERSION
    write(registry_path, registry); updated.append("workflow/PROJECT_REGISTRY.json")

    layout_path = ROOT / "workflow/current/PROJECT_LAYOUT_STANDARD.json"
    layout = load(layout_path)
    current_profile = (layout.get("profiles") or {}).get("CURRENT") or {}
    selection = current_profile.get("selection")
    if isinstance(selection, str) and "3.1.0 and 3.1.1-created projects" in selection:
        current_profile["selection"] = selection.replace(
            "3.1.0 and 3.1.1-created projects",
            "3.1.0, 3.1.1 and 3.1.2-created projects",
        )
    write(layout_path, layout)

    if update_human_entry():
        updated.append("workflow/current/WORKFLOW_CURRENT.md")

    for ref in CURRENT_POLICY_FILES:
        path = ROOT / ref
        if not path.is_file():
            raise SystemExit(f"missing current policy: {ref}")
        payload = load(path)
        if "workflow_version" not in payload:
            raise SystemExit(f"current policy lacks top-level workflow_version: {ref}")
        if payload.get("workflow_version") != TARGET_VERSION:
            payload["workflow_version"] = TARGET_VERSION
            write(path, payload)
            if ref not in updated:
                updated.append(ref)

    subprocess.check_call([
        sys.executable,
        str(ROOT / "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"),
        "--root", str(ROOT),
    ], cwd=ROOT)

    ruleset = load(ROOT / "workflow/current/EFFECTIVE_RULESET.json")
    if ruleset.get("workflow_version") != TARGET_VERSION:
        raise SystemExit("effective ruleset version was not rebuilt")
    if ruleset.get("ruleset_id") != TARGET_RULESET_ID:
        raise SystemExit("effective ruleset id was not rebuilt")

    print(json.dumps({
        "result": "PASS",
        "workflow_version": TARGET_VERSION,
        "updated_files": updated,
        "effective_ruleset_id": ruleset["ruleset_id"],
        "required_rule_file_count": ruleset["required_rule_file_count"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
