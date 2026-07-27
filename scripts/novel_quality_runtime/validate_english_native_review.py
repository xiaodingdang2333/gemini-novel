from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from workflow_common import active_project_record, read_json, sha256_file

POLICY_PATH = "workflow/current/ENGLISH_NATIVE_REVIEW_POLICY.json"
REQUIRED_DIMENSIONS = {
    "grammar_and_mechanics",
    "idiomatic_word_choice_and_collocation",
    "dialogue_naturalness",
    "narrative_rhythm",
    "cultural_and_genre_register",
    "chinese_to_english_transfer_risk",
    "voice_consistency",
    "platform_readability",
}


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def is_english_project(project_meta: dict, state: dict) -> bool:
    language_values = {
        str(project_meta.get("language") or "").strip().lower(),
        str(project_meta.get("primary_language") or "").strip().lower(),
    }
    direct_english_policy = (
        str(state.get("draft_language_policy") or "")
        == "CONCEIVE_AND_DRAFT_IN_ENGLISH_NO_SENTENCE_BY_SENTENCE_TRANSLATION"
    )
    gate_value = state.get("native_english_style_gate")
    explicit_gate = gate_value is True or str(gate_value or "").strip().upper() in {
        "ACTIVE",
        "ENABLED",
        "HARD_GATE_ACTIVE",
        "TRUE",
    }
    return "english" in language_values or direct_english_policy or explicit_gate


def chapter_number(value: object) -> int | None:
    if isinstance(value, int):
        return value
    match = re.fullmatch(r"CH(\d{3})", str(value or "").strip(), re.IGNORECASE)
    return int(match.group(1)) if match else None


def validate_review(project: Path, number: int, prose: Path) -> None:
    chapter = f"CH{number:03d}"
    review_path = project / "audits" / f"NATIVE_ENGLISH_REVIEW_{chapter}.json"
    if not review_path.is_file():
        fail(
            "NATIVE_ENGLISH_REVIEW_MISSING",
            {"chapter": chapter, "expected": review_path.relative_to(project).as_posix()},
        )

    review = read_json(review_path)
    if review.get("audit_type") != "NATIVE_ENGLISH_CHAPTER_REVIEW":
        fail("NATIVE_ENGLISH_REVIEW_TYPE_INVALID", chapter)
    if chapter_number(review.get("chapter")) != number:
        fail(
            "NATIVE_ENGLISH_REVIEW_CHAPTER_MISMATCH",
            {"chapter": chapter, "recorded": review.get("chapter")},
        )

    expected_ref = prose.relative_to(project).as_posix()
    if review.get("chapter_ref") != expected_ref:
        fail(
            "NATIVE_ENGLISH_REVIEW_PROSE_REF_MISMATCH",
            {"chapter": chapter, "expected": expected_ref, "recorded": review.get("chapter_ref")},
        )

    recorded_sha = review.get("formal_utf8_sha256")
    actual_sha = sha256_file(prose)
    if recorded_sha != actual_sha:
        fail(
            "NATIVE_ENGLISH_REVIEW_PROSE_SHA_MISMATCH",
            {"chapter": chapter, "expected": actual_sha, "recorded": recorded_sha},
        )

    dimensions = review.get("dimensions")
    if not isinstance(dimensions, dict):
        fail("NATIVE_ENGLISH_REVIEW_DIMENSIONS_MISSING", chapter)
    missing = sorted(REQUIRED_DIMENSIONS - set(dimensions))
    if missing:
        fail(
            "NATIVE_ENGLISH_REVIEW_DIMENSIONS_INCOMPLETE",
            {"chapter": chapter, "missing": missing},
        )
    failed = sorted(
        name for name in REQUIRED_DIMENSIONS if (dimensions.get(name) or {}).get("status") != "PASS"
    )
    if failed:
        fail(
            "NATIVE_ENGLISH_REVIEW_DIMENSION_FAILED",
            {"chapter": chapter, "failed": failed},
        )

    if review.get("result") != "PASS" or review.get("formal_promotion_valid") is not True:
        fail("NATIVE_ENGLISH_REVIEW_BLOCKED", chapter)
    if review.get("human_native_editor_involved") is True and not review.get(
        "human_editor_identity_or_receipt"
    ):
        fail("NATIVE_ENGLISH_HUMAN_EDITOR_CLAIM_UNSUPPORTED", chapter)
    if not review.get("limitation"):
        fail("NATIVE_ENGLISH_REVIEW_LIMITATION_MISSING", chapter)


def validate_five_chapter_review(project: Path, formal_until: int) -> None:
    for end in range(5, formal_until + 1, 5):
        start = end - 4
        review_path = (
            project
            / "audits"
            / f"NATIVE_ENGLISH_CROSS_CHAPTER_REVIEW_CH{start:03d}_CH{end:03d}.json"
        )
        if not review_path.is_file():
            fail(
                "NATIVE_ENGLISH_CROSS_CHAPTER_REVIEW_MISSING",
                {
                    "range": f"CH{start:03d}-CH{end:03d}",
                    "expected": review_path.relative_to(project).as_posix(),
                },
            )
        review = read_json(review_path)
        checks = review.get("checks") or {}
        required = {
            "cross_chapter_voice_consistency",
            "terminology_consistency",
            "register_drift",
            "repeated_non_native_patterns",
        }
        failed = sorted(
            name for name in required if (checks.get(name) or {}).get("status") != "PASS"
        )
        if review.get("result") != "PASS" or failed:
            fail(
                "NATIVE_ENGLISH_CROSS_CHAPTER_REVIEW_BLOCKED",
                {"range": f"CH{start:03d}-CH{end:03d}", "failed": failed},
            )


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    policy_path = root / POLICY_PATH
    if not policy_path.is_file():
        fail("NATIVE_ENGLISH_POLICY_MISSING", POLICY_PATH)
    policy = read_json(policy_path)
    if policy.get("status") != "CANONICAL_ACTIVE":
        fail("NATIVE_ENGLISH_POLICY_INACTIVE")

    _, _, active = active_project_record(root)
    project = root / active["project_path"]
    project_meta = read_json(project / "00_PROJECT.json")
    state = read_json(root / active["project_state_ref"])
    if not is_english_project(project_meta, state):
        print(
            json.dumps(
                {"result": "PASS", "applies": False, "reason": "NON_ENGLISH_PROJECT"},
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    formal_until = int(state.get("formal_until", 0) or 0)
    for number in range(1, formal_until + 1):
        chapter = f"CH{number:03d}"
        prose_matches = sorted((project / "正文").glob(f"{chapter}_*.md"))
        if len(prose_matches) != 1:
            fail("NATIVE_ENGLISH_FORMAL_PROSE_UNIQUE_FAIL", chapter)
        validate_review(project, number, prose_matches[0])
    validate_five_chapter_review(project, formal_until)

    print(
        json.dumps(
            {
                "result": "PASS",
                "applies": True,
                "formal_chapters_checked": formal_until,
                "per_chapter_review_model": "ONE_NATIVE_ENGLISH_REVIEW_PER_FORMAL_CHAPTER",
                "five_chapter_review_required": True,
                "review_blob_binding": "EXACT_FORMAL_UTF8_SHA256_REQUIRED",
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
