#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.novel_automation.project_requirements import collect_project_requirements
from scripts.novel_automation.isolated_review_resilience import run_resilient_isolated_review
from scripts.novel_automation.quality_extension_common import _load_chapters


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def selected_numbers(last: int) -> list[int]:
    # Continuous opening, a contiguous middle-risk window, and the closing arc.
    # The sample remains bounded at twenty chapters to limit model cost.
    candidates = set(range(1, min(last, 10) + 1))
    if last > 15:
        mid = max(11, min(last - 9, last // 2 - 2))
        candidates.update(range(mid, min(last, mid + 5)))
    candidates.update(range(max(1, last - 4), last + 1))
    return sorted(n for n in candidates if 1 <= n <= last)[:20]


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
    formal_root = project / str(manifest["formal_directory"])
    # Bind the complete frozen manuscript before asking a model to review it.
    # A concurrent edit must invalidate the receipt, never silently be
    # certified by computing hashes only after the model has finished.
    def full_manuscript_hashes():
        result = {}
        all_paths = sorted(formal_root.glob("CH[0-9][0-9][0-9]_*.md"))
        if len(all_paths) != last:
            raise ValueError("EDITORIAL_FULL_MANUSCRIPT_CHAPTER_COUNT_MISMATCH")
        for number in range(1, last + 1):
            matches = [path for path in all_paths if path.name.startswith(f"CH{number:03d}_")]
            if len(matches) != 1:
                raise ValueError(f"EDITORIAL_FULL_MANUSCRIPT_INVALID:CH{number:03d}")
            result[f"CH{number:03d}"] = sha256(matches[0])
        return result

    try:
        full_hashes = full_manuscript_hashes()
    except ValueError as exc:
        print(json.dumps({"result": "BLOCKED", "reasons": [str(exc)]}, ensure_ascii=False))
        return 1
    paths = []
    for number in selected_numbers(last):
        matches = sorted((project / str(manifest["formal_directory"])).glob(f"CH{number:03d}_*.md"))
        if len(matches) != 1:
            print(json.dumps({"result":"BLOCKED","reasons":[f"FORMAL_CHAPTER_INVALID:CH{number:03d}"]}, ensure_ascii=False))
            return 1
        paths.append(matches[0])
    chapters = _load_chapters(paths)
    requirements = collect_project_requirements(project_root=project, manifest=manifest)
    if requirements.get("blocking_reasons"):
        print(json.dumps({"result": "BLOCKED", "reasons": requirements["blocking_reasons"]}, ensure_ascii=False))
        return 1
    reasons, evidence = run_resilient_isolated_review(
        project_root=project,
        chapters=chapters,
        requirements=requirements,
        receipt_directory=str(manifest["receipt_directory"]),
        review_reason="EDITORIAL_READINESS_BEFORE_SUBMISSION",
        four_zero_project=True,
    )
    try:
        if full_manuscript_hashes() != full_hashes:
            reasons = [*reasons, "EDITORIAL_MANUSCRIPT_CHANGED_DURING_REVIEW"]
    except ValueError as exc:
        reasons = [*reasons, str(exc)]
    output = project / str(manifest["receipt_directory"]) / "EDITORIAL_READINESS_REVIEW.json"
    payload = {
        "schema_version":"1.0",
        "quality_version":"4.2.1",
        "project_id":manifest["project_id"],
        "all_formal_sha256":full_hashes,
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
