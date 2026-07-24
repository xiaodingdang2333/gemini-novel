from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from workflow_common import active_project_record, canonical_sha256, compute_metrics, load_version, read_json, sha256_file

OLD_PATTERNS = [
    "P0_DIALOGUE_VISUAL_CH*.json", "P0_SEMANTIC_SURFACE_CH*.json",
    "CREATIVE_CRAFT_DEGRADATION_CH*.json", "CREATIVE_CRAFT_REVIEW_CH*.json",
    "STRONG_QA_CH*.json", "SOURCE_CONTAMINATION_RANGE_CH001_CH*.json",
    "HOLISTIC_READY_CH001_CH*.json", "CONTRACT_PREWRITE_VALIDATION_CH*.json",
    "PREWRITE_CH*_MACHINE_VALIDATION*.json",
]


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def normalized(value: object) -> str:
    return re.sub(r"\s+", "", str(value or "")).strip("。；;，, ")


def parse_plan_chapters(path: Path) -> dict[int, dict[str, object]]:
    rows: dict[int, dict[str, object]] = {}
    pattern = re.compile(r"CH(\d{3})(?:｜(\d+)[—-](\d+)(?:字|个中文字符))?[^：:]*[：:]\s*(.+)$")
    fallback = re.compile(r"CH(\d{3})[^：:]*[：:]\s*(.+)$")
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = pattern.search(line)
        if match:
            rows[int(match.group(1))] = {
                "summary": match.group(4).strip(),
                "min": int(match.group(2)) if match.group(2) else None,
                "max": int(match.group(3)) if match.group(3) else None,
            }
            continue
        match = fallback.search(line)
        if match:
            rows[int(match.group(1))] = {"summary": match.group(2).strip(), "min": None, "max": None}
    return rows


def require_fields(payload: dict, fields: list[str], code: str, chapter: str) -> None:
    missing = [field for field in fields if field not in payload]
    if missing:
        fail(code, {"chapter": chapter, "missing": missing})


def valid_sha(value: object) -> bool:
    return bool(re.fullmatch(r"[0-9a-fA-F]{64}", str(value or "")))


def valid_length(metrics: dict, length: dict, bundle: dict, prose_sha: str) -> bool:
    try:
        minimum = int(length["min"])
        maximum = int(length["max"])
    except (KeyError, TypeError, ValueError):
        fail("LENGTH_CONTRACT_INVALID", length)
    body_chars = int(metrics["body_chars_non_whitespace"])
    if minimum <= body_chars <= maximum:
        return True
    exception = (bundle.get("numeric") or {}).get("quality_priority_length_exception")
    if not isinstance(exception, dict):
        return False
    checks = [
        exception.get("result") == "PASS",
        exception.get("exact_formal_sha256") == prose_sha,
        exception.get("human_approved") is True,
        exception.get("machine_issued") is False,
        bool(exception.get("semantic_review_pass")),
        bool(exception.get("rejected_padding_options")),
        bool(exception.get("quality_degradation_risk")),
    ]
    return all(checks)


def current_start_chapter(state: dict) -> int:
    boundary = state.get("migration_boundary") or {}
    match = re.fullmatch(r"CH(\d{3})", str(boundary.get("first_current_workflow_chapter") or ""))
    return int(match.group(1)) if match else 1


def stage_volume_end(project: Path, stage: dict) -> int:
    volume_id = str(stage.get("volume_id") or "")
    endings = []
    for path in (project / "L2_故事阶段").glob(f"{volume_id}_STAGE*.json"):
        item = read_json(path)
        endings.append(int((item.get("chapter_range") or {}).get("to", 0) or 0))
    return max(endings) if endings else 0


