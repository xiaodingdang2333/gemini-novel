#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET_VERSION = "3.1.4"
TARGET_RULESET = "NOVEL_WORKFLOW_3_1_4_EFFECTIVE_RULESET_20260805"
UNIT_CONTRACT = "novel-dispatcher-unit-v1"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def replace_once(path: Path, old: str, new: str) -> None:
    text = read(path)
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"CONVERGENCE_REPLACE_EXPECTED_ONCE:{path.relative_to(ROOT)}:{count}:{old[:120]!r}")
    write(path, text.replace(old, new, 1))


def insert_before(path: Path, marker: str, insertion: str) -> None:
    text = read(path)
    if marker not in text:
        raise SystemExit(f"CONVERGENCE_MARKER_MISSING:{path.relative_to(ROOT)}:{marker[:100]!r}")
    if insertion.strip() in text:
        raise SystemExit(f"CONVERGENCE_INSERT_ALREADY_PRESENT:{path.relative_to(ROOT)}")
    write(path, text.replace(marker, insertion + marker, 1))


def patch_git_review_receipt() -> None:
    path = ROOT / "scripts/novel_automation/git_review_receipt.py"
    replace_once(
        path,
        "from .semantic_review import SemanticReviewResult\n",
        "from .semantic_review import SemanticReviewResult\nfrom .semantic_evidence import validate_fact_delta\n",
    )
    replace_once(
        path,
        '        "review_execution", "dimensions", "findings", "owner_approval",\n',
        '        "review_execution", "dimensions", "fact_delta", "findings", "owner_approval",\n',
    )
    replace_once(
        path,
        '    if set(payload) - allowed_fields or payload.get("schema_version") != "2.0":\n        reasons.append("SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID")\n',
        '    schema_version = payload.get("schema_version")\n    if set(payload) - allowed_fields or schema_version not in {"2.0", "2.1"}:\n        reasons.append("SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID")\n    if schema_version == "2.0" and "fact_delta" in payload:\n        reasons.append("SEMANTIC_REVIEW_RECEIPT_SCHEMA_INVALID")\n',
    )
    marker = '    normalized = [message.casefold() for message in all_dimension_messages]\n'
    insertion = '''    if schema_version == "2.1":\n        if set(dimensions) != set(required_dimensions):\n            reasons.append("SEMANTIC_REVIEW_DIMENSION_SCOPE_NOT_EXACT")\n        reasons.extend(validate_fact_delta(payload.get("fact_delta")))\n\n'''
    insert_before(path, marker, insertion)
    replace_once(
        path,
        '        dimensions=dimensions,\n        receipt_path=str(path.relative_to(project_root).as_posix()),\n',
        '        dimensions=dimensions,\n        fact_delta=dict(payload["fact_delta"]) if schema_version == "2.1" else None,\n        receipt_path=str(path.relative_to(project_root).as_posix()),\n',
    )


def patch_quality_extensions() -> None:
    path = ROOT / "scripts/novel_automation/quality_extensions.py"
    old = '''    state_path = project_root / "工程元数据/QUALITY_REVIEW_STATE.json"\n    payload = _stable_json_write(state_path, payload)\n    return QualityExtensionResult("BLOCKED" if blockers else "PASS", tuple(dict.fromkeys(blockers)), tuple(dict.fromkeys(warnings)), payload)\n'''
    new = '''    # Immutable per-candidate receipt: objective evidence is never represented only by\n    # the mutable latest-state pointer. generated_at is excluded from the identity so\n    # rerunning an unchanged batch reuses the exact same receipt bytes/path.\n    immutable_payload = dict(payload)\n    immutable_payload.pop("generated_at", None)\n    receipt_key = _canonical_sha256(immutable_payload)[:16]\n    receipt_path = project_root / str(manifest["receipt_directory"]) / f"QUALITY_EXTENSION_{range_name}_{receipt_key}.json"\n    if receipt_path.is_file():\n        existing = _load_json(receipt_path)\n        if existing != immutable_payload:\n            raise RuntimeError(f"QUALITY_EXTENSION_IMMUTABLE_RECEIPT_COLLISION:{receipt_path.name}")\n    else:\n        _stable_json_write(receipt_path, immutable_payload)\n    bound_payload = dict(immutable_payload)\n    bound_payload["receipt_ref"] = _safe_relative(project_root, receipt_path)\n    bound_payload["receipt_sha256"] = _sha256_bytes(receipt_path.read_bytes())\n    state_payload = dict(bound_payload)\n    state_payload["generated_at"] = _utc_now()\n    state_path = project_root / "工程元数据/QUALITY_REVIEW_STATE.json"\n    _stable_json_write(state_path, state_payload)\n    return QualityExtensionResult("BLOCKED" if blockers else "PASS", tuple(dict.fromkeys(blockers)), tuple(dict.fromkeys(warnings)), bound_payload)\n'''
    replace_once(path, old, new)


