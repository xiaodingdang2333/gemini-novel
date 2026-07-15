#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ID = "night-registrar-001"
TITLE = "夜班户籍员：我给非人办身份证"
PROJECT_REL = Path("novels") / TITLE
PROJECT = ROOT / PROJECT_REL
DATE = "2026-07-15"
READY_ROOT_REF = str(PROJECT_REL / "检查点/HOLISTIC_READY_PROMOTION_CH001_CH048_20260715.json").replace("\\", "/")
QUALITY_ROOT_REF = str(PROJECT_REL / "工程元数据/QUALITY_GATE_REGISTRY.json").replace("\\", "/")
RESULT_REL = Path("server-integration/revalidation-results/NIGHT_REGISTRAR_CH001_CH048_EXACT_BLOB_REVALIDATION_20260715.json")
RECHECK_REL = Path("server-integration/revalidation-results/NIGHT_REGISTRAR_CH001_CH048_HOLISTIC_RECHECK_20260715.json")
ROUTE_CHECKPOINT_REL = Path("workflow/route-checkpoints/NIGHT_REGISTRAR_SERVER_EXACT_BLOB_REVALIDATION_20260715.json")
CURRENT_REL = Path("CURRENT.json")
PROJECT_REGISTRY_REL = Path("workflow/PROJECT_REGISTRY.json")
PROJECT_META_REL = PROJECT_REL / "00_PROJECT.json"
PUBLICATION_PROFILE_REL = PROJECT_REL / "工程元数据/PUBLICATION_PROFILE.json"
ROUTER_REL = PROJECT_REL / "00_作品总控.md"

sys.path.insert(0, str(ROOT / "scripts/novel_quality_runtime"))
import common  # type: ignore  # noqa: E402


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def blob(path: Path) -> str:
    return common.git_blob_sha(path, ROOT)


def update_entry(entry: dict[str, Any], blob_set_id: str, result_ref: str) -> None:
    entry.update({
        "status": "READY_CH001_CH048_AWAITING_EXPLICIT_DRAFT_UPLOAD_AUTHORIZATION",
        "canonical_formal_until": 48,
        "formal_until": 48,
        "next_action": "AWAIT_EXPLICIT_USER_COMMAND_TO_UPLOAD_CH001_CH048_TO_FANQIE_DRAFTS",
        "publication_upload_status": "BLOCKED_PENDING_EXPLICIT_DRAFT_UPLOAD_AUTHORIZATION",
        "formal_quality_state": "READY",
        "holistic_ready_status": "PASS",
        "server_revalidation_status": "PASS",
        "server_revalidation_ref": result_ref,
        "server_revalidated_blob_set_id": blob_set_id,
        "upload_authorization_status": "PENDING_EXPLICIT_USER_COMMAND",
        "auto_upload_to_drafts": False,
    })


def update_registry_project(payload: Any, blob_set_id: str, result_ref: str) -> bool:
    found = False
    if isinstance(payload, dict):
        if PROJECT_ID in payload and isinstance(payload[PROJECT_ID], dict):
            update_entry(payload[PROJECT_ID], blob_set_id, result_ref)
            found = True
        for value in payload.values():
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict) and item.get("project_id") == PROJECT_ID:
                        update_entry(item, blob_set_id, result_ref)
                        found = True
            elif isinstance(value, dict) and value.get("project_id") == PROJECT_ID:
                update_entry(value, blob_set_id, result_ref)
                found = True
    elif isinstance(payload, list):
        for item in payload:
            if isinstance(item, dict) and item.get("project_id") == PROJECT_ID:
                update_entry(item, blob_set_id, result_ref)
                found = True
    return found


def check(condition: bool, code: str, checks: list[dict[str, Any]], evidence: Any = None) -> None:
    checks.append({"code": code, "result": "PASS" if condition else "FAIL", "evidence": evidence})
    if not condition:
        raise SystemExit(f"server exact-blob revalidation failed: {code}: {evidence}")


