import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "scripts" / "novel_quality_runtime"
if str(RUNTIME) not in sys.path:
    sys.path.insert(0, str(RUNTIME))

from market_kb_retrieval_common import knowledge_inventory, query_knowledge


def load_json(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_gate_requires_three_fail_closed_receipts():
    gate = load_json("workflow/current/MARKET_KB_RETRIEVAL_AND_REUSE_GATE.json")
    assert gate["gate_id"] == "NEW_BOOK_FULL_KB_RETRIEVAL_REUSE_BEFORE_P3"
    assert gate["before"] == "P3_BOOK_DIRECTION"
    assert gate["receipts"]["retrieval"] == "工程元数据/KB_RETRIEVAL_RECEIPT.json"
    assert gate["receipts"]["reuse_or_gap"] == "工程元数据/KB_REUSE_OR_GAP_DECISION.json"
    assert gate["receipts"]["consumption"] == "工程元数据/KB_CONSUMPTION_RECEIPT.json"
    assert set(gate["sample_registry_refs"]) == {
        "market-kb/01_SAMPLE_REGISTRY.json",
        "market-kb/13_INCREMENTAL_SAMPLE_REGISTRY.json",
    }
    rules = gate["rules"]
    assert rules["full_structured_kb_index_traversal_required"] is True
    assert rules["raw_sample_fulltext_global_traversal_forbidden"] is True
    assert rules["duplicate_scan_must_cover_foundation_and_incremental_sample_registries"] is True
    assert rules["duplicate_full_teardown_check_required_before_new_sample_teardown"] is True
    assert rules["all_retrieval_top_hits_must_be_consumed_or_rejected_with_reason"] is True
    assert rules["minimum_distinct_consumed_knowledge_ids_across_p3_options"] == 3


def test_state_machine_blocks_p3_without_retrieval_reuse_consumption():
    state = load_json("workflow/current/WORKFLOW_STATE_MACHINE.json")
    p2 = state["phases"]["P2_RESEARCH"]
    required = set(p2["required_artifacts"])
    assert "工程元数据/KB_RETRIEVAL_RECEIPT.json" in required
    assert "工程元数据/KB_REUSE_OR_GAP_DECISION.json" in required
    assert "工程元数据/KB_CONSUMPTION_RECEIPT.json" in required
    assert p2["full_structured_kb_index_traversal_required"] is True
    assert p2["duplicate_full_teardown_check_required_before_new_sample"] is True


def test_receipt_schemas_are_strict_and_consumption_is_material():
    retrieval = load_json("workflow/current/KB_RETRIEVAL_RECEIPT.schema.json")
    reuse = load_json("workflow/current/KB_REUSE_OR_GAP_DECISION.schema.json")
    consumption = load_json("workflow/current/KB_CONSUMPTION_RECEIPT.schema.json")
    assert retrieval["additionalProperties"] is False
    assert retrieval["properties"]["full_index_traversal"]["const"] is True
    assert retrieval["properties"]["raw_sample_text_injected"]["const"] is False
    assert reuse["additionalProperties"] is False
    assert reuse["properties"]["all_required_duties_decided"]["const"] is True
    duplicate = reuse["properties"]["duplicate_full_teardown_check"]
    assert "registry_refs" in duplicate["required"]
    assert duplicate["properties"]["registry_refs"]["minItems"] == 2
    assert consumption["additionalProperties"] is False
    assert consumption["properties"]["distinct_consumed_knowledge_count"]["minimum"] == 3
    assert consumption["properties"]["all_retrieval_top_hits_accounted_for"]["const"] is True


def test_retrieval_runtime_traverses_real_structured_kb_with_unique_ids():
    inventory = knowledge_inventory(ROOT)
    assert inventory["source_file_count"] >= 8
    assert inventory["knowledge_entry_count"] >= 10
    assert len(inventory["index_snapshot_sha256"]) == 64
    assert len(inventory["knowledge_ids"]) == len(set(inventory["knowledge_ids"]))
    assert not any(kid.startswith("AUTO_BOOK_TEARDOWN_root_story_engine") for kid in inventory["knowledge_ids"])
    assert "QF_BEAST_PET_AS_AGENT_AND_RESOURCE" in inventory["knowledge_ids"]
    assert "QF_NILIN_EVIDENCE_CHANGES_PERMISSION" in inventory["knowledge_ids"]
    hits = query_knowledge(ROOT, ["女频", "开篇", "关系", "生命周期"], 12)
    assert hits
    valid = set(inventory["knowledge_ids"])
    assert all(row["knowledge_id"] in valid for row in hits)


def test_incremental_registry_closes_historical_duplicate_gap():
    incremental = load_json("market-kb/13_INCREMENTAL_SAMPLE_REGISTRY.json")
    pairs = {(row["title"], row["author"]) for row in incremental["samples"].values()}
    assert ("亏成首富从游戏开始", "青衫取醉") in pairs
    assert ("我在精神病院学斩神", "三九音域") in pairs
    assert ("御兽从零分开始", "给我加葱") in pairs
    source = (ROOT / "scripts/novel_quality_runtime/validate_market_kb_reuse_gate.py").read_text(encoding="utf-8")
    assert "registered_title_author_pairs(root, expected_registry_refs)" in source


def test_standalone_validator_is_wired_into_ci():
    workflow = (ROOT / ".github/workflows/novel-workflow.yml").read_text(encoding="utf-8")
    assert "market-kb/**" in workflow
    assert "test_workflow_314_market_kb_retrieval_reuse_gate.py" in workflow
    assert "validate_market_kb_reuse_gate.py ." in workflow
    source = (ROOT / "scripts/novel_quality_runtime/validate_market_kb_reuse_gate.py").read_text(encoding="utf-8")
    assert "KB_RETRIEVAL_RECEIPT_MISSING" in source
    assert "KB_REUSE_OR_GAP_DECISION_MISSING" in source
    assert "KB_CONSUMPTION_RECEIPT_MISSING" in source
    assert "REGISTERED_SAMPLE_CANNOT_BE_FULL_TEARDOWN_AGAIN" in source
    assert "KB_RETRIEVAL_TOP_HITS_NOT_FULLY_ACCOUNTED_FOR" in source


def test_new_full_teardown_schema_preserves_reusable_atoms_and_source_quality():
    teardown = load_json("market-kb/BOOK_TEARDOWN.schema.json")
    quality = load_json("market-kb/SOURCE_QUALITY_MAP.schema.json")
    assert "knowledge_atoms" in teardown["required"]
    assert "source_quality_map_ref" in teardown["required"]
    atom = teardown["properties"]["knowledge_atoms"]["items"]
    for field in ["problem_solved", "mechanism", "failure_mode", "transfer_rule", "anti_copy_boundary", "evidence_chapter_ranges"]:
        assert field in atom["required"]
    assert "contaminated_or_untrusted_ranges" in quality["required"]
