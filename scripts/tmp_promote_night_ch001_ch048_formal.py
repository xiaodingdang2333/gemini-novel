#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ID = "night-registrar-001"
TITLE = "夜班户籍员：我给非人办身份证"
PROJECT_REL = Path("novels") / TITLE
PROJECT = ROOT / PROJECT_REL
PREFLIGHT_REL = PROJECT_REL / "audits/FORMAL_PROMOTION_PREFLIGHT_CH001_CH048_20260715.json"
QUALITY_REL = PROJECT_REL / "工程元数据/QUALITY_GATE_REGISTRY.json"
SOURCE_REGISTRY_REL = PROJECT_REL / "工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json"
PROFILE_REL = PROJECT_REL / "工程元数据/PUBLICATION_PROFILE.json"
PROJECT_META_REL = PROJECT_REL / "00_PROJECT.json"
ROUTER_REL = PROJECT_REL / "00_作品总控.md"
CURRENT_REL = Path("CURRENT.json")
REGISTRY_REL = Path("workflow/PROJECT_REGISTRY.json")
PROMOTION_REL = PROJECT_REL / "检查点/FORMAL_PROMOTION_CH001_CH048_20260715.json"
TRANSACTION_REL = PROJECT_REL / "提交事务/FORMAL_PROMOTION_CH001_CH048_20260715.json"
ROUTE_RECEIPT_REL = Path("workflow/route-checkpoints/NIGHT_REGISTRAR_FORMAL_PROMOTION_CH001_CH048_20260715.json")
RETRO_CONTRACT_REL = PROJECT_REL / "章节合同/CONTRACT_CH001_CH010_SOURCE_SAFE_RETROACTIVE_FORMALIZATION_20260715.md"

UPLOAD_STATUS = "BLOCKED_PENDING_HOLISTIC_READY_AND_SERVER_REVALIDATION"
NEXT_ACTION = "RUN_HOLISTIC_READY_CH001_CH048"
PROMOTION_REF = str(PROMOTION_REL).replace("\\", "/")
TRANSACTION_REF = str(TRANSACTION_REL).replace("\\", "/")

RANGES = [
    (1, 10, RETRO_CONTRACT_REL),
    (11, 20, PROJECT_REL / "章节合同/CONTRACT_CH011_CH020_SOURCE_SAFE.md"),
    (21, 30, PROJECT_REL / "章节合同/CONTRACT_CH021_CH030_SOURCE_SAFE.md"),
    (31, 40, PROJECT_REL / "章节合同/CONTRACT_CH031_CH040_SOURCE_SAFE.md"),
    (41, 48, PROJECT_REL / "章节合同/CONTRACT_CH041_CH048_SOURCE_SAFE.md"),
]