def patch_workflow_migration_check() -> None:
    path = ROOT / "scripts/novel_quality_runtime/workflow_migration_check.py"
    helper = '''\n\ndef _prior_snapshot_attestation_ok(\n    root: Path, project_path: str, project_id: str, expected: list[dict[str, str | bool]]\n) -> bool:\n    if not expected:\n        return True\n    audits = root / project_path / "audits"\n    for receipt_path in sorted(audits.glob("WORKFLOW_MIGRATION_*_TO_*.json")):\n        try:\n            receipt = read_json(receipt_path)\n        except Exception:\n            continue\n        if (\n            receipt.get("result") == "PASS"\n            and receipt.get("project_id") == project_id\n            and receipt.get("historical_normalized_snapshot_bindings") == expected\n        ):\n            return True\n    return False\n\n\n'''
    insert_before(path, "def _valid_receipt(\n", helper)
    old = '''    if not _catalog_has_path(policy, project_version, current_version):\n        return {\n            "result": "BLOCKED",\n            "code": "NO_WORKFLOW_MIGRATION_PATH",\n            "project_id": project_id,\n            "from_workflow_version": project_version,\n            "to_workflow_version": current_version,\n        }\n\n    receipt_ref = _receipt_ref(project_version, current_version)\n    receipt_path = root / project_path / receipt_ref\n    expected_snapshot_bindings = historical_normalized_snapshot_bindings(root, project_path, project_id)\n    receipt_ok = False\n    if receipt_path.is_file():\n        try:\n            receipt_ok = _valid_receipt(\n                read_json(receipt_path),\n                project_id=project_id,\n                from_version=project_version,\n                to_version=current_version,\n                layout_standard_id=standard_id,\n                expected_snapshot_bindings=expected_snapshot_bindings,\n            )\n        except Exception:\n            receipt_ok = False\n    if not receipt_ok:\n        actions.append("WRITE_WORKFLOW_MIGRATION_RECEIPT")\n\n    if actions:\n'''
    new = '''    expected_snapshot_bindings = historical_normalized_snapshot_bindings(root, project_path, project_id)\n    snapshot_attested = _prior_snapshot_attestation_ok(root, project_path, project_id, expected_snapshot_bindings)\n\n    # A backward-compatible PATCH with no project-local mutation is immediately\n    # compatible. Do not create one no-op receipt per runtime patch. Historical\n    # normalized snapshots remain protected by any prior exact PASS attestation.\n    if not actions and snapshot_attested:\n        return {\n            "result": "PASS",\n            "mode": "COMPATIBLE_PATCH_NO_PROJECT_MUTATION",\n            "project_id": project_id,\n            "project_path": project_path,\n            "project_workflow_version": project_version,\n            "target_workflow_version": current_version,\n            "project_workflow_version_preserved": True,\n            "snapshot_attestation_reused": bool(expected_snapshot_bindings),\n        }\n\n    if not _catalog_has_path(policy, project_version, current_version):\n        return {\n            "result": "BLOCKED",\n            "code": "NO_WORKFLOW_MIGRATION_PATH",\n            "project_id": project_id,\n            "from_workflow_version": project_version,\n            "to_workflow_version": current_version,\n        }\n\n    receipt_ref = _receipt_ref(project_version, current_version)\n    receipt_path = root / project_path / receipt_ref\n    receipt_ok = False\n    if receipt_path.is_file():\n        try:\n            receipt_ok = _valid_receipt(\n                read_json(receipt_path),\n                project_id=project_id,\n                from_version=project_version,\n                to_version=current_version,\n                layout_standard_id=standard_id,\n                expected_snapshot_bindings=expected_snapshot_bindings,\n            )\n        except Exception:\n            receipt_ok = False\n    if not receipt_ok:\n        actions.append("WRITE_WORKFLOW_MIGRATION_RECEIPT")\n\n    if actions:\n'''
    replace_once(path, old, new)


