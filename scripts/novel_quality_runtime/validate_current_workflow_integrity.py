#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Orchestrate current workflow and active-project integrity without touching legacy books."""
from __future__ import annotations

import argparse
import hashlib
import json
import py_compile
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
ACTIVE_MACHINE_FILES = [
    "workflow/v2.2-LTS/workflow.json",
    "workflow/v2.2-LTS/PROTOCOL_INDEX.json",
    "workflow/v2.2-LTS/PROTOCOL_GATE_BINDINGS.json",
]
# Split literals so this detector does not flag its own rule definitions.
FORBIDDEN_ACTIVE_TOKENS = [
    "L1_" + "全书主状态.md",
    "L2_" + "分卷状态",
    "L3_" + "ARC状态",
    '"project_market_slice_path": "' + "市场引用/PROJECT_MARKET_SLICE.json" + '"',
    '"growth": "' + "成长锁/" + '"',
    '"scale": "' + "尺度账本/" + '"',
]
TEMPORARY_ARTIFACT_GLOBS = [
    ".current-workflow-*-trigger",
    ".repair-*",
    ".v12-diagnostics",
    ".github/workflows/*remediation*20260717*.yml",
    ".github/workflows/*finalize*20260717*.yml",
    ".github/workflows/*opened*closure*20260717*.yml",
    "scripts/remediate_*20260717.py",
    "scripts/finalize_*20260717.py",
]


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def git_blob(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", required=True)
    parser.add_argument("--formal-until", type=int, required=True)
    parser.add_argument("--output-json", required=True)
    args = parser.parse_args()

    checks: list[dict[str, Any]] = []
    blockers: list[str] = []

    def add(code: str, ok: bool, evidence: Any = None) -> None:
        checks.append({"code": code, "result": "PASS" if ok else "FAIL", "evidence": evidence})
        if not ok:
            blockers.append(code)

    def run_check(code: str, command: list[str]) -> None:
        completed = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
        add(code, completed.returncode == 0, {
            "returncode": completed.returncode,
            "stdout_tail": completed.stdout[-1200:],
            "stderr_tail": completed.stderr[-1200:],
        })

    current = load(ROOT / "CURRENT.json")
    system = current.get("system") or {}
    task = current.get("current_task") or {}
    project = ROOT / args.project_dir
    project_json = load(project / "00_PROJECT.json")
    project_id = project_json.get("project_id", project_json.get("book_id"))
    add(
        "CURRENT_ACTIVE_PROJECT_ROUTE",
        system.get("active_project_id") == project_id
        and system.get("active_project_path") == args.project_dir
        and task.get("project_id") == project_id
        and task.get("project_path") == args.project_dir,
        {
            "system": {
                "active_project_id": system.get("active_project_id"),
                "active_project_path": system.get("active_project_path"),
            },
            "task": {"project_id": task.get("project_id"), "project_path": task.get("project_path")},
        },
    )

    manifest_path = ROOT / "workflow/v2.2-LTS/EFFECTIVE_RULESET.json"
    manifest = load(manifest_path)
    mismatches = []
    for row in manifest.get("required_rule_files", []):
        path = ROOT / str(row.get("path") or "")
        actual = git_blob(path) if path.is_file() else None
        if actual != row.get("git_blob_sha"):
            mismatches.append({"path": row.get("path"), "expected": row.get("git_blob_sha"), "actual": actual})
    add("EFFECTIVE_RULESET_EXACT_BLOB_CLOSURE", not mismatches, mismatches)
    add(
        "CURRENT_RULESET_POINTER",
        system.get("effective_ruleset_id") == manifest.get("ruleset_id")
        and system.get("effective_ruleset_manifest_blob_sha") == git_blob(manifest_path),
        {
            "current_id": system.get("effective_ruleset_id"),
            "manifest_id": manifest.get("ruleset_id"),
            "current_sha": system.get("effective_ruleset_manifest_blob_sha"),
            "actual_sha": git_blob(manifest_path),
        },
    )

    compile_failures = []
    compile_paths = sorted((ROOT / "scripts/novel_quality_runtime").glob("*.py")) + [ROOT / "scripts/validate_novel_project_layout.py"]
    for path in compile_paths:
        try:
            py_compile.compile(str(path), doraise=True)
        except Exception as exc:
            compile_failures.append({"path": str(path.relative_to(ROOT)), "error": str(exc)})
    add("CANONICAL_RUNTIME_COMPILES", not compile_failures, compile_failures)

    stale = []
    scan_files = [ROOT / rel for rel in ACTIVE_MACHINE_FILES] + sorted((ROOT / "scripts/novel_quality_runtime").glob("*.py"))
    for path in scan_files:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8-sig")
        for token in FORBIDDEN_ACTIVE_TOKENS:
            if token in text:
                stale.append({"path": str(path.relative_to(ROOT)), "token": token})
    add("NO_DEPRECATED_PATHS_IN_ACTIVE_ROUTE", not stale, stale)

    temporary: set[str] = set()
    for pattern in TEMPORARY_ARTIFACT_GLOBS:
        for path in ROOT.glob(pattern):
            temporary.add(str(path.relative_to(ROOT)))
    add("NO_TEMPORARY_REMEDIATION_ARTIFACTS", not temporary, sorted(temporary))

    run_check("ACTIVE_PROJECT_LAYOUT_PASS", [
        sys.executable,
        "scripts/validate_novel_project_layout.py",
        "--project-dir",
        args.project_dir,
    ])
    run_check("MASTER_PLAN_LOCK_PASS", [
        sys.executable,
        "scripts/novel_quality_runtime/validate_master_plan_lock.py",
        "--project-dir",
        args.project_dir,
    ])
    for number in range(1, args.formal_until + 1):
        run_check(f"CONTRACT_PLAN_PASS_CH{number:03d}", [
            sys.executable,
            "scripts/novel_quality_runtime/validate_master_plan_lock.py",
            "--project-dir",
            args.project_dir,
            "--chapter-contract",
            f"章节合同/CH{number:03d}_CONTRACT.json",
        ])
    run_check("PROJECT_PRODUCTION_PREFLIGHT_PASS", [
        sys.executable,
        "scripts/novel_quality_runtime/validate_project_production_preflight.py",
        "--project-dir",
        args.project_dir,
        "--output-json",
        f"{args.project_dir}/工程元数据/PRODUCTION_PREFLIGHT.json",
    ])
    run_check("HOLISTIC_READY_PASS", [
        sys.executable,
        "scripts/novel_quality_runtime/validate_ready_promotion_holistic.py",
        "--project-dir",
        args.project_dir,
        "--from-chapter",
        "1",
        "--to-chapter",
        str(args.formal_until),
        "--output-json",
        f"/tmp/holistic-ready-CH001-CH{args.formal_until:03d}.json",
    ])
    run_check("ATOMIC_LATEST_CHAPTER_PASS", [
        sys.executable,
        "scripts/novel_quality_runtime/validate_atomic_chapter_state.py",
        "--project-dir",
        args.project_dir,
        "--chapter",
        str(args.formal_until),
        "--output-json",
        f"/tmp/atomic-state-CH{args.formal_until:03d}.json",
    ])

    conflicts = [
        project / "工程元数据/PROJECT_MANIFEST.json",
        project / "大纲/CH001_CH030_商业主线规划.md",
        project / "章节事实账本/CH001_CH003_FACT_LEDGER.md",
        project / "章节事实账本/CH004_FACT_LEDGER.md",
    ]
    add("NO_ACTIVE_PROJECT_CONFLICT_FILES", not any(path.exists() for path in conflicts), [
        str(path.relative_to(ROOT)) for path in conflicts if path.exists()
    ])

    payload = {
        "schema_version": "1.1",
        "gate": "CURRENT_WORKFLOW_AND_ACTIVE_PROJECT_INTEGRITY_V2",
        "scope": {
            "workflow": "workflow/v2.2-LTS",
            "project_dir": args.project_dir,
            "formal_until": args.formal_until,
            "legacy_projects_checked": False,
            "legacy_projects_modified": False,
        },
        "result": "PASS" if not blockers else "FAIL",
        "checks": checks,
        "blocking_codes": blockers,
    }
    output = ROOT / args.output_json
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not blockers else 1


if __name__ == "__main__":
    raise SystemExit(main())
