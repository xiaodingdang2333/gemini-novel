from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any


def load(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(payload, dict):
        raise ValueError(f"OBJECT_REQUIRED:{path}")
    return payload


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    errors: list[str] = []
    version = load(root / "VERSION.json")
    current = str(version.get("canonical_workflow_version") or "")
    pipeline = load(root / "workflow/current/CHAPTER_PIPELINE.json")
    quality = load(root / "workflow/current/QUALITY_CYCLE_POLICY.json")
    title_policy = load(root / "workflow/current/CHAPTER_TITLE_GATE.json")
    isolated_policy = load(root / "workflow/current/ISOLATED_CODEX_REVIEW_POLICY.json")
    numeric = load(root / "workflow/current/NUMERIC_AND_PUBLICATION_INTEGRITY_POLICY.json")
    machine = load(root / "workflow/current/MACHINE_GATES.json")
    workflow = load(root / "workflow/current/WORKFLOW_CURRENT.json")
    migration = load(root / "workflow/current/WORKFLOW_MIGRATION_POLICY.json")
    reliability = load(root / "workflow/current/RELIABILITY_HARDENING_POLICY.json")
    server_schema = load(root / "server-integration/schemas/server-write-request.schema.json")
    state_schema = load(root / "workflow/current/PROJECT_STATE.schema.json")
    ruleset = load(root / version["effective_ruleset_manifest"])

    for name, payload in (
        ("CHAPTER_PIPELINE", pipeline),
        ("QUALITY_CYCLE_POLICY", quality),
        ("CHAPTER_TITLE_GATE", title_policy),
        ("ISOLATED_CODEX_REVIEW_POLICY", isolated_policy),
        ("NUMERIC_AND_PUBLICATION_INTEGRITY_POLICY", numeric),
        ("MACHINE_GATES", machine),
        ("WORKFLOW_CURRENT", workflow),
        ("WORKFLOW_MIGRATION_POLICY", migration),
        ("RELIABILITY_HARDENING_POLICY", reliability),
    ):
        if payload.get("workflow_version") != current:
            errors.append(f"AUTHORITY_VERSION_MISMATCH:{name}:{payload.get('workflow_version')}:{current}")

    # One authority per concern: pipeline owns sequence/artifact model only.
    for forbidden in ("chapter_length_policy", "review_cycles"):
        if forbidden in pipeline:
            errors.append(f"PIPELINE_DUPLICATES_POLICY_AUTHORITY:{forbidden}")
    for forbidden in ("chapter_numeric_integrity", "quality_cycles"):
        if forbidden in workflow:
            errors.append(f"WORKFLOW_CURRENT_DUPLICATES_POLICY_AUTHORITY:{forbidden}")

    # Migration obligation semantics have exactly one canonical authority:
    # WORKFLOW_MIGRATION_POLICY. Reliability policy may reference it, but must
    # never redefine receipt/no-op/obligation gates.
    migration_upgrade = reliability.get("workflow_upgrade_migration") or {}
    if migration_upgrade.get("policy_ref") != "workflow/current/WORKFLOW_MIGRATION_POLICY.json":
        errors.append("MIGRATION_AUTHORITY_REFERENCE_INVALID")

    forbidden_migration_authority = (
        "migration_receipt_required",
        "compatible_patch_without_project_mutation",
        "migration_requires_receipt",
        "patch_version_difference_alone_never_creates_migration_obligation",
        "failed_receipt_blocks_only_when_corresponding_obligation_still_exists",
        "receipt_is_evidence_not_trigger",
        "migration_obligation_model",
    )
    duplicated_migration_authority = sorted(
        key for key in forbidden_migration_authority
        if key in migration_upgrade
    )
    if duplicated_migration_authority:
        errors.append(
            "RELIABILITY_DUPLICATES_MIGRATION_AUTHORITY:"
            + ",".join(duplicated_migration_authority)
        )

    migration_rules = migration.get("rules") or {}
    if migration_rules.get("receipt_is_evidence_not_trigger") is not True:
        errors.append("MIGRATION_POLICY_RECEIPT_SEMANTICS_INVALID")
    if migration_rules.get(
        "patch_version_difference_alone_never_creates_migration_obligation"
    ) is not True:
        errors.append("MIGRATION_POLICY_PATCH_OBLIGATION_SEMANTICS_INVALID")

    partition = workflow.get("authority_partition")
    expected_partition = {
        "version_and_compatibility": "VERSION.json",
        "sequence_and_artifact_model": "workflow/current/CHAPTER_PIPELINE.json",
        "hard_prerequisites": "workflow/current/MACHINE_GATES.json",
        "review_cadence_and_semantic_scope": "workflow/current/QUALITY_CYCLE_POLICY.json",
        "numeric_and_publication_truth": "workflow/current/NUMERIC_AND_PUBLICATION_INTEGRITY_POLICY.json",
    }
    if partition != expected_partition:
        errors.append("AUTHORITY_PARTITION_INVALID")

    # Cover binary may be deferred during prose production, but not actual publication.
    publication_policy = numeric.get("publication_package") or {}
    publication_gate = (machine.get("gates") or {}).get("PUBLICATION_PACKAGE") or {}
    requires = set(publication_gate.get("requires") or [])
    if publication_policy.get("final_cover_required_before_chapter_production") is not False:
        errors.append("NUMERIC_POLICY_COVER_PROSE_RULE_INVALID")
    if "final_cover_blob_present" in requires:
        errors.append("MACHINE_GATE_CONTRADICTS_DEFERRED_FINAL_COVER")
    if publication_gate.get("cover_pending_may_not_enter_chapter_production") is True:
        errors.append("MACHINE_GATE_BLOCKS_ALLOWED_COVER_PENDING")

    # Fallback and preferred isolated reviewer have different truthful constraints.
    isolated_gate = (machine.get("gates") or {}).get("ISOLATED_CODEX_REVIEW") or {}
    common_requires = set(isolated_gate.get("requires") or [])
    for codex_only in ("repository_access_false", "calibration_receipt_pass", "review_command_hash_match", "whitelist_packet"):
        if codex_only in common_requires:
            errors.append(f"ISOLATED_GATE_COMMON_REQUIREMENT_BREAKS_WEB_FALLBACK:{codex_only}")
    if not isolated_gate.get("preferred_codex_path_requires"):
        errors.append("ISOLATED_GATE_CODEX_PATH_REQUIREMENTS_MISSING")
    if not isolated_gate.get("web_fallback_path_requires"):
        errors.append("ISOLATED_GATE_WEB_FALLBACK_REQUIREMENTS_MISSING")

    # Structural schemas must not become a second current-version authority.
    write_props = server_schema.get("properties") or {}
    if isinstance(write_props.get("workflow_version"), dict) and "const" in write_props["workflow_version"]:
        errors.append("SERVER_SCHEMA_HARDCODES_WORKFLOW_PATCH")
    if isinstance(write_props.get("quality_profile"), dict) and "const" in write_props["quality_profile"]:
        errors.append("SERVER_SCHEMA_HARDCODES_QUALITY_PROFILE_PATCH")
    state_props = state_schema.get("properties") or {}
    for field in ("workflow_version", "workflow_migration_version", "ruleset_id"):
        spec = state_props.get(field)
        if isinstance(spec, dict) and "enum" in spec:
            errors.append(f"PROJECT_STATE_SCHEMA_HARDCODES_COMPATIBILITY:{field}")

    # Semantic reviews must not duplicate objective machine truth.
    semantic_dims = quality.get("per_chapter_semantic_review")
    expected_dims = [
        "native_language_quality", "continuity", "character_consistency",
        "pacing_and_paid_hook", "creative_craft", "source_contamination",
        "originality_risk", "chinese_readability", "platform_readability",
    ]
    if semantic_dims != expected_dims:
        errors.append("SEMANTIC_REVIEW_SCOPE_INVALID")
    objective_names = {"length_contract", "chapter_task", "write_authorization", "exact_numeric_metrics"}
    if objective_names.intersection(semantic_dims or []):
        errors.append("SEMANTIC_REVIEW_DUPLICATES_MACHINE_FACTS")

    # Chapter-title quality is a non-degradable 4.0.0 gate.
    if workflow.get("chapter_title_gate_policy") != "workflow/current/CHAPTER_TITLE_GATE.json":
        errors.append("CHAPTER_TITLE_GATE_WORKFLOW_REF_INVALID")
    if workflow.get("chapter_title_review_schema") != "workflow/current/CHAPTER_TITLE_REVIEW.schema.json":
        errors.append("CHAPTER_TITLE_REVIEW_SCHEMA_REF_INVALID")
    if title_policy.get("mandatory") is not True:
        errors.append("CHAPTER_TITLE_GATE_NOT_MANDATORY")
    web_title = quality.get("per_chapter_title_review") or {}
    if (
        web_title.get("mandatory") is not True
        or web_title.get("minimum_candidates") != 8
        or web_title.get("minimum_title_types") != 4
        or web_title.get("minimum_score") != 80
        or web_title.get("cannot_be_disabled_by_project_requirements") is not True
    ):
        errors.append("CHAPTER_TITLE_WEB_GATE_POLICY_INVALID")
    machine_title = (machine.get("gates") or {}).get("CHAPTER_TITLE_QUALITY") or {}
    if machine_title.get("mandatory") is not True or machine_title.get("owner_override_forbidden") is not True:
        errors.append("CHAPTER_TITLE_MACHINE_GATE_NOT_HARD")
    ten_dims = ((quality.get("ten_chapter_server_codex_review") or {}).get("semantic_dimensions") or [])
    if "chapter_title_quality" not in ten_dims:
        errors.append("CHAPTER_TITLE_TEN_CHAPTER_DIMENSION_MISSING")
    if "chapter_title_quality" not in (isolated_policy.get("review_dimensions") or []):
        errors.append("CHAPTER_TITLE_ISOLATED_REVIEW_DIMENSION_MISSING")
    if ((isolated_policy.get("chapter_title_quality") or {}).get("mandatory")) is not True:
        errors.append("CHAPTER_TITLE_ISOLATED_REVIEW_NOT_MANDATORY")

    # Current ruleset must contain active code, not one-off historical patch machinery.
    ruleset_paths = [row.get("path") for row in ruleset.get("required_rule_files") or [] if isinstance(row, dict)]
    historical_release = re.compile(r"^scripts/maintenance/(?:finalize_workflow_3_1_|apply_workflow_3_1_)")
    stale = sorted(path for path in ruleset_paths if isinstance(path, str) and historical_release.search(path))
    if stale:
        errors.append("RULESET_CONTAINS_HISTORICAL_RELEASE_SCRIPTS:" + ",".join(stale))

    active_historical = sorted(
        path.relative_to(root).as_posix()
        for path in (root / "scripts/maintenance").glob("*.py")
        if historical_release.search(path.relative_to(root).as_posix())
    )
    if active_historical:
        errors.append("ACTIVE_TREE_CONTAINS_HISTORICAL_RELEASE_SCRIPTS:" + ",".join(active_historical))

    if errors:
        print(json.dumps({"result": "BLOCKED", "errors": errors}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps({
        "result": "PASS",
        "workflow_version": current,
        "authority_partition": partition,
        "checks": [
            "single_authority_per_concern",
            "migration_authority_partition",
            "cover_policy_consistency",
            "isolated_review_fallback_consistency",
            "schema_runtime_version_separation",
            "semantic_machine_scope_separation",
            "mandatory_chapter_title_quality_gate",
            "active_ruleset_has_no_historical_release_scripts",
        ],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
