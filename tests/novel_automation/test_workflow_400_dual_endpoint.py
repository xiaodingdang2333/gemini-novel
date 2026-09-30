from __future__ import annotations

import hashlib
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
    batch_working_memory_prefix_sha256,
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
        working["chapters"].append({
            "chapter": f"CH{n:03d}",
            "draft_sha256": "a" * 64,
            "review_ref": f"章节审查/CH{n:03d}_GIT_REVIEW_RECEIPT.json",
            "review_sha256": "b" * 64,
            "review_result": "PASS",
            "review_origin": "WEB_CHATGPT",
            "fact_delta": {key:[] for key in ("facts_added","debts_opened","debts_resolved","character_state_changes","relationship_state_changes","knowledge_changes","tasks_opened","tasks_resolved","foreshadowing_opened","foreshadowing_resolved","promises_opened","promises_resolved","causal_links_added")},
        })
    assert validate_batch_working_memory(working, project_id="demo", base_formal_until=0, candidate_numbers=[1,2,3]) == []
    working["chapters"][0]["fact_delta"]["facts_added"] = ["第一章建立的重要事实"]
    working["chapters"][0]["fact_delta"]["promises_opened"] = ["第一章留下的重要承诺"]
    merged = merge_working_memory(long_memory, working, new_formal_until=3)
    assert merged["formal_until"] == 3
    assert {"section":"facts","memory_item":"第一章建立的重要事实","chapter_refs":["CH001"]} in merged["history_index"]
    assert {"section":"promises","memory_item":"第一章留下的重要承诺","chapter_refs":["CH001"]} in merged["history_index"]
    assert validate_long_term_memory(merged, project_id="demo", formal_until=3) == []
    dependency_probe = {
        "schema_version": "1.0",
        "project_id": "demo",
        "base_formal_until": 0,
        "chapters": [{
            "chapter": "CH001",
            "draft_sha256": "a" * 64,
            "review_ref": "章节审查/CH001.json",
            "review_sha256": "b" * 64,
            "review_result": "PASS",
            "review_origin": "WEB_CHATGPT",
            "fact_delta": {key: [] for key in (
                "facts_added","debts_opened","debts_resolved","character_state_changes",
                "relationship_state_changes","knowledge_changes","tasks_opened","tasks_resolved",
                "foreshadowing_opened","foreshadowing_resolved","promises_opened",
                "promises_resolved","causal_links_added"
            )},
        }],
    }
    prefix_before = batch_working_memory_prefix_sha256(dependency_probe, prior_count=1)
    dependency_probe["chapters"][0]["draft_sha256"] = "c" * 64
    dependency_probe["chapters"][0]["review_sha256"] = "d" * 64
    dependency_probe["chapters"][0]["review_ref"] = "章节审查/CH001_RECHECK.json"
    prefix_same_semantics = batch_working_memory_prefix_sha256(dependency_probe, prior_count=1)
    assert prefix_same_semantics == prefix_before
    dependency_probe["chapters"][0]["fact_delta"]["facts_added"] = ["事实状态已经改变"]
    prefix_after_semantic_change = batch_working_memory_prefix_sha256(dependency_probe, prior_count=1)
    assert prefix_after_semantic_change != prefix_before

    with tempfile.TemporaryDirectory() as td:
        project = Path(td)
        (project / "草稿").mkdir()
        (project / "章节审查").mkdir()
        draft = project / "草稿/CH001_Test.md"
        draft.write_text("# 第一章\n\n新的正文内容产生了明确变化。\n", encoding="utf-8")
        draft_sha = hashlib.sha256(draft.read_bytes()).hexdigest()
        delta = {
            "facts_added": ["新的事实已经建立"],
            "debts_opened": [], "debts_resolved": [],
            "character_state_changes": [], "relationship_state_changes": [],
            "knowledge_changes": [], "tasks_opened": [], "tasks_resolved": [],
            "foreshadowing_opened": [], "foreshadowing_resolved": [],
            "promises_opened": [], "promises_resolved": [], "causal_links_added": [],
        }
        review = {
            "schema_version": "2.2",
            "project_id": "demo",
            "chapter": "CH001",
            "draft_sha256": draft_sha,
            "review_result": "PASS",
            "fact_delta": delta,
        }
        review_path = project / "章节审查/CH001_GIT_REVIEW_RECEIPT.json"
        review_path.write_text(json.dumps(review, ensure_ascii=False), encoding="utf-8")
        bound = {
            "schema_version": "1.0",
            "project_id": "demo",
            "base_formal_until": 0,
            "chapters": [{
                "chapter": "CH001",
                "draft_sha256": draft_sha,
                "review_ref": "章节审查/CH001_GIT_REVIEW_RECEIPT.json",
                "review_sha256": hashlib.sha256(review_path.read_bytes()).hexdigest(),
                "review_result": "PASS",
                "review_origin": "WEB_CHATGPT",
                "fact_delta": delta,
            }],
        }
        assert validate_batch_working_memory(
            bound,
            project_id="demo",
            base_formal_until=0,
            candidate_numbers=[1],
            project_root=project,
            draft_directory="草稿",
            project_state={"workflow_version": "4.0.0"},
        ) == []
        draft.write_text("# 第一章\n\n正文已经被修改。\n", encoding="utf-8")
        stale = validate_batch_working_memory(
            bound,
            project_id="demo",
            base_formal_until=0,
            candidate_numbers=[1],
            project_root=project,
            draft_directory="草稿",
            project_state={"workflow_version": "4.0.0"},
        )
        assert "BATCH_WORKING_MEMORY_DRAFT_SHA_MISMATCH:CH001" in stale

    template = json.loads((ROOT / "workflow/current/NEW_PROJECT_AUTOMATION_MANIFEST.template.json").read_text(encoding="utf-8"))
    assert template["workflow_version"] == "4.2.0"
    assert template["semantic_review_executor"] == "SERVER_AGY_CONTEXT_ISOLATED"
    assert template["quality_extension"]["opening_review_required"] is False
    assert template["quality_extension"]["initial_boundaries"] == [5]
    assert template["quality_extension"]["stable_interval"] == 5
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
    native_410_state = {"workflow_version": "4.1.0", "formal_until": 0}
    assert effective_workflow_version({"workflow_version": "4.1.0"}, native_410_state) == "4.1.0"
    assert is_four_zero({"workflow_version": "4.1.0"}, native_410_state)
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

    migrated_without_quality_block = _quality_config(
        {"workflow_version": "3.1.4"},
        migrated_state,
    )
    assert migrated_without_quality_block["opening_review_required"] is False
    assert migrated_without_quality_block["initial_boundaries"] == [10]
    assert migrated_without_quality_block["stable_interval"] == 10
    assert migrated_without_quality_block["web_session_handoff_interval"] == 0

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
    assert schema["properties"]["semantic_review_executor"]["default"] == "SERVER_AGY_CONTEXT_ISOLATED"

    status_schema = json.loads((ROOT / "workflow/current/AUTOMATION_STATUS.schema.json").read_text(encoding="utf-8"))
    assert "enum" not in status_schema["properties"]["workflow_version"]
    assert "MACHINE_CHECKED" in status_schema["properties"]["status"]["enum"]

    upload_schema = json.loads((ROOT / "server-integration/schemas/project-upload-fields.schema.json").read_text(encoding="utf-8"))
    assert "enum" not in upload_schema["properties"]["workflow_version"]

    long_schema = json.loads((ROOT / "workflow/current/LONG_TERM_MEMORY.schema.json").read_text(encoding="utf-8"))
    batch_schema = json.loads((ROOT / "workflow/current/BATCH_WORKING_MEMORY.schema.json").read_text(encoding="utf-8"))
    assert "open_debts" in long_schema["required"]
    assert "history_index" in long_schema["required"]
    batch_item = batch_schema["properties"]["chapters"]["items"]
    for field in ("draft_sha256", "review_ref", "review_sha256", "review_result", "review_origin"):
        assert field in batch_item["required"]
    batch_delta_required = batch_item["properties"]["fact_delta"]["required"]
    assert "relationship_state_changes" in batch_delta_required
    assert "relationship_changes" not in batch_delta_required

    review_schema = json.loads((ROOT / "workflow/current/GIT_REVIEW_RECEIPT.schema.json").read_text(encoding="utf-8"))
    assert "2.2" in review_schema["properties"]["schema_version"]["enum"]
    assert "causal_links_added" in review_schema["$defs"]["fact_delta_4_0"]["required"]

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
