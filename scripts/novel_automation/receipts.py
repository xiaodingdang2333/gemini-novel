from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .batch_artifacts import write_batch_artifacts
from .status import build_status, canonical_fingerprint


class ReceiptError(ValueError):
    pass


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _evidence_rebind_blocker(reason: object) -> bool:
    value = str(reason)
    prefixes = (
        "SEMANTIC_REVIEW_",
        "PROJECT_REQUIREMENTS_COMPLIANCE_",
        "WEB_SESSION_HANDOFF_",
        "QUALITY_EXTENSION_CHAPTER_SHA_MISMATCH",
    )
    return any(value.startswith(prefix) for prefix in prefixes)


def _build_public_status_card(
    *,
    receipt_dir: Path,
    status_payload: dict[str, Any],
) -> dict[str, Any] | None:
    """Build a derived user-facing status card without creating another state authority.

    PROJECT_STATE remains the only dynamic project-state authority.  Machine
    codes and raw blocker lists stay in audits/AUTOMATION_STATUS.json; this card
    only answers what the user needs to know: where the batch is, who handles
    the next step, and whether the user must act.
    """
    project_root = receipt_dir.parent
    state_path = project_root / "工程元数据/PROJECT_STATE.json"
    if not state_path.is_file():
        return None
    try:
        state = json.loads(state_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(state, dict):
        return None

    status = str(status_payload.get("status") or "")
    reasons = [str(item) for item in (
        status_payload.get("batch_blocking_reasons")
        or status_payload.get("blocking_reasons")
        or []
    )]
    reason_set = set(reasons)
    needs_owner = bool(status_payload.get("needs_owner_action")) or status == "NEEDS_OWNER"
    formal_until = int(state.get("formal_until", status_payload.get("formal_until_after", 0)) or 0)
    next_chapter = str(state.get("next_chapter") or f"CH{formal_until + 1:03d}")
    affected_range = status_payload.get("processed_range") or status_payload.get("discovered_range")
    effective_workflow = str(state.get("workflow_migration_version") or state.get("workflow_version") or "")

    if status == "PASS":
        display = "已正式入库"
        handler = "网页ChatGPT"
        user_required = False
        user_action = ""
        plain = f"CH001-CH{formal_until:03d}已正式入库；下一章为{next_chapter}。当前没有需要你处理的事项。"
    elif status in {"WAITING"}:
        display = "正在检查"
        handler = "服务器"
        user_required = False
        user_action = ""
        plain = "候选正文已经交给服务器，正在进行确定性检查；正文尚未正式入库。"
    elif status == "MACHINE_CHECKED":
        display = "正在检查" if effective_workflow == "4.2.0" else "正在写"
        handler = "服务器" if effective_workflow == "4.2.0" else "网页ChatGPT"
        user_required = False
        user_action = ""
        plain = (
            "当前五章候选正文已通过服务器机器检查，仍需完成本批 Luna/max 隔离强审；审核通过后也必须先完成人工确认，确认前不得提交或推送 main，也不得继续下一批。"
            if effective_workflow == "4.2.0"
            else "当前候选正文已通过本轮服务器机器检查；尚未到十章正式入库边界，网页端可继续写下一章。"
        )
    elif status == "IDLE":
        display = "已正式入库"
        handler = "网页ChatGPT"
        user_required = False
        user_action = ""
        plain = f"当前没有新的候选正文等待检查；已正式到CH{formal_until:03d}，下一章为{next_chapter}。"
    elif needs_owner:
        display = "已阻塞"
        handler = "用户"
        user_required = True
        user_action = "需要你对当前阻塞事项作出决定；机器细节保存在内部审计文件中。"
        plain = "检查停在需要你决定的节点；当前候选正文没有正式入库。"
    elif reason_set and reason_set <= {"PROMOTION_DISABLED_BY_MODE"}:
        display = "正在检查"
        handler = "服务器"
        user_required = False
        user_action = ""
        plain = "机器检查已经通过，服务器正在进入正式入库步骤；你不需要操作。"
    elif reasons and all(_evidence_rebind_blocker(reason) for reason in reasons):
        display = "正在检查"
        handler = "网页ChatGPT"
        user_required = False
        user_action = ""
        plain = "服务器已经锁定最终候选正文版本；网页端正在完成绑定这一版本的最终审稿证据。"
    elif status == "INTERNAL_ERROR":
        display = "已阻塞"
        handler = "服务器"
        user_required = False
        user_action = ""
        plain = "服务器检查发生内部错误；正文没有正式入库，服务器维护完成后再继续。"
    else:
        display = "已阻塞"
        handler = "网页ChatGPT"
        user_required = False
        user_action = ""
        plain = "检查发现需要修复的问题；正文没有正式入库，网页端修复后会重新交给服务器检查。"

    return {
        "schema_version": "2.0",
        "project_id": str(state.get("project_id") or status_payload.get("project_id") or ""),
        "workflow_version": str(state.get("workflow_version") or status_payload.get("workflow_version") or ""),
        "display_status": display,
        "formal_until": formal_until,
        "next_chapter": next_chapter,
        "affected_range": affected_range,
        "plain_status": plain,
        "next_handler": handler,
        "user_action_required": user_required,
        "user_action": user_action,
        "details_ref": "工程元数据/PROJECT_STATE.json",
        "machine_details_ref": "audits/AUTOMATION_STATUS.json",
        "derived_from_project_state_sha256": _sha256(state_path),
        "phase": state.get("phase"),
        "next_action": state.get("next_action"),
        "updated_at": str(status_payload.get("checked_at") or state.get("updated_at") or "UNKNOWN"),
    }


def _write_public_status_card(*, receipt_dir: Path, status_payload: dict[str, Any]) -> None:
    payload = _build_public_status_card(receipt_dir=receipt_dir, status_payload=status_payload)
    if payload is None:
        return
    _write_json(receipt_dir.parent / "状态卡/PROJECT_STATUS_CARD.json", payload)


def _validate_status_payload(payload: dict[str, Any]) -> None:
    required = (
        "project_id", "project_path", "branch", "workflow_version",
        "validation_profile", "formal_until_before", "formal_until_after",
        "status", "chapter_results", "blocking_reasons",
        "needs_owner_action", "retryable",
    )
    missing = [key for key in required if key not in payload]
    if missing:
        raise ReceiptError("AUTOMATION_STATUS_FIELDS_MISSING:" + ",".join(missing))
    rebuilt = build_status(
        project_id=payload["project_id"],
        project_path=payload["project_path"],
        branch=payload["branch"],
        workflow_version=payload["workflow_version"],
        validation_profile=payload["validation_profile"],
        formal_until_before=payload["formal_until_before"],
        formal_until_after=payload["formal_until_after"],
        status=payload["status"],
        input_commit=payload.get("input_commit"),
        output_commit=payload.get("output_commit"),
        discovered_range=payload.get("discovered_range"),
        processed_range=payload.get("processed_range"),
        first_blocked_chapter=payload.get("first_blocked_chapter"),
        blocking_reasons=payload["blocking_reasons"],
        chapter_results=payload["chapter_results"],
        validation_results=payload.get("validation_results"),
        batch_first_blocked_chapter=payload.get("batch_first_blocked_chapter"),
        batch_blocking_reasons=payload.get("batch_blocking_reasons", ()),
        needs_owner_action=payload["needs_owner_action"],
        retryable=payload["retryable"],
        started_at=payload.get("started_at"),
        finished_at=payload.get("finished_at"),
        project_state_sha256=payload.get("project_state_sha256"),
    )
    expected_fingerprint = rebuilt["fingerprint"]
    if "quality_extension_results" in payload:
        expected_fingerprint = canonical_fingerprint({
            "base_fingerprint": expected_fingerprint,
            "quality_extension_results": payload["quality_extension_results"],
        })
    if payload.get("fingerprint") != expected_fingerprint:
        raise ReceiptError("AUTOMATION_STATUS_FINGERPRINT_MISMATCH")


def write_receipts(
    *,
    receipt_dir: Path,
    status_payload: dict[str, Any],
    run_payload: dict[str, Any] | None = None,
    failure_payload: dict[str, Any] | None = None,
) -> None:
    _validate_status_payload(status_payload)
    status = str(status_payload["status"])
    _write_json(receipt_dir / "AUTOMATION_STATUS.json", status_payload)
    write_batch_artifacts(receipt_dir=receipt_dir, status_payload=status_payload, batch_size=10)
    _write_public_status_card(receipt_dir=receipt_dir, status_payload=status_payload)
    if status == "PASS":
        if run_payload is None:
            raise ReceiptError("PASS requires LAST_RUN payload")
        _write_json(receipt_dir / "LAST_RUN.json", run_payload)
    elif status in {"BLOCKED", "NEEDS_OWNER", "INTERNAL_ERROR"}:
        if failure_payload is None:
            raise ReceiptError(f"{status} requires LAST_FAILURE payload")
        _write_json(receipt_dir / "LAST_FAILURE.json", failure_payload)


def same_fingerprint(existing_path: Path, fingerprint: str) -> bool:
    if not existing_path.is_file():
        return False
    try:
        payload = json.loads(existing_path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return False
    return payload.get("fingerprint") == fingerprint
