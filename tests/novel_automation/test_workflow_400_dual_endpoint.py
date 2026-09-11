from __future__ import annotations

import json
import tempfile
from pathlib import Path
from types import SimpleNamespace

from scripts.novel_automation.quality_extensions import _quality_config
from scripts.novel_automation.validate_and_promote_project import (
    _candidate_due_review_reasons,
    _is_four_zero_migration_preserved_candidate,
)
from scripts.novel_automation.workflow_400_cycle import (
    decide_cycle,
    effective_workflow_version,
    is_four_zero,
    merge_working_memory,
    validate_batch_working_memory,
    validate_long_term_memory,
)
from scripts.validate_novel_project_layout import phase_required_files

ROOT = Path(__file__).resolve().parents[2]


def main():
    one = decide_cycle(formal_until=0, candidate_numbers=[1])
    assert not one.machine_checkpoint_due and not one.codex_review_due and not one.promotion_allowed and one.checkpoint_kind == "IN_PROGRESS"
    first = decide_cycle(formal_until=0, candidate_numbers=[1,2,3])
    assert first.machine_checkpoint_due and not first.codex_review_due and not first.promotion_allowed and first.checkpoint_kind == "OPENING_THREE"
    four = decide_cycle(formal_until=0, candidate_numbers=[1,2,3,4])
    assert not four.machine_checkpoint_due and not four.codex_review_due and not four.promotion_allowed and four.checkpoint_kind == "IN_PROGRESS"
    five = decide_cycle(formal_until=0, candidate_numbers=[1,2,3,4,5])
    assert five.machine_checkpoint_due and not five.codex_review_due and not five.promotion_allowed and five.checkpoint_kind == "FIVE_CHAPTER"
    nine = decide_cycle(formal_until=0, candidate_numbers=list(range(1,10)))
    assert not nine.machine_checkpoint_due and not nine.codex_review_due and not nine.promotion_allowed
    ten = decide_cycle(formal_until=0, candidate_numbers=list(range(1,11)))
    assert ten.machine_checkpoint_due and ten.codex_review_due and ten.promotion_allowed and ten.checkpoint_kind == "TEN_CHAPTER"
    eleven = decide_cycle(formal_until=10, candidate_numbers=[11])
    assert not eleven.machine_checkpoint_due and not eleven.codex_review_due and not eleven.promotion_allowed
    fifteen = decide_cycle(formal_until=10, candidate_numbers=list(range(11,16)))
    assert fifteen.machine_checkpoint_due and not fifteen.codex_review_due and not fifteen.promotion_allowed
    twenty = decide_cycle(formal_until=10, candidate_numbers=list(range(11,21)))
    assert twenty.codex_review_due and twenty.promotion_allowed
    try:
        decide_cycle(formal_until=0, candidate_numbers=list(range(1,12)))
    except ValueError as exc:
        assert "FOUR_ZERO_QUALITY_BOUNDARY_EXCEEDED" in str(exc)
    else:
        raise AssertionError("crossing an unclosed ten-chapter boundary must fail closed")
    long_memory = {"schema_version":"1.0","project_id":"demo","formal_until":0,"facts":[],"character_states":[],"relationships":[],"knowledge_boundaries":[],"open_tasks":[],"open_debts":[],"foreshadowing":[],"promises":[],"causal_chains":[],"history_index":[]}
    assert validate_long_term_memory(long_memory, project_id="demo", formal_until=0) == []
    working = {"schema_version":"1.0","project_id":"demo","base_formal_until":0,"chapters":[]}
    for n in range(1,4):
        working["chapters"].append({"chapter":f"CH{n:03d}","web_self_review_result":"PASS","fact_delta":{key:[] for key in ("facts_added","debts_opened","debts_resolved","character_state_changes","relationship_state_changes","knowledge_changes","tasks_opened","tasks_resolved","foreshadowing_opened","foreshadowing_resolved","promises_opened","promises_resolved","causal_links_added")}})
    assert validate_batch_working_memory(working, project_id="demo", base_formal_until=0, candidate_numbers=[1,2,3]) == []
    working["chapters"][0]["fact_delta"]["facts_added"] = ["第一章建立的重要事实"]
    working["chapters"][0]["fact_delta"]["promises_opened"] = ["第一章留下的重要承诺"]
    merged = merge_working_memory(long_memory, working, new_formal_until=3)
    assert merged["formal_until"] == 3
    assert {"section":"facts","memory_item":"第一章建立的重要事实","chapter_refs":["CH001"]} in merged["history_index"]
    assert {"section":"promises","memory_item":"第一章留下的重要承诺","chapter_refs":["CH001"]} in merged["history_index"]
    assert validate_long_term_memory(merged, project_id="demo", formal_until=3) == []
    template = json.loads((ROOT / "workflow/current/NEW_PROJECT_AUTOMATION_MANIFEST.template.json").read_text(encoding="utf-8"))
    assert template["workflow_version"] == "4.0.0"
    assert template["semantic_review_executor"] == "WEB_CHATGPT"
    assert template["quality_extension"]["opening_review_required"] is False
    assert template["quality_extension"]["initial_boundaries"] == [10]
    assert template["quality_extension"]["stable_interval"] == 10
    assert template["quality_extension"]["web_session_handoff_interval"] == 0

    legacy_manifest = {
        "workflow_version": "3.1.4",
        "quality_extension": {
            "enabled": True,
            "opening_review_required": True,
            "initial_boundaries": [10, 20, 30],
            "stable_interval": 20,
            "web_session_handoff_interval": 10,
        },
    }
    migrated_state = {
        "workflow_version": "3.1.4",
        "workflow_migration_version": "4.0.0",
        "formal_until": 0,
    }
    assert effective_workflow_version(legacy_manifest, migrated_state) == "4.0.0"
    assert is_four_zero(legacy_manifest, migrated_state)
    migrated_state["migration_boundary"] = {
        "last_historical_chapter": "CH003",
        "first_current_workflow_chapter": "CH004",
        "historical_body_mutation_forbidden": True,
    }
    assert _is_four_zero_migration_preserved_candidate(legacy_manifest, migrated_state, "CH001")
    assert _is_four_zero_migration_preserved_candidate(legacy_manifest, migrated_state, "CH003")
    assert not _is_four_zero_migration_preserved_candidate(legacy_manifest, migrated_state, "CH004")
    migrated_config = _quality_config(legacy_manifest, migrated_state)
    assert migrated_config["opening_review_required"] is False
    assert migrated_config["initial_boundaries"] == [10]
    assert migrated_config["stable_interval"] == 10
    assert migrated_config["web_session_handoff_interval"] == 0

    with tempfile.TemporaryDirectory() as td:
        project = Path(td)
        task = project / "CH004_CONTRACT.json"
        task.write_text(json.dumps({"story_stage_ref": "L2_故事阶段/MISSING.json"}), encoding="utf-8")
        plan = SimpleNamespace(retrospective_import=False, task_path=task)
        assert _candidate_due_review_reasons(
            project_root=project,
            manifest=legacy_manifest,
            plan=plan,
            candidate_sha256={},
            project_state=migrated_state,
        ) == []
        legacy_reasons = _candidate_due_review_reasons(
            project_root=project,
            manifest=legacy_manifest,
            plan=plan,
            candidate_sha256={},
            project_state={"workflow_version": "3.1.4"},
        )
        assert "DUE_REVIEW_STAGE_BINDING_INVALID" in legacy_reasons

    schema = json.loads((ROOT / "workflow/current/AUTOMATION_MANIFEST.schema.json").read_text(encoding="utf-8"))
    assert "enum" not in schema["properties"]["workflow_version"]
    assert schema["properties"]["semantic_review_executor"]["default"] == "WEB_CHATGPT"

    status_schema = json.loads((ROOT / "workflow/current/AUTOMATION_STATUS.schema.json").read_text(encoding="utf-8"))
    assert "enum" not in status_schema["properties"]["workflow_version"]
    assert "MACHINE_CHECKED" in status_schema["properties"]["status"]["enum"]

    upload_schema = json.loads((ROOT / "server-integration/schemas/project-upload-fields.schema.json").read_text(encoding="utf-8"))
    assert "enum" not in upload_schema["properties"]["workflow_version"]

    long_schema = json.loads((ROOT / "workflow/current/LONG_TERM_MEMORY.schema.json").read_text(encoding="utf-8"))
    batch_schema = json.loads((ROOT / "workflow/current/BATCH_WORKING_MEMORY.schema.json").read_text(encoding="utf-8"))
    assert "open_debts" in long_schema["required"]
    assert "history_index" in long_schema["required"]
    batch_delta_required = batch_schema["properties"]["chapters"]["items"]["properties"]["fact_delta"]["required"]
    assert "relationship_state_changes" in batch_delta_required
    assert "relationship_changes" not in batch_delta_required

    standard = json.loads((ROOT / "workflow/current/PROJECT_LAYOUT_STANDARD.json").read_text(encoding="utf-8"))
    profile = standard["profiles"]["CURRENT"]
    with tempfile.TemporaryDirectory() as td:
        project = Path(td)
        state = {"phase": "P7_CHAPTER_PRODUCTION", "formal_until": 0}
        issues: list[str] = []
        four_zero_missing = phase_required_files(project, profile, state, issues, four_zero_project=True)
        assert "工程元数据/长期记忆.json" in four_zero_missing
        assert "工程元数据/批次工作记忆.json" in four_zero_missing
        legacy_missing = phase_required_files(project, profile, state, [], four_zero_project=False)
        assert "工程元数据/长期记忆.json" not in legacy_missing
        assert "工程元数据/批次工作记忆.json" not in legacy_missing

    print("WORKFLOW_400_DUAL_ENDPOINT_TESTS_PASS")


if __name__ == "__main__":
    main()
