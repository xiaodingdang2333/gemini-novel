import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_json(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_p1_machine_workflow_requires_repository_materialization_before_p2():
    workflow = load_json("workflow/current/WORKFLOW_CURRENT.json")
    p1 = next(phase for phase in workflow["phases"] if phase["id"] == "P1")
    assert p1["repository_materialization_required_after_confirmation"] is True
    assert p1["registry_entry_required"] is True
    assert p1["chat_only_phase_progression_forbidden"] is True
    assert p1["p2_may_start_only_after_bootstrap_pass"] is True
    assert p1["project_bootstrap_receipt"] == "工程元数据/PROJECT_BOOTSTRAP_RECEIPT.json"
    bootstrap = workflow["project_bootstrap"]
    assert bootstrap["required_before"] == "P2_RESEARCH"
    assert bootstrap["provisional_project_path_allowed_before_final_title"] is True
    assert bootstrap["production_branch_required_during_p1_p2"] is False
    assert bootstrap["chat_only_research_direction_or_master_plan_is_noncanonical"] is True
    assert bootstrap["backfill_cannot_impersonate_original_phase_order"] is True


def test_state_machine_requires_bootstrap_receipt_in_p1_transition():
    state = load_json("workflow/current/WORKFLOW_STATE_MACHINE.json")
    p1 = state["phases"]["P1_PROJECT_BRIEF"]
    assert "工程元数据/PROJECT_BOOTSTRAP_RECEIPT.json" in p1["required_artifacts"]
    assert p1["repository_materialization_required_after_confirmation"] is True
    assert p1["registry_entry_required"] is True
    assert p1["chat_only_phase_progression_forbidden"] is True
    assert p1["project_state_may_enter_p2_only_after_bootstrap_pass"] is True
    assert state["new_project_only_artifacts"]["P1_REPOSITORY_MATERIALIZATION"] == [
        "工程元数据/PROJECT_BOOTSTRAP_RECEIPT.json"
    ]


def test_machine_gate_has_explicit_project_bootstrap_fail_closed_gate():
    gates = load_json("workflow/current/MACHINE_GATES.json")["gates"]
    bootstrap = gates["PROJECT_BOOTSTRAP"]
    assert bootstrap["before"] == "RESEARCH"
    assert bootstrap["receipt_ref"] == "工程元数据/PROJECT_BOOTSTRAP_RECEIPT.json"
    assert bootstrap["chat_only_confirmation_is_not_phase_evidence"] is True
    assert bootstrap["project_state_p2_before_bootstrap_result"] == "BLOCKED"
    assert bootstrap["backfill_cannot_impersonate_original_phase_order"] is True
    assert bootstrap["existing_projects_retroactive_block"] is False
    for required in [
        "stable_project_id",
        "repository_project_directory_present",
        "project_registry_entry_present",
        "project_bootstrap_receipt_pass",
        "bootstrap_receipt_matches_project_id_path_and_refs",
    ]:
        assert required in bootstrap["requires"]


def test_human_workflow_forbids_chat_only_p1_progression():
    text = (ROOT / "workflow/current/WORKFLOW_CURRENT.md").read_text(encoding="utf-8")
    assert "P1 人工确认不是“只在聊天里记住就算完成”" in text
    assert "PROJECT_BOOTSTRAP_RECEIPT.json" in text
    assert "一律不是 canonical phase evidence" in text
    assert "必须从 P1 仓库物化后的状态重新执行对应阶段" in text


def test_phase_validator_enforces_bootstrap_and_supports_explicit_project_path():
    source = (ROOT / "scripts/novel_quality_runtime/validate_project_phase_gate.py").read_text(encoding="utf-8")
    assert "PROJECT_BOOTSTRAP_GATE_EFFECTIVE_AT" in source
    assert "PROJECT_BOOTSTRAP_RECEIPT_MISSING" in source
    assert "PROJECT_BOOTSTRAP_RECEIPT_MISMATCH" in source
    assert "PROJECT_BOOTSTRAP_REQUIREMENTS_DIRECTORY_MISSING" in source
    assert 'parser.add_argument("--project-path"' in source
    assert "resolve_project_record(root, args.project_path)" in source
