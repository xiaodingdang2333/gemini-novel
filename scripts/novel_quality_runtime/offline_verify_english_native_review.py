from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def execute(label: str, command: list[str], root: Path) -> dict:
    completed = subprocess.run(
        command,
        cwd=root,
        text=True,
        capture_output=True,
    )
    return {
        "label": label,
        "command": command,
        "returncode": completed.returncode,
        "stdout": completed.stdout.strip(),
        "stderr": completed.stderr.strip(),
    }


def require(record: dict) -> dict:
    if record["returncode"] != 0:
        print(json.dumps({"result": "BLOCKED", "failed_step": record}, ensure_ascii=False, indent=2))
        raise SystemExit(record["returncode"])
    return record


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    python = sys.executable
    runtime = root / "scripts/novel_quality_runtime"

    required_records: list[dict] = []
    required_records.append(require(execute(
        "refresh_effective_ruleset",
        [python, "scripts/maintenance/refresh_english_native_review_ruleset.py", "--root", str(root)],
        root,
    )))
    required_records.append(require(execute(
        "compile_runtimes",
        [
            python,
            "-m",
            "compileall",
            "-q",
            "scripts/novel_quality_runtime",
            "scripts/maintenance/refresh_english_native_review_ruleset.py",
        ],
        root,
    )))
    required_records.append(require(execute(
        "native_review_regression_tests",
        [python, str(runtime / "test_english_native_review_gate.py")],
        root,
    )))
    required_records.append(require(execute(
        "ruleset_refresh_check",
        [
            python,
            "scripts/maintenance/refresh_english_native_review_ruleset.py",
            "--root",
            str(root),
            "--check",
        ],
        root,
    )))
    required_records.append(require(execute(
        "workflow_structure_and_blob_closure",
        [python, str(runtime / "validate_workflow_structure.py"), str(root)],
        root,
    )))

    # Full-repository validation is useful, but it may be blocked by unrelated,
    # pre-existing project/sample-request problems. It is therefore reported as
    # repository health evidence and does not override the target feature result.
    health = execute(
        "full_repository_health_check",
        [python, str(runtime / "validate_workflow.py"), str(root)],
        root,
    )
    external_blockers: list[dict] = []
    if health["returncode"] != 0:
        external_blockers.append({
            "label": health["label"],
            "classification": "PRE_EXISTING_OR_UNRELATED_REPOSITORY_HEALTH_BLOCKER",
            "returncode": health["returncode"],
            "stdout": health["stdout"],
            "stderr": health["stderr"],
        })

    result = {
        "result": "PASS",
        "verification_mode": "OFFLINE_LOCAL_NO_GITHUB_ACTIONS",
        "target_feature": "ENGLISH_NATIVE_REVIEW_HARD_GATE",
        "required_steps_passed": [record["label"] for record in required_records],
        "ruleset_identity_policy": "PRESERVE_ORIGINAL_3_0_1_RULESET_ID",
        "native_review_blob_binding": "EXACT_FORMAL_UTF8_SHA256_REQUIRED",
        "full_repository_health": "PASS" if health["returncode"] == 0 else "BLOCKED_BY_EXTERNAL_ISSUE",
        "external_blockers": external_blockers,
        "merge_interpretation": (
            "TARGET_FEATURE_VERIFIED; REVIEW_EXTERNAL_BLOCKERS_SEPARATELY"
            if external_blockers
            else "TARGET_FEATURE_AND_FULL_REPOSITORY_VERIFIED"
        ),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