def main() -> None:
    base_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)
    if dirty.strip():
        raise SystemExit("clean-runner checkout is dirty before revalidation")

    current = load_json(ROOT / CURRENT_REL)
    entry = current["novels"][PROJECT_ID]
    ready = load_json(ROOT / READY_ROOT_REF)
    quality_path = ROOT / QUALITY_ROOT_REF
    quality = load_json(quality_path)
    project_meta = load_json(ROOT / PROJECT_META_REL)
    publication = load_json(ROOT / PUBLICATION_PROFILE_REL)
    layout = common.load_project_layout(PROJECT)
    checks: list[dict[str, Any]] = []

    rows: list[dict[str, str]] = []
    for n in range(1, 49):
        ch = f"CH{n:03d}"
        formal = common.resolve_chapter_file(PROJECT, layout, n)
        sha = blob(formal)
        rows.append({"chapter": ch, "blob_sha": sha})
        q = quality.get("chapters", {}).get(ch)
        check(isinstance(q, dict), f"{ch}_QUALITY_ENTRY_PRESENT", checks)
        check(q.get("current_blob_sha") == sha, f"{ch}_QUALITY_BLOB_MATCH", checks, {"actual": sha, "registered": q.get("current_blob_sha")})
        check(q.get("quality_state") == "READY", f"{ch}_QUALITY_STATE_READY", checks, q.get("quality_state"))
        check(not q.get("blocking_codes"), f"{ch}_NO_BLOCKING_CODES", checks, q.get("blocking_codes"))
        holistic = q.get("holistic_ready") or {}
        check(holistic.get("result") == "PASS" and holistic.get("blob_sha") == sha, f"{ch}_HOLISTIC_BINDING_PASS", checks, holistic)

    blob_set_id = common.blob_set_id(rows)
    check(entry.get("canonical_formal_until") == 48, "CURRENT_FORMAL_UNTIL_48", checks, entry.get("canonical_formal_until"))
    check(entry.get("formal_blob_set_id") == blob_set_id, "CURRENT_FORMAL_BLOB_SET_MATCH", checks, {"actual": blob_set_id, "expected": entry.get("formal_blob_set_id")})
    check(entry.get("holistic_ready_status") == "PASS", "CURRENT_HOLISTIC_READY_PASS", checks, entry.get("holistic_ready_status"))
    check(ready.get("promotion_result") == "PASS", "READY_RECEIPT_PROMOTION_PASS", checks, ready.get("promotion_result"))
    check(ready.get("current_blob_set_id") == blob_set_id, "READY_RECEIPT_BLOB_SET_MATCH", checks, {"actual": blob_set_id, "receipt": ready.get("current_blob_set_id")})
    check(not ready.get("blocking_reasons"), "READY_RECEIPT_NO_BLOCKERS", checks, ready.get("blocking_reasons"))
    check((ready.get("creative_craft") or {}).get("result") == "PASS", "READY_CREATIVE_CRAFT_PASS", checks, ready.get("creative_craft"))
    check((ready.get("source_contamination") or {}).get("result") == "PASS", "READY_SOURCE_CONTAMINATION_PASS", checks, ready.get("source_contamination"))
    check(quality.get("production_ready") is True, "QUALITY_REGISTRY_PRODUCTION_READY", checks, quality.get("production_ready"))
    check(quality.get("formal_blob_set_id") == blob_set_id, "QUALITY_REGISTRY_BLOB_SET_MATCH", checks, quality.get("formal_blob_set_id"))

    check(project_meta.get("fanqie_account") == "account-b", "FANQIE_ACCOUNT_MATCH", checks, project_meta.get("fanqie_account"))
    check(project_meta.get("expected_author_name") == "桃枝醒醒", "AUTHOR_MATCH", checks, project_meta.get("expected_author_name"))
    check(project_meta.get("fanqie_book_id") == "7660929090555235353", "FANQIE_BOOK_ID_MATCH", checks, project_meta.get("fanqie_book_id"))
    check(project_meta.get("ai_use") == "yes", "AI_USE_DECLARED", checks, project_meta.get("ai_use"))
    check(project_meta.get("auto_upload_to_drafts") is False, "AUTO_UPLOAD_DISABLED", checks, project_meta.get("auto_upload_to_drafts"))
    check(project_meta.get("upload_status") == "not_ready", "TRANSPORT_NOT_ARMED", checks, project_meta.get("upload_status"))
    check(publication.get("platform_synopsis_latest_verification_result") == "PASS", "PLATFORM_SYNOPSIS_PASS", checks, publication.get("platform_synopsis_latest_verification_result"))
    check(publication.get("human_signed_title_risk_accepted") is True, "SIGNED_TITLE_RISK_ACCEPTED", checks, publication.get("human_signed_title_risk_accepted"))

    # Rerun the canonical validator from this independent clean checkout.
    command = [
        sys.executable,
        str(ROOT / "scripts/novel_quality_runtime/validate_ready_promotion_holistic.py"),
        "--project-dir", str(PROJECT_REL),
        "--from-chapter", "1",
        "--to-chapter", "48",
        "--output-json", str(RECHECK_REL),
    ]
    subprocess.run(command, cwd=ROOT, check=True)
    recheck = load_json(ROOT / RECHECK_REL)
    check(recheck.get("promotion_result") == "PASS", "CLEAN_RUNNER_CANONICAL_RECHECK_PASS", checks, recheck.get("promotion_result"))
    check(recheck.get("current_blob_set_id") == blob_set_id, "CLEAN_RUNNER_RECHECK_BLOB_SET_MATCH", checks, recheck.get("current_blob_set_id"))
    check(not recheck.get("blocking_reasons"), "CLEAN_RUNNER_RECHECK_NO_BLOCKERS", checks, recheck.get("blocking_reasons"))

    result_ref = str(RESULT_REL).replace("\\", "/")
    result = {
        "schema_version": "1.0",
        "revalidation_id": "NIGHT_REGISTRAR_CH001_CH048_EXACT_BLOB_REVALIDATION_20260715",
        "project_id": PROJECT_ID,
        "title": TITLE,
        "scope": {"from_chapter": 1, "to_chapter": 48},
        "executor_environment": "GITHUB_HOSTED_CLEAN_LINUX_RUNNER",
        "checkout_mode": "FRESH_MAIN_CHECKOUT_FETCH_DEPTH_0",
        "base_commit_sha": base_commit,
        "formal_blob_set_id": blob_set_id,
        "holistic_ready_ref": READY_ROOT_REF,
        "holistic_ready_blob_sha": blob(ROOT / READY_ROOT_REF),
        "quality_registry_ref": QUALITY_ROOT_REF,
        "quality_registry_blob_sha": blob(quality_path),
        "canonical_holistic_recheck_ref": str(RECHECK_REL).replace("\\", "/"),
        "identity": {
            "fanqie_account": "account-b",
            "expected_author_name": "桃枝醒醒",
            "fanqie_book_id": "7660929090555235353",
        },
        "checks": checks,
        "failed_checks": [],
        "result": "PASS",
        "fanqie_transport_called": False,
        "draft_upload_performed": False,
        "auto_upload_remains_disabled": True,
        "upload_worker_inline_revalidation_required_at_transport": True,
        "truthfulness_note": "This is an independent exact-blob revalidation in a fresh GitHub-hosted Linux runner. The Aliyun Fanqie upload worker was not invoked because the user did not authorize upload; that worker must repeat its inline scan/verify when transport is later authorized.",
        "created_at": DATE,
    }
    write_json(ROOT / RESULT_REL, result)

    quality = load_json(quality_path)
    quality.update({
        "status": "CANONICAL_FORMAL_CH001_CH048_READY_AWAITING_EXPLICIT_UPLOAD_AUTHORIZATION",
        "production_ready": True,
        "ready_for_draft_upload": False,
        "server_revalidation_status": "PASS",
        "server_revalidation_ref": result_ref,
        "server_revalidated_blob_set_id": blob_set_id,
        "blocking_codes": ["EXPLICIT_DRAFT_UPLOAD_AUTHORIZATION_PENDING"],
        "truthfulness_note": "CH001-CH048 passed Holistic READY and independent clean-runner exact-blob revalidation. Auto upload remains disabled; the actual upload worker will repeat inline revalidation only after an explicit upload command.",
        "updated_at": DATE,
    })
    write_json(quality_path, quality)

    current = load_json(ROOT / CURRENT_REL)
    update_entry(current["novels"][PROJECT_ID], blob_set_id, result_ref)
    write_json(ROOT / CURRENT_REL, current)
    registry = load_json(ROOT / PROJECT_REGISTRY_REL)
    if not update_registry_project(registry, blob_set_id, result_ref):
        raise SystemExit("project registry entry not found")
    write_json(ROOT / PROJECT_REGISTRY_REL, registry)

    project_meta = load_json(ROOT / PROJECT_META_REL)
    project_meta.update({
        "project_status": "READY_CH001_CH048_AWAITING_EXPLICIT_DRAFT_UPLOAD_AUTHORIZATION",
        "auto_upload_to_drafts": False,
        "upload_status": "not_ready",
        "publication_upload_status": "BLOCKED_PENDING_EXPLICIT_DRAFT_UPLOAD_AUTHORIZATION",
        "quality_state": "READY",
        "holistic_ready_status": "PASS",
        "server_revalidation_status": "PASS",
        "server_revalidation_ref": result_ref,
        "server_revalidated_blob_set_id": blob_set_id,
        "upload_authorization_status": "PENDING_EXPLICIT_USER_COMMAND",
        "next_action": "AWAIT_EXPLICIT_USER_COMMAND_TO_UPLOAD_CH001_CH048_TO_FANQIE_DRAFTS",
    })
    write_json(ROOT / PROJECT_META_REL, project_meta)

    publication = load_json(ROOT / PUBLICATION_PROFILE_REL)
    publication.update({
        "status": "READY_CH001_CH048_AWAITING_EXPLICIT_DRAFT_UPLOAD_AUTHORIZATION",
        "upload_allowed": False,
        "upload_status": "BLOCKED_PENDING_EXPLICIT_DRAFT_UPLOAD_AUTHORIZATION",
        "publication_upload_status": "BLOCKED_PENDING_EXPLICIT_DRAFT_UPLOAD_AUTHORIZATION",
        "holistic_ready_status": "PASS",
        "server_revalidation_status": "PASS",
        "server_revalidation_ref": result_ref,
        "server_revalidated_blob_set_id": blob_set_id,
        "upload_authorization_status": "PENDING_EXPLICIT_USER_COMMAND",
        "next_action": "AWAIT_EXPLICIT_USER_COMMAND_TO_UPLOAD_CH001_CH048_TO_FANQIE_DRAFTS",
    })
    write_json(ROOT / PUBLICATION_PROFILE_REL, publication)

    router_path = ROOT / ROUTER_REL
    router = router_path.read_text(encoding="utf-8")
    marker = "## 独立服务器环境exact-blob复验通过（2026-07-15）"
    if marker not in router:
        router += (
            "\n\n" + marker + "\n\n"
            f"- CH001—CH048正式Blob集合 `{blob_set_id}` 已在全新干净Linux运行器中重新检出并复验通过。\n"
            "- 正式Holistic验证器在独立环境中再次运行并通过；账号、作者、book_id和平台简介绑定一致。\n"
            f"- 复验回执：`{result_ref}`。\n"
            "- 未调用番茄上传；auto_upload仍为false。下一步必须由用户明确授权上传CH001—CH048到草稿箱，上传worker届时还会重复一次内联scan/verify。\n"
        )
    router_path.write_text(router, encoding="utf-8")

    write_json(ROOT / ROUTE_CHECKPOINT_REL, {
        "schema_version": "1.0",
        "checkpoint_id": "NIGHT_REGISTRAR_SERVER_EXACT_BLOB_REVALIDATION_20260715",
        "project_id": PROJECT_ID,
        "title": TITLE,
        "scope": {"from": "CH001", "to": "CH048"},
        "formal_blob_set_id": blob_set_id,
        "holistic_ready_result": "PASS",
        "server_exact_blob_revalidation_result": "PASS",
        "server_exact_blob_revalidation_ref": result_ref,
        "executor_environment": "GITHUB_HOSTED_CLEAN_LINUX_RUNNER",
        "fanqie_transport_called": False,
        "auto_upload_to_drafts": False,
        "remaining_gate": "EXPLICIT_DRAFT_UPLOAD_AUTHORIZATION",
        "next_action": "AWAIT_EXPLICIT_USER_COMMAND_TO_UPLOAD_CH001_CH048_TO_FANQIE_DRAFTS",
        "created_at": DATE,
    })

    for rel in [
        Path("scripts/tmp_run_night_exact_blob_revalidation.py"),
        Path(".github/workflows/tmp_run_night_exact_blob_revalidation.yml"),
        Path("web-workflow-triggers/night-exact-blob-revalidation.json"),
    ]:
        path = ROOT / rel
        if path.exists():
            path.unlink()

    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], cwd=ROOT, check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], cwd=ROOT, check=True)
    subprocess.run(["git", "add", "-A"], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", "server: pass night CH001-CH048 exact-blob revalidation"], cwd=ROOT, check=True)
    subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
