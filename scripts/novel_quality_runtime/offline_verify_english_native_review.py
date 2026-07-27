from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def run(label: str, command: list[str], root: Path) -> dict:
    completed = subprocess.run(
        command,
        cwd=root,
        text=True,
        capture_output=True,
    )
    record = {
        "label": label,
        "command": command,
        "returncode": completed.returncode,
        "stdout": completed.stdout.strip(),
        "stderr": completed.stderr.strip(),
    }
    if completed.returncode != 0:
        print(json.dumps({"result": "BLOCKED", "failed_step": record}, ensure_ascii=False, indent=2))
        raise SystemExit(completed.returncode)
    return record


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    python = sys.executable
    runtime = root / "scripts/novel_quality_runtime"

    records = []
    records.append(
        run(
            "refresh_effective_ruleset",
            [python, "scripts/maintenance/refresh_english_native_review_ruleset.py", "--root", str(root)],
            root,
        )
    )
    records.append(
        run(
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
        )
    )
    records.append(
        run(
            "native_review_regression_tests",
            [python, str(runtime / "test_english_native_review_gate.py")],
            root,
        )
    )
    records.append(
        run(
            "ruleset_refresh_check",
            [
                python,
                "scripts/maintenance/refresh_english_native_review_ruleset.py",
                "--root",
                str(root),
                "--check",
            ],
            root,
        )
    )
    records.append(
        run(
            "workflow_structure_and_blob_closure",
            [python, str(runtime / "validate_workflow_structure.py"), str(root)],
            root,
        )
    )
    records.append(
        run(
            "canonical_workflow_validation",
            [python, str(runtime / "validate_workflow.py"), str(root)],
            root,
        )
    )

    print(
        json.dumps(
            {
                "result": "PASS",
                "verification_mode": "OFFLINE_LOCAL_NO_GITHUB_ACTIONS",
                "steps": [record["label"] for record in records],
                "ruleset_identity_policy": "PRESERVE_ORIGINAL_3_0_1_RULESET_ID",
                "native_review_blob_binding": "EXACT_FORMAL_UTF8_SHA256_REQUIRED",
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
