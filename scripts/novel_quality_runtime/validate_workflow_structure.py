from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from workflow_common import active_project_record, git_blob_sha_file, load_version, load_registry, read_json


def _leaf_paths(value: object, prefix: str = "") -> dict[str, object]:
    if isinstance(value, dict):
        result: dict[str, object] = {}
        for key, child in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            result.update(_leaf_paths(child, path))
        return result
    return {prefix: value}


def validate_current_policy(root: Path, current: dict[str, object]) -> None:
    """保持分支内动态路由可变，其余 CURRENT 字段必须与当前权威一致。"""
    policy = read_json(root / "workflow/current/CURRENT_CANONICAL_POLICY.json")
    if policy.get("workflow_version") != read_json(root / "VERSION.json").get("canonical_workflow_version"):
        fail("CURRENT_CANONICAL_POLICY_VERSION_MISMATCH")
    dynamic = set(policy.get("dynamic_leaf_allowlist") or [])
    expected = _leaf_paths(policy.get("canonical_current_fields") or {})
    actual = _leaf_paths(current)
    # A server-origin task needs explicit project-bound owner handoff evidence;
    # the ordinary web-origin default remains unchanged for all other projects.
    if actual.get("current_task.execution_owner") == "server_codex":
        project_ref = str(actual.get("current_task.project_path") or "")
        project = (root / project_ref).resolve()
        if not project_ref or not project.is_relative_to((root / "novels").resolve()):
            fail("SERVER_EXECUTION_PROJECT_PATH_INVALID")
        state_path = project / "工程元数据/PROJECT_STATE.json"
        manifest_path = project / "工程元数据/AUTOMATION_MANIFEST.json"
        if not state_path.is_file() or not manifest_path.is_file():
            fail("SERVER_EXECUTION_PROJECT_METADATA_MISSING")
        state = read_json(state_path)
        manifest = read_json(manifest_path)
        ref = str(state.get("execution_authorization_ref") or "")
        receipt = (project / ref).resolve()
        if not ref or not receipt.is_relative_to(project) or not receipt.is_file():
            fail("SERVER_EXECUTION_AUTHORIZATION_MISSING")
        auth = read_json(receipt)
        if (auth.get("project_id") != actual.get("current_task.project_id")
                or auth.get("authorized_executor") != "server_codex"
                or auth.get("status") != "USER_AUTHORIZED"
                or not str(auth.get("user_instruction") or "").strip()
                or manifest.get("semantic_review_executor") != "SERVER_CODEX"
                or state.get("execution_origin") != "server_codex"
                or state.get("execution_owner") != "server_codex"):
            fail("SERVER_EXECUTION_AUTHORIZATION_INVALID")
        expected["current_task.execution_origin"] = "server_codex"
        expected["current_task.execution_owner"] = "server_codex"
    unexpected = sorted(set(actual) - set(expected) - dynamic)
    missing = sorted(set(expected) - set(actual))
    mismatch = {
        path: {"expected": expected[path], "actual": actual.get(path)}
        for path in sorted(expected)
        if actual.get(path) != expected[path]
    }
    if unexpected or missing or mismatch:
        fail("CURRENT_CANONICAL_FIELDS_MISMATCH", {
            "unexpected_non_allowlisted_fields": unexpected,
            "missing_canonical_fields": missing,
            "mismatched_canonical_fields": mismatch,
        })


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def validate_chinese_first_policy(root: Path, version: dict[str, object]) -> None:
    """中文优先是长期流程约束；英文值仅保留为机器兼容代号。"""
    expected_human = "workflow/current/当前流程.md"
    expected_policy = "workflow/current/中文优先规范.json"
    expected_policy_human = "workflow/current/中文优先规范.md"

    if version.get("human_entry") != expected_human:
        fail("CHINESE_FIRST_HUMAN_ENTRY_MISMATCH", {"expected": expected_human, "actual": version.get("human_entry")})
    if version.get("chinese_first_policy") != expected_policy:
        fail("CHINESE_FIRST_POLICY_ROUTE_MISMATCH", {"expected": expected_policy, "actual": version.get("chinese_first_policy")})
    if version.get("chinese_first_policy_human") != expected_policy_human:
        fail("CHINESE_FIRST_POLICY_HUMAN_ROUTE_MISMATCH", {"expected": expected_policy_human, "actual": version.get("chinese_first_policy_human")})

    for ref in [expected_human, expected_policy, expected_policy_human]:
        if not (root / ref).is_file():
            fail("CHINESE_FIRST_REQUIRED_FILE_MISSING", ref)

    policy = read_json(root / expected_policy)
    required_true = [
        "新项目中文优先",
        "未来流程必须继承",
        "用户可见英文必须有中文解释",
        "用户状态汇报不得只输出英文代号",
    ]
    for key in required_true:
        if policy.get(key) is not True:
            fail("CHINESE_FIRST_REQUIRED_RULE_DISABLED", key)
    if policy.get("旧项目追溯改名") is not False or policy.get("历史证据允许改名") is not False:
        fail("CHINESE_FIRST_HISTORICAL_RENAME_PROTECTION_MISSING")
    future = policy.get("未来更新约束") or {}
    if future.get("允许因开发方便改回英文默认入口") is not False:
        fail("CHINESE_FIRST_FUTURE_REGRESSION_PROTECTION_MISSING")
    if future.get("取消或弱化规范需要用户明确批准") is not True:
        fail("CHINESE_FIRST_USER_APPROVAL_GUARD_MISSING")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--repository-only", action="store_true", help="Validate a fresh repository with no active novel; never a production preflight")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    version = load_version(root)
    workflow_version = version.get("canonical_workflow_version")
    if not isinstance(workflow_version, str) or not (re.fullmatch(r"3\.1\.\d+", workflow_version) or re.fullmatch(r"4\.[012]\.0", workflow_version)):
        fail("WORKFLOW_VERSION_FAMILY_MISMATCH", workflow_version)

    expected = {
        "workflow_storage_path": "workflow/current",
        "machine_entry": "workflow/current/WORKFLOW_CURRENT.json",
        "effective_ruleset_manifest": "workflow/current/EFFECTIVE_RULESET.json",
    }
    mismatched = {key: {"expected": value, "actual": version.get(key)} for key, value in expected.items() if version.get(key) != value}
    if mismatched:
        fail("VERSION_ROUTING_MISMATCH", mismatched)

    validate_chinese_first_policy(root, version)

    if args.repository_only:
        current = read_json(root / "CURRENT.json")
        registry = load_registry(root, current)
        system = current.get("system") or {}
        if any(system.get(key) is not None for key in ("active_project_id", "active_project_path", "project_state_ref")):
            fail("REPOSITORY_ONLY_REQUIRES_NO_ACTIVE_PROJECT")
        if registry.get("projects"):
            fail("REPOSITORY_ONLY_REQUIRES_EMPTY_PROJECT_REGISTRY")
        active = {}
    else:
        current, registry, active = active_project_record(root)
    validate_current_policy(root, current)
    system = current.get("system") or {}
    current_expected = {
        "workflow_version": workflow_version,
        "workflow_path": version["workflow_storage_path"],
        "human_entry": version["human_entry"],
        "machine_entry": version["machine_entry"],
        "effective_ruleset_manifest": version["effective_ruleset_manifest"],
    }
    current_mismatch = {key: {"expected": value, "actual": system.get(key)} for key, value in current_expected.items() if system.get(key) != value}
    if current_mismatch:
        fail("CURRENT_ROUTING_MISMATCH", current_mismatch)
    if (current.get("current_task") or {}).get("project_id") != system.get("active_project_id"):
        fail("CURRENT_TASK_ACTIVE_PROJECT_MISMATCH")
    task = current.get("current_task") or {}
    if task.get("project_path") != system.get("active_project_path"):
        fail("CURRENT_TASK_ACTIVE_PATH_MISMATCH")
    if task.get("project_state_ref") != system.get("project_state_ref"):
        fail("CURRENT_TASK_ACTIVE_STATE_REF_MISMATCH")
    if active.get("project_path") != system.get("active_project_path"):
        fail("ACTIVE_PROJECT_PATH_MISMATCH", {"registry": active.get("project_path"), "current": system.get("active_project_path")})
    if active.get("project_state_ref") != system.get("project_state_ref"):
        fail("ACTIVE_PROJECT_STATE_REF_MISMATCH", {"registry": active.get("project_state_ref"), "current": system.get("project_state_ref")})

    registry_expected = {
        "workflow_version": workflow_version,
        "dynamic_state_policy": "ACTIVE_PROJECT_PROGRESS_LIVES_ONLY_IN_PROJECT_STATE",
        "layout_standard_ref": "workflow/current/PROJECT_LAYOUT_STANDARD.json",
        "synopsis_gate_ref": "workflow/current/SYNOPSIS_GATE.json",
        "effective_ruleset_ref": version["effective_ruleset_manifest"],
    }
    registry_mismatch = {key: {"expected": value, "actual": registry.get(key)} for key, value in registry_expected.items() if registry.get(key) != value}
    if registry_mismatch:
        fail("PROJECT_REGISTRY_ROUTING_MISMATCH", registry_mismatch)

    dynamic_progress_keys = {
        "formal_until", "draft_until", "last_formal_chapter", "last_fully_closed_chapter",
        "next_chapter", "next_action", "last_automation_fingerprint", "last_automation_range",
    }
    dynamic_leaks = []
    for project in registry.get("projects", []):
        if not isinstance(project, dict) or project.get("project_status") != "ACTIVE_PRODUCTION":
            continue
        leaked = sorted(dynamic_progress_keys.intersection(project))
        if leaked:
            dynamic_leaks.append({"project_id": project.get("project_id"), "fields": leaked})
    if dynamic_leaks:
        fail("ACTIVE_REGISTRY_DYNAMIC_STATE_FORBIDDEN", dynamic_leaks)

    machine = read_json(root / version["machine_entry"])
    if machine.get("workflow_version") != workflow_version or machine.get("status") != "CANONICAL_ACTIVE":
        fail("MACHINE_ENTRY_VERSION_OR_STATUS_MISMATCH")
    required_31_refs = {
        "ai_texture_scan_policy": "workflow/current/AI_TEXTURE_SCAN_POLICY.json",
        "isolated_agy_review_policy": "workflow/current/ISOLATED_AGY_REVIEW_POLICY.json",
        "project_requirements_policy": "workflow/current/PROJECT_REQUIREMENTS_POLICY.md",
        "current_canonical_policy": "workflow/current/CURRENT_CANONICAL_POLICY.json",
        "quality_extension_result_schema": "workflow/current/QUALITY_EXTENSION_RESULT.schema.json",
    }
    missing_31_refs = {key: value for key, value in required_31_refs.items() if machine.get(key) != value}
    if missing_31_refs:
        fail("WORKFLOW_3_1_POLICY_REFS_MISSING", missing_31_refs)

    reliability = machine.get("reliability_hardening")
    if not isinstance(reliability, dict):
        fail("WORKFLOW_3_1_RELIABILITY_POLICY_MISSING")
    reliability_expected = {
        "clean_diverged_dispatcher_worktree": "AUTO_REBUILD",
        "dirty_diverged_dispatcher_worktree": "FAIL_CLOSED_PRESERVE",
        "active_dynamic_state_source": "PROJECT_STATE_ONLY",
        "web_evidence_binding_source": "SERVER_DETERMINISTIC_CURRENT_DRAFT_BYTES",
        "post_incident_process_review": "REQUIRED_AFTER_RESOLUTION",
        "workflow_change_requires_user_approval": True,
    }
    reliability_mismatch = {key: {"expected": value, "actual": reliability.get(key)} for key, value in reliability_expected.items() if reliability.get(key) != value}
    if reliability_mismatch:
        fail("WORKFLOW_3_1_RELIABILITY_POLICY_MISMATCH", reliability_mismatch)

    manifest_path = root / version["effective_ruleset_manifest"]
    ruleset = read_json(manifest_path)
    if ruleset.get("workflow_version") != workflow_version or ruleset.get("status") != "CANONICAL_ACTIVE":
        fail("RULESET_VERSION_OR_STATUS_MISMATCH")

    required = ruleset.get("required_rule_files") or []
    if ruleset.get("required_rule_file_count") != len(required) or not required:
        fail("RULESET_FILE_COUNT_MISMATCH", {"declared": ruleset.get("required_rule_file_count"), "actual": len(required)})
    missing = []
    stale = []
    for item in required:
        path = root / str(item.get("path") or "")
        if not path.is_file():
            missing.append(item.get("path"))
            continue
        actual = git_blob_sha_file(path)
        if item.get("git_blob_sha") != actual:
            stale.append({"path": item.get("path"), "expected": item.get("git_blob_sha"), "actual": actual})
    if missing:
        fail("REQUIRED_RULE_FILE_MISSING", missing)
    if stale:
        fail("RULESET_BLOB_BINDING_STALE", stale)

    authoritative_paths = [
        root / "VERSION.json", root / "CURRENT.json", root / "README.md", root / "workflow/PROJECT_REGISTRY.json",
        root / ".github/workflows/novel-workflow.yml", root / ".github/workflows/novel-layout-validation.yml",
        root / "scripts/validate_novel_project_layout.py",
    ]
    if not args.repository_only:
        active_project = root / active["project_path"]
        authoritative_paths.extend(active_project / ref for ref in (
            "00_PROJECT.json", "00_作品总控.md", "工程元数据/PROJECT_STATE.json",
            "工程元数据/PROJECT_LAYOUT.json", "工程元数据/PUBLICATION_PROFILE.json",
            "状态卡/PROJECT_STATUS_CARD.json",
        ))
    authoritative_paths.extend(path for path in (root / "workflow/current").glob("*") if path.is_file())
    authoritative_paths.extend(root / item["path"] for item in required if str(item.get("path", "")).startswith("scripts/novel_quality_runtime/"))
    forbidden_patterns = [r"workflow/v2\.2-LTS", r"validate_v16", r"V2_2_LTS_EFFECTIVE_RULESET", r"V16_SINGLE_DYNAMIC_SOURCE"]
    forbidden_hits = []
    self_path = Path(__file__).resolve()
    target_self_path = (root / "scripts/novel_quality_runtime/validate_workflow_structure.py").resolve()
    for path in dict.fromkeys(authoritative_paths):
        if path.resolve() in {self_path, target_self_path}:
            continue
        if not path.is_file() or path.suffix.lower() not in {".json", ".md", ".py", ".yml", ".yaml"}:
            continue
        text = path.read_text(encoding="utf-8-sig")
        for pattern in forbidden_patterns:
            if re.search(pattern, text):
                forbidden_hits.append({"path": path.relative_to(root).as_posix(), "pattern": pattern})
    if forbidden_hits:
        fail("ACTIVE_AUTHORITY_CONTAINS_LEGACY_ROUTE", forbidden_hits)

    print(json.dumps({
        "result": "PASS", "workflow_version": workflow_version, "ruleset_id": ruleset.get("ruleset_id"),
        "required_rule_files_checked": len(required), "active_project_id": system.get("active_project_id"),
        "validation_scope": "REPOSITORY_ONLY_NO_NOVEL" if args.repository_only else "FULL_ACTIVE_PROJECT",
        "active_project_authorities_scanned": 0 if args.repository_only else 6, "quality_extension": "BOUND_AND_ACTIVE",
        "reliability_hardening": f"{workflow_version}_ACTIVE", "中文优先规范": "已启用",
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