def patch_validate_workflow() -> None:
    path = ROOT / "scripts/novel_quality_runtime/validate_workflow.py"
    replace_once(
        path,
        '        ([sys.executable,str(runtime_dir/"validate_workflow_structure.py"),str(root)],"routing_and_ruleset_closure"),\n',
        '        ([sys.executable,str(runtime_dir/"validate_workflow_structure.py"),str(root)],"routing_and_ruleset_closure"),\n        ([sys.executable,str(runtime_dir/"validate_quality_authority.py"),str(root)],"quality_authority_consistency"),\n',
    )
    old = '        "compatibility_note":"3.0.1 historical evidence remains immutable. Projects created under 3.1.0, 3.1.1 or 3.1.2 keep the same new-project quality gates; 3.1.2 adds isolated-review dependency resilience and production-maintenance isolation without retroactively invalidating valid prose evidence."\n'
    new = '        "compatibility_note":str(version.get("project_compatibility_policy") or "Compatible project evidence remains governed by VERSION.json.")\n'
    replace_once(path, old, new)


def rewrite_rebuild_ruleset() -> None:
    path = ROOT / "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"
    content = '''#!/usr/bin/env python3\nfrom __future__ import annotations\n\nimport argparse\nimport hashlib\nimport json\nimport re\nfrom pathlib import Path\n\nCURRENT_ADDITIONS = {\n    "scripts/novel_quality_runtime/review_evidence.py": "runtime",\n    "scripts/novel_quality_runtime/validate_quality_authority.py": "runtime",\n    "scripts/novel_automation/semantic_evidence.py": "runtime",\n    "tests/novel_automation/test_workflow_314_quality_convergence.py": "test",\n}\nHISTORICAL_RELEASE_RE = re.compile(r"^scripts/maintenance/(?:finalize_workflow_3_1_|apply_workflow_3_1_)")\n\n\ndef git_blob_sha(path: Path) -> str:\n    raw = path.read_bytes()\n    return hashlib.sha1(f"blob {len(raw)}\\0".encode("ascii") + raw).hexdigest()\n\n\ndef main() -> int:\n    parser = argparse.ArgumentParser()\n    parser.add_argument("--root", default=".")\n    parser.add_argument("--manifest", default="workflow/current/EFFECTIVE_RULESET.json")\n    args = parser.parse_args()\n    root = Path(args.root).resolve()\n    manifest_path = root / args.manifest\n    version = json.loads((root / "VERSION.json").read_text(encoding="utf-8-sig"))\n    payload = json.loads(manifest_path.read_text(encoding="utf-8-sig"))\n    existing = {\n        row["path"]: row for row in payload.get("required_rule_files", [])\n        if isinstance(row, dict) and isinstance(row.get("path"), str)\n        and not HISTORICAL_RELEASE_RE.search(row["path"])\n    }\n    for path, role in CURRENT_ADDITIONS.items():\n        existing[path] = {"path": path, "role": role}\n    rows = []\n    missing = []\n    for ref in sorted(existing):\n        target = root / ref\n        if not target.is_file():\n            missing.append(ref)\n            continue\n        row = dict(existing[ref])\n        row["git_blob_sha"] = git_blob_sha(target)\n        rows.append(row)\n    if missing:\n        raise SystemExit("Missing ruleset files: " + ", ".join(missing))\n    payload["schema_version"] = "6.0"\n    payload["ruleset_id"] = version["effective_ruleset_id"]\n    payload["workflow_version"] = version["canonical_workflow_version"]\n    payload["required_rule_files"] = rows\n    payload["required_rule_file_count"] = len(rows)\n    manifest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")\n    print(json.dumps({\n        "result": "PASS",\n        "workflow_version": payload["workflow_version"],\n        "ruleset_id": payload["ruleset_id"],\n        "required_rule_file_count": len(rows),\n        "manifest": args.manifest,\n    }, ensure_ascii=False))\n    return 0\n\n\nif __name__ == "__main__":\n    raise SystemExit(main())\n'''
    write(path, content)