def validate_due_reviews(project: Path, number: int, stage: dict, transaction: dict, chapter: str) -> None:
    expected = []
    if number % 5 == 0:
        expected.append("SMALL_REVIEW")
    if number == stage_volume_end(project, stage):
        expected.append("VOLUME_DEEP_REVIEW")
    if number % 100 == 0:
        expected.append("GLOBAL_REVIEW")
    recorded = transaction.get("due_cycle_reviews")
    if not isinstance(recorded, dict):
        fail("DUE_CYCLE_REVIEWS_INVALID", chapter)
    unexpected = sorted(set(recorded) - set(expected))
    if unexpected:
        fail("UNEXPECTED_CYCLE_REVIEW_RECORDED", {"chapter": chapter, "unexpected": unexpected})
    for name in expected:
        item = recorded.get(name)
        if not isinstance(item, dict) or item.get("result") != "PASS" or not item.get("ref"):
            fail("DUE_CYCLE_REVIEW_MISSING_OR_FAILED", {"chapter": chapter, "review": name})
        if not (project / str(item["ref"])).is_file():
            fail("DUE_CYCLE_REVIEW_REF_MISSING", {"chapter": chapter, "review": name, "ref": item["ref"]})


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    version = load_version(root)
    workflow_version = version["canonical_workflow_version"]
    ruleset = read_json(root / version["effective_ruleset_manifest"])
    ruleset_id = ruleset["ruleset_id"]
    pipeline = read_json(root / "workflow/current/CHAPTER_PIPELINE.json")
    _, _, active = active_project_record(root)
    state = read_json(root / active["project_state_ref"])
    project = root / active["project_path"]
    index_path = project / "工程元数据/EVIDENCE_INDEX.json"
    continuity_path = project / "工程元数据/CONTINUITY_STATE.json"
    if not index_path.is_file() or not continuity_path.is_file():
        fail("EVIDENCE_INDEX_OR_CONTINUITY_STATE_MISSING")
    index = read_json(index_path)
    index_entries = {entry["chapter"]: entry for entry in index.get("chapters", [])}
    formal_until = int(state.get("formal_until", 0) or 0)
    if int(index.get("formal_until", -1)) != formal_until or len(index_entries) != formal_until:
        fail("EVIDENCE_INDEX_FORMAL_RANGE_MISMATCH", {"state": formal_until, "index": index.get("formal_until"), "entries": len(index_entries)})

    leftovers = []
    for pattern in OLD_PATTERNS:
        leftovers.extend(path.relative_to(root).as_posix() for path in (project / "audits").glob(pattern))
    if leftovers:
        fail("REDUNDANT_LEGACY_AUDITS_REMAIN", sorted(leftovers))

    first_current = current_start_chapter(state)
    checked = 0
    current_checked = 0
    exceptions = []
    for number in range(1, formal_until + 1):
        chapter = f"CH{number:03d}"
        prose_matches = sorted((project / "正文").glob(f"{chapter}_*.md"))
        if len(prose_matches) != 1:
            fail("FORMAL_PROSE_UNIQUE_FAIL", chapter)
        prose = prose_matches[0]
        contract_path = project / "章节合同" / f"{chapter}_CONTRACT.json"
        authorization_path = project / "章节授权" / f"{chapter}_PREWRITE_AUTHORIZATION.json"
        ledger_path = project / "章节事实账本" / f"{chapter}.json"
        transaction_path = project / "提交事务" / f"COMMIT_{chapter}_R1.json"
        bundle_path = project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
        required = [contract_path, authorization_path, ledger_path, transaction_path, bundle_path]
        missing = [path.relative_to(project).as_posix() for path in required if not path.is_file()]
        if missing:
            fail("CHAPTER_ARTIFACT_MISSING", {"chapter": chapter, "missing": missing})
        contract = read_json(contract_path)
        authorization = read_json(authorization_path)
        ledger = read_json(ledger_path)
        transaction = read_json(transaction_path)
        bundle = read_json(bundle_path)

        contract_copy = dict(contract)
        claimed_contract_sha = contract_copy.pop("contract_content_sha256", None)
        actual_contract_sha = canonical_sha256(contract_copy)
        if claimed_contract_sha != actual_contract_sha:
            fail("IMMUTABLE_CONTRACT_HASH_MISMATCH", chapter)
        if contract.get("contract_state") != "IMMUTABLE":
            fail("CONTRACT_NOT_IMMUTABLE", chapter)
        if authorization.get("authorized_contract_sha256") != actual_contract_sha or authorization.get("write_authorized") is not True:
            fail("AUTHORIZATION_CONTRACT_MISMATCH", chapter)

        current_format = number >= first_current
        stage = None
        if current_format:
            require_fields(contract, pipeline["current_chapter_task_required_fields"], "CURRENT_TASK_FIELDS_MISSING", chapter)
            require_fields(authorization, pipeline["current_write_authorization_required_fields"], "CURRENT_AUTHORIZATION_FIELDS_MISSING", chapter)
            require_fields(bundle, pipeline["current_evidence_bundle_required_fields"], "CURRENT_EVIDENCE_FIELDS_MISSING", chapter)
            require_fields(transaction, pipeline["current_transaction_required_fields"], "CURRENT_TRANSACTION_FIELDS_MISSING", chapter)
            if contract.get("workflow_version") != workflow_version or contract.get("effective_ruleset_id") != ruleset_id:
                fail("CURRENT_TASK_WORKFLOW_OR_RULESET_MISMATCH", chapter)
            if contract.get("project_id") != state.get("project_id") or contract.get("chapter_id") != chapter or contract.get("planned_chapter_id") != chapter:
                fail("CURRENT_TASK_ID_MISMATCH", chapter)
            if contract.get("master_plan_lock_ref") != "工程元数据/MASTER_PLAN_LOCK.json" or contract.get("plan_alignment_status") != "PASS":
                fail("CURRENT_TASK_PLAN_BINDING_INVALID", chapter)
            volume_ref = str(contract.get("volume_plan_ref") or "")
            stage_ref = str(contract.get("story_stage_ref") or "")
            volume_path = project / volume_ref
            stage_path = project / stage_ref
            if not volume_path.is_file() or not stage_path.is_file():
                fail("CURRENT_TASK_VOLUME_OR_STAGE_REF_MISSING", {"chapter": chapter, "volume": volume_ref, "stage": stage_ref})
            stage = read_json(stage_path)
            rng = stage.get("chapter_range") or {}
            if not int(rng.get("from", 0)) <= number <= int(rng.get("to", 0)):
                fail("CURRENT_TASK_OUTSIDE_STORY_STAGE", {"chapter": chapter, "range": rng})
            plan_row = parse_plan_chapters(volume_path).get(number)
            if not plan_row:
                fail("CURRENT_TASK_CHAPTER_NOT_IN_VOLUME_PLAN", chapter)
            if normalized(contract.get("planned_chapter_summary")) != normalized(plan_row["summary"]):
                fail("CURRENT_TASK_SUMMARY_PLAN_MISMATCH", {"chapter": chapter, "task": contract.get("planned_chapter_summary"), "plan": plan_row["summary"]})
            target = contract.get("planned_target_length") if isinstance(contract.get("planned_target_length"), dict) else {}
            if target.get("min") != plan_row["min"] or target.get("max") != plan_row["max"]:
                fail("CURRENT_TASK_LENGTH_PLAN_MISMATCH", {"chapter": chapter, "task": target, "plan": plan_row})
            if authorization.get("workflow_version") != workflow_version or authorization.get("effective_ruleset_id") != ruleset_id:
                fail("CURRENT_AUTHORIZATION_WORKFLOW_OR_RULESET_MISMATCH", chapter)
            if authorization.get("project_id") != state.get("project_id") or authorization.get("chapter") != chapter:
                fail("CURRENT_AUTHORIZATION_ID_MISMATCH", chapter)
            if authorization.get("immutable_contract_ref") != f"章节合同/{chapter}_CONTRACT.json" or authorization.get("volume_plan_ref") != volume_ref or authorization.get("story_stage_ref") != stage_ref:
                fail("CURRENT_AUTHORIZATION_TASK_BINDING_MISMATCH", chapter)
            authorized_state_ref = str(authorization.get("authorized_state_ref") or "")
            authorized_state_path = project / authorized_state_ref
            if not authorized_state_ref.startswith("状态快照/") or not authorized_state_path.is_file() or authorization.get("authorized_state_fingerprint") != sha256_file(authorized_state_path):
                fail("CURRENT_AUTHORIZATION_STATE_SNAPSHOT_MISMATCH", chapter)
            if authorization.get("result") != "AUTHORIZED":
                fail("CURRENT_AUTHORIZATION_RESULT_INVALID", chapter)
            if bundle.get("workflow_version") != workflow_version or bundle.get("ruleset_id") != ruleset_id or bundle.get("story_stage_ref") != stage_ref:
                fail("CURRENT_EVIDENCE_WORKFLOW_RULESET_OR_STAGE_MISMATCH", chapter)
            if bundle.get("formal_path") != prose.relative_to(project).as_posix() or bundle.get("formal_utf8_sha256") != sha256_file(prose):
                fail("CURRENT_EVIDENCE_FORMAL_BINDING_MISMATCH", chapter)
            if bundle.get("contract_ref") != f"章节合同/{chapter}_CONTRACT.json" or bundle.get("contract_content_sha256") != actual_contract_sha or bundle.get("authorization_ref") != f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json":
                fail("CURRENT_EVIDENCE_TASK_OR_AUTH_BINDING_MISMATCH", chapter)
            if (bundle.get("fast_check") or {}).get("result") != "PASS":
                fail("CURRENT_FAST_CHECK_BLOCKED", chapter)
            if transaction.get("workflow_version") != workflow_version or transaction.get("ruleset_id") != ruleset_id or transaction.get("chapter") != chapter:
                fail("CURRENT_TRANSACTION_WORKFLOW_RULESET_OR_ID_MISMATCH", chapter)
            for side in ("before", "after"):
                ref = str(transaction.get(f"state_{side}_ref") or "")
                path = project / ref
                if not ref.startswith("状态快照/") or not path.is_file() or transaction.get(f"state_{side}_sha256") != sha256_file(path):
                    fail("CURRENT_TRANSACTION_STATE_SNAPSHOT_MISMATCH", {"chapter": chapter, "side": side})
            validate_due_reviews(project, number, stage, transaction, chapter)
            current_checked += 1

        metrics = compute_metrics(prose)
        numeric = bundle.get("numeric") or {}
        if numeric.get("metrics") != metrics:
            fail("BUNDLE_METRICS_MISMATCH", chapter)
        prose_sha = sha256_file(prose)
        length = numeric.get("length_contract") or {}
        if not valid_length(metrics, length, bundle, prose_sha):
            fail("CHAPTER_LENGTH_BLOCKED", {"chapter": chapter, "metrics": metrics, "contract": length})
        if numeric.get("quality_priority_length_exception"):
            exceptions.append(chapter)
        if metrics["prompt_leak"] or metrics["duplicated_long_paragraphs"]:
            fail("P0_PROSE_BLOCKED", {"chapter": chapter, "metrics": metrics})
        gates = ["semantic", "creative_craft", "source_contamination"]
        if current_format:
            gates.append("continuity")
        for gate in gates:
            if (bundle.get(gate) or {}).get("result") != "PASS":
                fail("BUNDLE_GATE_BLOCKED", {"chapter": chapter, "gate": gate})
        if (bundle.get("final_decision") or {}).get("result") != "PASS":
            fail("BUNDLE_FINAL_BLOCKED", chapter)
        if ledger.get("status") != "COMMITTED" or transaction.get("status") != "COMMITTED":
            fail("LEDGER_OR_TRANSACTION_NOT_COMMITTED", chapter)
        if transaction.get("authorization_ref") != f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json":
            fail("TRANSACTION_AUTH_REF_MISMATCH", chapter)
        if transaction.get("evidence_bundle_ref") != f"evidence/{chapter}/CHAPTER_EVIDENCE_BUNDLE.json":
            fail("TRANSACTION_BUNDLE_REF_MISMATCH", chapter)
        if transaction.get("formal_utf8_sha256") != prose_sha:
            fail("TRANSACTION_PROSE_SHA_MISMATCH", chapter)
        entry = index_entries.get(chapter)
        if not entry or entry.get("formal_utf8_sha256") != prose_sha or entry.get("bundle_sha256") != sha256_file(bundle_path):
            fail("EVIDENCE_INDEX_MISMATCH", chapter)
        checked += 1

    continuity = read_json(continuity_path)
    inputs = continuity.get("continuity_inputs") or {}
    if inputs.get("evidence_index_sha256") != sha256_file(index_path):
        fail("CONTINUITY_EVIDENCE_INDEX_SHA_MISMATCH")
    blob_set = [{"chapter": e["chapter"], "formal_utf8_sha256": e["formal_utf8_sha256"], "bundle_sha256": e["bundle_sha256"]} for e in index.get("chapters", [])]
    if inputs.get("formal_blob_set_sha256") != canonical_sha256(blob_set):
        fail("CONTINUITY_FORMAL_BLOB_SET_MISMATCH")
    review_ref = continuity.get("last_full_range_review_ref")
    if not review_ref or inputs.get("content_review_sha256") != sha256_file(project / review_ref):
        fail("CONTINUITY_CONTENT_REVIEW_SHA_MISMATCH")
    source_ref = index.get("latest_source_review_ref")
    if not source_ref or inputs.get("source_review_sha256") != sha256_file(project / source_ref):
        fail("CONTINUITY_SOURCE_REVIEW_SHA_MISMATCH")
    if continuity.get("ready_root") != canonical_sha256(inputs):
        fail("CONTINUITY_READY_ROOT_MISMATCH")

    print(json.dumps({
        "result": "PASS",
        "workflow_version": workflow_version,
        "checked_chapters": checked,
        "historical_chapters_checked": checked - current_checked,
        "current_workflow_chapters_checked": current_checked,
        "quality_priority_length_exceptions": exceptions,
        "evidence_model": "ONE_BUNDLE_PER_CHAPTER",
        "contract_model": "IMMUTABLE_TASK_PLUS_SEPARATE_AUTHORIZATION",
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
