#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from scripts.novel_automation.quality_extensions import _load_chapters, scan_ai_texture


def main() -> int:
    parser = argparse.ArgumentParser(description="Run deterministic AI-texture and repetition scan.")
    parser.add_argument("--project-root", required=True)
    parser.add_argument("--candidate", action="append", required=True)
    parser.add_argument("--recent-formal", action="append", default=[])
    parser.add_argument("--hard-warning", action="append", default=[])
    parser.add_argument("--output")
    args = parser.parse_args()
    root = Path(args.project_root).resolve()
    candidates = _load_chapters([root / value for value in args.candidate])
    report = scan_ai_texture(
        project_root=root,
        candidate_chapters=candidates,
        recent_formal_paths=[root / value for value in args.recent_formal],
        hard_warning_codes=args.hard_warning,
    )
    content = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        output = root / args.output
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(content, encoding="utf-8")
    print(content, end="")
    return 1 if report["result"] == "BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
