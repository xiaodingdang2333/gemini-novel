#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ID = "night-registrar-001"
TITLE = "夜班户籍员：我给非人办身份证"
PROJECT_REL = Path("novels") / TITLE
PROJECT = ROOT / PROJECT_REL
EXPECTED_ACCOUNT = "account-b"
EXPECTED_AUTHOR = "桃枝醒醒"
EXPECTED_BOOK_ID = "7660929090555235353"
EXPECTED_BLOB_SET = "f85b4e28bfb22d38f7a7d9a57a02ccd8d060de42a55746a7510efd3bf751542c"
READY_REF = PROJECT_REL / "检查点/HOLISTIC_READY_PROMOTION_CH001_CH048_20260715.json"
SERVER_REVALIDATION_REF = Path("server-integration/revalidation-results/NIGHT_REGISTRAR_CH001_CH048_EXACT_BLOB_REVALIDATION_20260715.json")
AUTH_REF = PROJECT_REL / "audits/DRAFT_UPLOAD_AUTHORIZATION_CH001_CH048_20260715.json"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def main() -> None:
    current_path = ROOT / "CURRENT.json"
    project_path = PROJECT / "00_PROJECT.json"
    publication_path = PROJECT / "工程元数据/PUBLICATION_PROFILE.json"
    ready_path = ROOT / READY_REF
    server_path = ROOT / SERVER_REVALIDATION_REF

    current = read_json(current_path)
    project = read_json(project_path)
    publication = read_json(publication_path)
    ready = read_json(ready_path)
    server = read_json(server_path)
    route = current["novels"][PROJECT_ID]

    for payload, label in ((route, "CURRENT"), (project, "00_PROJECT")):
        require(payload.get("fanqie_account") == EXPECTED_ACCOUNT, f"{label}: account mismatch")
        require(payload.get("expected_author_name") == EXPECTED_AUTHOR, f"{label}: author mismatch")
        require(payload.get("fanqie_book_id") == EXPECTED_BOOK_ID, f"{label}: book id mismatch")
        require(payload.get("formal_blob_set_id") == EXPECTED_BLOB_SET, f"{label}: blob set mismatch")

    require(route.get("holistic_ready_status") == "PASS", "CURRENT: holistic READY not PASS")
    require(route.get("server_revalidation_status") == "PASS", "CURRENT: server revalidation not PASS")
    require(project.get("quality_state") == "READY", "00_PROJECT: quality state not READY")
    require(project.get("holistic_ready_status") == "PASS", "00_PROJECT: holistic READY not PASS")
    require(project.get("server_revalidation_status") == "PASS", "00_PROJECT: server revalidation not PASS")
    require(project.get("upload_range") == {"from_chapter": 1, "to_chapter": 48}, "00_PROJECT: upload range mismatch")
    require(ready.get("promotion_result") == "PASS", "READY receipt not PASS")
    require(ready.get("current_blob_set_id") == EXPECTED_BLOB_SET, "READY receipt blob set mismatch")
    require(server.get("result") == "PASS", "server exact-blob revalidation not PASS")
    require(server.get("formal_blob_set_id") == EXPECTED_BLOB_SET, "server exact-blob set mismatch")
    require(server.get("identity", {}).get("fanqie_account") == EXPECTED_ACCOUNT, "server account mismatch")
    require(server.get("identity", {}).get("expected_author_name") == EXPECTED_AUTHOR, "server author mismatch")
    require(server.get("identity", {}).get("fanqie_book_id") == EXPECTED_BOOK_ID, "server book id mismatch")
    require(server.get("draft_upload_performed") is False, "unexpected prior draft upload flag")

    now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    auth_ref_str = str(AUTH_REF)
    authorization = {
        "schema_version": "1.0",
        "authorization_id": "NIGHT_REGISTRAR_CH001_CH048_DRAFT_UPLOAD_AUTHORIZATION_20260715",
        "project_id": PROJECT_ID,
        "title": TITLE,
        "authorization_source": "current_conversation",
        "user_command_verbatim": "授权给你上传草稿箱",
        "authorized_at": now,
        "authorized_transport": "FANQIE_DRAFT_BOX_ONLY",
        "scope": {"from_chapter": 1, "to_chapter": 48},
        "formal_blob_set_id": EXPECTED_BLOB_SET,
        "identity": {
            "fanqie_account": EXPECTED_ACCOUNT,
            "expected_author_name": EXPECTED_AUTHOR,
            "fanqie_book_id": EXPECTED_BOOK_ID,
        },
        "holistic_ready_ref": str(READY_REF),
        "holistic_ready_result": "PASS",
        "server_exact_blob_revalidation_ref": str(SERVER_REVALIDATION_REF),
        "server_exact_blob_revalidation_result": "PASS",
        "permissions": {
            "upload_to_drafts": True,
            "publish": False,
            "schedule_publication": False,
            "alter_prose_during_transport": False,
            "expand_range": False,
        },
        "server_worker_must_repeat_inline_scan_verify": True,
        "status": "AUTHORIZED_PENDING_SERVER_UPLOAD_WORKER",
    }
    write_json(ROOT / AUTH_REF, authorization)

    project.update({
        "project_status": "READY_CH001_CH048_DRAFT_UPLOAD_AUTHORIZED_PENDING_SERVER_WORKER",
        "auto_upload_to_drafts": True,
        "upload_status": "ready_for_draft_upload",
        "publication_upload_status": "READY_FOR_DRAFT_UPLOAD",
        "next_action": "SERVER_UPLOAD_WORKER_UPLOAD_CH001_CH048_TO_FANQIE_DRAFTS",
        "upload_authorization_status": "AUTHORIZED",
        "upload_authorization_ref": auth_ref_str,
        "upload_authorized_at": now,
    })
    project.setdefault("ready_evidence", {}).update({
        "explicit_upload_authorization": True,
        "upload_authorization_ref": auth_ref_str,
        "authorized_scope": "CH001_CH048_FANQIE_DRAFT_BOX_ONLY",
    })
    write_json(project_path, project)

    publication.update({
        "status": "READY_CH001_CH048_DRAFT_UPLOAD_AUTHORIZED_PENDING_SERVER_WORKER",
        "upload_allowed": True,
        "upload_status": "ready_for_draft_upload",
        "publication_upload_status": "READY_FOR_DRAFT_UPLOAD",
        "next_action": "SERVER_UPLOAD_WORKER_UPLOAD_CH001_CH048_TO_FANQIE_DRAFTS",
        "upload_authorization_status": "AUTHORIZED",
        "upload_authorization_ref": auth_ref_str,
        "upload_authorized_at": now,
        "auto_upload_to_drafts": True,
        "upload_range": {"from_chapter": 1, "to_chapter": 48},
    })
    write_json(publication_path, publication)

    scope = route.setdefault("server_listener_scope", [])
    if "fanqie_draft_box_upload" not in scope:
        scope.append("fanqie_draft_box_upload")
    route.update({
        "status": "READY_CH001_CH048_DRAFT_UPLOAD_AUTHORIZED_PENDING_SERVER_WORKER",
        "next_action": "SERVER_UPLOAD_WORKER_UPLOAD_CH001_CH048_TO_FANQIE_DRAFTS",
        "publication_upload_status": "READY_FOR_DRAFT_UPLOAD",
        "upload_authorization_status": "AUTHORIZED",
        "upload_authorization_ref": auth_ref_str,
        "upload_authorized_at": now,
        "auto_upload_to_drafts": True,
        "upload_range": {"from_chapter": 1, "to_chapter": 48},
    })
    write_json(current_path, current)

    for relative in (
        Path("scripts/tmp_authorize_night_ch001_ch048_draft_upload.py"),
        Path(".github/workflows/tmp_authorize_night_ch001_ch048_draft_upload.yml"),
        Path("workflow/route-checkpoints/TRIGGER_NIGHT_CH001_CH048_DRAFT_UPLOAD_AUTHORIZATION_20260715.json"),
    ):
        path = ROOT / relative
        if path.exists():
            path.unlink()


if __name__ == "__main__":
    main()
