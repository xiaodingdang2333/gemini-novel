#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET_VERSION = "3.1.1"

CURRENT_POLICY_FILES = [
    "workflow/current/ACTIVE_WORKFLOW_ALLOWLIST.json",
    "workflow/current/LONG_BATCH_EXECUTION_POLICY.json",
    "workflow/current/LONGFORM_OPENING_TRACTION_POLICY.json",
    "workflow/current/MACHINE_GATES.json",
    "workflow/current/SYNOPSIS_GATE.json",
    "workflow/current/CHAPTER_PIPELINE.json",
    "workflow/current/QUALITY_CYCLE_POLICY.json",
    "workflow/current/AI_TEXTURE_SCAN_POLICY.json",
    "workflow/current/WORKFLOW_STATE_MACHINE.json",
    "workflow/current/ISOLATED_CODEX_REVIEW_POLICY.json",
    "workflow/current/NUMERIC_AND_PUBLICATION_INTEGRITY_POLICY.json",
    "workflow/current/ENGLISH_NATIVE_REVIEW_POLICY.json",
]


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    version = load(ROOT / "VERSION.json")
    if version.get("canonical_workflow_version") != TARGET_VERSION:
        raise SystemExit(f"VERSION.json must already declare {TARGET_VERSION}")
    machine = load(ROOT / "workflow/current/WORKFLOW_CURRENT.json")
    current = load(ROOT / "CURRENT.json")
    registry = load(ROOT / "workflow/PROJECT_REGISTRY.json")
    for name, payload in (("machine", machine), ("current", current.get("system") or {}), ("registry", registry)):
        if payload.get("workflow_version") != TARGET_VERSION:
            raise SystemExit(f"{name} is not routed to {TARGET_VERSION}")

    updated: list[str] = []
    for ref in CURRENT_POLICY_FILES:
        path = ROOT / ref
        if not path.is_file():
            raise SystemExit(f"missing current policy: {ref}")
        payload = load(path)
        if "workflow_version" not in payload:
            raise SystemExit(f"current policy lacks top-level workflow_version: {ref}")
        if payload.get("workflow_version") != TARGET_VERSION:
            payload["workflow_version"] = TARGET_VERSION
            write(path, payload)
            updated.append(ref)

    subprocess.check_call([
        sys.executable,
        str(ROOT / "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"),
        "--root", str(ROOT),
    ], cwd=ROOT)

    ruleset = load(ROOT / "workflow/current/EFFECTIVE_RULESET.json")
    if ruleset.get("workflow_version") != TARGET_VERSION:
        raise SystemExit("effective ruleset version was not rebuilt")
    if ruleset.get("ruleset_id") != "NOVEL_WORKFLOW_3_1_1_EFFECTIVE_RULESET_20260804":
        raise SystemExit("effective ruleset id was not rebuilt")

    print(json.dumps({
        "result": "PASS",
        "workflow_version": TARGET_VERSION,
        "updated_policy_files": updated,
        "effective_ruleset_id": ruleset["ruleset_id"],
        "required_rule_file_count": ruleset["required_rule_file_count"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
