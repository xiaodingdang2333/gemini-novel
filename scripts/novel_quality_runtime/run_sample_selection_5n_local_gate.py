#!/usr/bin/env python3
"""Run the complete local verification path for the current enhanced 5N research gate."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = Path(__file__).resolve().parent
TEST = RUNTIME / "test_sample_selection_5n_gate.py"
VALIDATOR = RUNTIME / "validate_sample_selection_5n_gate.py"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command: list[str], cwd: Path) -> dict:
    completed = subprocess.run(command, cwd=cwd, text=True, capture_output=True)
    return {"command": command, "cwd": str(cwd), "exit_code": completed.returncode, "stdout": completed.stdout, "stderr": completed.stderr}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--request", type=Path)
    parser.add_argument("--request-receipt", type=Path)
    args = parser.parse_args()

    version = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8-sig"))
    ruleset = ROOT / version["effective_ruleset_manifest"]
    checks = [
        run([sys.executable, "-m", "unittest", "-v", TEST.name], RUNTIME),
        run([sys.executable, "-m", "py_compile", VALIDATOR.name, TEST.name, Path(__file__).name], RUNTIME),
    ]

    json_paths = [
        ROOT / "VERSION.json",
        ROOT / version["machine_entry"],
        ruleset,
        ROOT / "workflow/current/RESEARCH_RISK_POLICY.json",
        ROOT / "workflow/current/SAMPLE_SELECTION_5N_GATE.schema.json",
    ]
    json_results = []
    for path in json_paths:
        try:
            json.loads(path.read_text(encoding="utf-8-sig"))
            json_results.append({"path": str(path.relative_to(ROOT)), "status": "PASS", "sha256": sha256(path)})
        except Exception as exc:
            json_results.append({"path": str(path.relative_to(ROOT)), "status": "FAIL", "error": str(exc)})

    request_result = None
    if args.request:
        if not args.request_receipt:
            parser.error("--request-receipt is required when --request is supplied")
        request_result = run([sys.executable, str(VALIDATOR), str(args.request), "--receipt", str(args.request_receipt)], ROOT)

    passed = all(item["exit_code"] == 0 for item in checks)
    passed = passed and all(item["status"] == "PASS" for item in json_results)
    if request_result is not None:
        passed = passed and request_result["exit_code"] == 0

    receipt = {
        "receipt_type": "SAMPLE_SELECTION_5N_LOCAL_VALIDATION_RECEIPT",
        "status": "PASS" if passed else "FAIL",
        "workflow_version": version["canonical_workflow_version"],
        "validation_mode": "LOCAL_MACHINE",
        "github_actions_required": False,
        "checks": checks,
        "json_validation": json_results,
        "request_validation": request_result,
        "validated_files": {
            str(VALIDATOR.relative_to(ROOT)): sha256(VALIDATOR),
            str(TEST.relative_to(ROOT)): sha256(TEST),
            str(Path(__file__).resolve().relative_to(ROOT)): sha256(Path(__file__).resolve()),
            str(ruleset.relative_to(ROOT)): sha256(ruleset),
        },
        "validated_at": datetime.now(timezone.utc).isoformat(),
    }
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, ensure_ascii=False))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
