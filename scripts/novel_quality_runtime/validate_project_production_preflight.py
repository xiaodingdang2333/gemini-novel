#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Canonical compact fail-closed project production preflight for v2.2-LTS."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from common import git_blob_sha, load_project_layout, read_json, repo_root_from_script, write_json
from creative_craft import profile_context, validate_range as validate_craft_range
from source_contamination import baseline_context, validate_range as validate_source_range

REQUIRED_CONTRACT_FIELDS = {
    "prose_authenticity_priority", "scene_anchor", "environment_or_background_function",
    "third_person_narrative_carrier", "interiority_target", "expression_behavior_detail_target",
    "dialogue_scene_function", "dialogue_density_risk", "transcript_mode_risk",
    "prose_reference_band_ref", "serial_dialogue_absolute_prohibition",
    "expected_dialogue_scene_function", "dense_dialogue_exception", "length_contract_ref",
    "target_body_chars_min", "target_body_chars_max", "hard_min_body_chars",
    "short_chapter_exception", "short_exception_reason", "hook_type", "hook_type_zh",
    "hook_source", "hook_source_zh", "hook_target", "hook_target_zh",
    "hook_causal_link", "hook_causal_link_zh", "master_plan_lock_ref", "volume_plan_ref",
    "planned_chapter_id", "planned_chapter_summary", "planned_target_length", "plan_alignment_status",
}


