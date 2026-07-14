#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fail-closed project production preflight.

Production quality gates and publication/upload gates are intentionally scoped
separately. A missing cover approval receipt blocks publication/setup/upload,
but must not block prose remediation or chapter drafting once story-production
authorities are valid.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from common import git_blob_sha, load_project_layout, read_json, repo_root_from_script, write_json
from creative_craft import profile_context
from source_contamination import baseline_context

REQUIRED_CONTRACT_FIELDS = {
    "prose_authenticity_priority", "scene_anchor", "environment_or_background_function",
    "third_person_narrative_carrier", "interiority_target", "expression_behavior_detail_target",
    "dialogue_scene_function", "dialogue_density_risk", "transcript_mode_risk",
    "prose_reference_band_ref", "serial_dialogue_absolute_prohibition",
    "expected_dialogue_scene_function", "dense_dialogue_exception", "length_contract_ref",
    "target_body_chars_min", "target_body_chars_max", "hard_min_body_chars",
    "short_chapter_exception", "short_exception_reason", "hook_type", "hook_type_zh",
    "hook_source", "hook_source_zh", "hook_target", "hook_target_zh",
    "hook_causal_link", "hook_causal_link_zh",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--output-json", required=True)
    return parser.parse_args()


def find_length_contract(project: Path) -> Path | None:
    for name in ["CHAPTER_LENGTH_CONTRACT.json", "CHAPTER_LENGTH_CONTRACT.md"]:
        path = project / name
        if path.exists():
            return path
    return None


def contract_field_scan(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    missing = sorted(field for field in REQUIRED_CONTRACT_FIELDS if field not in text)
    return {"path": str(path), "missing_fields": missing, "result": "PASS" if not missing else "FAIL"}


def main() -> None:
    args = parse_args()
    root = repo_root_from_script(__file__)
    project = root / args.project_dir
    checks: list[dict[str, Any]] = []
    production_blockers: list[str] = []
    publication_blockers: list[str] = []

    def add(code: str, ok: bool, evidence: Any, scope: str = "PRODUCTION") -> None:
        checks.append({"code": code, "scope": scope, "result": "PASS" if ok else "FAIL", "evidence": evidence})
        if not ok:
            if scope == "PRODUCTION":
                production_blockers.append(code)
            elif scope == "PUBLICATION":
                publication_blockers.append(code)
            else:
                raise ValueError(f"Unsupported preflight scope: {scope}")

    receipt_path = project / "工程元数据" / "EFFECTIVE_RULESET_LOAD_RECEIPT.json"
    receipt = read_json(receipt_path) if receipt_path.exists() else {}
    add("EFFECTIVE_RULESET_LOAD_RECEIPT_PASS", receipt.get("ruleset_load_result") == "PASS", str(receipt_path))

    try:
        layout = load_project_layout(project)
        add("PROJECT_LAYOUT_MANIFEST_PASS", True, str(project / "工程元数据" / "PROJECT_LAYOUT.json"))
    except Exception as exc:
        layout = {}
        add("PROJECT_LAYOUT_MANIFEST_PASS", False, str(exc))

    if layout:
        creative_profile = profile_context(project, root, layout)
        add(
            "CREATIVE_CRAFT_PROFILE_VALID",
            creative_profile.get("result") == "PASS",
            {
                "profile_ref": creative_profile.get("path"),
                "profile_id": (creative_profile.get("profile") or {}).get("profile_id"),
                "profile_blob_sha": creative_profile.get("profile_blob_sha"),
                "blockers": creative_profile.get("blockers", []),
            },
        )
    else:
        creative_profile = {"result": "FAIL", "blockers": ["PROJECT_LAYOUT_MANIFEST_PASS"]}
        add("CREATIVE_CRAFT_PROFILE_VALID", False, creative_profile)

    if layout:
        source_baseline = baseline_context(project, root, layout)
        add(
            "SOURCE_CONTAMINATION_BASELINE_PASS",
            source_baseline.get("result") == "PASS",
            {
                "baseline_ref": source_baseline.get("path"),
                "baseline_blob_sha": source_baseline.get("baseline_blob_sha"),
                "source_scope_fingerprint": source_baseline.get("source_scope_fingerprint"),
                "blockers": source_baseline.get("blockers", []),
            },
        )
    else:
        source_baseline = {"result": "FAIL", "blockers": ["PROJECT_LAYOUT_MANIFEST_PASS"]}
        add("SOURCE_CONTAMINATION_BASELINE_PASS", False, source_baseline)

    slice_path = project / "市场引用" / "PROJECT_MARKET_SLICE.json"
    market_slice = read_json(slice_path) if slice_path.exists() else {}
    add("PROJECT_MARKET_SLICE_EXISTS", bool(market_slice), str(slice_path))
    recommendation = market_slice.get("PROJECT_CHAPTER_LENGTH_RECOMMENDATION") or market_slice.get("project_chapter_length_recommendation")
    add("PROJECT_CHAPTER_LENGTH_RECOMMENDATION_PRESENT", isinstance(recommendation, dict), recommendation)

    length_contract = find_length_contract(project)
    length_text = length_contract.read_text(encoding="utf-8") if length_contract else ""
    add("CHAPTER_LENGTH_CONTRACT_EXISTS", length_contract is not None, str(length_contract) if length_contract else None)
    add("CHAPTER_LENGTH_CONTRACT_LOCKED", bool(length_contract and "LOCKED" in length_text), str(length_contract) if length_contract else None)

    registry_path = project / "工程元数据" / "QUALITY_GATE_REGISTRY.json"
    add("QUALITY_GATE_REGISTRY_EXISTS", registry_path.exists(), str(registry_path))

    p0_policy = layout.get("p0_reference_policy") if isinstance(layout, dict) else None
    add("P0_REFERENCE_POLICY_DECLARED", p0_policy in {"ABSOLUTE_ONLY_BOOTSTRAP", "PROVISIONAL_REFERENCE", "PROJECT_REFERENCE_BAND"}, p0_policy)

    contract_path = project / "07_章节功能与合同协议.md"
    if contract_path.exists():
        field_result = contract_field_scan(contract_path)
        add("ACTIVE_CONTRACT_MERGED_SCHEMA_FIELDS_PRESENT", field_result["result"] == "PASS", field_result)
    else:
        add("ACTIVE_CONTRACT_MERGED_SCHEMA_FIELDS_PRESENT", False, str(contract_path))

    publication_receipt_candidates = [
        project / "工程元数据" / "PUBLICATION_SETUP_RECEIPT.json",
        root / "publication-setup" / project.name / "PUBLICATION_SETUP_RECEIPT.json",
    ]
    publication_receipt_path = next((p for p in publication_receipt_candidates if p.exists()), None)
    publication_receipt = read_json(publication_receipt_path) if publication_receipt_path else {}
    add(
        "PUBLICATION_SETUP_RECEIPT_PASS",
        publication_receipt.get("publication_setup_result") == "PASS",
        str(publication_receipt_path) if publication_receipt_path else None,
        scope="PUBLICATION",
    )

    router_path = project / str(layout.get("workflow_router_path", "00_作品总控.md"))
    add("WORKFLOW_ROUTER_EXISTS", router_path.exists(), str(router_path))
    add("L1_EXISTS", (project / "L1_全书主状态.md").exists(), str(project / "L1_全书主状态.md"))
    for directory, code in [
        ("L0_永久圣经", "L0_EXISTS"), ("L2_分卷状态", "L2_EXISTS"),
        ("L3_ARC状态", "L3_EXISTS"), ("L4_热状态", "L4_EXISTS"),
    ]:
        path = project / directory
        add(code, path.exists() and any(path.iterdir()), str(path))

    payload = {
        "gate": "PROJECT_PRODUCTION_PREFLIGHT_V1_1",
        "project": project.name,
        "project_dir": args.project_dir,
        "input_router_blob_sha": git_blob_sha(router_path, root) if router_path.exists() else None,
        "creative_craft_profile": {
            "result": creative_profile.get("result"),
            "profile_ref": creative_profile.get("path"),
            "profile_blob_sha": creative_profile.get("profile_blob_sha"),
        },
        "source_contamination_baseline": {
            "result": source_baseline.get("result"),
            "baseline_ref": source_baseline.get("path"),
            "baseline_blob_sha": source_baseline.get("baseline_blob_sha"),
            "source_scope_fingerprint": source_baseline.get("source_scope_fingerprint"),
        },
        "checks": checks,
        "production_blocking_codes": production_blockers,
        "publication_blocking_codes": publication_blockers,
        "production_preflight_result": "PASS" if not production_blockers else "BLOCKED",
        "publication_preflight_result": "PASS" if not publication_blockers else "BLOCKED",
        "candidate_drafting_allowed": not production_blockers,
        "publication_or_upload_allowed": not publication_blockers,
    }
    write_json(root / args.output_json, payload)
    if production_blockers:
        raise SystemExit("Project production preflight blocked: " + ", ".join(production_blockers))


if __name__ == "__main__":
    main()
