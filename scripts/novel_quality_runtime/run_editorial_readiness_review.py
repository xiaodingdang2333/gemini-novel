#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.novel_automation.quality_extensions import (
    collect_project_requirements,
    run_isolated_review,
)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def selected_numbers(last: int) -> list[int]:
    candidates = {1, 2, 3, max(1, last - 2), max(1, last - 1), last}
    if last > 9:
        candidates.update({max(1, round(last * .25)), max(1, round(last * .5)), max(1, round(last * .75))})
    return sorted(n for n in candidates if 1 <= n <= last)[:9]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--project-dir", required=True)
    args = parser.parse_args()
    root = Path(args.root).resolve()
    project = (root / args.project_dir).resolve()
    manifest = load_json(project / "工程元数据/AUTOMATION_MANIFEST.json")
    state = load_json(project / "工程元数据/PROJECT_STATE.json")
    last = int(state.get("formal_until", 0))
    if last < 3:
        print(json.dumps({"result":"BLOCKED","reasons":["EDITORIAL_READINESS_REQUIRES_AT_LEAST_THREE_FORMAL_CHAPTERS"]}, ensure_ascii=False))
        return 1
    paths = []
    for number in selected_numbers(last):
        matches = sorted((project / str(manifest["formal_directory"])).glob(f"CH{number:03d}_*.md"))
        if len(matches) != 1:
            print(json.dumps({"result":"BLOCKED","reasons":[f"FORMAL_CHAPTER_INVALID:CH{number:03d}"]}, ensure_ascii=False))
            return 1
        paths.append(matches[0])
    from scripts.novel_automation.quality_extensions import _load_chapters
    chapters = _load_chapters(paths)
    requirements = collect_project_requirements(project_root=project, manifest=manifest)
    reasons, evidence = run_isolated_review(
        project_root=project,
        chapters=chapters,
        requirements=requirements,
        receipt_directory=str(manifest["receipt_directory"]),
        review_reason="EDITORIAL_READINESS_BEFORE_SUBMISSION",
    )
    output = project / str(manifest["receipt_directory"]) / "EDITORIAL_READINESS_REVIEW.json"
    payload = {
        "schema_version":"1.0",
        "project_id":manifest["project_id"],
        "selected_chapters":[chapter.chapter for chapter in chapters],
        "formal_sha256":{chapter.chapter:chapter.raw_sha256 for chapter in chapters},
        "requirements_sha256":requirements.get("requirements_sha256"),
        "isolated_review_ref":evidence.get("ref") if evidence else "",
        "isolated_review_sha256":evidence.get("sha256") if evidence else "",
        "result":"PASS" if not reasons and evidence and evidence.get("result") == "PASS" else "BLOCKED",
        "limitations":[
            "This is model-assisted editorial screening, not a human-editor certificate.",
            "It does not guarantee platform acceptance, commercial performance, or undetectable AI assistance."
        ],
        "blocking_reasons":reasons,
        "completed_at":datetime.now(timezone.utc).isoformat(),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["result"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