def update_version_and_policies() -> None:
    version_path = ROOT / "VERSION.json"
    version = load(version_path)
    version["canonical_workflow_version"] = TARGET_VERSION
    version["effective_ruleset_id"] = TARGET_RULESET
    version["previous_canonical_version"] = "3.1.3"
    version["release_type"] = "PATCH"
    version["compatibility"] = "BACKWARD_COMPATIBLE_QUALITY_CONVERGENCE"
    version.setdefault("intent_routing", {}).setdefault("long_novel", {})["workflow_version"] = TARGET_VERSION
    for key in ("compatible_project_workflow_versions", "new_project_quality_workflow_versions"):
        values = list(version.get(key) or [])
        if TARGET_VERSION not in values:
            values.append(TARGET_VERSION)
        version[key] = values
    rulesets = list(version.get("compatible_project_ruleset_ids") or [])
    if TARGET_RULESET not in rulesets:
        rulesets.append(TARGET_RULESET)
    version["compatible_project_ruleset_ids"] = rulesets
    version["workflow_family_rule"] = "Only one active version is allowed inside each workflow family. Long-novel 3.1.4 and short-story 1.0 are separate intent-routed workflow families."
    version["project_compatibility_policy"] = (
        "Compatible 3.x project authorities and immutable historical evidence remain valid under 3.1.4. "
        "Runtime PATCH upgrades do not require no-op project migration receipts; project-local mutation still requires explicit migration evidence."
    )
    for feature in [
        "separate deterministic machine truth from semantic reviewer judgment so objective values have one authority",
        "revalidate original semantic and immutable quality receipts from final formal bytes instead of trusting copied PASS fields",
        "bind every due-cycle review to exact chapter range and formal SHA map",
        "use compact 3.1 evidence bundles and exact 3.2 transaction bindings for new promotions while preserving historical bundles",
        "make runtime schemas structural and keep current-version compatibility authority only in VERSION.json and runtime validators",
        "remove historical one-off release patch scripts from the active ruleset and repository tree",
    ]:
        features = list(version.get("patch_features") or [])
        if feature not in features:
            features.append(feature)
        version["patch_features"] = features
    dump(version_path, version)

    current_path = ROOT / "CURRENT.json"
    current = load(current_path)
    current.setdefault("system", {})["workflow_version"] = TARGET_VERSION
    dump(current_path, current)

    registry_path = ROOT / "workflow/PROJECT_REGISTRY.json"
    registry = load(registry_path)
    registry["workflow_version"] = TARGET_VERSION
    dump(registry_path, registry)

    for path in sorted((ROOT / "workflow/current").glob("*.json")):
        payload = load(path)
        if payload.get("workflow_version") == "3.1.3":
            payload["workflow_version"] = TARGET_VERSION
            dump(path, payload)


