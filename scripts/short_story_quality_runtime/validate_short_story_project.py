#!/usr/bin/env python3
"""Validate a short-story project against workflow 1.0.

This validator checks required artifacts, exact-count floor, opening-audit
consistency, final gate status, and Fanqie tag completeness. Literary
judgments remain human/agent-reviewed and are recorded in FINAL_AUDIT.json.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

MIN_COUNT = 6000
REQUIRED_META = [
    "PROJECT_STATE.json",
    "FINAL_AUDIT.json",
    "STORY_CARD.json",
    "MOTIVATION_LEDGER.json",
    "OPENING_AUDIT.json",
]
FANQIE_GROUPS = ["主分类", "情节", "角色", "情绪", "背景"]
OPENING_DIMENSIONS = [
    "specificity",
    "abnormality",
    "contrast",
    "reversal",
    "core_question",
    "causal_relevance",
]


class ValidationError(Exception):
    pass


def load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValidationError(f"missing file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValidationError(f"invalid json: {path}: {exc}") from exc


def manuscript_body(text: str) -> str:
    filtered: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if re.match(r"^#\s*《.*》", stripped):
            continue
        if stripped.startswith("作者：") or stripped.startswith("作者:"):
            continue
        filtered.append(line)
    return "\n".join(filtered)


def compact(text: str) -> str:
    return re.sub(r"\s+", "", text)


def non_whitespace_count(text: str) -> int:
    return len(compact(manuscript_body(text)))


def find_single(pattern: str, root: Path) -> Path:
    matches = list(root.glob(pattern))
    if len(matches) != 1:
        raise ValidationError(
            f"expected exactly one {pattern!r} under {root}, found {len(matches)}"
        )
    return matches[0]


def require_pass(data: dict[str, Any], keys: list[str], source: str) -> None:
    for key in keys:
        if data.get(key) != "PASS":
            raise ValidationError(f"{source}.{key} must be PASS")


def validate_opening(opening: dict[str, Any], manuscript_text: str) -> None:
    excerpt = compact(str(opening.get("opening_excerpt", "")))
    if not 100 <= len(excerpt) <= 200:
        raise ValidationError("opening_excerpt must contain 100-200 non-whitespace characters")

    body = compact(manuscript_body(manuscript_text))
    if not body.startswith(excerpt):
        raise ValidationError("opening_excerpt must exactly match the manuscript opening")

    hits = opening.get("first_100_hits", [])
    if not isinstance(hits, list) or len(set(hits)) < 2:
        raise ValidationError("first_100_hits must contain at least two distinct 三反 items")
    allowed_hits = {"反常", "反差", "反转"}
    if not set(hits).issubset(allowed_hits):
        raise ValidationError("first_100_hits contains an unsupported item")

    if opening.get("three_reversal_hits", 0) != len(set(hits)):
        raise ValidationError("three_reversal_hits must equal distinct first_100_hits count")

    scores = opening.get("dimension_scores", {})
    if not isinstance(scores, dict):
        raise ValidationError("dimension_scores must be an object")
    for name in OPENING_DIMENSIONS:
        if not isinstance(scores.get(name), int) or scores[name] <= 0:
            raise ValidationError(f"opening dimension score invalid: {name}")

    score = opening.get("score", 0)
    if score < 80:
        raise ValidationError("opening score must be >= 80")
    if sum(scores[name] for name in OPENING_DIMENSIONS) != score:
        raise ValidationError("opening score must equal the sum of dimension_scores")

    if opening.get("first_50_specific_abnormal_fact") is not True:
        raise ValidationError("first_50_specific_abnormal_fact must be true")
    if not str(opening.get("first_200_core_question", "")).strip():
        raise ValidationError("first_200_core_question must not be empty")
    if opening.get("mainline_causal_relevance") is not True:
        raise ValidationError("opening abnormality must be causally relevant to the main plot")
    if opening.get("status") != "PASS":
        raise ValidationError("OPENING_AUDIT.status must be PASS")


def validate(project_root: Path) -> dict[str, Any]:
    if not project_root.is_dir():
        raise ValidationError(f"project root is not a directory: {project_root}")

    manuscript = find_single("正文/*_上传终稿.md", project_root)
    cover = find_single("封面/*_封面.png", project_root)
    release_md = project_root / "发布信息" / "发布信息.md"
    if not release_md.is_file():
        raise ValidationError(f"missing file: {release_md}")

    meta_dir = project_root / "工程元数据"
    for name in REQUIRED_META:
        if not (meta_dir / name).is_file():
            raise ValidationError(f"missing file: {meta_dir / name}")

    state = load_json(meta_dir / "PROJECT_STATE.json")
    audit = load_json(meta_dir / "FINAL_AUDIT.json")
    opening = load_json(meta_dir / "OPENING_AUDIT.json")

    manuscript_text = manuscript.read_text(encoding="utf-8")
    count = non_whitespace_count(manuscript_text)
    if count < MIN_COUNT:
        raise ValidationError(f"manuscript count {count} < {MIN_COUNT}")

    if audit.get("exact_non_whitespace_count") != count:
        raise ValidationError("FINAL_AUDIT exact count does not match manuscript")

    validate_opening(opening, manuscript_text)

    require_pass(
        audit,
        [
            "plot_precision",
            "motivation",
            "goal_conflict",
            "closed_loop",
            "seven_step",
            "opening",
            "causality",
            "continuity",
            "originality",
            "no_padding",
            "ending",
            "package",
        ],
        "FINAL_AUDIT",
    )

    platform = str(state.get("platform", "")).strip().lower()
    if platform in {"番茄", "fanqie", "番茄小说"}:
        tags = state.get("platform_tags", {})
        for group in FANQIE_GROUPS:
            values = tags.get(group)
            if not isinstance(values, list) or not values:
                raise ValidationError(f"fanqie tag group missing or empty: {group}")
        if audit.get("platform_tags") != "PASS":
            raise ValidationError("FINAL_AUDIT.platform_tags must be PASS for Fanqie")

    if audit.get("paywall") not in {"PASS", "NOT_APPLICABLE"}:
        raise ValidationError("FINAL_AUDIT.paywall is not release-ready")
    if audit.get("final_status") != "READY_TO_UPLOAD":
        raise ValidationError("FINAL_AUDIT.final_status must be READY_TO_UPLOAD")
    if state.get("status") != "READY_TO_UPLOAD":
        raise ValidationError("PROJECT_STATE.status must be READY_TO_UPLOAD")

    return {
        "status": "PASS",
        "project_root": str(project_root),
        "manuscript": str(manuscript),
        "cover": str(cover),
        "exact_non_whitespace_count": count,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("project_root", type=Path)
    args = parser.parse_args()
    try:
        result = validate(args.project_root)
    except ValidationError as exc:
        print(json.dumps({"status": "BLOCKED", "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