def repo_rel(root: Path, path: Path | None) -> str | None:
    if path is None:
        return None
    return str(path.resolve().relative_to(root.resolve()))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--output-json", required=True)
    args = parser.parse_args()

    root = repo_root_from_script(__file__)
    project = root / args.project_dir
    checks: list[dict[str, Any]] = []
    production_blockers: list[str] = []
    publication_blockers: list[str] = []

    def add(code: str, ok: bool, evidence: Any, scope: str = "PRODUCTION") -> None:
        checks.append({"code": code, "scope": scope, "result": "PASS" if ok else "FAIL", "evidence": evidence})
        if not ok:
            (production_blockers if scope == "PRODUCTION" else publication_blockers).append(code)

    current = read_json(root / "CURRENT.json")
    system = current.get("system") or {}
    project_json = read_json(project / "00_PROJECT.json")
    project_id = project_json.get("project_id", project_json.get("book_id"))

    receipt_path = project / "工程元数据/EFFECTIVE_RULESET_LOAD_RECEIPT.json"
    receipt = read_json(receipt_path) if receipt_path.is_file() else {}
    add(
        "EFFECTIVE_RULESET_LOAD_RECEIPT_PASS",
        receipt.get("ruleset_load_result") == "PASS"
        and receipt.get("ruleset_id") == system.get("effective_ruleset_id")
        and receipt.get("manifest_blob_sha") == system.get("effective_ruleset_manifest_blob_sha"),
        {
            "ref": repo_rel(root, receipt_path),
            "ruleset_id": receipt.get("ruleset_id"),
            "manifest_blob_sha": receipt.get("manifest_blob_sha"),
        },
    )

    try:
        layout = load_project_layout(project)
        add("PROJECT_LAYOUT_MANIFEST_PASS", True, {"ref": repo_rel(root, project / "工程元数据/PROJECT_LAYOUT.json")})
    except Exception as exc:
        layout = {}
        add("PROJECT_LAYOUT_MANIFEST_PASS", False, str(exc))

    if system.get("active_project_id") == project_id:
        task = current.get("current_task") or {}
        add(
            "CURRENT_ACTIVE_PROJECT_ROUTE_MATCH",
            task.get("project_id") == project_id and task.get("project_path") == args.project_dir,
            {
                "active_project_id": system.get("active_project_id"),
                "task_project_id": task.get("project_id"),
                "task_project_path": task.get("project_path"),
            },
        )

    craft = profile_context(project, root, layout) if layout else {"result": "FAIL", "blockers": ["PROJECT_LAYOUT"]}
    add(
        "CREATIVE_CRAFT_PROFILE_VALID",
        craft.get("result") == "PASS",
        {
            "ref": repo_rel(root, project / "工程元数据/CREATIVE_CRAFT_PROFILE.json"),
            "profile_id": (craft.get("profile") or {}).get("profile_id"),
            "profile_blob_sha": craft.get("profile_blob_sha"),
            "blockers": craft.get("blockers", []),
        },
    )

    source = baseline_context(project, root, layout) if layout else {"result": "FAIL", "blockers": ["PROJECT_LAYOUT"]}
    add(
        "SOURCE_CONTAMINATION_BASELINE_PASS",
        source.get("result") == "PASS",
        {
            "ref": source.get("path"),
            "baseline_blob_sha": source.get("baseline_blob_sha"),
            "source_count": len(source.get("source_records") or []),
            "blockers": source.get("blockers", []),
        },
    )

    market_path = project / "工程元数据/市场引用/PROJECT_MARKET_SLICE.json"
    market = read_json(market_path) if market_path.is_file() else {}
    add("PROJECT_MARKET_SLICE_EXISTS", bool(market), {"ref": repo_rel(root, market_path)})
    recommendation = market.get("PROJECT_CHAPTER_LENGTH_RECOMMENDATION") or market.get("project_chapter_length_recommendation")
    add("PROJECT_CHAPTER_LENGTH_RECOMMENDATION_PRESENT", isinstance(recommendation, dict), {"ref": repo_rel(root, market_path)})

    length_path = project / "CHAPTER_LENGTH_CONTRACT.md"
    length_text = length_path.read_text(encoding="utf-8-sig") if length_path.is_file() else ""
    add("CHAPTER_LENGTH_CONTRACT_EXISTS", length_path.is_file(), {"ref": repo_rel(root, length_path)})
    add("CHAPTER_LENGTH_CONTRACT_LOCKED", "LOCKED" in length_text, {"ref": repo_rel(root, length_path)})

    quality_path = project / "工程元数据/QUALITY_GATE_REGISTRY.json"
    quality = read_json(quality_path) if quality_path.is_file() else {}
    add(
        "QUALITY_GATE_REGISTRY_CANONICAL",
        isinstance(quality.get("chapters"), dict)
        and quality.get("effective_ruleset_id") == system.get("effective_ruleset_id")
        and quality.get("effective_ruleset_manifest_sha") == system.get("effective_ruleset_manifest_blob_sha"),
        {"ref": repo_rel(root, quality_path), "chapter_count": len(quality.get("chapters") or {})},
    )

    add(
        "P0_REFERENCE_POLICY_DECLARED",
        layout.get("p0_reference_policy") in {"ABSOLUTE_ONLY_BOOTSTRAP", "PROVISIONAL_REFERENCE", "PROJECT_REFERENCE_BAND"},
        layout.get("p0_reference_policy"),
    )

    protocol_path = project / "07_章节功能与合同协议.md"
    protocol_text = protocol_path.read_text(encoding="utf-8-sig") if protocol_path.is_file() else ""
    missing_fields = sorted(field for field in REQUIRED_CONTRACT_FIELDS if field not in protocol_text)
    add("ACTIVE_CONTRACT_MERGED_SCHEMA_FIELDS_PRESENT", not missing_fields, {"ref": repo_rel(root, protocol_path), "missing": missing_fields})

    router_path = project / str(layout.get("workflow_router_path", "00_作品总控.md"))
    add("WORKFLOW_ROUTER_EXISTS", router_path.is_file(), {"ref": repo_rel(root, router_path)})

    for directory, code in [
        ("L0_永久圣经", "L0_EXISTS"),
        ("L1_卷层", "L1_EXISTS"),
        ("L2_线路层", "L2_EXISTS"),
        ("L3_章层", "L3_EXISTS"),
        ("L4_热状态", "L4_EXISTS"),
    ]:
        path = project / directory
        add(code, path.is_dir() and any(path.iterdir()), {"ref": repo_rel(root, path)})

    master_output = project / "工程元数据/MASTER_PLAN_PREFLIGHT.json"
    master = subprocess.run(
        [
            sys.executable,
            str(root / "scripts/novel_quality_runtime/validate_master_plan_lock.py"),
            "--project-dir",
            args.project_dir,
            "--output-json",
            str(master_output.relative_to(root)),
        ],
        cwd=root,
        text=True,
        capture_output=True,
    )
    add(
        "MASTER_PLAN_LOCK_GATE_PASS",
        master.returncode == 0,
        {
            "ref": repo_rel(root, master_output),
            "returncode": master.returncode,
            "stderr_tail": master.stderr[-1000:],
            "stdout_tail": master.stdout[-1000:],
        },
    )

    formal_until = int(project_json.get("formal_until", 0) or 0)
    if formal_until:
        source_range = validate_source_range(project, root, 1, formal_until)
        add(
            "FORMAL_RANGE_SOURCE_CONTAMINATION_PASS",
            source_range.get("result") == "PASS",
            {
                "range": [1, formal_until],
                "range_review_ref": source_range.get("range_review_ref"),
                "blocking_reasons": source_range.get("blocking_reasons", []),
            },
        )
        craft_range = validate_craft_range(project, root, 1, formal_until)
        add(
            "FORMAL_RANGE_CREATIVE_CRAFT_PASS",
            craft_range.get("result") == "PASS",
            {
                "range": [1, formal_until],
                "profile_ref": craft_range.get("profile_ref"),
                "blocking_reasons": craft_range.get("blocking_reasons", []),
            },
        )

    publication_candidates = [
        project / "工程元数据/PUBLICATION_SETUP_RECEIPT.json",
        root / "publication-setup" / project.name / "PUBLICATION_SETUP_RECEIPT.json",
    ]
    publication_path = next((path for path in publication_candidates if path.is_file()), None)
    publication = read_json(publication_path) if publication_path else {}
    add(
        "PUBLICATION_SETUP_RECEIPT_PASS",
        publication.get("publication_setup_result") == "PASS",
        {"ref": repo_rel(root, publication_path)},
        "PUBLICATION",
    )

    payload = {
        "gate": "PROJECT_PRODUCTION_PREFLIGHT_V1_3",
        "project": project.name,
        "project_id": project_id,
        "project_dir": args.project_dir,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "input_router_ref": repo_rel(root, router_path),
        "input_router_blob_sha": git_blob_sha(router_path, root) if router_path.is_file() else None,
        "checks": checks,
        "production_blocking_codes": production_blockers,
        "publication_blocking_codes": publication_blockers,
        "production_preflight_result": "PASS" if not production_blockers else "BLOCKED",
        "publication_preflight_result": "PASS" if not publication_blockers else "BLOCKED",
        "candidate_drafting_allowed": not production_blockers,
        "publication_or_upload_allowed": not publication_blockers,
        "evidence_policy": "COMPACT_REPO_RELATIVE_REFS_NO_EMBEDDED_SOURCE_OR_PROFILE_DUPLICATION",
    }
    write_json(root / args.output_json, payload)
    if production_blockers:
        raise SystemExit("Project production preflight blocked: " + ", ".join(production_blockers))


if __name__ == "__main__":
    main()
