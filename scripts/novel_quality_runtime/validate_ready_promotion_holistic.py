#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Holistic exact-blob READY promotion validator."""
from __future__ import annotations

import argparse
from typing import Any

from common import blob_set_id, git_blob_sha, load_project_layout, read_json, repo_root_from_script, resolve_chapter_file, write_json
from creative_craft import validate_range
from source_contamination import validate_range as validate_source_contamination_range

BODY_GATES = ["length_gate", "p0_numeric_gate", "p0_semantic_gate", "surface_gate", "strong_qa"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--from-chapter", type=int, required=True)
    parser.add_argument("--to-chapter", type=int, required=True)
    parser.add_argument("--output-json", required=True)
    parser.add_argument("--manifest", default="workflow/v2.2-LTS/EFFECTIVE_RULESET.json")
    return parser.parse_args()


def gate_passes(gate: Any, blob_sha: str, gate_name: str, entry: dict[str, Any]) -> tuple[bool, str | None]:
    if not isinstance(gate, dict):
        return False, f"{gate_name}:MISSING"
    if gate.get("blob_sha") != blob_sha:
        return False, f"{gate_name}:STALE_OR_WRONG_BLOB"
    controlled_semantic_pass = (
        gate_name == "p0_semantic_gate"
        and gate.get("result") == "PASS_WITH_FORWARD_RISK_CONTROL"
        and bool(entry.get("forward_risk_codes"))
    )
    if gate.get("result") != "PASS" and not controlled_semantic_pass:
        return False, f"{gate_name}:result={gate.get('result')}"
    if gate_name == "strong_qa" and gate.get("evidence_complete") is not True:
        return False, "strong_qa:EVIDENCE_INCOMPLETE"
    return True, None


def production_preflight_passes(preflight: dict[str, Any]) -> bool:
    """Accept scoped production preflight or a legacy unscoped preflight.

    Publication/upload scope must not be allowed to block prose quality promotion.
    """
    scoped = preflight.get("production_preflight_result")
    if scoped is not None:
        return scoped == "PASS"
    return preflight.get("preflight_result") == "PASS"


def main() -> None:
    args = parse_args()
    root = repo_root_from_script(__file__)
    project = root / args.project_dir
    layout = load_project_layout(project)
    registry_path = project / str(layout["quality_gate_registry_path"])
    registry = read_json(registry_path)
    manifest_path = root / args.manifest
    manifest = read_json(manifest_path)
    manifest_blob_sha = git_blob_sha(manifest_path, root)
    entries = registry.get("chapters", {})
    rows = []
    blockers: list[str] = []

    ruleset_receipt_path = project / "工程元数据" / "EFFECTIVE_RULESET_LOAD_RECEIPT.json"
    ruleset_receipt = read_json(ruleset_receipt_path) if ruleset_receipt_path.exists() else {}
    if ruleset_receipt.get("ruleset_load_result") != "PASS":
        blockers.append("EFFECTIVE_RULESET_LOAD_RECEIPT_NOT_PASS")
    if ruleset_receipt.get("ruleset_id") != manifest.get("ruleset_id"):
        blockers.append("EFFECTIVE_RULESET_RECEIPT_ID_MISMATCH")
    if ruleset_receipt.get("manifest_blob_sha") != manifest_blob_sha:
        blockers.append("EFFECTIVE_RULESET_RECEIPT_MANIFEST_MISMATCH")
    if registry.get("effective_ruleset_id") != manifest.get("ruleset_id"):
        blockers.append("QUALITY_REGISTRY_RULESET_ID_MISMATCH")
    if registry.get("effective_ruleset_manifest_sha") != manifest_blob_sha:
        blockers.append("QUALITY_REGISTRY_MANIFEST_MISMATCH")

    preflight_path = project / "工程元数据" / "PRODUCTION_PREFLIGHT.json"
    preflight = read_json(preflight_path) if preflight_path.exists() else {}
    if not production_preflight_passes(preflight):
        blockers.append("PROJECT_PRODUCTION_PREFLIGHT_NOT_PASS")

    open_incidents = registry.get("open_project_blocking_incidents", [])
    if open_incidents:
        blockers.append("OPEN_PROJECT_BLOCKING_INCIDENTS")

    creative_craft = validate_range(project, root, args.from_chapter, args.to_chapter)
    creative_rows = {row["chapter"]: row for row in creative_craft.get("chapters", [])}
    blockers.extend(creative_craft.get("blocking_reasons", []))

    source_contamination = validate_source_contamination_range(project, root, args.from_chapter, args.to_chapter)
    blockers.extend(source_contamination.get("blocking_reasons", []))

    for n in range(args.from_chapter, args.to_chapter + 1):
        chapter = f"CH{n:03d}"
        path = resolve_chapter_file(project, layout, n)
        blob_sha = git_blob_sha(path, root)
        entry = entries.get(chapter)
        row_blockers = []
        if not isinstance(entry, dict):
            row_blockers.append("QUALITY_REGISTRY_ENTRY_MISSING")
        else:
            if entry.get("current_blob_sha") != blob_sha:
                row_blockers.append("QUALITY_REGISTRY_STALE_BLOB")
            if entry.get("effective_ruleset_id") != manifest.get("ruleset_id"):
                row_blockers.append("CHAPTER_RULESET_ID_MISMATCH")
            if entry.get("effective_ruleset_manifest_sha") != manifest_blob_sha:
                row_blockers.append("CHAPTER_RULESET_MANIFEST_MISMATCH")
            for gate_name in BODY_GATES:
                ok, reason = gate_passes(entry.get(gate_name), blob_sha, gate_name, entry)
                if not ok and reason:
                    row_blockers.append(reason)
            window_gate = entry.get("local_window_audit")
            if entry.get("local_window_required") is True:
                if not isinstance(window_gate, dict) or window_gate.get("result") != "PASS":
                    row_blockers.append("LOCAL_WINDOW_AUDIT_NOT_PASS")
            if entry.get("blocking_codes"):
                row_blockers.append("CHAPTER_BLOCKING_CODES_PRESENT")
        rows.append({
            "chapter": chapter,
            "path": str(path.relative_to(root)),
            "blob_sha": blob_sha,
            "blocking_reasons": row_blockers,
            "creative_craft": creative_rows.get(chapter),
        })
        blockers.extend(f"{chapter}:{reason}" for reason in row_blockers)

    result = "PASS" if not blockers else "FAIL"
    payload = {
        "gate": "HOLISTIC_READY_PROMOTION_V1_1",
        "input_scope": {"project_dir": args.project_dir, "from_chapter": args.from_chapter, "to_chapter": args.to_chapter},
        "quality_registry_ref": str(registry_path.relative_to(root)),
        "quality_registry_blob_sha": git_blob_sha(registry_path, root),
        "effective_ruleset_id": manifest.get("ruleset_id"),
        "effective_ruleset_manifest_ref": args.manifest,
        "effective_ruleset_manifest_sha": manifest_blob_sha,
        "production_preflight_ref": str(preflight_path.relative_to(root)),
        "production_preflight_result_seen": preflight.get("production_preflight_result", preflight.get("preflight_result")),
        "publication_preflight_result_ignored_for_prose_promotion": preflight.get("publication_preflight_result"),
        "creative_craft": {
            "result": creative_craft.get("result"),
            "profile_ref": creative_craft.get("profile_ref"),
            "profile_id": creative_craft.get("profile_id"),
            "profile_blob_sha": creative_craft.get("profile_blob_sha"),
            "blocking_reasons": creative_craft.get("blocking_reasons", []),
        },
        "source_contamination": {
            "result": source_contamination.get("result"),
            "baseline_ref": source_contamination.get("baseline_ref"),
            "baseline_blob_sha": source_contamination.get("baseline_blob_sha"),
            "range_review_ref": source_contamination.get("range_review_ref"),
            "blocking_reasons": source_contamination.get("blocking_reasons", []),
        },
        "current_blob_set_id": blob_set_id(rows),
        "chapters": rows,
        "blocking_reasons": blockers,
        "promotion_result": result,
        "ready_after_strong_qa_allowed": result == "PASS",
        "trusts_markdown_pass_text": False,
        "trusts_free_ready_booleans": False,
    }
    write_json(root / args.output_json, payload)
    if blockers:
        raise SystemExit("Holistic READY promotion blocked: " + "; ".join(blockers))


if __name__ == "__main__":
    main()
