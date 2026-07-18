from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_sha(data: Any) -> str:
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def main() -> None:
    root = Path(".").resolve()
    current = read_json(root / "CURRENT.json")
    project_id = current["system"]["active_project_id"]
    state_ref = current["novels"][project_id]["project_state_ref"]
    state = read_json(root / state_ref)
    project = root / state["project_path"]
    formal_until = int(state["formal_until"])

    index_path = project / "工程元数据/EVIDENCE_INDEX.json"
    old_index = read_json(index_path)
    chapters = []
    for number in range(1, formal_until + 1):
        chapter = f"CH{number:03d}"
        prose = sorted((project / "正文").glob(f"{chapter}_*.md"))
        if len(prose) != 1:
            raise SystemExit(f"{chapter}: formal prose count={len(prose)}")
        bundle_path = project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
        bundle = read_json(bundle_path)
        chapters.append({
            "chapter": chapter,
            "formal_path": prose[0].relative_to(project).as_posix(),
            "formal_utf8_sha256": sha256_file(prose[0]),
            "contract_ref": f"章节合同/{chapter}_CONTRACT.json",
            "authorization_ref": f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json",
            "bundle_ref": f"evidence/{chapter}/CHAPTER_EVIDENCE_BUNDLE.json",
            "bundle_sha256": sha256_file(bundle_path),
            "result": bundle["final_decision"]["result"],
        })

    blob_set = [{"chapter": e["chapter"], "formal_utf8_sha256": e["formal_utf8_sha256"], "bundle_sha256": e["bundle_sha256"]} for e in chapters]
    index = {
        "schema_version": old_index.get("schema_version", "1.0"),
        "index_model": "ONE_BUNDLE_PER_CHAPTER",
        "project_id": project_id,
        "formal_until": formal_until,
        "chapters": chapters,
        "latest_bundle_ref": chapters[-1]["bundle_ref"],
        "status": "READY",
        "ruleset_id": state["ruleset_id"],
        "current_blob_set_sha256": canonical_sha(blob_set),
        "latest_content_review_ref": old_index.get("latest_content_review_ref"),
        "latest_source_review_ref": old_index.get("latest_source_review_ref"),
    }
    write_json(index_path, index)

    continuity_path = project / "工程元数据/CONTINUITY_STATE.json"
    continuity = read_json(continuity_path)
    content_ref = continuity.get("last_full_range_review_ref") or index.get("latest_content_review_ref")
    source_ref = index.get("latest_source_review_ref")
    if formal_until > 35:
        content_ref = index["latest_content_review_ref"]
        source_ref = index["latest_source_review_ref"]
    latest = f"CH{formal_until:03d}"
    inputs = dict(continuity.get("continuity_inputs", {}))
    inputs.update({
        "latest_transaction_sha256": sha256_file(project / f"提交事务/COMMIT_{latest}_R1.json"),
        "latest_ledger_sha256": sha256_file(project / f"章节事实账本/{latest}.json"),
        "hot_state_sha256": sha256_file(project / state["hot_state_ref"]),
        "foreshadow_sha256": sha256_file(project / "04_伏笔与谜题库.md"),
        "knowledge_sha256": sha256_file(project / "06_人物认知权限.md"),
        "volume_plan_sha256": sha256_file(project / "L1_卷层/VOL02_活人比数字重要.md") if formal_until > 35 else inputs.get("volume_plan_sha256"),
        "evidence_index_sha256": sha256_file(index_path),
        "formal_blob_set_sha256": canonical_sha(blob_set),
    })
    if content_ref:
        inputs["content_review_sha256"] = sha256_file(project / content_ref)
    if source_ref:
        inputs["source_review_sha256"] = sha256_file(project / source_ref)
    timing_ref = "工程元数据/CH036_CH063_PRODUCTION_TIMING_20260718.json"
    if (project / timing_ref).is_file() and read_json(project / timing_ref).get("status") == "COMPLETED":
        inputs["production_timing_sha256"] = sha256_file(project / timing_ref)
    continuity.update({
        "formal_until": formal_until,
        "continuity_inputs": inputs,
        "ready_root": canonical_sha(inputs),
        "ruleset_id": state["ruleset_id"],
        "status": "CURRENT",
        "last_full_range_review_ref": content_ref,
    })
    write_json(continuity_path, continuity)
    print(json.dumps({"result": "PASS", "formal_until": formal_until, "indexed": len(chapters)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
