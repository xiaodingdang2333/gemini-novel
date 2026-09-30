"""Canonical local operator entry. Preserves the original five-chapter engine."""
from __future__ import annotations

import os
import shlex
from pathlib import Path
import subprocess
import sys

from . import server_batch_intake


def configure_reviewer() -> Path:
    root = Path(__file__).resolve().parents[2]
    calibration = Path.home() / ".local/state/gemini-novel/agy-review-calibration.json"
    # This fresh migration must never inherit a previous gemini worktree's
    # reviewer command or calibration just because the shell exported them.
    os.environ["NOVEL_ISOLATED_REVIEW_COMMAND"] = (
        "python3 " + shlex.quote(str(root / "scripts/novel_quality_runtime/isolated_agy_cli.py")))
    os.environ["NOVEL_ISOLATED_REVIEW_CALIBRATION_RECEIPT"] = str(calibration)
    return calibration


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    calibration = configure_reviewer()
    if args == ["calibrate"]:
        root = Path(__file__).resolve().parents[2]
        return subprocess.run([
            sys.executable, str(root / "scripts/novel_quality_runtime/calibrate_isolated_reviewer.py"),
            "--command", os.environ["NOVEL_ISOLATED_REVIEW_COMMAND"],
            "--output", str(calibration),
        ], check=False).returncode
    return server_batch_intake.main(args)


if __name__ == "__main__":
    raise SystemExit(main())