def load_json(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def write_json(rel, obj):
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def git_blob(rel):
    return subprocess.check_output(
        ["git", "hash-object", str(rel).replace("\\", "/")], cwd=ROOT, text=True
    ).strip()


def contract_for(chapter_num):
    for start, end, rel in RANGES:
        if start <= chapter_num <= end:
            return rel
    raise RuntimeError(f"no contract mapping for CH{chapter_num:03d}")


def update_project_entry(entry):
    entry["status"] = "CANONICAL_FORMAL_CH001_CH048_HOLISTIC_READY_REQUIRED"
    entry["canonical_formal_until"] = 48
    entry["formal_until"] = 48
    entry["publication_upload_status"] = UPLOAD_STATUS
    entry["next_action"] = NEXT_ACTION
    entry["formal_promotion_ref"] = PROMOTION_REF
    entry["formal_promotion_transaction_ref"] = TRANSACTION_REF
    entry["formal_promotion_result"] = "PASS"
    entry["formal_quality_state"] = "PASS_NOT_READY"
    entry["holistic_ready_status"] = "PENDING"
    entry["server_revalidation_status"] = "PENDING"
    entry["latest_checkpoint_ref"] = PROMOTION_REF


def update_registry_project(registry):
    found = False
    if isinstance(registry, dict):
        if PROJECT_ID in registry and isinstance(registry[PROJECT_ID], dict):
            update_project_entry(registry[PROJECT_ID])
            found = True
        for value in registry.values():
            if isinstance(value, list):
                for entry in value:
                    if isinstance(entry, dict) and entry.get("project_id") == PROJECT_ID:
                        update_project_entry(entry)
                        found = True
    elif isinstance(registry, list):
        for entry in registry:
            if isinstance(entry, dict) and entry.get("project_id") == PROJECT_ID:
                update_project_entry(entry)
                found = True
    if not found:
        raise RuntimeError("project registry entry not found")


def ensure_retro_contract():
    path = ROOT / RETRO_CONTRACT_REL
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "# CH001—CH010 来源安全重写合同追认\n\n"
        f"当前签约书名：《{TITLE}》\n\n"
        "性质：对2026-07-14已经完成并通过精确Blob审计的CH001—CH010来源安全重写进行机器绑定追认；"
        "不改变正文，不补造写作前授权，不覆盖历史审计。\n\n"
        "依据：\n\n"
        "- `工程元数据/FULL_SOURCE_SAFE_REWRITE_CH001_CH048_20260714.json`\n"
        "- `audits/SOURCE_CONTAMINATION_CH001_CH010_CANDIDATE_20260714.json`\n"
        "- `audits/P0_NUMERIC_MANIFEST_CH001_CH010_SOURCE_SAFE_R1_20260714.json`\n"
        "- `audits/CREATIVE_CRAFT_CH001_CH010_SOURCE_SAFE_R1_20260714.json`\n"
        "- `audits/CHAPTER_STRONG_QA_CH001_CH010_SOURCE_SAFE_R1_20260714.json`\n"
        "- `检查点/LOCAL_10_CHAPTER_AUDIT_CH001_CH010_SOURCE_SAFE_R1_20260714.json`\n\n"
        "## 承重边界\n\n"
        "1. 主线为活人被城市记录判死后的当前事实保全与2019白页事故追责。\n"
        "2. 林照夜不恢复身份、不发放身份证或城市权限。\n"
        "3. 林照夜与祁妄是核验员与事故关键证人的可终止协作。\n"
        "4. 禁止非人分类受理、轮流办事、担保同住和系统配对机制。\n"
        "5. 本追认只用于把已经通过的精确正文Blob登记为正式正文，READY仍须另行运行Holistic门禁。\n",
        encoding="utf-8",
    )


