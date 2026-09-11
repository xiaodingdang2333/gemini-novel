#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WF = ROOT / "workflow/current"
VERSION = "4.0.0"
RULESET = "NOVEL_WORKFLOW_4_0_0_EFFECTIVE_RULESET_20260911_DUAL_ENDPOINT_TEN_CHAPTER"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def replace_once(path: Path, old: str, new: str):
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise RuntimeError(f"PATCH_ANCHOR_MISSING:{path.relative_to(ROOT)}:{old[:80]}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def update_all_current_json_versions():
    for path in WF.glob("*.json"):
        try:
            data = read_json(path)
        except Exception:
            continue
        if isinstance(data, dict) and "workflow_version" in data:
            data["workflow_version"] = VERSION
            write_json(path, data)


def update_version():
    path = ROOT / "VERSION.json"
    data = read_json(path)
    data["schema_version"] = "3.0"
    data["canonical_workflow_version"] = VERSION
    data["release_type"] = "MAJOR"
    data["released_at"] = "2026-09-11"
    data["previous_canonical_version"] = "3.1.4"
    data["effective_ruleset_id"] = RULESET
    data["compatibility"] = "OPT_IN_PROJECT_MIGRATION_WITH_3_X_HISTORY_PRESERVED"
    data.setdefault("intent_routing", {}).setdefault("long_novel", {})["workflow_version"] = VERSION
    data["workflow_family_rule"] = "Only one active version is allowed inside each workflow family. Long-novel 4.0.0 and short-story 1.0 are separate intent-routed workflow families."
    versions = list(data.get("compatible_project_workflow_versions") or [])
    if VERSION not in versions:
        versions.append(VERSION)
    data["compatible_project_workflow_versions"] = versions
    quality_versions = list(data.get("new_project_quality_workflow_versions") or [])
    if VERSION not in quality_versions:
        quality_versions.append(VERSION)
    data["new_project_quality_workflow_versions"] = quality_versions
    rulesets = list(data.get("compatible_project_ruleset_ids") or [])
    if RULESET not in rulesets:
        rulesets.append(RULESET)
    data["compatible_project_ruleset_ids"] = rulesets
    data["major_features"] = [
        "web_writer_owns_prose_and_per_chapter_semantic_self_review",
        "server_deterministic_machine_checkpoint_every_five_chapters",
        "server_codex_strong_review_only_at_each_ten_chapter_quality_boundary",
        "opening_ch001_ch003_uses_deterministic_checkpoint_without_codex",
        "formal_promotion_occurs_only_after_ten_chapter_quality_cycle_pass",
        "every_chapter_reads_long_term_memory_before_writing",
        "every_chapter_updates_batch_working_memory_after_web_self_review",
        "ten_chapter_review_reads_recent_ten_plus_whole_book_long_term_memory_and_selectively_reopens_old_prose",
        "volume_end_long_range_review_is_web_owned_and_hundred_chapter_global_scope_is_folded_into_the_due_ten_chapter_codex_review",
        "all_objective_checks_run_before_any_codex_invocation",
        "single_promotion_closure_preflight_forbids_finalize_only_surprise_requirements",
        "project_failures_are_isolated_and_unknown_runtime_defects_fail_closed_to_maintenance",
        "existing_3_x_projects_preserve_historical_evidence_until_explicitly_migrated"
    ]
    data["project_compatibility_policy"] = (
        "3.x projects and immutable historical evidence remain valid. 4.0.0 behavior is activated "
        "only for new 4.0.0 projects or an explicit project migration; prose and historical review "
        "evidence must never be rewritten merely to adopt 4.0.0."
    )
    write_json(path, data)


def update_registry_and_current():
    registry_path = ROOT / "workflow/PROJECT_REGISTRY.json"
    registry = read_json(registry_path)
    registry["workflow_version"] = VERSION
    write_json(registry_path, registry)

    path = ROOT / "CURRENT.json"
    data = read_json(path)
    system = data.setdefault("system", {})
    system["workflow_version"] = VERSION
    q = data.setdefault("quality_extension", {})
    q["deterministic_scan_every_candidate_batch"] = True
    q["opening_codex_review_required"] = False
    q["machine_checkpoint_every_chapters"] = 5
    q["isolated_review_boundaries"] = [10]
    q["stable_interval_after_ch010"] = 10
    q.pop("stable_interval_after_ch030", None)
    q["volume_end_extra_codex_call"] = False
    q["hundred_chapter_global_scope_folded_into_ten_chapter_review"] = True
    q["long_term_memory_required_before_each_chapter"] = True
    q["batch_working_memory_refresh_every_chapter"] = True
    execution = data.setdefault("execution_policy", {})
    execution["server_quality_autowatch_scope_web_origin"] = [
        "candidate_exact_byte_binding",
        "deterministic_quality_validation",
        "five_chapter_machine_checkpoint",
        "ten_chapter_context_isolated_codex_review_when_due",
        "evidence_validation",
        "atomic_promotion_only_after_complete_ten_chapter_quality_cycle"
    ]
    write_json(path, data)


def update_current_policy():
    path = WF / "CURRENT_CANONICAL_POLICY.json"
    data = read_json(path)
    data["workflow_version"] = VERSION
    data["中文说明"] = "网页负责故事、正文、逐章自审和逐章工作记忆；服务器负责确定性机器检查、每十章一次独立智能强审和十章质量周期后的原子正式入库。"
    canonical = data["canonical_current_fields"]
    canonical["system"]["workflow_version"] = VERSION
    q = canonical.setdefault("quality_extension", {})
    q["deterministic_scan_every_candidate_batch"] = True
    q["opening_codex_review_required"] = False
    q["machine_checkpoint_every_chapters"] = 5
    q["isolated_review_boundaries"] = [10]
    q["stable_interval_after_ch010"] = 10
    q.pop("stable_interval_after_ch030", None)
    q["volume_end_extra_codex_call"] = False
    q["hundred_chapter_global_scope_folded_into_ten_chapter_review"] = True
    q["long_term_memory_required_before_each_chapter"] = True
    q["batch_working_memory_refresh_every_chapter"] = True
    canonical["execution_policy"]["server_quality_autowatch_scope_web_origin"] = [
        "candidate_exact_byte_binding",
        "deterministic_quality_validation",
        "five_chapter_machine_checkpoint",
        "ten_chapter_context_isolated_codex_review_when_due",
        "evidence_validation",
        "atomic_promotion_only_after_complete_ten_chapter_quality_cycle"
    ]
    write_json(path, data)


def update_workflow_machine():
    path = WF / "WORKFLOW_CURRENT.json"
    data = read_json(path)
    data["workflow_version"] = VERSION
    data["quality_extension"] = {
        "runtime": "scripts/novel_automation/quality_extensions.py",
        "quality_cycle_policy_ref": "workflow/current/QUALITY_CYCLE_POLICY.json",
        "ai_texture_policy_ref": "workflow/current/AI_TEXTURE_SCAN_POLICY.json",
        "isolated_review_policy_ref": "workflow/current/ISOLATED_CODEX_REVIEW_POLICY.json",
        "project_requirements_policy_ref": "workflow/current/PROJECT_REQUIREMENTS_POLICY.md",
        "four_zero_cycle_runtime": "scripts/novel_automation/workflow_400_cycle.py",
        "machine_checkpoint_every_chapters": 5,
        "server_codex_review_every_chapters": 10,
        "opening_ch001_ch003_codex_review_required": False,
        "formal_quality_cycle_size": 10,
        "volume_end_extra_server_codex_call": False,
        "hundred_chapter_global_scope_folded_into_due_ten_chapter_review": True,
        "promotion_binding": "EXACT_BYTES_AND_COMPLETE_TEN_CHAPTER_QUALITY_CYCLE"
    }
    data["evidence_binding"] = {
        "source": "COMMITTED_CANDIDATE_BYTES_VERIFIED_BY_SERVER",
        "web_self_review_committed_with_candidate_batch": True,
        "server_recomputes_exact_sha_byte_and_line_metrics": True,
        "draft_change_invalidates_downstream_evidence": True,
        "manual_hash_guessing_forbidden": True,
        "repair_order": [
            "web_chapter_self_review",
            "batch_working_memory",
            "deterministic_machine_checkpoint",
            "ten_chapter_codex_review_when_due"
        ]
    }
    opening = data.setdefault("longform_opening_traction", {})
    opening["new_project_first_server_batch_exact_range"] = "CH001_CH003"
    opening["opening_deterministic_machine_checkpoint_required_before_ch004"] = True
    opening["isolated_opening_review_required_before_ch004"] = False
    scale = data.setdefault("execution_scale", {})
    scale["new_project_opening_batch"] = {"min": 3, "max": 3, "range": "CH001_CH003", "server_codex_due": False}
    scale["machine_checkpoint"] = {"every_chapters": 5, "model_calls": 0}
    scale["ten_chapter_quality_cycle"] = {"every_chapters": 10, "server_codex_calls_normal": 1, "formal_promotion_boundary": True}
    write_json(path, data)


def update_quality_cycle():
    path = WF / "QUALITY_CYCLE_POLICY.json"
    data = {
        "schema_version": "2.0",
        "workflow_version": VERSION,
        "status": "CANONICAL_ACTIVE",
        "policy_id": "DUAL_ENDPOINT_TEN_CHAPTER_QUALITY_CYCLE_4_0_0",
        "every_chapter_web_write_cycle": [
            "read_latest_formal_long_term_memory",
            "read_current_batch_working_memory",
            "read_recent_full_chapters_and_current_plans",
            "write_prose",
            "web_self_review",
            "extract_fact_delta",
            "append_batch_working_memory_before_next_chapter"
        ],
        "opening": {
            "ch001_ch003_exact_first_batch": True,
            "server_machine_checkpoint_after_ch003": True,
            "server_codex_review_after_ch003": False,
            "ch004_may_start_after_opening_machine_checkpoint_pass": True
        },
        "every_candidate_batch_server_deterministic_check": [
            "exact_candidate_hash_binding",
            "chapter_contract_and_authorization",
            "length_contract",
            "schema_and_artifact_completeness",
            "prompt_or_metadata_leakage",
            "long_paragraph_reuse_against_batch_and_recent_formal_chapters",
            "batch_working_memory_continuity",
            "long_term_memory_base_binding",
            "production_branch_safety",
            "stale_evidence_detection"
        ],
        "five_chapter_machine_checkpoint": {
            "interval": 5,
            "server_codex_calls": 0,
            "semantic_small_review_required": False,
            "formal_promotion": False,
            "status_after_pass": "MACHINE_CHECKED"
        },
        "ten_chapter_server_codex_review": {
            "interval": 10,
            "server_codex_calls_normal": 1,
            "deterministic_preflight_must_pass_first": True,
            "review_scope": [
                "current_ten_chapter_full_prose",
                "whole_book_long_term_memory",
                "current_batch_working_memory",
                "locked_master_plan",
                "current_volume_plan",
                "current_story_stage",
                "project_requirements",
                "prior_ten_chapter_review_conclusions"
            ],
            "semantic_dimensions": [
                "promise_delivery",
                "causality_progression",
                "character_agency",
                "subtext_and_reality",
                "ai_texture",
                "non_replaceability",
                "long_range_continuity",
                "foreshadowing_and_open_tasks",
                "character_relationship_and_knowledge_consistency"
            ],
            "selective_historical_prose_reread": True,
            "formal_promotion_after_pass": True
        },
        "targeted_recheck": {
            "after_targeted_revision": True,
            "previous_findings_are_closed_scope": True,
            "unchanged_unrelated_new_findings_forbidden": True,
            "direct_revision_regressions_may_be_added": True,
            "max_rounds": 3,
            "after_limit": "MANUAL_ADJUDICATION_REQUIRED"
        },
        "volume_end": {
            "owner": "WEB_CHATGPT",
            "extra_server_codex_call": False,
            "if_also_ten_chapter_boundary_expand_same_codex_review": True,
            "checks": [
                "volume_goal_completed",
                "character_growth",
                "resource_and_relationship_change",
                "genre_promise_delivery",
                "repetition_patterns",
                "open_debts_inherited",
                "next_volume_detailing"
            ]
        },
        "hundred_chapter_global_review": {
            "extra_server_codex_call": False,
            "fold_into_due_ten_chapter_review": True,
            "checks": [
                "main_line_drift",
                "early_promises",
                "relationship_balance",
                "assembly_line_repetition",
                "ending_reachability",
                "long_range_foreshadowing_debt"
            ]
        },
        "per_chapter_semantic_review": [
            "native_language_quality",
            "continuity",
            "character_consistency",
            "pacing_and_paid_hook",
            "creative_craft",
            "source_contamination",
            "originality_risk",
            "chinese_readability",
            "platform_readability"
        ],
        "per_chapter_semantic_owner": "WEB_CHATGPT",
        "server_codex_per_chapter_review_forbidden": True,
        "semantic_review_must_not_repeat_objective_machine_facts": True,
        "fact_delta_required_for_new_chapter_reviews": True,
        "ten_chapter_review_exact_chapter_sha_map_required": True,
        "unknown_pipeline_defect_result": "MAINTENANCE_REQUIRED"
    }
    write_json(path, data)


def update_long_batch():
    path = WF / "LONG_BATCH_EXECUTION_POLICY.json"
    data = read_json(path)
    data["workflow_version"] = VERSION
    data["policy_id"] = "LONG_BATCH_EXECUTION_DUAL_ENDPOINT_4_0_0"
    context = data.setdefault("context_window", {})
    context["recent_full_chapter_count"] = 5
    context["hot_state_refresh_every_chapters"] = 5
    context.pop("small_review_every_chapters", None)
    context["machine_checkpoint_every_chapters"] = 5
    context["server_codex_review_every_chapters"] = 10
    context["web_session_handoff_every_chapters_for_new_projects"] = 0
    context["volume_deep_review_at_volume_end"] = True
    context["volume_deep_review_owner"] = "WEB_CHATGPT"
    context["full_book_review_every_chapters"] = 100
    context["hundred_chapter_review_folded_into_due_ten_chapter_codex"] = True
    context["reload_all_historical_prose_for_normal_continuation"] = False
    required = list(context.get("required_current_context") or [])
    for item in ["LONG_TERM_MEMORY", "BATCH_WORKING_MEMORY"]:
        if item not in required:
            required.append(item)
    context["required_current_context"] = required
    data["chapter_memory_cycle"] = {
        "read_long_term_memory_before_every_chapter": True,
        "read_batch_working_memory_before_every_chapter": True,
        "append_fact_delta_after_every_web_self_review": True,
        "next_chapter_may_not_start_before_working_memory_update": True,
        "full_historical_prose_reload_required": False,
        "historical_prose_selective_reread_on_memory_conflict": True
    }
    data["formal_quality_cycle"] = {
        "size": 10,
        "five_chapter_checkpoint_promotes_formal_prose": False,
        "ten_chapter_codex_pass_required_for_promotion": True,
        "promotion_is_atomic_for_current_quality_cycle": True
    }
    codex = data.setdefault("server_codex", {})
    codex["review_every_chapters"] = 10
    codex["ordinary_chapter_review_forbidden"] = True
    codex["opening_ch001_ch003_review_forbidden"] = True
    codex["five_chapter_review_forbidden"] = True
    codex["story_stage_end_extra_call_forbidden"] = True
    codex["major_rewrite_extra_full_review_forbidden"] = True
    write_json(path, data)


def update_isolated_policy():
    path = WF / "ISOLATED_CODEX_REVIEW_POLICY.json"
    data = read_json(path)
    data["workflow_version"] = VERSION
    data["runtime_policy_version"] = "isolated-codex-review-4.0.0"
    data["purpose"] = "Only run one independent strong review at each ten-chapter quality boundary after all deterministic checks pass; use long-term memory for long-range consistency and selective historical reread when needed."
    data["schedule"] = {
        "opening_ch001_ch003": False,
        "every_ten_chapters": True,
        "first_boundary": 10,
        "stable_interval": 10,
        "story_stage_end_extra_call": False,
        "major_rewrite_extra_full_review": False,
        "volume_end_extra_call": False,
        "hundred_chapter_global_scope_folded_into_due_review": True
    }
    data["context_whitelist"] = [
        "anonymous_current_ten_chapter_text",
        "book_title_and_synopsis",
        "book_promise",
        "book_voice_card",
        "long_term_memory",
        "batch_working_memory",
        "locked_master_plan",
        "current_volume_plan",
        "current_story_stage",
        "effective_project_requirements",
        "prior_ten_chapter_review_conclusions",
        "prior_isolated_review_findings_for_targeted_recheck",
        "selectively_requested_historical_chapter_text"
    ]
    data["context_forbidden"] = [
        "write_authorizations",
        "market_sample_prose",
        "unrelated_git_history",
        "other_books",
        "author_explanations_not_recorded_in_project_authorities"
    ]
    data["long_range_review"] = {
        "long_term_memory_is_review_evidence": True,
        "check_open_tasks_foreshadowing_relationships_knowledge_and_promises": True,
        "selective_historical_reread_allowed": True,
        "full_history_reload_default": False
    }
    write_json(path, data)


def update_opening_policy():
    path = WF / "LONGFORM_OPENING_TRACTION_POLICY.json"
    data = read_json(path)
    data["workflow_version"] = VERSION
    data["first_three_chapter_server_gate"] = {
        "type": "DETERMINISTIC_MACHINE_CHECKPOINT",
        "server_codex_required": False,
        "before_ch004": True,
        "web_three_chapter_payoff_self_review_required": True
    }
    write_json(path, data)


def update_machine_gates():
    path = WF / "MACHINE_GATES.json"
    data = read_json(path)
    data["workflow_version"] = VERSION
    gates = data["gates"]
    write_gate = gates.get("CHAPTER_WRITE") or {}
    req = list(write_gate.get("requires") or [])
    for item in ["latest_long_term_memory_read", "current_batch_working_memory_read"]:
        if item not in req:
            req.append(item)
    write_gate["requires"] = req
    write_gate["next_chapter_requires_previous_chapter_working_memory_delta"] = True
    gates["CHAPTER_WRITE"] = write_gate
    gates["FIVE_CHAPTER_MACHINE_CHECKPOINT"] = {
        "before": "CONTINUE_BEYOND_MACHINE_CHECKPOINT",
        "applies_when": ["cross_ch005_or_any_later_five_chapter_boundary"],
        "requires": [
            "all_candidate_files_complete",
            "all_contracts_and_authorizations_valid",
            "all_exact_metrics_pass",
            "all_web_self_reviews_hash_bound",
            "batch_working_memory_contiguous",
            "long_term_memory_base_binding_valid",
            "deterministic_scan_pass",
            "production_branch_safe"
        ],
        "server_codex_calls": 0,
        "formal_promotion": False
    }
    gates["ISOLATED_CODEX_REVIEW"] = {
        "before": "TEN_CHAPTER_FORMAL_PROMOTION",
        "applies_when": ["cross_any_ten_chapter_boundary"],
        "requires": [
            "all_deterministic_preflight_pass",
            "exact_current_ten_chapter_hash_binding",
            "long_term_memory_binding",
            "batch_working_memory_binding",
            "review_scope_includes_long_range_consistency",
            "pass_result"
        ],
        "opening_ch001_ch003_review": False,
        "five_chapter_review": False,
        "extra_story_stage_end_call": False,
        "extra_major_rewrite_full_review": False,
        "targeted_revision_result": "BLOCK_FORMAL_PROMOTION_WITH_REPORT",
        "reviewer_prose_edit_forbidden": True,
        "policy_ref": "workflow/current/ISOLATED_CODEX_REVIEW_POLICY.json",
        "preferred_codex_path_requires": [
            "calibration_receipt_pass",
            "review_command_hash_match",
            "whitelist_packet",
            "repository_access_false",
            "context_isolated_true"
        ],
        "web_fallback_path_requires": [
            "exact_owner_authorization",
            "owner_authorization_sha256",
            "fallback_receipt_sha256",
            "repository_access_true",
            "context_isolation_claim_NOT_CONTEXT_ISOLATED",
            "may_impersonate_codex_false"
        ]
    }
    first3 = gates.get("FIRST_THREE_CHAPTER_PAYOFF") or {}
    req = [item for item in (first3.get("requires") or []) if item != "isolated_opening_review_pass"]
    for item in ["web_opening_self_review_pass", "opening_deterministic_machine_checkpoint_pass"]:
        if item not in req:
            req.append(item)
    first3["requires"] = req
    gates["FIRST_THREE_CHAPTER_PAYOFF"] = first3
    formal = gates.get("FORMAL_PROMOTION") or {}
    formal["applies_when"] = ["complete_ten_chapter_quality_cycle"]
    req = list(formal.get("requires") or [])
    for item in ["ten_chapter_quality_boundary", "five_chapter_machine_checkpoint_pass", "ten_chapter_codex_review_pass", "promotion_closure_preflight_pass"]:
        if item not in req:
            req.append(item)
    formal["requires"] = req
    formal["five_chapter_checkpoint_may_promote"] = False
    gates["FORMAL_PROMOTION"] = formal
    write_json(path, data)


def update_pipeline():
    path = WF / "CHAPTER_PIPELINE.json"
    data = read_json(path)
    data["schema_version"] = "2.0"
    data["pipeline_id"] = "DUAL_ENDPOINT_WORKING_MEMORY_TEN_CHAPTER_ATOMIC_PROMOTION"
    data["workflow_version"] = VERSION
    data["candidate_fact_packet"] = {
        "user_visible_name": "服务器机器检查结果",
        "source": "SERVER_RECOMPUTED_COMMITTED_CANDIDATE_BYTES",
        "rule": "网页正文、自审回执和批次工作记忆同批提交；服务器只重新计算客观事实并验证绑定，不再要求一次服务器到网页再回服务器的中间人工交接。"
    }
    data["steps"] = [
        "LOAD_PROJECT_STATE_AND_LATEST_LONG_TERM_MEMORY",
        "LOAD_CURRENT_BATCH_WORKING_MEMORY",
        "LOAD_LOCKED_MASTER_PLAN_CURRENT_VOLUME_AND_STORY_STAGE",
        "LOAD_PROJECT_REQUIREMENTS_WHEN_ENABLED",
        "CREATE_IMMUTABLE_CHAPTER_TASK_AND_WRITE_AUTHORIZATION",
        "WEB_READ_LONG_TERM_AND_WORKING_MEMORY_BEFORE_EACH_CHAPTER",
        "WEB_DRAFT_PROSE",
        "WEB_SELF_REVIEW_AND_EXTRACT_FACT_DELTA",
        "WEB_APPEND_BATCH_WORKING_MEMORY_BEFORE_NEXT_CHAPTER",
        "COMMIT_CANDIDATE_PROSE_WEB_SELF_REVIEW_AND_WORKING_MEMORY_TO_PRODUCTION_BRANCH",
        "SERVER_RECOMPUTE_EXACT_BYTES_AND_RUN_ALL_DETERMINISTIC_CHECKS",
        "SERVER_WRITE_MACHINE_CHECKPOINT_AT_CH003_AND_EVERY_FIVE_CHAPTER_BOUNDARY",
        "RUN_CALIBRATED_CONTEXT_ISOLATED_CODEX_REVIEW_ONLY_AT_TEN_CHAPTER_BOUNDARY",
        "IF_CODEX_TARGETED_REVISION_WEB_EDITS_AND_SERVER_RECHECKS_AFFECTED_DEPENDENCIES",
        "RUN_SINGLE_PROMOTION_CLOSURE_PREFLIGHT",
        "ATOMIC_PROMOTION_ONLY_AFTER_COMPLETE_TEN_CHAPTER_QUALITY_CYCLE",
        "MERGE_BATCH_WORKING_MEMORY_INTO_FORMAL_LONG_TERM_MEMORY",
        "UPDATE_DERIVED_PLAIN_STATUS_CARD"
    ]
    data["normal_user_visible_sequence"] = [
        "网页逐章写并自审",
        "每五章服务器机器检查",
        "每十章服务器智能强审",
        "通过后十章质量周期正式入库"
    ]
    data["normal_user_intervention_between_machine_steps"] = False
    data["four_zero_memory_model"] = {
        "formal_long_term_memory_ref": "工程元数据/长期记忆.json",
        "batch_working_memory_ref": "工程元数据/批次工作记忆.json",
        "web_self_review_updates_working_memory_each_chapter": True,
        "server_promotion_merges_working_memory_into_formal_memory": True,
        "selective_old_chapter_reread_on_conflict": True
    }
    data["formal_quality_cycle"] = {
        "size": 10,
        "machine_checkpoint_every": 5,
        "codex_review_every": 10,
        "opening_machine_checkpoint": 3,
        "promotion_only_at_cycle_end": True
    }
    write_json(path, data)


def update_reliability():
    path = WF / "RELIABILITY_HARDENING_POLICY.json"
    data = read_json(path)
    data["workflow_version"] = VERSION
    data["web_server_quality_handoff"] = {
        "web_story_planning_prose_and_semantic_owner": True,
        "server_story_decision_authority": "NONE_IN_WEB_ORIGIN",
        "server_may_modify_prose_in_web_origin": False,
        "normal_sequence": [
            "WEB_WRITES_SELF_REVIEWS_AND_UPDATES_WORKING_MEMORY",
            "WEB_COMMITS_CURRENT_BATCH_ONCE",
            "SERVER_RUNS_DETERMINISTIC_CHECKS",
            "SERVER_RUNS_CODEX_ONLY_IF_TEN_CHAPTER_BOUNDARY_AND_ALL_MACHINE_CHECKS_PASS",
            "SERVER_PROMOTES_ONLY_COMPLETE_TEN_CHAPTER_CYCLE"
        ],
        "mid_cycle_server_to_web_evidence_roundtrip_required": False,
        "user_intervention_between_normal_steps": "NOT_REQUIRED"
    }
    data["model_call_budget"] = {
        "ordinary_chapter_server_codex_calls": 0,
        "five_chapter_checkpoint_server_codex_calls": 0,
        "ten_chapter_boundary_normal_server_codex_calls": 1,
        "opening_ch001_ch003_server_codex_calls": 0,
        "machine_failure_before_codex_result": "DO_NOT_CALL_MODEL",
        "dependency_failure_same_candidate_retry": "FORBIDDEN_UNTIL_RESOLVED"
    }
    data["promotion_closure"] = {
        "single_preflight_must_discover_all_required_artifacts": True,
        "finalizer_may_introduce_new_prerequisite_after_preflight": False,
        "five_chapter_checkpoint_may_promote": False,
        "ten_chapter_cycle_atomicity": True
    }
    data["project_fault_isolation"] = {
        "one_project_failure_must_not_mutate_other_projects": True,
        "unknown_defect_status": "MAINTENANCE_REQUIRED",
        "unknown_defect_must_not_self_modify_runtime": True,
        "unrelated_project_branch_repair_forbidden": True
    }
    write_json(path, data)


def update_migration_policy():
    path = WF / "WORKFLOW_MIGRATION_POLICY.json"
    data = read_json(path)
    data["workflow_version"] = VERSION
    data["policy_id"] = "WORKFLOW_MIGRATION_POLICY_4_0_0"
    data["purpose"] = "Preserve 3.x historical evidence and require explicit project-local opt-in before activating the 4.0.0 ten-chapter cycle and long-term-memory model."
    rules = data.setdefault("rules", {})
    rules["four_zero_major_upgrade_is_opt_in"] = True
    rules["three_x_project_may_remain_legacy_without_block"] = True
    rules["four_zero_migration_must_not_modify_prose"] = True
    catalog = list(data.get("migration_catalog") or [])
    catalog.append({
        "from": "3.1.4",
        "to": VERSION,
        "scope": "EXPLICIT_PROJECT_MIGRATION_ONLY",
        "actions": [
            "preserve_all_prose_and_historical_review_evidence",
            "initialize_formal_long_term_memory_from_verified_existing_material",
            "initialize_empty_or_current_batch_working_memory",
            "switch_default_chapter_semantic_owner_to_web_chatgpt",
            "activate_five_chapter_machine_and_ten_chapter_codex_cadence",
            "validate_project_under_4_0_0_before_resuming_writing"
        ],
        "preserve": [
            "all_existing_prose",
            "immutable_prewrite_contracts_and_authorizations",
            "historical_review_receipts",
            "master_plan_lock",
            "publication_lock"
        ],
        "receipt_policy": "REQUIRED_BECAUSE_PROJECT_LOCAL_STATE_MODEL_CHANGES"
    })
    data["migration_catalog"] = catalog
    write_json(path, data)


def update_layout():
    path = WF / "PROJECT_LAYOUT_STANDARD.json"
    data = read_json(path)
    data["workflow_version"] = VERSION
    profile = (data.get("profiles") or {}).get("CURRENT") or {}
    phase = profile.setdefault("phase_dependent_files", {})
    chapter_files = list(phase.get("CHAPTER_PRODUCTION_OR_LATER") or [])
    for item in ["工程元数据/长期记忆.json", "工程元数据/批次工作记忆.json"]:
        if item not in chapter_files:
            chapter_files.append(item)
    phase["CHAPTER_PRODUCTION_OR_LATER_4_0_0_ONLY"] = ["工程元数据/长期记忆.json", "工程元数据/批次工作记忆.json"]
    data["four_zero_project_memory"] = {
        "applies_to": "4.0.0 projects and explicitly migrated projects only",
        "formal_long_term_memory": "工程元数据/长期记忆.json",
        "batch_working_memory": "工程元数据/批次工作记忆.json",
        "historical_projects_retroactive_requirement": False
    }
    write_json(path, data)


def update_human_flow():
    text = """# 当前长篇小说生产流程（四点零零版）

这是当前长篇小说生产系统唯一默认的人类阅读入口。版本权威以根目录版本文件为准。

## 一、最简理解

正常写书只有两个参与方：

- 网页助手负责想、写、逐章自审、修改正文，并维护当前批次工作记忆；
- 服务器负责机器检查、代码仓库安全、每十章一次独立智能强审，以及十章质量周期通过后的正式入库。

用户正常只需要说“继续写”。机器内部细节默认不要求用户处理。

## 二、每章写作规则

每一章动笔前必须先读取最新长期记忆、当前批次工作记忆、总纲、当前卷、当前故事阶段、项目级要求、最近正文和上一章。长期记忆至少覆盖重要事实、人物状态、人物关系、人物知识边界、未完成任务、未回收伏笔、重要承诺和重大因果链。

写完一章立即自审。自审后提取本章事实变化，并在开始下一章前写入当前批次工作记忆。一次连续写多章时，后章必须看到前章刚产生但尚未正式入库的变化。

不要求每次重新读取全书正文。长期记忆发现疑点时，再定向回读相关旧章节。

## 三、前三章

新书第一批固定为第一章至第三章。网页逐章写、逐章自审、逐章更新工作记忆。第三章结束后服务器只做开篇机器检查，不调用服务器智能审稿器。通过后可以继续第四章。

## 四、五章机器检查

每到第五章、十五章、二十五章等五章中点，服务器进行纯机器检查，不调用智能审稿器。检查文件完整性、合同与授权、字数、正文精确版本、结构格式、工作记忆连续性、长期记忆基线、重复文本、异常泄漏、证据过期和生产分支安全。

五章机器检查通过只表示可以继续写，不代表这一批已经正式入库。

## 五、十章质量关

第一至第十章、十一至第二十章、二十一至第三十章依次构成十章质量周期。

每到第十章、第二十章、第三十章等边界，服务器先完成全部机器检查。机器检查任何一项失败，都不得调用智能审稿器。

机器检查全部通过后，服务器智能审稿器正常只调用一次。它读取当前十章完整正文、全书长期记忆、当前批次工作记忆、总纲、当前卷、当前故事阶段、项目级要求和上一轮重要审核结论，检查人物、因果、节奏、读者承诺、长期一致性、伏笔、任务、人物知识边界、关系变化、原创风险和机械化表达。

发现几十章以前的历史疑点时，根据长期记忆索引定向回读相关旧章节，不默认重读全部历史正文。

## 六、发现问题后的修改

服务器智能审稿器只提问题，不能修改正文。网页根据问题做最小定点修改。

修改后服务器只重新运行受影响的机器检查和依赖材料，再对上一轮明确问题做定向复核。不得把定向复核变成新的自由全审。最多三轮，超过后转人工裁决。

## 七、正式入库

正式入库只发生在完整十章质量周期通过以后。五章机器检查不得把半个周期提前变成正式正文。

正式入库前必须先运行一次完整闭包预检。预检必须提前发现正式入库所需的全部材料。正式入库程序不得在预检通过以后突然提出新的前置文件要求。

正式入库成功后，将当前批次工作记忆合并为正式长期记忆，更新项目状态、事实账、连续性状态和必要证据，然后清空下一周期的工作记忆基线。

## 八、卷末与百章长程检查

卷末由网页进行长程深审，检查本卷目标、人物成长、关系与资源变化、伏笔、未完成事项和下一卷衔接。卷末不额外调用服务器智能审稿器；如果卷末恰逢十章边界，就扩大同一次十章智能强审的范围。

每一百章本来也是十章边界，因此不增加额外智能调用，而是把当次十章强审升级为全书级审计，重点检查主线漂移、开篇承诺、长期伏笔、关系失衡、套路重复和结局可达性。

## 九、服务器使用智能审稿器的硬限制

普通章节不得调用。

前三章开篇不得调用。

五章机器检查不得调用。

故事阶段结束不得额外调用。

重大修改不得自动开启一轮新的完整审核，只能在正常十章质量关或已有问题的定向复核中处理。

正常情况下每十章只调用一次。

## 十、故障处理

一本小说故障只能暂停这一本，不能修改其他小说分支。

已知基础设施问题走固定恢复程序。未知流程或基础设施缺陷立即停止生产并进入“流程维护中”，不得一边写小说一边无限修改流程，也不得重复调用智能审稿器试错。

## 十一、历史项目兼容

旧版本小说、历史正文、合同、授权和审核证据不得因为四点零零版自动重写。

只有新建的四点零零版小说或经过明确迁移的旧小说才启用本版本的长期记忆、批次工作记忆、五章机器检查和十章质量周期。

迁移不得改写正文。迁移完成后必须先通过项目级验证，才能继续创作。

## 十二、上传与公开发布

写作、上传草稿箱和公开发布仍然是三个独立授权。正式正文通过质量流程不等于获得公开发布授权。公开发布必须另行得到用户明确许可。
"""
    (WF / "当前流程.md").write_text(text, encoding="utf-8")
    # Keep the compatibility human entry aligned as well.
    (WF / "WORKFLOW_CURRENT.md").write_text(text, encoding="utf-8")


def create_four_zero_policy_and_runtime():
    policy = {
        "schema_version": "1.0",
        "workflow_version": VERSION,
        "status": "CANONICAL_ACTIVE",
        "policy_id": "DUAL_ENDPOINT_LONG_MEMORY_TEN_CHAPTER_4_0_0",
        "roles": {
            "web": ["planning", "prose", "per_chapter_self_review", "fact_delta", "batch_working_memory", "targeted_prose_revision"],
            "server_deterministic": ["git", "schema", "length", "hash", "artifact", "memory_continuity", "checkpoint", "promotion"],
            "server_codex": ["one_strong_review_per_ten_chapter_boundary", "targeted_recheck_only_after_findings"]
        },
        "memory": {
            "formal_ref": "工程元数据/长期记忆.json",
            "working_ref": "工程元数据/批次工作记忆.json",
            "required_long_term_sections": ["facts", "character_states", "relationships", "knowledge_boundaries", "open_tasks", "foreshadowing", "promises", "causal_chains"],
            "working_memory_must_be_contiguous": True,
            "read_before_every_chapter": True,
            "update_after_every_chapter": True
        },
        "cadence": {
            "opening_machine_checkpoint": 3,
            "machine_checkpoint_interval": 5,
            "server_codex_review_interval": 10,
            "formal_promotion_interval": 10,
            "volume_end_extra_codex": False,
            "hundred_chapter_extra_codex": False
        }
    }
    write_json(WF / "DUAL_ENDPOINT_TEN_CHAPTER_POLICY.json", policy)

    runtime = '''from __future__ import annotations\n\nfrom dataclasses import dataclass\nfrom typing import Any\n\nWORKFLOW_VERSION = "4.0.0"\nLONG_TERM_MEMORY_REF = "工程元数据/长期记忆.json"\nBATCH_WORKING_MEMORY_REF = "工程元数据/批次工作记忆.json"\nREQUIRED_LONG_TERM_SECTIONS = (\n    "facts", "character_states", "relationships", "knowledge_boundaries",\n    "open_tasks", "foreshadowing", "promises", "causal_chains",\n)\n\n\n@dataclass(frozen=True)\nclass CycleDecision:\n    candidate_end: int\n    machine_checkpoint_due: bool\n    codex_review_due: bool\n    promotion_allowed: bool\n    checkpoint_kind: str\n\n\ndef is_four_zero(manifest: dict[str, Any], project_state: dict[str, Any] | None = None) -> bool:\n    state = project_state or {}\n    return str(state.get("workflow_migration_version") or state.get("workflow_version") or manifest.get("workflow_version") or "") == WORKFLOW_VERSION\n\n\ndef decide_cycle(*, formal_until: int, candidate_numbers: list[int]) -> CycleDecision:\n    if formal_until < 0 or formal_until % 10 != 0:\n        raise ValueError("FOUR_ZERO_FORMAL_BOUNDARY_MUST_BE_MULTIPLE_OF_TEN")\n    if not candidate_numbers:\n        raise ValueError("FOUR_ZERO_CANDIDATE_RANGE_EMPTY")\n    expected = list(range(formal_until + 1, max(candidate_numbers) + 1))\n    if candidate_numbers != expected:\n        raise ValueError("FOUR_ZERO_CANDIDATE_RANGE_NOT_CONTIGUOUS")\n    end = candidate_numbers[-1]\n    offset = end - formal_until\n    if formal_until == 0 and end == 3:\n        return CycleDecision(end, True, False, False, "OPENING_THREE")\n    if offset == 5:\n        return CycleDecision(end, True, False, False, "FIVE_CHAPTER")\n    if offset == 10:\n        return CycleDecision(end, True, True, True, "TEN_CHAPTER")\n    raise ValueError(f"FOUR_ZERO_UNSUPPORTED_CANDIDATE_ENDPOINT:{formal_until}:{end}")\n\n\ndef validate_long_term_memory(payload: dict[str, Any], *, project_id: str, formal_until: int) -> list[str]:\n    errors: list[str] = []\n    if payload.get("schema_version") != "1.0": errors.append("LONG_TERM_MEMORY_SCHEMA_INVALID")\n    if payload.get("project_id") != project_id: errors.append("LONG_TERM_MEMORY_PROJECT_MISMATCH")\n    if int(payload.get("formal_until", -1) or -1) != formal_until: errors.append("LONG_TERM_MEMORY_FORMAL_BOUNDARY_MISMATCH")\n    for key in REQUIRED_LONG_TERM_SECTIONS:\n        if not isinstance(payload.get(key), list): errors.append(f"LONG_TERM_MEMORY_SECTION_INVALID:{key}")\n    return errors\n\n\ndef validate_batch_working_memory(payload: dict[str, Any], *, project_id: str, base_formal_until: int, candidate_numbers: list[int]) -> list[str]:\n    errors: list[str] = []\n    if payload.get("schema_version") != "1.0": errors.append("BATCH_WORKING_MEMORY_SCHEMA_INVALID")\n    if payload.get("project_id") != project_id: errors.append("BATCH_WORKING_MEMORY_PROJECT_MISMATCH")\n    if int(payload.get("base_formal_until", -1) or -1) != base_formal_until: errors.append("BATCH_WORKING_MEMORY_BASE_MISMATCH")\n    entries = payload.get("chapters")\n    if not isinstance(entries, list): return errors + ["BATCH_WORKING_MEMORY_CHAPTERS_INVALID"]\n    expected_ids = [f"CH{number:03d}" for number in candidate_numbers]\n    actual_ids = [str(row.get("chapter") or "") for row in entries if isinstance(row, dict)]\n    if actual_ids != expected_ids: errors.append("BATCH_WORKING_MEMORY_NOT_CONTIGUOUS")\n    required_delta = ("facts_added", "debts_opened", "debts_resolved", "character_state_changes", "relationship_changes", "knowledge_changes", "tasks_opened", "tasks_resolved", "foreshadowing_opened", "foreshadowing_resolved", "promises_opened", "promises_resolved", "causal_links_added")\n    for row in entries:\n        if not isinstance(row, dict): continue\n        delta = row.get("fact_delta")\n        if not isinstance(delta, dict):\n            errors.append(f"BATCH_WORKING_MEMORY_FACT_DELTA_MISSING:{row.get('chapter')}")\n            continue\n        for key in required_delta:\n            if key not in delta or not isinstance(delta[key], list): errors.append(f"BATCH_WORKING_MEMORY_FACT_DELTA_FIELD_INVALID:{row.get('chapter')}:{key}")\n        if row.get("web_self_review_result") != "PASS": errors.append(f"BATCH_WORKING_MEMORY_WEB_REVIEW_NOT_PASS:{row.get('chapter')}")\n    return errors\n'''
    runtime_path = ROOT / "scripts/novel_automation/workflow_400_cycle.py"
    runtime_path.write_text(runtime, encoding="utf-8")

    test = '''from __future__ import annotations\n\nfrom scripts.novel_automation.workflow_400_cycle import decide_cycle, validate_batch_working_memory, validate_long_term_memory\n\n\ndef main():\n    first = decide_cycle(formal_until=0, candidate_numbers=[1,2,3])\n    assert first.machine_checkpoint_due and not first.codex_review_due and not first.promotion_allowed\n    five = decide_cycle(formal_until=0, candidate_numbers=[1,2,3,4,5])\n    assert five.machine_checkpoint_due and not five.codex_review_due and not five.promotion_allowed\n    ten = decide_cycle(formal_until=0, candidate_numbers=list(range(1,11)))\n    assert ten.machine_checkpoint_due and ten.codex_review_due and ten.promotion_allowed\n    fifteen = decide_cycle(formal_until=10, candidate_numbers=list(range(11,16)))\n    assert not fifteen.codex_review_due and not fifteen.promotion_allowed\n    twenty = decide_cycle(formal_until=10, candidate_numbers=list(range(11,21)))\n    assert twenty.codex_review_due and twenty.promotion_allowed\n    try:\n        decide_cycle(formal_until=0, candidate_numbers=[1,2,3,4])\n    except ValueError:\n        pass\n    else:\n        raise AssertionError("unsupported endpoint must fail closed")\n    long_memory = {"schema_version":"1.0","project_id":"demo","formal_until":0,"facts":[],"character_states":[],"relationships":[],"knowledge_boundaries":[],"open_tasks":[],"foreshadowing":[],"promises":[],"causal_chains":[]}\n    assert validate_long_term_memory(long_memory, project_id="demo", formal_until=0) == []\n    working = {"schema_version":"1.0","project_id":"demo","base_formal_until":0,"chapters":[]}\n    for n in range(1,4):\n        working["chapters"].append({"chapter":f"CH{n:03d}","web_self_review_result":"PASS","fact_delta":{key:[] for key in ("facts_added","debts_opened","debts_resolved","character_state_changes","relationship_changes","knowledge_changes","tasks_opened","tasks_resolved","foreshadowing_opened","foreshadowing_resolved","promises_opened","promises_resolved","causal_links_added")}})\n    assert validate_batch_working_memory(working, project_id="demo", base_formal_until=0, candidate_numbers=[1,2,3]) == []\n    print("WORKFLOW_400_DUAL_ENDPOINT_TESTS_PASS")\n\n\nif __name__ == "__main__":\n    main()\n'''
    test_path = ROOT / "tests/novel_automation/test_workflow_400_dual_endpoint.py"
    test_path.write_text(test, encoding="utf-8")


def patch_runtime():
    # 4.0 no longer requires the server->web->server fact-packet handshake. Web review receipts
    # travel with the final candidate; the server recomputes exact bytes and verifies them.
    path = ROOT / "scripts/novel_automation/quality_extensions.py"
    text = path.read_text(encoding="utf-8")
    old = '''    raw = manifest.get("quality_extension")\n    if isinstance(raw, dict):\n        config = dict(raw)\n        config.setdefault("enabled", True)\n        config.setdefault("opening_review_required", True)\n        config.setdefault("initial_boundaries", [10, 20, 30])\n        config.setdefault("stable_interval", 20)\n        config.setdefault("recent_formal_window", 20)\n        config.setdefault("hard_warning_codes", [])\n        config.setdefault("web_session_handoff_interval", 10)\n        config["legacy_default"] = False\n        return config\n'''
    new = '''    raw = manifest.get("quality_extension")\n    if isinstance(raw, dict):\n        config = dict(raw)\n        config.setdefault("enabled", True)\n        if str(manifest.get("workflow_version") or "") == "4.0.0":\n            config["opening_review_required"] = False\n            config["initial_boundaries"] = [10]\n            config["stable_interval"] = 10\n            config.setdefault("recent_formal_window", 20)\n            config.setdefault("hard_warning_codes", [])\n            config["web_session_handoff_interval"] = 0\n            config["legacy_default"] = False\n            return config\n        config.setdefault("opening_review_required", True)\n        config.setdefault("initial_boundaries", [10, 20, 30])\n        config.setdefault("stable_interval", 20)\n        config.setdefault("recent_formal_window", 20)\n        config.setdefault("hard_warning_codes", [])\n        config.setdefault("web_session_handoff_interval", 10)\n        config["legacy_default"] = False\n        return config\n'''
    if old not in text:
        raise RuntimeError("PATCH_QUALITY_CONFIG_ANCHOR_MISSING")
    text = text.replace(old, new, 1)
    old = '''    forced, forced_reason, trigger_reasons = _review_trigger(project_root, chapters)\n    blockers.extend(trigger_reasons)\n'''
    new = '''    if str(manifest.get("workflow_version") or "") == "4.0.0":\n        forced, forced_reason, trigger_reasons = False, None, []\n    else:\n        forced, forced_reason, trigger_reasons = _review_trigger(project_root, chapters)\n    blockers.extend(trigger_reasons)\n'''
    if old not in text:
        raise RuntimeError("PATCH_QUALITY_TRIGGER_ANCHOR_MISSING")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

    path = ROOT / "scripts/novel_automation/isolated_review.py"
    text = path.read_text(encoding="utf-8")
    old = '''    candidates = [\n        project_root / "工程元数据/CREATIVE_CORE.json", project_root / "工程元数据/BOOK_PROMISE.json",\n        project_root / "工程元数据/BOOK_VOICE_CARD.json", project_root / "工程元数据/PUBLICATION_PACKAGE.json",\n        project_root / "工程元数据/CONTINUITY_STATE.json",\n        project_root / "发布资料/简介.md", project_root / "发布资料/书名与作者.md",\n    ]\n'''
    new = '''    candidates = [\n        project_root / "工程元数据/CREATIVE_CORE.json", project_root / "工程元数据/BOOK_PROMISE.json",\n        project_root / "工程元数据/BOOK_VOICE_CARD.json", project_root / "工程元数据/PUBLICATION_PACKAGE.json",\n        project_root / "工程元数据/CONTINUITY_STATE.json", project_root / "工程元数据/长期记忆.json",\n        project_root / "工程元数据/批次工作记忆.json", project_root / "全书总纲.md",\n        project_root / "L1_卷层/CURRENT_VOLUME.json",\n        project_root / "发布资料/简介.md", project_root / "发布资料/书名与作者.md",\n    ]\n'''
    if old not in text:
        raise RuntimeError("PATCH_ISOLATED_CONTEXT_ANCHOR_MISSING")
    text = text.replace(old, new, 1)
    old = '''你只能依据本目录中的匿名正文和白名单上下文审稿。不得假设你知道总纲、章节任务、作者意图、历史对话或其他仓库内容。\n'''
    new = '''你只能依据本目录中的匿名正文和白名单上下文审稿。四点零零版的白名单可以包含长期记忆、批次工作记忆、总纲、当前卷与当前故事阶段；它们用于检查几十章跨度的设定、伏笔、任务、人物关系和知识边界。发现长期记忆中的历史疑点时，只能根据白名单提供的相关旧章定向复核，不得自由浏览仓库或其他小说。\n'''
    if old not in text:
        raise RuntimeError("PATCH_ISOLATED_PROMPT_ANCHOR_MISSING")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

    path = ROOT / "scripts/novel_automation/validate_and_promote_project.py"
    text = path.read_text(encoding="utf-8")
    old = '''    if plan.retrospective_import or not plan.task_path.is_file():\n        return []\n'''
    new = '''    if str(manifest.get("workflow_version") or "") == "4.0.0":\n        return []\n    if plan.retrospective_import or not plan.task_path.is_file():\n        return []\n'''
    if old not in text:
        raise RuntimeError("PATCH_DUE_REVIEW_ANCHOR_MISSING")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

    # The structure validator must accept the new major family.
    path = ROOT / "scripts/novel_quality_runtime/validate_workflow_structure.py"
    text = path.read_text(encoding="utf-8")
    old = '''    if not isinstance(workflow_version, str) or not re.fullmatch(r"3\\.1\\.\\d+", workflow_version):\n        fail("WORKFLOW_VERSION_FAMILY_MISMATCH", workflow_version)\n'''
    new = '''    if not isinstance(workflow_version, str) or not (re.fullmatch(r"3\\.1\\.\\d+", workflow_version) or workflow_version == "4.0.0"):\n        fail("WORKFLOW_VERSION_FAMILY_MISMATCH", workflow_version)\n'''
    if old not in text:
        raise RuntimeError("PATCH_VERSION_FAMILY_ANCHOR_MISSING")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

    # Long-batch validator: five chapters are deterministic only; Codex is ten-chapter only.
    path = ROOT / "scripts/novel_quality_runtime/validate_long_batch_execution_policy.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace('require(context.get("small_review_every_chapters") == 5, "SMALL_REVIEW_MUST_BE_5")', 'require(context.get("machine_checkpoint_every_chapters") == 5, "MACHINE_CHECKPOINT_MUST_BE_5")')
    text = text.replace('require(context.get("web_session_handoff_every_chapters_for_new_projects") == 10, "WEB_SESSION_HANDOFF_MUST_BE_10")', 'require(context.get("server_codex_review_every_chapters") == 10, "SERVER_CODEX_REVIEW_MUST_BE_10")\n    require(context.get("web_session_handoff_every_chapters_for_new_projects") == 0, "MID_CYCLE_WEB_HANDOFF_MUST_BE_DISABLED")')
    old = '''        "FACT_LEDGER", "OPEN_DEBTS", "CHARACTER_KNOWLEDGE_BOUNDARIES",\n        "FORESHADOWING_REGISTRY",\n'''
    new = '''        "FACT_LEDGER", "OPEN_DEBTS", "CHARACTER_KNOWLEDGE_BOUNDARIES",\n        "FORESHADOWING_REGISTRY", "LONG_TERM_MEMORY", "BATCH_WORKING_MEMORY",\n'''
    if old not in text:
        raise RuntimeError("PATCH_LONG_CONTEXT_ANCHOR_MISSING")
    text = text.replace(old, new, 1)
    old = '''    require(codex.get("isolated_quality_review_uses_whitelist_packet_only") is True, "ISOLATED_REVIEW_WHITELIST_REQUIRED")\n'''
    new = '''    require(codex.get("isolated_quality_review_uses_whitelist_packet_only") is True, "ISOLATED_REVIEW_WHITELIST_REQUIRED")\n    require(codex.get("review_every_chapters") == 10, "SERVER_CODEX_REVIEW_INTERVAL_MUST_BE_10")\n    require(codex.get("ordinary_chapter_review_forbidden") is True, "SERVER_CODEX_ORDINARY_CHAPTER_REVIEW_NOT_FORBIDDEN")\n    require(codex.get("opening_ch001_ch003_review_forbidden") is True, "SERVER_CODEX_OPENING_REVIEW_NOT_FORBIDDEN")\n    require(codex.get("five_chapter_review_forbidden") is True, "SERVER_CODEX_FIVE_CHAPTER_REVIEW_NOT_FORBIDDEN")\n'''
    if old not in text:
        raise RuntimeError("PATCH_CODEX_VALIDATOR_ANCHOR_MISSING")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

    path = ROOT / "scripts/novel_quality_runtime/test_long_batch_execution_policy.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace('changed["context_window"]["small_review_every_chapters"] = 5', 'changed["context_window"]["machine_checkpoint_every_chapters"] = 5')
    # Existing negative tests remain useful; add direct cadence assertions after the main policy validation.
    marker = '''    module.validate_unique_branch_alignment(unique, policy, version)\n'''
    addition = '''    module.validate_unique_branch_alignment(unique, policy, version)\n    assert policy["context_window"]["machine_checkpoint_every_chapters"] == 5\n    assert policy["context_window"]["server_codex_review_every_chapters"] == 10\n    assert policy["server_codex"]["ordinary_chapter_review_forbidden"] is True\n    assert policy["server_codex"]["opening_ch001_ch003_review_forbidden"] is True\n'''
    if marker not in text:
        raise RuntimeError("PATCH_LONG_TEST_ANCHOR_MISSING")
    path.write_text(text.replace(marker, addition, 1), encoding="utf-8")

    # CI runs the new dedicated 4.0 tests.
    path = ROOT / ".github/workflows/novel-workflow.yml"
    text = path.read_text(encoding="utf-8")
    marker = '''      - name: Run 3.1.4 quality convergence regression tests\n        run: python tests/novel_automation/test_workflow_314_quality_convergence.py\n'''
    addition = marker + '''      - name: Run 4.0.0 dual-endpoint ten-chapter regression tests\n        run: python tests/novel_automation/test_workflow_400_dual_endpoint.py\n'''
    if marker not in text:
        raise RuntimeError("PATCH_CI_ANCHOR_MISSING")
    path.write_text(text.replace(marker, addition, 1), encoding="utf-8")


def patch_dispatcher_for_cycle():
    path = ROOT / "scripts/novel_automation/status.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace('ALLOWED_STATUSES = {"IDLE", "WAITING", "PASS", "BLOCKED", "NEEDS_OWNER", "INTERNAL_ERROR"}', 'ALLOWED_STATUSES = {"IDLE", "WAITING", "PASS", "MACHINE_CHECKED", "BLOCKED", "NEEDS_OWNER", "INTERNAL_ERROR"}')
    text = text.replace('"promoted_range": processed_range if status == "PASS" else None,', '"promoted_range": processed_range if status == "PASS" else None,')
    path.write_text(text, encoding="utf-8")

    path = ROOT / "scripts/novel_automation/novel_dispatcher.py"
    text = path.read_text(encoding="utf-8")
    old_import = '''from .validate_and_promote_project import validate_project\n'''
    new_import = '''from .validate_and_promote_project import validate_project\nfrom .workflow_400_cycle import decide_cycle, is_four_zero\n'''
    if old_import not in text:
        raise RuntimeError("PATCH_DISPATCH_IMPORT_ANCHOR_MISSING")
    text = text.replace(old_import, new_import, 1)
    old = '''            if not allow_promotion:\n                status = _blocked_only_status(status)\n'''
    new = '''            if status.get("status") == "PASS" and is_four_zero(project.manifest, state):\n                numbers = [row.number for row in candidate_rows]\n                decision = decide_cycle(formal_until=formal_until, candidate_numbers=numbers)\n                if not decision.promotion_allowed:\n                    status = build_status(\n                        project_id=status["project_id"], project_path=status["project_path"], branch=status["branch"],\n                        workflow_version=status["workflow_version"], validation_profile=status.get("validation_profile"),\n                        formal_until_before=formal_until, formal_until_after=formal_until, status="MACHINE_CHECKED",\n                        input_commit=status.get("input_commit"), discovered_range=status.get("discovered_range"),\n                        processed_range=status.get("processed_range"), first_blocked_chapter=None, blocking_reasons=(),\n                        chapter_results=status.get("chapter_results", []), validation_results=status.get("validation_results", []),\n                        batch_first_blocked_chapter=None, batch_blocking_reasons=(), needs_owner_action=False, retryable=True,\n                        project_state_sha256=status.get("project_state_sha256"),\n                    )\n                    status["machine_checkpoint_kind"] = decision.checkpoint_kind\n                    status["server_codex_due"] = False\n                    status["formal_promotion_deferred"] = True\n            if not allow_promotion:\n                status = _blocked_only_status(status)\n'''
    if old not in text:
        raise RuntimeError("PATCH_DISPATCH_CYCLE_ANCHOR_MISSING")
    text = text.replace(old, new, 1)
    # Persist successful machine-only checkpoint receipts without promotion.
    old = '''        if status["status"] == "PASS":\n            try:\n'''
    new = '''        if status["status"] == "MACHINE_CHECKED":\n            write_receipts(\n                receipt_dir=receipt_dir,\n                status_payload=status,\n                run_payload=status,\n                failure_payload=None,\n            )\n        elif status["status"] == "PASS":\n            try:\n'''
    if old not in text:
        raise RuntimeError("PATCH_DISPATCH_MACHINE_CHECK_ANCHOR_MISSING")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def update_ruleset_rebuilder():
    path = ROOT / "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"
    text = path.read_text(encoding="utf-8")
    marker = '''CURRENT_ADDITIONS = {\n'''
    additions = '''CURRENT_ADDITIONS = {\n    "workflow/current/DUAL_ENDPOINT_TEN_CHAPTER_POLICY.json": "machine_policy",\n    "scripts/novel_automation/workflow_400_cycle.py": "runtime",\n    "tests/novel_automation/test_workflow_400_dual_endpoint.py": "test",\n'''
    if marker not in text:
        raise RuntimeError("PATCH_RULESET_REBUILDER_ANCHOR_MISSING")
    path.write_text(text.replace(marker, additions, 1), encoding="utf-8")


def main():
    update_version()
    update_all_current_json_versions()
    update_registry_and_current()
    update_current_policy()
    update_workflow_machine()
    update_quality_cycle()
    update_long_batch()
    update_isolated_policy()
    update_opening_policy()
    update_machine_gates()
    update_pipeline()
    update_reliability()
    update_migration_policy()
    update_layout()
    update_human_flow()
    create_four_zero_policy_and_runtime()
    patch_runtime()
    patch_dispatcher_for_cycle()
    update_ruleset_rebuilder()
    print(json.dumps({"result":"PASS","workflow_version":VERSION,"next":"rebuild_effective_ruleset_and_run_regressions"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
