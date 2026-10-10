#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_editorial_readiness(*, project: Path) -> dict[str, Any]:
    manifest_path = project / "工程元数据" / "AUTOMATION_MANIFEST.json"
    if not manifest_path.is_file():
        return {"result": "BLOCKED", "blocking_reasons": ["AUTOMATION_MANIFEST_MISSING"]}
    manifest = _read_json(manifest_path)
    receipt_dir = project / str(manifest.get("receipt_directory") or "audits")
    readiness_path = receipt_dir / "EDITORIAL_READINESS_REVIEW.json"
    if not readiness_path.is_file():
        return {"result": "BLOCKED", "blocking_reasons": ["EDITORIAL_READINESS_REVIEW_MISSING"]}
    try:
        readiness = _read_json(readiness_path)
    except (OSError, ValueError):
        return {"result": "BLOCKED", "blocking_reasons": ["EDITORIAL_READINESS_REVIEW_INVALID_JSON"]}

    reasons: list[str] = []
    if readiness.get("schema_version") != "1.0":
        reasons.append("EDITORIAL_READINESS_SCHEMA_INVALID")
    if readiness.get("project_id") != manifest.get("project_id"):
        reasons.append("EDITORIAL_READINESS_PROJECT_MISMATCH")
    if readiness.get("result") != "PASS":
        reasons.append("EDITORIAL_READINESS_NOT_PASS")
    if readiness.get("quality_version") == "4.2.1":
        full_map = readiness.get("all_formal_sha256")
        if not isinstance(full_map, dict) or not full_map:
            reasons.append("EDITORIAL_READINESS_FULL_MANUSCRIPT_BINDING_MISSING")
        else:
            formal_root = project / str(manifest.get("formal_directory") or "正文")
            actual = {}
            for path in sorted(formal_root.glob("CH[0-9][0-9][0-9]_*.md")):
                ch = path.name.split("_", 1)[0]
                if ch in actual:
                    reasons.append(f"EDITORIAL_READINESS_DUPLICATE_FORMAL:{ch}")
                actual[ch] = _sha256(path)
            if full_map != actual:
                reasons.append("EDITORIAL_READINESS_FULL_MANUSCRIPT_SHA_MISMATCH")
    selected = readiness.get("selected_chapters")
    formal_hashes = readiness.get("formal_sha256")
    if not isinstance(selected, list) or not selected or not isinstance(formal_hashes, dict):
        reasons.append("EDITORIAL_READINESS_FORMAL_BINDING_MISSING")
    else:
        for chapter in selected:
            if not isinstance(chapter, str) or not chapter.startswith("CH"):
                reasons.append("EDITORIAL_READINESS_CHAPTER_ID_INVALID")
                continue
            matches = sorted((project / str(manifest.get("formal_directory") or "正文")).glob(f"{chapter}_*.md"))
            if len(matches) != 1:
                reasons.append(f"EDITORIAL_READINESS_FORMAL_CHAPTER_INVALID:{chapter}")
                continue
            if formal_hashes.get(chapter) != _sha256(matches[0]):
                reasons.append(f"EDITORIAL_READINESS_FORMAL_SHA_MISMATCH:{chapter}")

    isolated_ref = readiness.get("isolated_review_ref")
    isolated_sha = readiness.get("isolated_review_sha256")
    if not isinstance(isolated_ref, str) or not isolated_ref:
        reasons.append("EDITORIAL_READINESS_ISOLATED_REVIEW_REF_MISSING")
    else:
        isolated_path = (project / isolated_ref).resolve()
        if project.resolve() not in isolated_path.parents or not isolated_path.is_file():
            reasons.append("EDITORIAL_READINESS_ISOLATED_REVIEW_MISSING")
        elif not isinstance(isolated_sha, str) or isolated_sha != _sha256(isolated_path):
            reasons.append("EDITORIAL_READINESS_ISOLATED_REVIEW_SHA_MISMATCH")
        else:
            try:
                isolated = _read_json(isolated_path)
            except (OSError, ValueError):
                reasons.append("EDITORIAL_READINESS_ISOLATED_REVIEW_INVALID")
            else:
                if isolated.get("result") != "PASS":
                    reasons.append("EDITORIAL_READINESS_ISOLATED_REVIEW_NOT_PASS")
                if isolated.get("review_reason") != "EDITORIAL_READINESS_BEFORE_SUBMISSION":
                    reasons.append("EDITORIAL_READINESS_REVIEW_REASON_INVALID")

    return {
        "schema_version": "1.0",
        "project_id": manifest.get("project_id"),
        "readiness_ref": readiness_path.relative_to(project).as_posix(),
        "readiness_sha256": _sha256(readiness_path),
        "result": "PASS" if not reasons else "BLOCKED",
        "blocking_reasons": list(dict.fromkeys(reasons)),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--project-dir", required=True)
    args = parser.parse_args()
    root = Path(args.root).resolve()
    project = (root / args.project_dir).resolve()
    if root not in project.parents or not project.is_dir():
        payload = {"result": "BLOCKED", "blocking_reasons": ["PROJECT_PATH_INVALID"]}
    else:
        payload = validate_editorial_readiness(project=project)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
