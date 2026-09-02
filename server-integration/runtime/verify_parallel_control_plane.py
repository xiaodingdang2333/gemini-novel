#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path("/home/admin/chatgpt-novel-production-system")
PAIRS = {
    REPO / "server-integration/runtime/novel-dispatcher-autowatch": Path("/usr/local/sbin/novel-dispatcher-autowatch"),
    REPO / "server-integration/runtime/novel-parallel-supervisor.py": Path("/usr/local/sbin/novel-parallel-supervisor"),
    REPO / "server-integration/systemd/novel-production-dispatcher-autowatch.service": Path("/etc/systemd/system/novel-production-dispatcher-autowatch.service"),
    REPO / "server-integration/systemd/novel-production-dispatcher-autowatch.timer": Path("/etc/systemd/system/novel-production-dispatcher-autowatch.timer"),
    REPO / "server-integration/systemd/novel-production-parallel-supervisor.service": Path("/etc/systemd/system/novel-production-parallel-supervisor.service"),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unit_state(name: str) -> str:
    cp = subprocess.run(
        ["systemctl", "is-enabled", name],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    return cp.stdout.strip().splitlines()[0] if cp.stdout.strip() else "unknown"


def main() -> int:
    errors: list[str] = []
    for canonical, installed in PAIRS.items():
        if not canonical.is_file():
            errors.append(f"CANONICAL_RUNTIME_MISSING:{canonical}")
            continue
        if not installed.is_file():
            errors.append(f"INSTALLED_RUNTIME_MISSING:{installed}")
            continue
        if canonical.read_bytes() != installed.read_bytes():
            errors.append(
                f"INSTALLED_RUNTIME_HASH_MISMATCH:{installed}:"
                f"{sha256(canonical)}:{sha256(installed)}"
            )

    autowatch = unit_state("novel-production-dispatcher-autowatch.timer")
    direct = unit_state("novel-production-dispatcher.timer")
    supervisor = unit_state("novel-production-parallel-supervisor.service")

    if autowatch != "enabled":
        errors.append(f"AUTOWATCH_TIMER_NOT_ENABLED:{autowatch}")
    if direct not in {"disabled", "masked", "static", "not-found"}:
        errors.append(f"DIRECT_DISPATCHER_TIMER_MUST_BE_DISABLED:{direct}")
    if supervisor not in {"disabled", "static", "indirect", "not-found"}:
        errors.append(f"PARALLEL_SUPERVISOR_MUST_NOT_BE_BOOT_ENABLED:{supervisor}")

    payload = {
        "schema_version": "1.0",
        "control_plane": "PARALLEL_VALIDATE_SERIAL_PROMOTE_V1",
        "result": "BLOCKED" if errors else "PASS",
        "code": "INFRASTRUCTURE_CONFIG_DRIFT" if errors else "CONTROL_PLANE_CURRENT",
        "autowatch_timer": autowatch,
        "direct_dispatcher_timer": direct,
        "parallel_supervisor": supervisor,
        "errors": errors,
    }
    stream = sys.stderr if errors else sys.stdout
    print(json.dumps(payload, ensure_ascii=False, indent=2), file=stream)
    return 78 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
