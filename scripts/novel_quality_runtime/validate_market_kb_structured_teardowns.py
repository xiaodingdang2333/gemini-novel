from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOOKS = ROOT / "market-kb" / "books"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def main() -> int:
    teardown_paths = sorted(BOOKS.rglob("BOOK_TEARDOWN.json")) if BOOKS.is_dir() else []
    seen_ids: dict[str, str] = {}
    checked = []
    for path in teardown_paths:
        rel = path.relative_to(ROOT).as_posix()
        data = read_json(path)
        if data.get("schema_version") != "1.0":
            fail("BOOK_TEARDOWN_SCHEMA_VERSION_INVALID", rel)
        required = [
            "sample_id","title","author","source","source_quality_map_ref","teardown_scope","opening",
            "story_engine","stage_and_volume_loops","character_relationship_engines","resource_or_progression_loop",
            "escalation_ladder","information_release","lifecycle","success_patterns","failure_risks",
            "knowledge_atoms","anti_copy_boundary","status",
        ]
        missing = [key for key in required if not data.get(key)]
        if missing:
            fail("BOOK_TEARDOWN_REQUIRED_FIELD_MISSING", {"ref": rel, "fields": missing})
        quality_ref = str(data["source_quality_map_ref"])
        quality_path = ROOT / quality_ref
        if not quality_path.is_file():
            fail("SOURCE_QUALITY_MAP_MISSING", {"teardown": rel, "quality_ref": quality_ref})
        quality = read_json(quality_path)
        if quality.get("sample_id") != data.get("sample_id"):
            fail("SOURCE_QUALITY_SAMPLE_ID_MISMATCH", rel)
        source = data.get("source") or {}
        if quality.get("content_sha256") != source.get("content_sha256"):
            fail("SOURCE_QUALITY_HASH_MISMATCH", rel)
        if quality.get("source_ref") != source.get("source_ref"):
            fail("SOURCE_QUALITY_SOURCE_REF_MISMATCH", rel)
        scope = data.get("teardown_scope")
        overall = quality.get("overall_status")
        if scope == "FULL_TEXT_VERIFIED" and overall != "CLEAN_FULL_TEXT":
            fail("FULL_TEXT_VERIFIED_WITHOUT_CLEAN_SOURCE", rel)
        if scope == "PARTIAL_VERIFIED_WINDOWS" and overall not in {"PARTIAL_USABLE", "CLEAN_FULL_TEXT"}:
            fail("PARTIAL_TEARDOWN_SOURCE_NOT_USABLE", rel)
        if quality.get("usable_for_teardown") is not True:
            fail("TEARDOWN_SOURCE_MARKED_UNUSABLE", rel)
        opening = data.get("opening") or {}
        for key in ["ch001","ch001_ch003","ch001_ch010","ch001_ch030"]:
            if not str(opening.get(key) or "").strip():
                fail("BOOK_TEARDOWN_OPENING_WINDOW_MISSING", {"ref": rel, "window": key})
        atoms = data.get("knowledge_atoms") or []
        if len(atoms) < 3:
            fail("BOOK_TEARDOWN_TOO_FEW_KNOWLEDGE_ATOMS", rel)
        local_ids: set[str] = set()
        for atom in atoms:
            kid = str((atom or {}).get("knowledge_id") or "").strip()
            if not kid:
                fail("BOOK_TEARDOWN_KNOWLEDGE_ID_MISSING", rel)
            if kid in local_ids:
                fail("BOOK_TEARDOWN_DUPLICATE_LOCAL_KNOWLEDGE_ID", {"ref": rel, "knowledge_id": kid})
            local_ids.add(kid)
            if kid in seen_ids:
                fail("BOOK_TEARDOWN_DUPLICATE_GLOBAL_KNOWLEDGE_ID", {"knowledge_id": kid, "first": seen_ids[kid], "second": rel})
            seen_ids[kid] = rel
            for field in ["problem_solved","mechanism","observable_result","failure_mode","transfer_rule","anti_copy_boundary"]:
                if not str((atom or {}).get(field) or "").strip():
                    fail("BOOK_TEARDOWN_ATOM_FIELD_MISSING", {"ref": rel, "knowledge_id": kid, "field": field})
            if not (atom or {}).get("evidence_chapter_ranges"):
                fail("BOOK_TEARDOWN_ATOM_EVIDENCE_MISSING", {"ref": rel, "knowledge_id": kid})
        checked.append({"ref": rel, "sample_id": data["sample_id"], "scope": scope, "knowledge_atoms": len(atoms)})

    incremental_ref = ROOT / "market-kb/13_INCREMENTAL_SAMPLE_REGISTRY.json"
    if incremental_ref.is_file():
        registry = read_json(incremental_ref)
        for sample_id, row in (registry.get("samples") or {}).items():
            if not isinstance(row, dict):
                fail("INCREMENTAL_SAMPLE_REGISTRY_ROW_INVALID", sample_id)
            teardown_ref = row.get("teardown_ref")
            if teardown_ref and not (ROOT / str(teardown_ref)).is_file():
                fail("INCREMENTAL_SAMPLE_TEARDOWN_REF_MISSING", {"sample_id": sample_id, "ref": teardown_ref})

    print(json.dumps({
        "result": "PASS",
        "structured_teardown_count": len(checked),
        "unique_knowledge_atom_count": len(seen_ids),
        "teardowns": checked,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
