#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys

OLD_UNITS = [
    "novel-production-dispatcher-autowatch.timer",
    "novel-production-dispatcher.timer",
    "chatgpt-novel-main-sync.timer",
    "novel-production-dispatcher.service",
    "novel-production-dispatcher-autowatch.service",
    "novel-production-parallel-supervisor.service",
]

def state(command: str, name: str) -> str:
    cp = subprocess.run(
        ["systemctl", command, name],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    return cp.stdout.strip().splitlines()[0] if cp.stdout.strip() else "unknown"
def main() -> int:
    errors: list[str] = []
    rows: dict[str, dict[str, str]] = {}
    for name in OLD_UNITS:
        enabled = state("is-enabled", name)
        active = state("is-active", name)
        rows[name] = {"enabled": enabled, "active": active}
        if enabled == "enabled":
            errors.append(f"DEPRECATED_UNIT_ENABLED:{name}")
        if active == "active":
            errors.append(f"DEPRECATED_UNIT_ACTIVE:{name}")

    payload = {
        "schema_version": "2.0",
        "workflow_version": "4.2.0",
        "control_plane": "HISTORICAL_GIT_POLLING_DEACTIVATION",
        "result": "BLOCKED" if errors else "PASS",
        "code": "DEPRECATED_CONTROL_PLANE_REACTIVATED" if errors else "DEPRECATED_CONTROL_PLANE_DISABLED",
        "replacement": "scripts/novel_automation/server_batch_intake.py",
        "units": rows,
        "errors": errors,
    }
    stream = sys.stderr if errors else sys.stdout
    print(json.dumps(payload, ensure_ascii=False, indent=2), file=stream)
    return 78 if errors else 0

if __name__ == "__main__":
    raise SystemExit(main())
