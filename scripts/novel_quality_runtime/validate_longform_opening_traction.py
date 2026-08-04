from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from workflow_common import active_project_record, compatible_project_workflow_versions, load_version, project_workflow_version, read_json

PHASE_RANK = {
    "P1_PROJECT_BRIEF": 1, "PROJECT_BRIEF": 1,
    "P2_RESEARCH": 2, "RESEARCH": 2,
    "P3_BOOK_DIRECTION": 3, "BOOK_DIRECTION": 3,
    "P4_MASTER_PLAN": 4, "MASTER_PLAN": 4,
    "P5_STORY_STAGE": 5, "STORY_STAGE": 5,
    "P6_PUBLICATION_PACKAGE": 6, "PUBLICATION_PACKAGE": 6,
    "P7_CHAPTER_PRODUCTION": 7, "CURRENT_VOLUME_READY": 7,
    "CHAPTER_PRODUCTION": 7, "READY_TO_WRITE": 7, "PUBLICATION_READY": 7,
    "P8_ROLLING_DETAIL": 8, "P9_UPLOAD_AND_FINISH": 9,
}

DESIGN_REF = "工程元数据/开局设计/LONGFORM_OPENING_DESIGN.json"
AUDIT_REF = "工程元数据/开局审计/LONGFORM_OPENING_AUDIT.json"
ALLOWED_HITS = {"反常", "反差", "反转"}


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def manuscript_body(text: str) -> str:
    lines = text.splitlines()
    while lines:
        stripped = lines[0].strip()
        if not stripped:
            lines.pop(0)
            continue
        if re.match(r"^#{1,6}\s*(第.{1,20}章|CH\d{3}|《.*》)", stripped, flags=re.IGNORECASE):
            lines.pop(0)
            continue
        if stripped.startswith("作者：") or stripped.startswith("作者:"):
            lines.pop(0)
            continue
        break
    return "\n".join(lines)


def compact(text: str) -> str:
    return re.sub(r"\s+", "", text)


