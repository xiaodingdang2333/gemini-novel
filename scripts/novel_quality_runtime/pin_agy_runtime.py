"""Snapshot the installed native CLI; recalibrate before using a new snapshot."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil


def main() -> int:
    installed = shutil.which("agy")
    if not installed:
        raise SystemExit("AGY_EXECUTABLE_MISSING")
    raw = Path(installed).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    binary = Path.home() / ".local/share/gemini-novel/agy" / digest / "agy"
    binary.parent.mkdir(parents=True, exist_ok=True)
    if binary.exists():
        if binary.is_symlink() or hashlib.sha256(binary.read_bytes()).hexdigest() != digest:
            raise SystemExit("AGY_EXISTING_SNAPSHOT_INVALID")
    else:
        binary.write_bytes(raw)
        binary.chmod(0o555)
    pin = Path.home() / ".local/state/gemini-novel/agy-executable.json"
    pin.parent.mkdir(parents=True, exist_ok=True)
    pending = pin.with_suffix(".pending.json")
    pending.write_text(json.dumps({
        "path": str(binary), "sha256": digest,
        "origin": "INSTALLED_NATIVE_AGY_SNAPSHOT",
    }, indent=2) + "\n")
    pending.chmod(0o600)
    pending.replace(pin)
    print(json.dumps({"native_agy_sha256": digest, "calibration_required": True}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
