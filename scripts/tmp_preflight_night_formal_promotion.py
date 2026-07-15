#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
REPORT_REL = Path("novels/夜班户籍员：我给非人办身份证/audits/FORMAL_PROMOTION_PREFLIGHT_CH001_CH048_20260715.json")


def load(rel):
    return json.loads((PROJECT / rel).read_text(encoding="utf-8"))


def git_blob(path):
    return subprocess.check_output(["git", "hash-object", str(path)], cwd=ROOT, text=True).strip()


def result_pass(obj):
    keys = ["result", "qa_result", "p0_manifest_result", "window_result", "review_result", "full_book_review_result"]
    vals = [obj.get(k) for k in keys if k in obj]
    return bool(vals) and all(v in ("PASS", "SOURCE_SAFE_QUALITY_PASS", "COMPLETE_FULL_BOOK_EXACT_BLOB_PASS") for v in vals)


def blob_map(obj):
    rows = obj.get("chapter_blob_set") or obj.get("current_blob_set") or obj.get("chapter_blobs") or []
    if isinstance(rows, dict):
        return rows
    return {r["chapter"]: r["blob_sha"] for r in rows if isinstance(r, dict) and r.get("chapter") and r.get("blob_sha")}


def main():
    import sys
    sys.path.insert(0, str(ROOT / "scripts/novel_quality_runtime"))
    import common

    layout = common.load_project_layout(PROJECT)
    reg = load("工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json")
    ranges = reg.get("range_reviews", [])
    expected_ranges = [(1,10),(11,20),(21,30),(31,40),(41,48)]
    blockers = []
    entries = []

    by_range = {(r.get("from_chapter"), r.get("to_chapter")): r for r in ranges}
    for fr, to in expected_ranges:
        r = by_range.get((fr,to))
        if not r:
            blockers.append(f"MISSING_RANGE_REGISTRY_CH{fr:03d}_CH{to:03d}")
            continue
        refs = {
            "source": r.get("review_ref"),
            "p0": r.get("p0_ref"),
            "creative": r.get("creative_craft_ref"),
            "strong_qa": r.get("strong_qa_ref"),
            "local_window": r.get("local_window_ref")
        }
        artifacts = {}
        maps = {}
        for name, ref in refs.items():
            if not ref or not (PROJECT / ref).exists():
                blockers.append(f"MISSING_{name.upper()}_REF_CH{fr:03d}_CH{to:03d}")
                continue
            try:
                obj = load(ref)
            except Exception as exc:
                blockers.append(f"UNREADABLE_{name.upper()}_CH{fr:03d}_CH{to:03d}:{exc}")
                continue
            artifacts[name] = {"ref": ref, "pass": result_pass(obj)}
            if not artifacts[name]["pass"]:
                blockers.append(f"NON_PASS_{name.upper()}_CH{fr:03d}_CH{to:03d}")
            maps[name] = blob_map(obj)

        registry_map = {x["chapter"]: x["blob_sha"] for x in r.get("chapter_blob_set", [])}
        for n in range(fr, to + 1):
            ch = f"CH{n:03d}"
            try:
                path = common.resolve_chapter_file(PROJECT, layout, n)
            except Exception as exc:
                blockers.append(f"CHAPTER_PATH_UNRESOLVED_{ch}:{exc}")
                continue
            current_blob = git_blob(path)
            expected = registry_map.get(ch)
            checks = {"range_registry": expected == current_blob}
            if expected is None:
                blockers.append(f"MISSING_REGISTRY_BLOB_{ch}")
            elif expected != current_blob:
                blockers.append(f"CURRENT_BLOB_MISMATCH_{ch}")
            for name, bm in maps.items():
                if bm:
                    checks[name] = bm.get(ch) == current_blob
                    if bm.get(ch) != current_blob:
                        blockers.append(f"{name.upper()}_BLOB_MISMATCH_{ch}")
            entries.append({
                "chapter": ch,
                "current_formal_path": str(path.relative_to(PROJECT)).replace("\\", "/"),
                "current_blob_sha": current_blob,
                "expected_blob_sha": expected,
                "blob_checks": checks,
                "range": f"CH{fr:03d}-CH{to:03d}",
                "artifact_refs": refs
            })

    full_ref = reg.get("full_book_review_ref")
    full_pass = False
    if full_ref and (PROJECT / full_ref).exists():
        full_obj = load(full_ref)
        full_pass = result_pass(full_obj)
    if not full_pass:
        blockers.append("FULL_BOOK_EXACT_BLOB_SOURCE_AUDIT_NOT_PASS")

    report = {
        "schema_version": "1.0",
        "preflight_id": "FORMAL_PROMOTION_PREFLIGHT_CH001_CH048_20260715",
        "project_id": "night-registrar-001",
        "title": "夜班户籍员：我给非人办身份证",
        "scope": {"from": "CH001", "to": "CH048"},
        "chapter_count_expected": 48,
        "chapter_count_resolved": len(entries),
        "source_registry_status": reg.get("registry_status"),
        "full_book_source_audit_ref": full_ref,
        "full_book_source_audit_pass": full_pass,
        "entries": entries,
        "blocking_codes": sorted(set(blockers)),
        "preflight_result": "PASS_READY_TO_REBUILD_MACHINE_AUTHORITY" if not blockers and len(entries) == 48 else "BLOCKED_REMEDIATION_REQUIRED",
        "formal_state_changed": False,
        "canonical_formal_until_after_preflight": 0,
        "created_at": "2026-07-15"
    }
    out = ROOT / REPORT_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for rel in [
        Path("scripts/tmp_preflight_night_formal_promotion.py"),
        Path(".github/workflows/tmp_preflight_night_formal_promotion.yml"),
        Path("web-workflow-triggers/night-formal-promotion-preflight.json")
    ]:
        p = ROOT / rel
        if p.exists(): p.unlink()

    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], cwd=ROOT, check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], cwd=ROOT, check=True)
    subprocess.run(["git", "add", "-A"], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", "quality: run night formal promotion preflight"], cwd=ROOT, check=True)
    subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
