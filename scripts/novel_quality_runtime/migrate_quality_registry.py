#!/usr/bin/env python3
"""Rebind existing exact-blob quality evidence to a canonical ruleset.

The migration fails closed when a recorded gate lacks a readable evidence file
or that evidence does not mention the current formal blob.  It never rewrites
formal prose, historical transactions, or manual-review records.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from common import (
    git_blob_sha,
    load_project_layout,
    read_json,
    repo_root_from_script,
    resolve_chapter_file,
    write_json,
)


BODY_GATES = ("length_gate", "p0_numeric_gate", "p0_semantic_gate", "surface_gate", "strong_qa")


def args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--from-chapter", type=int, required=True)
    parser.add_argument("--to-chapter", type=int, required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--receipt", required=True, help="Path relative to --project-dir")
    parser.add_argument("--report", required=True)
    return parser.parse_args()


def evidence_ref(gate: dict[str, object]) -> str | None:
    for key in ("manifest_ref", "review_ref", "qa_ref"):
        value = gate.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def gate_result_accepted(name: str, gate: dict[str, object], entry: dict[str, object]) -> bool:
    if gate.get("result") == "PASS":
        return True
    return (
        name == "p0_semantic_gate"
        and gate.get("result") == "PASS_WITH_FORWARD_RISK_CONTROL"
        and bool(entry.get("forward_risk_codes"))
    )


def main() -> None:
    parsed = args()
    root = repo_root_from_script(__file__)
    project = root / parsed.project_dir
    layout = load_project_layout(project)
    registry_path = project / str(layout["quality_gate_registry_path"])
    registry = read_json(registry_path)
    manifest_path = root / parsed.manifest
    manifest = read_json(manifest_path)
    receipt_path = project / parsed.receipt
    receipt = read_json(receipt_path)

    if receipt.get("ruleset_load_result") != "PASS":
        raise SystemExit("canonical ruleset receipt is not PASS")
    if receipt.get("ruleset_id") != manifest.get("ruleset_id"):
        raise SystemExit("receipt ruleset_id does not match manifest")
    if receipt.get("manifest_blob_sha") != git_blob_sha(manifest_path, root):
        raise SystemExit("receipt manifest blob does not match current manifest")

    migrated = []
    failures = []
    chapters = registry.get("chapters")
    if not isinstance(chapters, dict):
        raise SystemExit("quality registry lacks chapters object")

    for number in range(parsed.from_chapter, parsed.to_chapter + 1):
        chapter_id = f"CH{number:03d}"
        entry = chapters.get(chapter_id)
        if not isinstance(entry, dict):
            failures.append(f"{chapter_id}:missing registry entry")
            continue
        formal_path = resolve_chapter_file(project, layout, number)
        blob_sha = git_blob_sha(formal_path, root)
        gate_failures = []
        for name in BODY_GATES:
            gate = entry.get(name)
            if not isinstance(gate, dict) or not gate_result_accepted(name, gate, entry):
                gate_failures.append(f"{name}:not accepted PASS")
                continue
            ref = evidence_ref(gate)
            evidence_path = project / ref if ref else None
            if not evidence_path or not evidence_path.exists():
                gate_failures.append(f"{name}:missing evidence ref")
                continue
            if blob_sha not in evidence_path.read_text(encoding="utf-8"):
                gate_failures.append(f"{name}:evidence does not bind current blob")
                continue
            gate["blob_sha"] = blob_sha
        if gate_failures:
            failures.extend(f"{chapter_id}:{item}" for item in gate_failures)
            continue
        entry["current_blob_sha"] = blob_sha
        entry["effective_ruleset_id"] = manifest["ruleset_id"]
        entry["effective_ruleset_manifest_ref"] = parsed.manifest
        entry["effective_ruleset_manifest_sha"] = git_blob_sha(manifest_path, root)
        migrated.append({"chapter": chapter_id, "formal_path": str(formal_path.relative_to(root)), "blob_sha": blob_sha})

    if failures:
        raise SystemExit("quality registry migration blocked: " + "; ".join(failures))

    registry["effective_ruleset_id"] = manifest["ruleset_id"]
    registry["effective_ruleset_manifest_ref"] = parsed.manifest
    registry["effective_ruleset_manifest_sha"] = git_blob_sha(manifest_path, root)
    registry["canonical_runtime"] = "scripts/novel_quality_runtime"
    registry["registry_status"] = "CANONICAL_RULESET_REBOUND"
    write_json(registry_path, registry)
    write_json(root / parsed.report, {
        "gate": "QUALITY_REGISTRY_CANONICAL_REBIND_V1",
        "result": "PASS",
        "project": parsed.project_dir,
        "manifest": parsed.manifest,
        "manifest_blob_sha": git_blob_sha(manifest_path, root),
        "receipt": parsed.receipt,
        "migrated_chapters": migrated,
        "formal_prose_modified": False,
        "historical_transactions_modified": False,
    })


if __name__ == "__main__":
    main()
