"""Verify a resumed author's current native turn without rewriting CLI history.

The pinned CLI can report a historical quota-error step in its cumulative
terminal result after later native steps finish. Only this exact case has a
second proof path. Fresh reviews continue to use the strict shared transport.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sqlite3

from scripts.novel_quality_runtime.agy_isolated_process import run_stream_turn as strict_turn


def trajectory_snapshot(path: Path) -> dict:
    if not path.is_file() or path.is_symlink():
        raise ValueError("AUTHOR_NATIVE_TRAJECTORY_UNAVAILABLE")
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        rows = db.execute("SELECT idx,step_type,status,error_details,step_payload FROM steps ORDER BY idx").fetchall()
    return {"last_index": max((r[0] for r in rows), default=-1), "rows": [
        {"index": i, "type": t, "status": s, "has_error_details": bool(e),
         "payload_sha256": hashlib.sha256(bytes(p or b"")).hexdigest(),
         "quota_error": bytes(p or b"") if t == 17 else b""}
        for i, t, s, e, p in rows]}


def verify_current_turn(raw: str, before: dict, after: dict, conversation: str) -> dict:
    events = [json.loads(line) for line in raw.splitlines() if line.strip()]
    if not events or events[0].get("event") != "init" or events[-1].get("event") != "result":
        raise ValueError("AUTHOR_CURRENT_TURN_BOUNDARY_INVALID")
    if sum(e.get("event") == "init" for e in events) != 1 or sum(e.get("event") == "result" for e in events) != 1:
        raise ValueError("AUTHOR_CURRENT_TURN_BOUNDARY_INVALID")
    init = events[0]
    result = events[-1]["result"]
    if init.get("conversation_id") != conversation or result.get("conversation_id") != conversation:
        raise ValueError("AUTHOR_CURRENT_TURN_IDENTITY_CHANGED")
    if init.get("init", {}).get("agent") != "novel-author" or init.get("init", {}).get("model") != "gemini-3.1-pro-high":
        raise ValueError("AUTHOR_CURRENT_TURN_IDENTITY_CHANGED")
    error = result.get("error", "")
    if result.get("status") != "ERROR" or not error.startswith("Individual quota reached."):
        raise ValueError("AUTHOR_CURRENT_TURN_NOT_HISTORICAL_QUOTA")
    old = [row for row in before["rows"] if row["type"] == 17 and error.encode() in row["quota_error"]]
    if not old:
        raise ValueError("AUTHOR_CURRENT_TURN_ERROR_NOT_PROVEN_HISTORICAL")
    previous = {row["index"]: row for row in before["rows"]}
    current = {row["index"]: row for row in after["rows"]}
    if any(current.get(index) != row for index, row in previous.items()):
        raise ValueError("AUTHOR_NATIVE_HISTORY_CHANGED")
    steps: dict[int, dict] = {}
    text = ""
    for event in events[1:-1]:
        if event.get("event") != "step_update":
            raise ValueError("AUTHOR_CURRENT_TURN_UNEXPECTED_EVENT")
        step = event["step_update"]
        index = step.get("step_index")
        if (step.get("conversation_id") != conversation or type(index) is not int
                or index <= before["last_index"] or step.get("tool_info") or step.get("subagent_info")
                or step.get("error") or step.get("step_type") not in {"user_input", "system_message", "checkpoint", "agent_response"}):
            raise ValueError("AUTHOR_CURRENT_TURN_FRESH_ERROR_TOOL_OR_REPLAY")
        steps[index] = step
        if step.get("step_type") == "agent_response":
            text += step.get("text_delta", "")
    fresh = [row for row in after["rows"] if row["index"] > before["last_index"]]
    if not fresh or set(steps) != {row["index"] for row in fresh}:
        raise ValueError("AUTHOR_CURRENT_TURN_TRAJECTORY_MISMATCH")
    codes = {"user_input": 14, "system_message": 101, "checkpoint": 23, "agent_response": 15}
    if any(row["status"] != 3 or row["has_error_details"]
           or row["type"] != codes[steps[row["index"]]["step_type"]]
           or steps[row["index"]].get("state") != "DONE" for row in fresh):
        raise ValueError("AUTHOR_CURRENT_TURN_NOT_NATIVE_DONE")
    ordered = [steps[index] for index in sorted(steps)]
    if (ordered[0]["step_type"] != "user_input" or ordered[-1]["step_type"] != "agent_response"
            or sum(s["step_type"] == "user_input" for s in ordered) != 1
            or sum(s["step_type"] == "agent_response" for s in ordered) != 1
            or not text.strip() or text.strip() != str(result.get("response", "")).strip()):
        raise ValueError("AUTHOR_CURRENT_TURN_RESPONSE_MISMATCH")
    return {"native_current_turn_state": "DONE", "cumulative_cli_status": "ERROR",
            "historical_error_indices": [row["index"] for row in old],
            "current_native_indices": sorted(steps), "history_unchanged": True,
            "raw_sha256": hashlib.sha256(raw.encode()).hexdigest()}


def run_stream_turn(command: list[str], prompt: str, **kwargs) -> tuple[dict, str]:
    before = None
    conversation = command[command.index("--conversation") + 1] if "--conversation" in command else None
    raw_path = kwargs.get("raw_path")
    if conversation and "/" not in conversation and ".." not in conversation:
        db_path = Path.home() / ".gemini/antigravity-cli/conversations" / (conversation + ".db")
        try:
            before = trajectory_snapshot(db_path)
        except (ValueError, sqlite3.Error):
            pass  # Strict native SUCCESS remains sufficient; fallback requires a snapshot.
    try:
        return strict_turn(command, prompt, **kwargs)
    except ValueError as exc:
        if str(exc) != "AGY_STREAM_EMPTY_OR_FAILED_RESULT" or before is None or raw_path is None:
            raise
        raw = Path(raw_path).read_text()
        proof = verify_current_turn(raw, before, trajectory_snapshot(db_path), conversation)
        proof_path = Path(raw_path).with_suffix(".current-turn-proof.json")
        proof_path.write_text(json.dumps(proof, ensure_ascii=False, indent=2) + "\n")
        proof_path.chmod(0o600)
        events = [json.loads(line) for line in raw.splitlines() if line.strip()]
        envelope = dict(events[-1]["result"])
        # Keep ERROR and its historical message intact. Never manufacture SUCCESS.
        envelope.update(stream_init=events[0]["init"], native_current_turn_state="DONE",
                        current_turn_proof_ref=str(proof_path))
        return envelope, raw