def converge_policy_authority() -> None:
    pipeline_path = ROOT / "workflow/current/CHAPTER_PIPELINE.json"
    pipeline = load(pipeline_path)
    pipeline["workflow_version"] = TARGET_VERSION
    pipeline["pipeline_id"] = "SOURCE_RECEIPT_COMPACT_BUNDLE_ATOMIC_PROMOTION"
    pipeline.pop("chapter_length_policy", None)
    pipeline.pop("review_cycles", None)
    pipeline.pop("current_evidence_bundle_required_fields", None)
    pipeline.pop("current_transaction_required_fields", None)
    pipeline.pop("quality_extension_binding_rules", None)
    pipeline["numeric_policy_ref"] = "workflow/current/NUMERIC_AND_PUBLICATION_INTEGRITY_POLICY.json"
    pipeline["quality_cycle_policy_ref"] = "workflow/current/QUALITY_CYCLE_POLICY.json"
    pipeline["evidence_bundle_models"] = {
        "3.0": {"status": "HISTORICAL_IMMUTABLE_COMPATIBILITY"},
        "3.1": {
            "status": "CURRENT",
            "required_fields": [
                "schema_version", "workflow_version", "ruleset_id", "project_id", "chapter",
                "draft_ref", "formal_ref", "formal_utf8_sha256", "contract_ref",
                "contract_content_sha256", "authorization_ref", "numeric", "semantic_review",
                "quality_extension", "validation_fingerprint"
            ],
            "forbidden_alias_fields": [
                "formal_path", "task_ref", "review_receipt_ref", "review_receipt_sha256",
                "length", "semantic", "continuity", "creative_craft", "source_contamination",
                "quality_extension_evidence", "final_decision"
            ],
        },
    }
    pipeline["transaction_models"] = {
        "3.0": {"status": "HISTORICAL_IMMUTABLE_COMPATIBILITY"},
        "3.1": {"status": "HISTORICAL_IMMUTABLE_COMPATIBILITY"},
        "3.2": {
            "status": "CURRENT",
            "required_fields": [
                "schema_version", "commit_id", "chapter", "formal_version", "status",
                "formal_path", "formal_utf8_sha256", "state_before_ref", "state_before_sha256",
                "state_after_ref", "state_after_sha256", "authorization_ref", "authorization_sha256",
                "evidence_bundle_ref", "evidence_bundle_sha256", "ledger_ref", "ledger_sha256",
                "project_state_ref", "workflow_version", "ruleset_id", "due_cycle_reviews"
            ],
        },
    }
    pipeline["ledger_models"] = {
        "1.1": {"status": "HISTORICAL_IMMUTABLE_COMPATIBILITY"},
        "1.2": {
            "status": "CURRENT",
            "required_fields": [
                "schema_version", "ledger_id", "chapter", "formal_path", "formal_utf8_sha256",
                "fact_delta", "open_debts", "semantic_review_ref", "semantic_review_sha256",
                "semantic_fact_delta_mode", "status"
            ],
        },
    }
    pipeline["source_evidence_rule"] = "FORMAL_PASS_MUST_BE_REDERIVED_FROM_ORIGINAL_HASH_BOUND_RECEIPTS"
    dump(pipeline_path, pipeline)

    quality_path = ROOT / "workflow/current/QUALITY_CYCLE_POLICY.json"
    quality = load(quality_path)
    quality["workflow_version"] = TARGET_VERSION
    quality.pop("per_chapter_fast_check", None)
    quality["per_chapter_semantic_review"] = [
        "native_language_quality", "continuity", "character_consistency",
        "pacing_and_paid_hook", "creative_craft", "source_contamination",
        "originality_risk", "chinese_readability", "platform_readability",
    ]
    quality["objective_truth_policy_ref"] = "workflow/current/NUMERIC_AND_PUBLICATION_INTEGRITY_POLICY.json"
    quality["semantic_review_must_not_repeat_objective_machine_facts"] = True
    quality["fact_delta_required_for_new_chapter_reviews"] = True
    quality["due_cycle_review_exact_chapter_sha_map_required"] = True
    dump(quality_path, quality)

    workflow_path = ROOT / "workflow/current/WORKFLOW_CURRENT.json"
    workflow = load(workflow_path)
    workflow["workflow_version"] = TARGET_VERSION
    workflow.pop("chapter_numeric_integrity", None)
    workflow.pop("quality_cycles", None)
    workflow["authority_partition"] = {
        "version_and_compatibility": "VERSION.json",
        "sequence_and_artifact_model": "workflow/current/CHAPTER_PIPELINE.json",
        "hard_prerequisites": "workflow/current/MACHINE_GATES.json",
        "review_cadence_and_semantic_scope": "workflow/current/QUALITY_CYCLE_POLICY.json",
        "numeric_and_publication_truth": "workflow/current/NUMERIC_AND_PUBLICATION_INTEGRITY_POLICY.json",
    }
    workflow["quality_extension"] = {
        "runtime": "scripts/novel_automation/quality_extensions.py",
        "quality_cycle_policy_ref": "workflow/current/QUALITY_CYCLE_POLICY.json",
        "ai_texture_policy_ref": "workflow/current/AI_TEXTURE_SCAN_POLICY.json",
        "isolated_review_policy_ref": "workflow/current/ISOLATED_CODEX_REVIEW_POLICY.json",
        "project_requirements_policy_ref": "workflow/current/PROJECT_REQUIREMENTS_POLICY.md",
        "promotion_binding": "IMMUTABLE_BATCH_RECEIPT_BY_EXACT_SHA",
    }
    family = list((workflow.get("project_requirements") or {}).get("new_project_quality_family") or [])
    if TARGET_VERSION not in family:
        family.append(TARGET_VERSION)
    workflow.setdefault("project_requirements", {})["new_project_quality_family"] = family
    dump(workflow_path, workflow)

    machine_path = ROOT / "workflow/current/MACHINE_GATES.json"
    machine = load(machine_path)
    machine["workflow_version"] = TARGET_VERSION
    publication = machine.setdefault("gates", {}).setdefault("PUBLICATION_PACKAGE", {})
    publication["requires"] = [
        item for item in (publication.get("requires") or []) if item != "final_cover_blob_present"
    ]
    publication["cover_pending_may_not_enter_chapter_production"] = False
    publication["final_cover_binary_gate"] = "P9_UPLOAD_OR_PUBLICATION_ONLY"
    isolated = machine["gates"].setdefault("ISOLATED_CODEX_REVIEW", {})
    isolated["requires"] = [
        "exact_candidate_hash_binding", "project_requirements_hash_binding",
        "six_boundary_dimensions", "pass_result"
    ]
    isolated["preferred_codex_path_requires"] = [
        "calibration_receipt_pass", "review_command_hash_match", "whitelist_packet",
        "repository_access_false", "context_isolated_true"
    ]
    isolated["web_fallback_path_requires"] = [
        "exact_owner_authorization", "owner_authorization_sha256", "fallback_receipt_sha256",
        "repository_access_true", "context_isolation_claim_NOT_CONTEXT_ISOLATED",
        "may_impersonate_codex_false"
    ]
    dump(machine_path, machine)

    reliability_path = ROOT / "workflow/current/RELIABILITY_HARDENING_POLICY.json"
    reliability = load(reliability_path)
    reliability["workflow_version"] = TARGET_VERSION
    reliability["policy_id"] = "NOVEL_RELIABILITY_HARDENING_3_1_4_20260805"
    upgrade = reliability.setdefault("workflow_upgrade_migration", {})
    upgrade["migration_receipt_required"] = "ONLY_WHEN_PROJECT_LOCAL_MUTATION_OR_NEW_ATTESTATION_IS_REQUIRED"
    upgrade["compatible_patch_without_project_mutation"] = "PASS_WITHOUT_NOOP_RECEIPT"
    reliability["server_runtime"]["unit_contract_policy"] = "INDEPENDENT_FROM_WORKFLOW_PATCH_VERSION"
    dump(reliability_path, reliability)


