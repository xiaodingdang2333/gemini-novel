#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Backfill missing exact-blob registry fields from existing passing QA evidence.

This is a narrow migration tool. It never edits prose, contracts, ledgers or
transactions. A chapter is changed only when its current formal blob, Strong
QA, P0/semantic/READY gates and typed surface result already agree.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from common import git_blob_sha, load_project_layout, read_json, repo_root_from_script, resolve_chapter_file, write_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--from-chapter", type=int, required=True)
    parser.add_argument("--to-chapter", type=int, required=True)
    parser.add_argument("--report-json", required=True)
    parser.add_argument("--execute", action="store_true")
    return parser.parse_args()


def project_ref(project: Path, ref: Any) -> Path | None:
    if not isinstance(ref, str) or not ref or Path(ref).is_absolute():
        return None
    path = (project / ref).resolve()
    try:
        path.relative_to(project.resolve())
    except ValueError:
        return None
    return path


def gate_passes(entry: dict[str, Any], name: str, blob_sha: str) -> bool:
    gate = entry.get(name)
    return isinstance(gate, dict) and gate.get("blob_sha") == blob_sha and gate.get("result") == "PASS"


def main() -> None:
    args = parse_args()
    if args.from_chapter < 1 or args.to_chapter < args.from_chapter:
        raise SystemExit("Invalid chapter range")
    root = repo_root_from_script(__file__)
    project = root / args.project_dir
    layout = load_project_layout(project)
    registry_path = project / str(layout["quality_gate_registry_path"])
    registry = read_json(registry_path)
    manifest_path = root / "workflow" / "v2.2-LTS" / "EFFECTIVE_RULESET.json"
    manifest = read_json(manifest_path)
    manifest_sha = git_blob_sha(manifest_path, root)
    rows: list[dict[str, Any]] = []
    blockers: list[str] = []

    chapters = registry.get("chapters")
    if not isinstance(chapters, dict):
        raise SystemExit("QUALITY_GATE_REGISTRY chapters must be an object")
    for number in range(args.from_chapter, args.to_chapter + 1):
        chapter = f"CH{number:03d}"
        entry = chapters.get(chapter)
        row_blockers: list[str] = []
        if not isinstance(entry, dict):
            row_blockers.append("REGISTRY_ENTRY_MISSING")
            rows.append({"chapter": chapter, "result": "FAIL", "blockers": row_blockers})
            blockers.extend(f"{chapter}:{item}" for item in row_blockers)
            continue
        formal = resolve_chapter_file(project, layout, number)
        blob_sha = git_blob_sha(formal, root)
        if entry.get("current_blob_sha") != blob_sha:
            row_blockers.append("CURRENT_BLOB_MISMATCH")
        for name in ("length_gate", "p0_numeric_gate", "p0_semantic_gate", "strong_qa", "ready_validator"):
            if not gate_passes(entry, name, blob_sha):
                row_blockers.append(f"{name}_NOT_PASS_FOR_CURRENT_BLOB")
        qa_ref = entry.get("strong_qa", {}).get("qa_ref") if isinstance(entry.get("strong_qa"), dict) else None
        qa_path = project_ref(project, qa_ref)
        if qa_path is None or not qa_path.is_file():
            row_blockers.append("STRONG_QA_REF_MISSING")
            qa: dict[str, Any] = {}
        else:
            qa = read_json(qa_path)
            if qa.get("formal_git_blob_sha") != blob_sha:
                row_blockers.append("STRONG_QA_BLOB_MISMATCH")
            if qa.get("qa_result") != "PASS" or qa.get("surface_result") != "PASS" or qa.get("blocking_codes") not in ([], None):
                row_blockers.append("STRONG_QA_SURFACE_EVIDENCE_NOT_PASS")
        if entry.get("surface_gate") is not None:
            surface = entry["surface_gate"]
            if not isinstance(surface, dict) or surface.get("blob_sha") != blob_sha or surface.get("result") != "PASS":
                row_blockers.append("EXISTING_SURFACE_GATE_CONFLICT")
        if row_blockers:
            rows.append({"chapter": chapter, "blob_sha": blob_sha, "result": "FAIL", "blockers": row_blockers})
            blockers.extend(f"{chapter}:{item}" for item in row_blockers)
            continue
        if args.execute:
            entry["surface_gate"] = {
                "manifest_ref": str(qa_ref),
                "result": "PASS",
                "blob_sha": blob_sha,
                "failure_codes": [],
            }
            entry["effective_ruleset_id"] = manifest["ruleset_id"]
            entry["effective_ruleset_manifest_sha"] = manifest_sha
        rows.append({"chapter": chapter, "blob_sha": blob_sha, "result": "PASS", "backfill_applied": bool(args.execute), "blockers": []})

    result = "PASS" if not blockers else "FAIL"
    report = {
        "gate": "EXACT_BLOB_REGISTRY_BACKFILL_V1",
        "project": args.project_dir,
        "scope": {"from_chapter": args.from_chapter, "to_chapter": args.to_chapter},
        "effective_ruleset_id": manifest["ruleset_id"],
        "effective_ruleset_manifest_sha": manifest_sha,
        "result": result,
        "execute": bool(args.execute),
        "rows": rows,
        "blocking_reasons": blockers,
        "prose_changed": False,
    }
    if args.execute and not blockers:
        write_json(registry_path, registry)
    write_json(root / args.report_json, report)
    if blockers:
        raise SystemExit("Registry backfill blocked: " + "; ".join(blockers))


if __name__ == "__main__":
    main()
