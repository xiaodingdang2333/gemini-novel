from __future__ import annotations
import json
import sys
from pathlib import Path
from workflow_common import canonical_sha256, compute_metrics, read_json, sha256_file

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


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    version = read_json(root / "VERSION.json")
    if version.get("canonical_workflow_version") != "3.0.0":
        fail("WORKFLOW_VERSION_MISMATCH", version.get("canonical_workflow_version"))
    current = read_json(root / "CURRENT.json")
    project_id = current["system"]["active_project_id"]
    state = read_json(root / current["novels"][project_id]["project_state_ref"])
    project = root / state["project_path"]
    index = read_json(project / "工程元数据/EVIDENCE_INDEX.json")
    index_entries = {entry["chapter"]: entry for entry in index["chapters"]}

    leftovers = []
    for pattern in OLD_PATTERNS:
        leftovers.extend(path.relative_to(root).as_posix() for path in (project / "audits").glob(pattern))
    if leftovers:
        fail("REDUNDANT_LEGACY_AUDITS_REMAIN", sorted(leftovers))

    for number in range(1, int(state["formal_until"]) + 1):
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
        if authorization.get("authorized_contract_sha256") != actual_contract_sha or not authorization.get("write_authorized"):
            fail("AUTHORIZATION_CONTRACT_MISMATCH", chapter)

        metrics = compute_metrics(prose)
        if bundle.get("numeric", {}).get("metrics") != metrics:
            fail("BUNDLE_METRICS_MISMATCH", chapter)
        length = bundle.get("numeric", {}).get("length_contract", {})
        if not (int(length["min"]) <= metrics["body_chars_non_whitespace"] <= int(length["max"])):
            fail("CHAPTER_LENGTH_BLOCKED", {"chapter": chapter, "metrics": metrics, "contract": length})
        if metrics["prompt_leak"] or metrics["duplicated_long_paragraphs"]:
            fail("P0_PROSE_BLOCKED", {"chapter": chapter, "metrics": metrics})
        for gate in ("semantic", "creative_craft", "source_contamination"):
            if bundle.get(gate, {}).get("result") != "PASS":
                fail("BUNDLE_GATE_BLOCKED", {"chapter": chapter, "gate": gate})
        if bundle.get("final_decision", {}).get("result") != "PASS":
            fail("BUNDLE_FINAL_BLOCKED", chapter)
        if ledger.get("status") != "COMMITTED":
            fail("LEDGER_NOT_COMMITTED", chapter)
        if transaction.get("status") != "COMMITTED":
            fail("TRANSACTION_NOT_COMMITTED", chapter)
        if transaction.get("authorization_ref") != f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json":
            fail("TRANSACTION_AUTH_REF_MISMATCH", chapter)
        if transaction.get("evidence_bundle_ref") != f"evidence/{chapter}/CHAPTER_EVIDENCE_BUNDLE.json":
            fail("TRANSACTION_BUNDLE_REF_MISMATCH", chapter)
        if transaction.get("formal_utf8_sha256") != sha256_file(prose):
            fail("TRANSACTION_PROSE_SHA_MISMATCH", chapter)
        entry = index_entries.get(chapter)
        if not entry or entry.get("bundle_sha256") != sha256_file(bundle_path):
            fail("EVIDENCE_INDEX_MISMATCH", chapter)

    index_path = project / "工程元数据/EVIDENCE_INDEX.json"
    continuity = read_json(project / "工程元数据/CONTINUITY_STATE.json")
    inputs = continuity.get("continuity_inputs") or {}
    if inputs.get("evidence_index_sha256") != sha256_file(index_path):
        fail("CONTINUITY_EVIDENCE_INDEX_SHA_MISMATCH")
    blob_set = [{"chapter": e["chapter"], "formal_utf8_sha256": e["formal_utf8_sha256"], "bundle_sha256": e["bundle_sha256"]} for e in index["chapters"]]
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
        "workflow_version": "3.0.0",
        "checked_chapters": int(state["formal_until"]),
        "evidence_model": "ONE_BUNDLE_PER_CHAPTER",
        "contract_model": "IMMUTABLE_CONTRACT_PLUS_SEPARATE_AUTHORIZATION",
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