def dehardcode_runtime_schemas() -> None:
    schema_path = ROOT / "server-integration/schemas/server-write-request.schema.json"
    schema = load(schema_path)
    schema["properties"]["workflow_version"] = {"type": "string", "pattern": r"^[0-9]+\.[0-9]+\.[0-9]+$"}
    schema["properties"]["quality_profile"] = {"type": "string", "pattern": r"^workflow-[0-9]+\.[0-9]+\.[0-9]+-current$"}
    dump(schema_path, schema)

    state_path = ROOT / "workflow/current/PROJECT_STATE.schema.json"
    state = load(state_path)
    state["properties"]["workflow_version"] = {"type": "string", "pattern": r"^[0-9]+\.[0-9]+\.[0-9]+$"}
    state["properties"]["workflow_migration_version"] = {"type": "string", "pattern": r"^[0-9]+\.[0-9]+\.[0-9]+$"}
    state["properties"]["ruleset_id"] = {"type": "string", "pattern": r"^NOVEL_WORKFLOW_[0-9A-Z_]+$"}
    dump(state_path, state)

    preflight = ROOT / "scripts/novel_automation/server_preflight.py"
    text = read(preflight)
    text, count = re.subn(r'DISPATCHER_UNIT_CONTRACT = "[^"]+"', f'DISPATCHER_UNIT_CONTRACT = "{UNIT_CONTRACT}"', text, count=1)
    if count != 1:
        raise SystemExit("SERVER_PREFLIGHT_UNIT_CONTRACT_PATCH_FAILED")
    write(preflight, text)

    service = ROOT / "server-integration/systemd/novel-production-dispatcher.service"
    text = read(service)
    text, count = re.subn(r'Environment=NOVEL_DISPATCHER_UNIT_CONTRACT=.*', f'Environment=NOVEL_DISPATCHER_UNIT_CONTRACT={UNIT_CONTRACT}', text, count=1)
    if count != 1:
        raise SystemExit("SYSTEMD_UNIT_CONTRACT_PATCH_FAILED")
    write(service, text)


