import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_json(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_new_book_p2_uses_three_creative_source_lanes():
    workflow = load_json("workflow/current/WORKFLOW_CURRENT.json")
    p2 = next(phase for phase in workflow["phases"] if phase["id"] == "P2")
    assert p2["creative_source_lanes"] == [
        "MODEL_NATIVE_BRAINSTORM",
        "TEARDOWN_FUNCTIONAL_RECOMBINATION",
        "RECENT_PUBLIC_NEWS_ABSTRACTION",
    ]
    assert p2["creative_source_lanes_required_for_new_books"] is True
    assert p2["recent_public_news_window_days"] == 30
    assert p2["news_seed_receipt_required_for_new_books"] is True
    assert p2["news_lane_must_win_final_selection"] is False


def test_news_seed_is_required_p2_evidence_but_not_forced_winner():
    state = load_json("workflow/current/WORKFLOW_STATE_MACHINE.json")
    p2 = state["phases"]["P2_RESEARCH"]
    assert "evidence/NEWS_CREATIVE_SEEDS_YYYYMMDD.json" in p2["required_artifacts"]
    assert "optional_when_needed" not in p2
    assert p2["news_lane_selection_required"] is False
    assert p2["existing_projects_retroactive_requirement"] is False


def test_machine_gate_no_longer_treats_news_as_stuck_only_fallback():
    gates = load_json("workflow/current/MACHINE_GATES.json")["gates"]["RESEARCH"]
    assert gates["creative_source_diversification_required_for_new_books"] is True
    assert gates["news_creative_seed_search_required_for_new_books"] is True
    assert gates["news_search_window_days"] == 30
    assert gates["news_candidate_must_be_selected"] is False
    assert "news_creative_seed_allowed_only_when_direction_or_stage_lacks_distinct_engine" not in gates


def test_human_workflow_states_news_is_normal_source_not_emergency_fallback():
    text = (ROOT / "workflow/current/WORKFLOW_CURRENT.md").read_text(encoding="utf-8")
    assert "新书在进入 P3 前固定执行三路独立创意来源" in text
    assert "不是等“没灵感”才补新闻" in text
    assert "不强制新闻组获胜" in text