def main():
    if not PROJECT.exists():
        raise SystemExit("project missing")

    current = load_json(CURRENT_REL)
    current_entry = current["novels"][PROJECT_ID]
    if current_entry.get("canonical_formal_until") != 0:
        raise SystemExit("canonical formal range is not at expected pre-promotion state 0")
    if current_entry.get("candidate_rewrite_until") != 48:
        raise SystemExit("candidate rewrite range mismatch")
    if current_entry.get("platform_synopsis_verification_result") != "PASS":
        raise SystemExit("platform synopsis gate not pass")
    if current_entry.get("fanqie_book_id") != "7660929090555235353":
        raise SystemExit("Fanqie identity binding mismatch")

    preflight = load_json(PREFLIGHT_REL)
    if preflight.get("preflight_result") != "PASS_READY_TO_REBUILD_MACHINE_AUTHORITY":
        raise SystemExit("formal promotion preflight not pass")
    if preflight.get("chapter_count_resolved") != 48 or preflight.get("blocking_codes"):
        raise SystemExit("formal promotion preflight has unresolved scope or blockers")
    if not preflight.get("full_book_source_audit_pass"):
        raise SystemExit("full-book source audit not pass")

    entries = preflight.get("entries", [])
    if len(entries) != 48:
        raise SystemExit("preflight does not contain 48 entries")

    ensure_retro_contract()
    for _, _, contract_rel in RANGES:
        if not (ROOT / contract_rel).exists():
            raise SystemExit(f"missing contract: {contract_rel}")

    ruleset_id = current["system"]["effective_ruleset_id"]
    ruleset_sha = current["system"]["effective_ruleset_manifest_blob_sha"]

    p0_cache = {}
    chapter_records = {}
    exact_blob_entries = []
    blob_lines = []

    for index, item in enumerate(entries, start=1):
        chapter = item["chapter"]
        expected_chapter = f"CH{index:03d}"
        if chapter != expected_chapter:
            raise SystemExit(f"chapter ordering mismatch: {chapter} != {expected_chapter}")
        if not all(item.get("blob_checks", {}).values()):
            raise SystemExit(f"preflight blob closure incomplete for {chapter}")

        formal_rel = PROJECT_REL / item["current_formal_path"]
        current_blob = git_blob(formal_rel)
        if current_blob != item["current_blob_sha"] or current_blob != item["expected_blob_sha"]:
            raise SystemExit(f"current blob mismatch for {chapter}")

        refs = item["artifact_refs"]
        for ref in refs.values():
            if not (PROJECT / ref).exists():
                raise SystemExit(f"missing evidence for {chapter}: {ref}")

        p0_ref = refs["p0"]
        if p0_ref not in p0_cache:
            p0_cache[p0_ref] = load_json(PROJECT_REL / p0_ref)
        p0 = p0_cache[p0_ref]
        p0_rows = {row["chapter"]: row for row in p0.get("chapters", [])}
        metric = p0_rows.get(chapter)
        if not metric or metric.get("blob_sha") != current_blob or metric.get("result") != "PASS":
            raise SystemExit(f"P0 metric mismatch for {chapter}")

        chapter_num = int(chapter[2:])
        contract_rel = contract_for(chapter_num)
        contract_project_ref = str(contract_rel.relative_to(PROJECT_REL)).replace("\\", "/")
        contract_blob = git_blob(contract_rel)

        record = {
            "chapter": chapter,
            "current_formal_path": item["current_formal_path"],
            "current_blob_sha": current_blob,
            "contract_ref": contract_project_ref,
            "contract_schema_version": "SOURCE_SAFE_RANGE_CONTRACT_MARKDOWN_V1",
            "contract_blob_sha": contract_blob,
            "effective_ruleset_id": ruleset_id,
            "effective_ruleset_manifest_sha": ruleset_sha,
            "quality_state": "PASS_NOT_READY",
            "blocking_codes": ["HOLISTIC_READY_PENDING"],
            "length_gate": {
                "manifest_ref": p0_ref,
                "result": "PASS",
                "blob_sha": current_blob,
                "count_method": "BODY_NON_WHITESPACE_CHARS",
                "body_non_whitespace_chars": metric.get("total_body_chars"),
            },
            "p0_numeric_gate": {
                "manifest_ref": p0_ref,
                "result": "PASS",
                "blob_sha": current_blob,
                "absolute_failures": metric.get("absolute_failures", []),
                "mandatory_body_review": "PASS",
            },
            "p0_semantic_gate": {
                "review_ref": refs["strong_qa"],
                "result": "PASS",
                "blob_sha": current_blob,
                "serial_dialogue_status": "PASS",
                "narrative_carrier_status": "PASS",
                "evidence_source": "RANGE_STRONG_QA_SEMANTIC_CHECKS",
            },
            "surface_gate": {
                "manifest_ref": refs["strong_qa"],
                "result": "PASS",
                "blob_sha": current_blob,
                "failure_codes": [],
                "evidence_source": "RANGE_STRONG_QA_SURFACE_CHECK",
            },
            "strong_qa": {
                "qa_ref": refs["strong_qa"],
                "result": "PASS",
                "blob_sha": current_blob,
                "failure_codes": [],
                "evidence_complete": True,
            },
            "creative_craft_gate": {
                "review_ref": refs["creative"],
                "result": "PASS",
                "blob_sha": current_blob,
            },
            "source_contamination_range_review": {
                "review_ref": refs["source"],
                "result": "PASS",
                "blob_sha": current_blob,
                "full_book_review_ref": preflight["full_book_source_audit_ref"],
            },
            "local_window_audit": {
                "audit_ref": refs["local_window"],
                "result": "PASS",
                "blob_sha": current_blob,
                "window": item["range"],
            },
            "holistic_ready": {
                "result": "PENDING",
                "receipt_ref": None,
            },
        }
        chapter_records[chapter] = record
        exact_blob_entries.append({
            "chapter": chapter,
            "formal_path": item["current_formal_path"],
            "blob_sha": current_blob,
            "quality_state": "PASS_NOT_READY",
        })
        blob_lines.append(f"{chapter}:{current_blob}")

    blob_set_id = hashlib.sha256("\n".join(blob_lines).encode("utf-8")).hexdigest()

    quality_registry = {
        "schema_version": "2.0",
        "registry_id": "night-registrar-001-QUALITY-GATE-REGISTRY",
        "project": TITLE,
        "status": "CANONICAL_FORMAL_CH001_CH048_PASS_NOT_READY_HOLISTIC_PENDING",
        "effective_ruleset_id": ruleset_id,
        "effective_ruleset_manifest_sha": ruleset_sha,
        "canonical_formal_until": 48,
        "formal_blob_set_id": blob_set_id,
        "formal_promotion_ref": PROMOTION_REF,
        "formal_promotion_result": "PASS",
        "production_ready": False,
        "ready_for_draft_upload": False,
        "chapters": chapter_records,
        "exact_blob_entries": exact_blob_entries,
        "chapter_count": 48,
        "blocking_codes": ["HOLISTIC_READY_PENDING", "SERVER_EXACT_BLOB_REVALIDATION_PENDING"],
        "truthfulness_note": "CH001-CH048 are canonical formal blobs with exact-blob range evidence. PASS_NOT_READY is intentional; no Holistic READY or upload permission is granted by formal promotion.",
        "updated_at": "2026-07-15",
    }
    write_json(QUALITY_REL, quality_registry)

    promotion = {
        "schema_version": "1.0",
        "checkpoint_id": "FORMAL_PROMOTION_CH001_CH048_20260715",
        "project_id": PROJECT_ID,
        "title": TITLE,
        "scope": {"from": "CH001", "to": "CH048"},
        "chapter_count": 48,
        "preflight_ref": str(PREFLIGHT_REL.relative_to(PROJECT_REL)).replace("\\", "/"),
        "preflight_result": "PASS_READY_TO_REBUILD_MACHINE_AUTHORITY",
        "formal_blob_set_id": blob_set_id,
        "canonical_formal_until_before": 0,
        "canonical_formal_until_after": 48,
        "quality_state_after": "PASS_NOT_READY",
        "body_files_changed": False,
        "quality_registry_ref": "工程元数据/QUALITY_GATE_REGISTRY.json",
        "full_book_source_audit_ref": preflight["full_book_source_audit_ref"],
        "full_book_source_audit_result": "PASS",
        "publication_metadata_gate": "PASS",
        "title_residual_risk": "HIGH_HUMAN_ACCEPTED",
        "holistic_ready_granted": False,
        "upload_allowed": False,
        "remaining_blockers": ["HOLISTIC_READY", "SERVER_EXACT_BLOB_REVALIDATION"],
        "next_action": NEXT_ACTION,
        "result": "PASS",
        "created_at": "2026-07-15",
    }
    write_json(PROMOTION_REL, promotion)

    transaction = {
        "schema_version": "1.0",
        "transaction_id": "FORMAL_PROMOTION_CH001_CH048_20260715",
        "project_id": PROJECT_ID,
        "operation": "PROMOTE_VALIDATED_CANDIDATE_BLOBS_TO_CANONICAL_FORMAL_RANGE",
        "scope": "CH001-CH048",
        "formal_blob_set_id": blob_set_id,
        "body_mutation": "NONE",
        "quality_registry_rebuilt": True,
        "canonical_formal_until": 48,
        "quality_state": "PASS_NOT_READY",
        "promotion_ref": PROMOTION_REF,
        "result": "COMMITTED",
        "created_at": "2026-07-15",
    }
    write_json(TRANSACTION_REL, transaction)

    update_project_entry(current_entry)
    current_entry["formal_blob_set_id"] = blob_set_id
    current_entry["quality_gate_registry_ref"] = str(QUALITY_REL).replace("\\", "/")
    write_json(CURRENT_REL, current)

    registry = load_json(REGISTRY_REL)
    update_registry_project(registry)
    write_json(REGISTRY_REL, registry)

    project_meta = load_json(PROJECT_META_REL)
    project_meta["project_status"] = "CANONICAL_FORMAL_CH001_CH048_HOLISTIC_READY_REQUIRED"
    project_meta["canonical_formal_until"] = 48
    project_meta["formal_until"] = 48
    project_meta["upload_status"] = UPLOAD_STATUS
    project_meta["publication_upload_status"] = UPLOAD_STATUS
    project_meta["next_action"] = NEXT_ACTION
    project_meta["formal_promotion_ref"] = PROMOTION_REF
    project_meta["formal_promotion_transaction_ref"] = TRANSACTION_REF
    project_meta["formal_promotion_result"] = "PASS"
    project_meta["formal_blob_set_id"] = blob_set_id
    project_meta["quality_state"] = "PASS_NOT_READY"
    project_meta["ready_receipt_ref"] = None
    write_json(PROJECT_META_REL, project_meta)

    profile = load_json(PROFILE_REL)
    profile["status"] = "FORMAL_CH001_CH048_PROMOTED_HOLISTIC_READY_REQUIRED"
    profile["canonical_formal_until"] = 48
    profile["formal_blob_set_id"] = blob_set_id
    profile["formal_promotion_ref"] = PROMOTION_REF
    profile["formal_promotion_result"] = "PASS"
    profile["upload_status"] = UPLOAD_STATUS
    profile["publication_upload_status"] = UPLOAD_STATUS
    profile["next_action"] = NEXT_ACTION
    write_json(PROFILE_REL, profile)

    source_registry = load_json(SOURCE_REGISTRY_REL)
    source_registry["registry_status"] = "FORMAL_CH001_CH048_EXACT_BLOB_PASS_TITLE_HIGH_RISK_HUMAN_ACCEPTED"
    source_registry["canonical_formal_until"] = 48
    source_registry["formal_blob_set_id"] = blob_set_id
    source_registry["formal_promotion_ref"] = PROMOTION_REF
    source_registry["publication_status"] = UPLOAD_STATUS
    source_registry["ch049_source_gate"] = "UNBLOCKED_FOR_CONTRACT_AND_PREWRITE_WITH_SIGNED_TITLE_WATCHLIST"
    write_json(SOURCE_REGISTRY_REL, source_registry)

    router_path = ROOT / ROUTER_REL
    router = router_path.read_text(encoding="utf-8")
    router = re.sub(r"(?m)^canonical_formal_until：\d+", "canonical_formal_until：48", router)
    router = re.sub(r"(?m)^publication_upload_status：.*$", f"publication_upload_status：{UPLOAD_STATUS}", router)
    router = re.sub(r"(?m)^next_action：.*$", f"next_action：{NEXT_ACTION}", router)
    marker = "## CH001—CH048 正式晋级（2026-07-15）"
    if marker not in router:
        router += (
            "\n\n" + marker + "\n\n"
            "- 正式晋级预检：PASS；48章当前正文与来源、P0、Creative Craft、Strong QA及窗口审计的精确Blob全部闭环。\n"
            "- `canonical_formal_until`：0 → 48。\n"
            "- 质量状态：`PASS_NOT_READY`；本次晋级不授予Holistic READY，不允许上传。\n"
            f"- 正式Blob集合ID：`{blob_set_id}`。\n"
            "- 剩余门禁：Holistic READY、服务器exact-blob复验。\n"
            "- 晋级回执：`检查点/FORMAL_PROMOTION_CH001_CH048_20260715.json`。\n"
        )
    router_path.write_text(router, encoding="utf-8")

    route_receipt = {
        "schema_version": "1.0",
        "checkpoint_id": "NIGHT_REGISTRAR_FORMAL_PROMOTION_CH001_CH048_20260715",
        "project_id": PROJECT_ID,
        "title": TITLE,
        "canonical_formal_until": 48,
        "formal_blob_set_id": blob_set_id,
        "quality_registry_rebuilt": True,
        "chapter_exact_blob_entries": 48,
        "quality_state": "PASS_NOT_READY",
        "holistic_ready": "PENDING",
        "server_revalidation": "PENDING",
        "publication_upload_status": UPLOAD_STATUS,
        "promotion_ref": PROMOTION_REF,
        "transaction_ref": TRANSACTION_REF,
        "next_action": NEXT_ACTION,
        "result": "PASS_WITH_NEXT_GATE",
        "created_at": "2026-07-15",
    }
    write_json(ROUTE_RECEIPT_REL, route_receipt)

    # Remove one-time machinery.
    for rel in [
        Path("scripts/tmp_promote_night_ch001_ch048_formal.py"),
        Path(".github/workflows/tmp_promote_night_ch001_ch048_formal.yml"),
        Path("web-workflow-triggers/night-formal-promotion-ch001-ch048.json"),
    ]:
        path = ROOT / rel
        if path.exists():
            path.unlink()

    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], cwd=ROOT, check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], cwd=ROOT, check=True)
    subprocess.run(["git", "add", "-A"], cwd=ROOT, check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode == 0:
        print("No changes")
        return
    subprocess.run(["git", "commit", "-m", "quality: promote night CH001-CH048 to canonical formal"], cwd=ROOT, check=True)
    subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