def update_human_entry() -> None:
    path = ROOT / "workflow/current/WORKFLOW_CURRENT.md"
    text = read(path)
    text = re.sub(r"^# 小说生产流程 3\.1\.3", "# 小说生产流程 3.1.4", text, count=1, flags=re.M)
    marker = "## 3.1.4 质量收敛与单一权威"
    if marker not in text:
        text = text.rstrip() + "\n\n" + marker + "\n\n" + (
            "- 客观机器事实与语义审稿判断严格分权：长度、哈希、文件存在、结构与版本由机器唯一判定；Web/人工只判断语义质量、连续性、人物、节奏、创作性、来源污染与事实增量。\n"
            "- 新章节使用 compact evidence bundle，只绑定原始语义回执和不可变 quality batch receipt 的 ref/SHA；禁止把相同 PASS 或相同事实复制到多个字段。\n"
            "- 5章、卷末、100章复核必须绑定精确章节范围和每章正式 SHA；正式 validator 每次从原始证据重新推导 PASS。\n"
            "- compatible PATCH 在没有项目本地变更时不再写空迁移回执；历史精确 attestation 可以跨后续兼容 PATCH 复用。\n"
            "- 最终封面二进制不是正文生产 gate；发布资料文本和封面方向先锁定，实际上传/发布前再强制最终封面。\n"
            "- JSON schema 只负责结构，当前 workflow/ruleset 由 VERSION.json + runtime validator 唯一裁决；systemd unit contract 与 workflow patch 版本解耦。\n"
        )
    write(path, text.rstrip() + "\n")


def delete_historical_release_scripts() -> None:
    patterns = [
        "finalize_workflow_3_1_*.py",
        "apply_workflow_3_1_*.py",
    ]
    current_script = Path(__file__).resolve()
    for pattern in patterns:
        for path in sorted((ROOT / "scripts/maintenance").glob(pattern)):
            if path.resolve() == current_script:
                continue
            path.unlink()


def main() -> int:
    patch_git_review_receipt()
    patch_quality_extensions()
    patch_workflow_migration_check()
    patch_validate_workflow()
    rewrite_rebuild_ruleset()
    update_version_and_policies()
    converge_policy_authority()
    dehardcode_runtime_schemas()
    update_human_entry()
    delete_historical_release_scripts()
    # This one-shot patcher is release machinery, not active workflow runtime.
    Path(__file__).unlink()
    print("APPLY_WORKFLOW_3_1_4_CONVERGENCE:PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
