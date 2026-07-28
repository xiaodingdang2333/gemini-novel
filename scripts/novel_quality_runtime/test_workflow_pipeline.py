from __future__ import annotations

import json
import tempfile
from pathlib import Path

from workflow_common import canonical_sha256, compute_metrics, read_json

ROOT = Path(__file__).resolve().parents[2]


def test_contract_hash_is_stable() -> None:
    data = {"chapter_id": "CH071", "chapter_jobs": ["推进剧情"], "contract_state": "IMMUTABLE"}
    assert canonical_sha256(data) == canonical_sha256(json.loads(json.dumps(data, ensure_ascii=False)))


def test_metrics_exclude_heading() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "CH071_test.md"
        path.write_text("# 第七十一章 标题\n\n正文一。\n\n“对白。”\n", encoding="utf-8")
        metrics = compute_metrics(path)
        assert metrics["body_chars_non_whitespace"] == len("正文一。“对白。”")
        assert metrics["paragraph_count"] == 2
        assert metrics["dialogue_led_paragraph_ratio"] == 0.5


def test_version_current_registry_routes_match() -> None:
    version = read_json(ROOT / "VERSION.json")
    current = read_json(ROOT / "CURRENT.json")
    registry = read_json(ROOT / "workflow/PROJECT_REGISTRY.json")
    assert version["canonical_workflow_version"] == "3.0.1"
    assert version["workflow_storage_path"] == "workflow/current"
    assert current["system"]["workflow_version"] == version["canonical_workflow_version"]
    assert current["system"]["workflow_path"] == version["workflow_storage_path"]
    assert current["system"]["effective_ruleset_manifest"] == version["effective_ruleset_manifest"]
    assert registry["workflow_version"] == version["canonical_workflow_version"]
    assert registry["effective_ruleset_ref"] == version["effective_ruleset_manifest"]


def test_machine_entry_has_two_to_three_options_and_four_decisions() -> None:
    machine = read_json(ROOT / "workflow/current/WORKFLOW_CURRENT.json")
    phase = next(item for item in machine["phases"] if item["id"] == "P3")
    assert phase["option_count"] == {"min": 2, "max": 3}
    assert len(machine["human_decisions"]) == 4
    publication_order = set(machine["publication_order"].split(";"))
    assert "MASTER_PLAN_LOCK_BEFORE_FINAL_TITLE_SYNOPSIS_TAGS_AND_COVER" in publication_order
    assert "FINAL_PUBLICATION_DIRECTORY_AND_COVER_BEFORE_CHAPTER_PRODUCTION" in publication_order


def test_machine_entry_exposes_current_execution_policies() -> None:
    machine = read_json(ROOT / "workflow/current/WORKFLOW_CURRENT.json")
    assert machine["active_workflow_allowlist"] == "workflow/current/ACTIVE_WORKFLOW_ALLOWLIST.json"
    assert machine["long_batch_execution_policy"] == "workflow/current/LONG_BATCH_EXECUTION_POLICY.json"
    assert machine["server_contracts"]["validator"] == "scripts/validate_server_integration_contracts.py"
    assert machine["execution_scale"]["small_task_chapters"]["max"] == 5
    assert machine["execution_scale"]["long_task_chapters"]["min"] == 6
    assert machine["server_write_policy"]["auto_upload_to_drafts_after_write"] is False
    assert machine["draft_upload_policy"]["exact_formal_blob_set_required"] is True
    assert machine["draft_upload_policy"]["idempotent_target_required"] is True


def test_research_risk_levels_and_fail_safe_downgrade() -> None:
    policy = read_json(ROOT / "workflow/current/RESEARCH_RISK_POLICY.json")
    assert set(policy["levels"]) == {"LIGHT", "STANDARD", "ENHANCED"}
    assert policy["levels"]["ENHANCED"]["requires_5n"] is True
    assert "higher plausible level" in policy["downgrade_rule"]


def test_rolling_plan_lock_levels() -> None:
    policy = read_json(ROOT / "workflow/current/ROLLING_PLAN_POLICY.json")
    assert policy["whole_book"]["lock"] == "STRONG_CORE_LOCK"
    assert policy["current_volume"]["lock"] == "STRONG_CHAPTER_LOCK"
    assert policy["next_volume"]["lock"] == "GROUP_LEVEL_LOCK"
    assert policy["future_volumes"]["lock"] == "DIRECTION_ONLY_LOCK"
    assert policy["legacy_full_detail_superset"]["accepted"] is True


def test_active_project_migrated_at_ch071() -> None:
    project = ROOT / "novels/全县等死，我把死县救活了"
    state = read_json(project / "工程元数据/PROJECT_STATE.json")
    static = read_json(project / "00_PROJECT.json")
    assert state["state_model"] == "SINGLE_DYNAMIC_SOURCE"
    assert state["workflow_migration_version"] == "3.0.1"
    assert state["formal_until"] == 70 and state["next_chapter"] == "CH071"
    assert state["current_volume_id"] == "VOL03"
    assert static["workflow_version"] == "3.0.1"


def test_story_stages_cover_current_volume_with_exact_seven_groups() -> None:
    project = ROOT / "novels/全县等死，我把死县救活了"
    pointer = read_json(project / "L1_卷层/CURRENT_VOLUME.json")
    current = pointer["current_volume"]
    expected = list(range(current["chapter_from"], current["chapter_to"] + 1))
    actual = []
    keys = ["step_1_goal","step_2_obstacles","step_3_effort","step_4_payoff","step_5_surprise","step_6_reversal","step_7_ending"]
    for path in sorted((project / "L2_故事阶段").glob("VOL03_STAGE*.json")):
        stage = read_json(path)
        assert all(key in stage for key in keys)
        assert stage["status"] == "STORY_STAGE_LOCKED"
        actual.extend(range(stage["chapter_range"]["from"], stage["chapter_range"]["to"] + 1))
    assert actual == expected


def test_plain_status_card_does_not_request_empty_human_action() -> None:
    card = read_json(ROOT / "novels/全县等死，我把死县救活了/状态卡/PROJECT_STATUS_CARD.json")
    assert card["user_action_required"] is False
    assert card["user_action"] == ""
    assert card["current_owner"] == "EXECUTOR"


def test_current_authorities_do_not_use_deleted_routes() -> None:
    paths = [ROOT / "VERSION.json", ROOT / "CURRENT.json", ROOT / "workflow/PROJECT_REGISTRY.json"]
    paths.extend(path for path in (ROOT / "workflow/current").glob("*") if path.is_file())
    text = "\n".join(path.read_text(encoding="utf-8-sig") for path in paths)
    assert "workflow/v2.2-LTS" not in text
    assert "validate_v16" not in text
    assert "V2_2_LTS_EFFECTIVE_RULESET" not in text


if __name__ == "__main__":
    tests = [value for name, value in sorted(globals().items()) if name.startswith("test_") and callable(value)]
    for test in tests:
        test()
    print(f"WORKFLOW_RUNTIME_TESTS_PASS:{len(tests)}")
