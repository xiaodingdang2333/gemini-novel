"""Verify a resumed author's current native turn without rewriting CLI history.

The pinned CLI can report a historical quota-error step in its cumulative
terminal result after later native steps finish. Only this exact case has a
second proof path. Fresh reviews continue to use the strict shared transport.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import threading

from scripts.novel_quality_runtime.agy_isolated_process import parse_stream_turn


def strict_turn(command, prompt, *, timeout, env=None, cwd=None, raw_path=None, on_init=None):
    """Snapshot after native loading and before sending any user content.

    Keep stdin open to the terminal event, exactly as the reviewer transport
    does. The author needs an init callback; reviewer runtime stays unchanged.
    """
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True, env=env, cwd=cwd,
                            start_new_session=True)
    rows, errors = [], []
    done = threading.Event()

    def read():
        try:
            first = proc.stdout.readline()
            rows.append(first)
            if not first or json.loads(first).get("event") != "init":
                raise ValueError("AGY_STREAM_INIT_MISSING")
            if on_init:
                on_init()
            blocks = [{"type": "text", "text": prompt[i:i + 6000]}
                      for i in range(0, len(prompt), 6000)]
            proc.stdin.write(json.dumps({"event": "user", "message": {"content": blocks}},
                                       ensure_ascii=False) + "\n")
            proc.stdin.flush()
            for line in proc.stdout:
                rows.append(line)
                if json.loads(line).get("event") == "result":
                    proc.stdin.close()
                    rows.extend(proc.stdout)
                    break
        except BaseException as exc:
            errors.append(exc)
        finally:
            done.set()

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    try:
        if not done.wait(timeout):
            raise RuntimeError("AGY_STREAM_TURN_TIMEOUT")
        proc.wait(timeout=20)
        if errors:
            raise ValueError("AGY_STREAM_PROTOCOL_ERROR") from errors[0]
        if proc.returncode:
            raise RuntimeError(f"AGY_STREAM_EXIT:{proc.returncode}")
        raw = "".join(rows)
        return parse_stream_turn(raw), raw
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
        reader.join(timeout=2)
        for pipe in (proc.stdin, proc.stdout):
            if pipe is not None and not pipe.closed:
                pipe.close()
        if raw_path is not None:
            raw_path.write_text("".join(rows), encoding="utf-8")
            raw_path.chmod(0o600)


def native_quota_error_identity(payload: bytes) -> str | None:
    """Pinned native error message/status fields, excluding archived HTTP traces."""
    def fields(data):
        pos = 0
        result = {}
        def varint():
            nonlocal pos
            value = 0
            for shift in range(0, 70, 7):
                if pos >= len(data): raise ValueError("truncated protobuf")
                byte = data[pos]; pos += 1
                value |= (byte & 127) << shift
                if byte < 128: return value
            raise ValueError("invalid protobuf")
        while pos < len(data):
            tag = varint(); number, wire = tag >> 3, tag & 7
            if not number: raise ValueError("invalid protobuf")
            if wire == 0: value = varint()
            elif wire == 2:
                size = varint()
                if size > len(data) - pos: raise ValueError("truncated protobuf")
                value = data[pos:pos + size]; pos += size
            elif wire in (1, 5):
                size = 8 if wire == 1 else 4
                if size > len(data) - pos: raise ValueError("truncated protobuf")
                value = data[pos:pos + size]; pos += size
            else: raise ValueError("unsupported protobuf")
            result.setdefault(number, []).append(value)
        return result
    try:
        def one(values):
            if len(values) != 1: raise ValueError("ambiguous identity")
            return values[0]
        error = fields(one(fields(one(fields(payload)[24]))[3]))
        message, status = one(error[1]), one(error[2])
        if (not message.startswith(b"Individual quota reached.")
                or not status.startswith(b"RESOURCE_EXHAUSTED (code 429): ")
                or status.split(b": ", 1)[1] != message): return None
        return hashlib.sha256(message + b"\0" + status).hexdigest()
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def trajectory_snapshot(path: Path) -> dict:
    if not path.is_file() or path.is_symlink():
        raise ValueError("AUTHOR_NATIVE_TRAJECTORY_UNAVAILABLE")
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        rows = db.execute("SELECT idx,step_type,status,error_details,step_payload FROM steps ORDER BY idx").fetchall()
    return {"last_index": max((r[0] for r in rows), default=-1), "rows": [
        {"index": i, "type": t, "status": s, "has_error_details": bool(e),
         "payload_sha256": hashlib.sha256(bytes(p or b"")).hexdigest(),
         "quota_error": bytes(p or b"") if t == 17 else b"",
         "quota_error_identity": native_quota_error_identity(bytes(p or b"")) if t == 17 else None}
        for i, t, s, e, p in rows]}


def archive_trajectory(path: Path, target: Path) -> dict:
    """Preserve every native historical row before the next user message."""
    if not path.is_file() or path.is_symlink() or target.exists():
        raise ValueError("AUTHOR_NATIVE_HISTORY_BACKUP_UNAVAILABLE")
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as source:
        with sqlite3.connect(target) as backup:
            source.backup(backup)
    target.chmod(0o400)
    return trajectory_snapshot(target)


def verify_current_turn(raw: str, before: dict, after: dict, conversation: str,
                        history_backup: Path | None = None) -> dict:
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
    fresh = [row for row in after["rows"] if row["index"] > before["last_index"]]
    changed = [index for index, row in previous.items() if current.get(index) != row]
    cleared = []
    checkpoint = next((row for row in fresh if row["type"] == 23 and row["status"] == 3), None)
    checkpoint_scope = "CURRENT_TURN" if checkpoint else "NOT_NEEDED"
    if checkpoint is None and changed:
        # Native compaction can finish after the adjacent planning checkpoint.
        # Require its complete contiguous tail, unchanged in the actual archive
        # and after snapshot. An arbitrary older checkpoint cannot authorize this.
        tail = before["rows"][-4:]
        if (len(tail) == 4 and [row["type"] for row in tail] == [14, 101, 23, 15]
                and [row["index"] for row in tail] == list(range(before["last_index"] - 3, before["last_index"] + 1))
                and all(row["status"] == 3 and not row["has_error_details"]
                        and not row["quota_error"] and current.get(row["index"]) == row for row in tail)):
            checkpoint = tail[2]
            checkpoint_scope = "IMMEDIATELY_PRECEDING_DONE_TURN"
    if changed:
        # Pinned native protobuf: DONE=3, CLEARED=5. Its checkpoint marks old
        # context cleared; archive those rows rather than changing the live DB.
        # Error clearing additionally requires exact native message/status identity.
        if (history_backup is None or not history_backup.is_file()
                or trajectory_snapshot(history_backup) != before
                or checkpoint is None):
            raise ValueError("AUTHOR_NATIVE_HISTORY_CHANGED")
        for index in changed:
            old_row, new_row = previous[index], current.get(index)
            if (not new_row or old_row["type"] not in {14, 15, 17, 101, 23}
                    or new_row["type"] != old_row["type"]
                    or old_row["status"] not in {3, 5} or new_row["status"] != 5
                    or old_row["has_error_details"] or new_row["has_error_details"]
                    or (old_row["type"] != 17 and (old_row["quota_error"] or new_row["quota_error"]))
                    or (old_row["type"] == 17 and (not old_row.get("quota_error_identity")
                        or old_row["quota_error_identity"] != new_row.get("quota_error_identity")))):
                raise ValueError("AUTHOR_NATIVE_HISTORY_CHANGED")
            cleared.append(index)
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
            "current_native_indices": sorted(steps), "history_unchanged": not cleared,
            "historical_error_unchanged": not any(previous[i]["type"] == 17 for i in cleared),
            "historical_error_identity_unchanged": True,
            "historical_error_payload_archived": bool(history_backup),
            "native_checkpoint_cleared_error_indices": [i for i in cleared if previous[i]["type"] == 17],
            "native_checkpoint_cleared_old_indices": cleared,
            "native_checkpoint_scope": checkpoint_scope,
            "native_checkpoint_index": checkpoint["index"] if checkpoint else None,
            "history_backup_ref": str(history_backup) if history_backup else None,
            "history_backup_sha256": hashlib.sha256(history_backup.read_bytes()).hexdigest() if history_backup else None,
            "raw_sha256": hashlib.sha256(raw.encode()).hexdigest()}


def run_stream_turn(command: list[str], prompt: str, **kwargs) -> tuple[dict, str]:
    before = None
    history_backup = None
    conversation = command[command.index("--conversation") + 1] if "--conversation" in command else None
    raw_path = kwargs.get("raw_path")
    if conversation and "/" not in conversation and ".." not in conversation:
        db_path = Path.home() / ".gemini/antigravity-cli/conversations" / (conversation + ".db")
    def capture():
        nonlocal before, history_backup
        if conversation and "/" not in conversation and ".." not in conversation:
            try:
                if raw_path:
                    history_backup = Path(raw_path).with_suffix(".before-user-history.sqlite3")
                    before = archive_trajectory(db_path, history_backup)
                else:
                    before = trajectory_snapshot(db_path)
                if raw_path:
                    safe = [{k: v for k, v in row.items() if k != "quota_error"}
                            for row in before["rows"]]
                    p = Path(raw_path).with_suffix(".before-user-trajectory.json")
                    p.write_text(json.dumps({"last_index": before["last_index"], "rows": safe}, indent=2) + "\n")
                    p.chmod(0o600)
            except (ValueError, sqlite3.Error):
                pass  # Strict SUCCESS still works; fallback requires native proof.
    try:
        return strict_turn(command, prompt, on_init=capture, **kwargs)
    except ValueError as exc:
        if str(exc) != "AGY_STREAM_EMPTY_OR_FAILED_RESULT" or before is None or raw_path is None:
            raise
        raw = Path(raw_path).read_text()
        after = trajectory_snapshot(db_path)
        if raw_path:
            safe = [{k: v for k, v in row.items() if k != "quota_error"}
                    for row in after["rows"]]
            p = Path(raw_path).with_suffix(".after-user-trajectory.json")
            p.write_text(json.dumps({"last_index": after["last_index"], "rows": safe}, indent=2) + "\n")
            p.chmod(0o600)
        proof = verify_current_turn(raw, before, after, conversation, history_backup)
        proof_path = Path(raw_path).with_suffix(".current-turn-proof.json")
        proof_path.write_text(json.dumps(proof, ensure_ascii=False, indent=2) + "\n")
        proof_path.chmod(0o600)
        events = [json.loads(line) for line in raw.splitlines() if line.strip()]
        envelope = dict(events[-1]["result"])
        # Keep ERROR and its historical message intact. Never manufacture SUCCESS.
        envelope.update(stream_init=events[0]["init"], native_current_turn_state="DONE",
                        current_turn_proof_ref=str(proof_path))
        return envelope, raw
