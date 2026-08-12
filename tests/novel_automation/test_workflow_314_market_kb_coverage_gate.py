import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_json(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_market_kb_coverage_gate_is_canonical_and_fail_closed():
    gate = load_json("workflow/current/MARKET_KB_COVERAGE_GATE.json")
    assert gate["gate_id"] == "NEW_BOOK_MARKET_KB_COVERAGE_BEFORE_P3"
    assert gate["before"] == "P3_BOOK_DIRECTION"
    assert gate["sample_coverage_check_ref"] == "工程元数据/SAMPLE_COVERAGE_CHECK.json"
    assert gate["incremental_receipt_ref"] == "工程元数据/MARKET_KB_INCREMENTAL_RECEIPT.json"
    assert gate["kb_control_ref"] == "market-kb/00_KB_CONTROL.json"
    assert gate["foundation_manifest_ref"] == "market-kb/12_KB_MANIFEST.json"
    rules = gate["rules"]
    assert rules["sample_coverage_check_is_mandatory"] is True
    assert rules["current_kb_snapshot_authority_is_00_kb_control"] is True
    assert rules["foundation_manifest_is_not_current_incremental_snapshot_authority"] is True
    assert rules["incremental_required_blocks_p3_until_batch_merge_committed"] is True
    assert rules["project_level_5n_research_does_not_substitute_for_market_kb_coverage_check"] is True
    assert rules["existing_projects_retroactive_block"] is False


def test_state_machine_requires_sample_coverage_and_conditional_incremental_receipt():
    state = load_json("workflow/current/WORKFLOW_STATE_MACHINE.json")
    p2 = state["phases"]["P2_RESEARCH"]
    assert "工程元数据/SAMPLE_COVERAGE_CHECK.json" in p2["required_artifacts"]
    conditional = p2["conditional_artifacts"]
    assert any(
        row.get("when") == "SAMPLE_COVERAGE_CHECK.decision == INCREMENTAL_SAMPLE_REQUIRED"
        and row.get("requires") == "工程元数据/MARKET_KB_INCREMENTAL_RECEIPT.json"
        for row in conditional
    )
    assert p2["project_level_research_does_not_substitute_for_market_kb_coverage"] is True


def test_phase_validator_enforces_current_control_snapshot_before_p3():
    source = (ROOT / "scripts/novel_quality_runtime/validate_project_phase_gate.py").read_text(encoding="utf-8")
    assert "validate_market_kb_coverage" in source
    assert "SAMPLE_COVERAGE_CHECK_MISSING" in source
    assert "MARKET_KB_INCREMENTAL_RECEIPT_MISSING" in source
    assert "MARKET_KB_TRANSACTION_MISMATCH" in source
    assert "MARKET_KB_INCREMENTAL_SNAPSHOT_DID_NOT_ADVANCE" in source
    assert 'static.get("market_kb_coverage_gate_required") is True' in source
    assert 'check.get("kb_control_ref") != "market-kb/00_KB_CONTROL.json"' in source
    assert 'check.get("foundation_manifest_ref") != "market-kb/12_KB_MANIFEST.json"' in source
    assert 'control = read_json(root / str(check["kb_control_ref"]))' in source
    assert "foundation_manifest = read_json" in source
    assert "market_kb_coverage = validate_market_kb_coverage" in source


def test_market_kb_itself_requires_sample_coverage_check_for_new_books():
    text = (ROOT / "market-kb/README.md").read_text(encoding="utf-8")
    assert "新书先执行 `SAMPLE_COVERAGE_CHECK`" in text
    assert "KB_BATCH_MERGE" in text


def test_new_receipt_schemas_are_strict_and_bind_current_control():
    coverage = load_json("workflow/current/SAMPLE_COVERAGE_CHECK.schema.json")
    incremental = load_json("workflow/current/MARKET_KB_INCREMENTAL_RECEIPT.schema.json")
    assert coverage["additionalProperties"] is False
    assert coverage["properties"]["schema_version"]["const"] == "1.1"
    assert coverage["properties"]["kb_control_ref"]["const"] == "market-kb/00_KB_CONTROL.json"
    assert coverage["properties"]["foundation_manifest_ref"]["const"] == "market-kb/12_KB_MANIFEST.json"
    assert "target_coverage_key" in coverage["required"]
    assert "decision" in coverage["required"]
    assert incremental["additionalProperties"] is False
    assert incremental["properties"]["schema_version"]["const"] == "1.1"
    assert incremental["properties"]["status"]["const"] == "PASS"
    assert incremental["properties"]["kb_control_ref"]["const"] == "market-kb/00_KB_CONTROL.json"
    assert incremental["properties"]["transaction_protocol"]["const"] == "KB_BATCH_MERGE"
