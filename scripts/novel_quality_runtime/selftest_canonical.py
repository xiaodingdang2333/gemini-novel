#!/usr/bin/env python3
"""Focused negative tests for the current workflow authority."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from workflow_common import active_project_record, compatible_project_workflow_versions, load_version, read_json
from validate_project_state import PHASE_RANK


def command(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def story_stage_case(project: Path, state: dict) -> dict:
    case = {"name": "active_story_stage_has_exact_seven_groups"}
    rank = PHASE_RANK.get(str(state.get("phase") or ""))
    if rank is not None and rank < 5:
        return {**case, "passed": True, "scope": "NOT_DUE_BEFORE_P5"}
    stage_ref = state.get("current_story_stage_ref")
    stage_path = project / str(stage_ref or "")
    stage = read_json(stage_path) if stage_ref and stage_path.is_file() else {}
    seven = ["step_1_goal", "step_2_obstacles", "step_3_effort", "step_4_payoff",
             "step_5_surprise", "step_6_reversal", "step_7_ending"]
    return {**case, "passed": rank is not None and all(key in stage for key in seven)}


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    version = load_version(root); compatible = compatible_project_workflow_versions(version)
    current, registry, active = active_project_record(root); cases: list[dict[str, object]] = []
    cases.append({"name":"version_and_current_route_match","passed":current["system"]["workflow_version"] == version["canonical_workflow_version"] and current["system"]["workflow_path"] == version["workflow_storage_path"]})
    cases.append({"name":"registry_uses_current_authorities","passed":registry.get("effective_ruleset_ref") == version["effective_ruleset_manifest"] and registry.get("layout_standard_ref") == "workflow/current/PROJECT_LAYOUT_STANDARD.json"})
    manifest_path = root / version["effective_ruleset_manifest"]; manifest = read_json(manifest_path)
    altered = json.loads(json.dumps(manifest)); altered["required_rule_files"][0]["git_blob_sha"] = "0" * 40
    probe = root / "workflow/current/.selftest-stale-manifest.json"; probe.write_text(json.dumps(altered, ensure_ascii=False), encoding="utf-8")
    result = command(root, "scripts/novel_quality_runtime/validate_effective_ruleset_preflight.py", "--manifest", str(probe.relative_to(root)), "--output-json", "/tmp/selftest-ruleset.json")
    probe.unlink(); cases.append({"name":"stale_ruleset_hash_fails_closed","passed":result.returncode != 0})
    project = root / active["project_path"]; state = read_json(root / active["project_state_ref"])
    cases.append(story_stage_case(project, state))
    status=read_json(project/"状态卡/PROJECT_STATUS_CARD.json")
    cases.append({"name":"plain_status_card_matches_active_project","passed":status.get("project_id") == active.get("project_id") and status.get("workflow_version") in compatible})
    sample_schema=read_json(root/"server-integration/schemas/sample-request.schema.json"); bases=sample_schema["properties"]["legal_access_basis"]["enum"]
    cases.append({"name":"automation_flag_is_not_a_legal_basis","passed":"automation_allowed" not in bases})
    write_schema=read_json(root/"server-integration/schemas/server-write-request.schema.json"); required=set(write_schema["required"])
    pins={"base_commit_sha","workflow_router_blob_sha","project_state_blob_sha","effective_ruleset_manifest_sha","quality_gate_registry_blob_sha","project_layout_blob_sha","current_volume_blob_sha","story_stage_blob_sha"}
    cases.append({"name":"server_write_request_has_current_state_pins","passed":pins.issubset(required)})
    cases.append({"name":"server_write_request_forbids_auto_upload","passed":write_schema["properties"]["auto_upload_to_drafts_after_write"].get("const") is False})
    quality_files=[
        "workflow/current/AI_TEXTURE_SCAN_POLICY.json", "workflow/current/ISOLATED_AGY_REVIEW_POLICY.json",
        "workflow/current/PROJECT_REQUIREMENTS_POLICY.md", "workflow/current/CREATIVE_CORE.schema.json",
        "workflow/current/BOOK_VOICE_CARD.schema.json", "workflow/current/WEB_SESSION_HANDOFF.schema.json",
        "scripts/novel_automation/quality_extensions.py", "workflow/current/CHAPTER_TITLE_GATE.json",
        "workflow/current/CHAPTER_TITLE_REVIEW.schema.json", "scripts/novel_automation/chapter_title_gate.py",
    ]
    cases.append({"name":"workflow_3_1_quality_authorities_exist","passed":all((root/ref).is_file() for ref in quality_files)})
    title_policy=read_json(root/"workflow/current/CHAPTER_TITLE_GATE.json")
    title_machine=(read_json(root/"workflow/current/MACHINE_GATES.json").get("gates") or {}).get("CHAPTER_TITLE_QUALITY") or {}
    title_isolated=read_json(root/"workflow/current/ISOLATED_AGY_REVIEW_POLICY.json")
    cases.append({"name":"chapter_title_gate_is_mandatory","passed":(title_policy.get("server_deterministic_gate") or {}).get("mandatory") is True and (title_policy.get("server_five_chapter_semantic_gate") or {}).get("mandatory") is True and title_machine.get("owner_override_forbidden") is True and "chapter_title_quality" in (title_isolated.get("review_dimensions") or [])})
    cases.append({"name":"five_chapter_review_requires_title_quality","passed":"chapter_title_quality" in (title_isolated.get("review_dimensions") or [])})
    policy=read_json(root/"workflow/current/LONG_BATCH_EXECUTION_POLICY.json"); codex=policy.get("server_agy") or {}
    cases.append({"name":"isolated_reviewer_is_calibrated_non_writing_boundary","passed":title_isolated.get("calibration_required_for_agy") is True and title_isolated.get("review_may_edit_prose") is False and codex.get("model") == "gemini-3.1-pro-high" and codex.get("reasoning") == "high"})
    allowlist=read_json(root/"workflow/current/ACTIVE_WORKFLOW_ALLOWLIST.json")
    active_files={p.name for p in (root/".github/workflows").iterdir() if p.is_file() and p.suffix.lower() in {".yml",".yaml"}}
    cases.append({"name":"active_workflow_set_equals_allowlist","passed":active_files == set(allowlist.get("allowed_workflow_files") or [])})
    failed=[case["name"] for case in cases if not case["passed"]]
    payload={"gate":"CURRENT_WORKFLOW_RUNTIME_SELFTEST","workflow_version":version["canonical_workflow_version"],"result":"PASS" if not failed else "FAIL","cases":cases,"failed":failed}
    print(json.dumps(payload,ensure_ascii=False,indent=2))
    if failed: raise SystemExit(1)

if __name__=="__main__": main()
