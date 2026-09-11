from __future__ import annotations

from scripts.novel_automation.workflow_400_cycle import decide_cycle, validate_batch_working_memory, validate_long_term_memory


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
    long_memory = {"schema_version":"1.0","project_id":"demo","formal_until":0,"facts":[],"character_states":[],"relationships":[],"knowledge_boundaries":[],"open_tasks":[],"open_debts":[],"foreshadowing":[],"promises":[],"causal_chains":[]}
    assert validate_long_term_memory(long_memory, project_id="demo", formal_until=0) == []
    working = {"schema_version":"1.0","project_id":"demo","base_formal_until":0,"chapters":[]}
    for n in range(1,4):
        working["chapters"].append({"chapter":f"CH{n:03d}","web_self_review_result":"PASS","fact_delta":{key:[] for key in ("facts_added","debts_opened","debts_resolved","character_state_changes","relationship_changes","knowledge_changes","tasks_opened","tasks_resolved","foreshadowing_opened","foreshadowing_resolved","promises_opened","promises_resolved","causal_links_added")}})
    assert validate_batch_working_memory(working, project_id="demo", base_formal_until=0, candidate_numbers=[1,2,3]) == []
    print("WORKFLOW_400_DUAL_ENDPOINT_TESTS_PASS")


if __name__ == "__main__":
    main()