def require_nonempty(payload: dict, fields: list[str], code: str) -> None:
    missing = [field for field in fields if payload.get(field) in (None, "", [], {})]
    if missing:
        fail(code, missing)


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    version = load_version(root)
    workflow_version = version["canonical_workflow_version"]
    compatible_versions = compatible_project_workflow_versions(version)
    _, _, active = active_project_record(root)
    state = read_json(root / active["project_state_ref"])
    project = root / active["project_path"]
    static = read_json(project / "00_PROJECT.json")
    project_version = project_workflow_version(static=static, state=state)
    if project_version not in compatible_versions:
        fail("PROJECT_WORKFLOW_VERSION_INCOMPATIBLE", {"project": project_version, "compatible": sorted(compatible_versions)})
    project_id = state.get("project_id")
    formal_until = int(state.get("formal_until", 0) or 0)
    rank = PHASE_RANK.get(str(state.get("phase") or ""))
    if rank is None:
        fail("UNKNOWN_PROJECT_PHASE", state.get("phase"))

    policy = read_json(root / "workflow/current/LONGFORM_OPENING_TRACTION_POLICY.json")
    if policy.get("workflow_version") != workflow_version or policy.get("status") != "CANONICAL_ACTIVE":
        fail("LONGFORM_OPENING_POLICY_INVALID")

    if state.get("migration_boundary"):
        print(json.dumps({"result": "PASS", "mode": "MIGRATED_PROJECT_NO_RETROACTIVE_OPENING_BLOCK"}, ensure_ascii=False, indent=2))
        return

    design_path = project / DESIGN_REF
    audit_path = project / AUDIT_REF

    if not design_path.is_file():
        if rank >= 7 and formal_until <= 3:
            fail("LONGFORM_OPENING_DESIGN_MISSING", DESIGN_REF)
        print(json.dumps({
            "result": "PASS",
            "mode": "NOT_DUE_OR_EXISTING_PROJECT_AFTER_CH003",
            "formal_until": formal_until,
        }, ensure_ascii=False, indent=2))
        return

    design = read_json(design_path)
    if design.get("project_id") != project_id or design.get("workflow_version") != project_version:
        fail("LONGFORM_OPENING_DESIGN_PROJECT_OR_VERSION_MISMATCH")
    if design.get("status") != "PASS" or design.get("mainline_causal_relevance") is not True:
        fail("LONGFORM_OPENING_DESIGN_NOT_PASS")
    require_nonempty(design, policy["design_gate"]["requires"], "LONGFORM_OPENING_DESIGN_FIELDS_MISSING")

    if formal_until < 1:
        print(json.dumps({"result": "PASS", "mode": "DESIGN_READY_BEFORE_CH001"}, ensure_ascii=False, indent=2))
        return

    if not audit_path.is_file():
        fail("LONGFORM_OPENING_AUDIT_MISSING", AUDIT_REF)
    audit = read_json(audit_path)
    if audit.get("project_id") != project_id or audit.get("workflow_version") != project_version:
        fail("LONGFORM_OPENING_AUDIT_PROJECT_OR_VERSION_MISMATCH")
    if audit.get("status") != "PASS" or audit.get("source_originality_pass") is not True or audit.get("mainline_causal_relevance") is not True:
        fail("LONGFORM_OPENING_AUDIT_NOT_PASS")

    prose_matches = sorted((project / "正文").glob("CH001_*.md"))
    if len(prose_matches) != 1:
        fail("CH001_FORMAL_PROSE_UNIQUE_FAIL", [path.name for path in prose_matches])
    body = compact(manuscript_body(prose_matches[0].read_text(encoding="utf-8-sig")))
    excerpt = compact(str(audit.get("opening_excerpt") or ""))
    if not excerpt or len(excerpt) > 200 or not body.startswith(excerpt):
        fail("LONGFORM_OPENING_EXCERPT_MISMATCH")

    hits = audit.get("first_200_hits")
    if not isinstance(hits, list) or len(set(hits)) < policy["three_reversal_adaptation"]["first_200_minimum_distinct_hits"]:
        fail("LONGFORM_OPENING_THREE_REVERSE_HITS_INSUFFICIENT", hits)
    if not set(hits).issubset(ALLOWED_HITS):
        fail("LONGFORM_OPENING_UNSUPPORTED_HIT", hits)

    for field in ["first_200_gate_pass", "first_1000_gate_pass", "chapter_1_end_gate_pass"]:
        if audit.get(field) is not True:
            fail("LONGFORM_OPENING_TEXT_GATE_FAILED", field)

    expected_dimensions = policy["scoring"]["dimensions"]
    scores = audit.get("dimension_scores")
    if not isinstance(scores, dict) or set(scores) != set(expected_dimensions):
        fail("LONGFORM_OPENING_SCORE_DIMENSIONS_INVALID")
    for name, maximum in expected_dimensions.items():
        value = scores.get(name)
        if not isinstance(value, int) or value < 0 or value > maximum:
            fail("LONGFORM_OPENING_SCORE_VALUE_INVALID", {"dimension": name, "value": value, "maximum": maximum})
    score = audit.get("score")
    if score != sum(scores.values()) or score < policy["scoring"]["pass_score"]:
        fail("LONGFORM_OPENING_SCORE_BLOCKED", {"score": score, "required": policy["scoring"]["pass_score"]})
    for name in policy["scoring"]["zero_score_direct_block_dimensions"]:
        if scores.get(name) == 0:
            fail("LONGFORM_OPENING_ZERO_SCORE_DIRECT_BLOCK", name)

    if formal_until >= 3:
        payoff = audit.get("first_three_chapter_payoff")
        if not isinstance(payoff, dict) or payoff.get("status") != "PASS":
            fail("FIRST_THREE_CHAPTER_PAYOFF_NOT_PASS")
        for field in policy["text_gate"]["first_3_chapters"]["requires"]:
            if payoff.get(field) is not True:
                fail("FIRST_THREE_CHAPTER_PAYOFF_FIELD_FAILED", field)
        if payoff.get("opening_promise_not_abandoned") is not True:
            fail("FIRST_THREE_CHAPTER_OPENING_PROMISE_ABANDONED")

    print(json.dumps({
        "result": "PASS",
        "mode": "LONGFORM_OPENING_GATE_ENFORCED",
        "canonical_workflow_version": workflow_version,
        "project_workflow_version": project_version,
        "formal_until": formal_until,
        "score": score,
        "hits": sorted(set(hits)),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
