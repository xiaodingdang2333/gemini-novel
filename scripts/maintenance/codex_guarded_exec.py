#!/usr/bin/env python3
from __future__ import annotations

import argparse
import fcntl
import json
import os
import signal
import subprocess
import sys
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_CODEX = Path("/root/.local/bin/codex")
DEFAULT_STATE_ROOT = Path("/var/lib/novel-codex-guard")
DEFAULT_INACTIVITY_SECONDS = 240
DEFAULT_WALL_SECONDS = 2700
DEFAULT_HEARTBEAT_SECONDS = 10
DEFAULT_POLL_SECONDS = 2
DEFAULT_MAX_ATTEMPTS = 2

ACTIVE_STATUSES = {"STARTING", "RUNNING", "RETRYING"}

GUARD_INSTRUCTION = """
[Novel maintenance runtime guard]
This is a fresh, bounded Codex maintenance session. Do not resume or fork an older Codex session and do not start nested Codex agents.

Treat the current filesystem as authoritative. Before every edit, re-read the exact target region from disk rather than relying on an earlier mental copy. If apply_patch or an equivalent edit reports a context/verification mismatch:
1. stop retrying the same patch;
2. re-read the exact current target region;
3. regenerate the smallest patch from the current bytes;
4. allow only one retry for that same edit;
5. if the second edit still mismatches, stop that edit and report the exact file/region instead of looping.

Preserve existing user work. Do not reset, stash, clean, checkout, force-push, or discard unrelated changes unless the user task explicitly requires it. Run focused tests for changed code. Finish with a concise status.
""".strip()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    cp = subprocess.run(
        ["git", "-C", str(repo), *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and cp.returncode:
        raise RuntimeError(f"GIT_FAILED:{' '.join(args)}:{cp.stderr.strip()}")
    return cp


def _safe_label(value: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in value).strip("_")
    return cleaned[:80] or "task"


def _checkpoint(repo: Path, state_root: Path, *, label: str, attempt: int) -> Path:
    checkpoint_root = state_root / "checkpoints"
    checkpoint_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    target = checkpoint_root / f"{stamp}-{_safe_label(label)}-a{attempt}"
    target.mkdir(parents=True, exist_ok=False)

    head = _git(repo, "rev-parse", "HEAD").stdout.strip()
    branch = _git(repo, "branch", "--show-current").stdout.strip()
    status = _git(repo, "status", "--porcelain=v1").stdout
    tracked = _git(repo, "diff", "--binary").stdout
    staged = _git(repo, "diff", "--cached", "--binary").stdout
    untracked_raw = _git(repo, "ls-files", "--others", "--exclude-standard", "-z").stdout

    (target / "HEAD").write_text(head + "\n", encoding="utf-8")
    (target / "branch.txt").write_text(branch + "\n", encoding="utf-8")
    (target / "status.txt").write_text(status, encoding="utf-8")
    (target / "tracked.patch").write_text(tracked, encoding="utf-8")
    (target / "staged.patch").write_text(staged, encoding="utf-8")
    (target / "untracked.zlist").write_bytes(untracked_raw.encode("utf-8"))

    untracked = [item for item in untracked_raw.split("\0") if item]
    with tarfile.open(target / "untracked.tar.gz", "w:gz") as archive:
        for rel in untracked:
            source = repo / rel
            if source.exists():
                archive.add(source, arcname=rel, recursive=True)

    metadata = {
        "schema_version": "1.0",
        "created_at": _now(),
        "repo": str(repo),
        "head": head,
        "branch": branch,
        "label": label,
        "attempt": attempt,
        "untracked_count": len(untracked),
    }
    _atomic_json(target / "checkpoint.json", metadata)
    return target


def _terminate_group(process: subprocess.Popen[bytes], grace_seconds: float = 5.0) -> None:
    if process.poll() is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    deadline = time.monotonic() + grace_seconds
    while process.poll() is None and time.monotonic() < deadline:
        time.sleep(0.1)
    if process.poll() is None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass


def _read_proc_io(pid: int) -> tuple[int, int, int, int]:
    values = {"rchar": 0, "wchar": 0, "read_bytes": 0, "write_bytes": 0}
    try:
        for line in Path(f"/proc/{pid}/io").read_text(encoding="utf-8").splitlines():
            key, _, raw = line.partition(":")
            if key in values:
                values[key] = int(raw.strip())
    except (OSError, ValueError):
        pass
    return values["rchar"], values["wchar"], values["read_bytes"], values["write_bytes"]


def _read_proc_cpu(pid: int) -> tuple[int, int]:
    try:
        parts = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8").split()
        return int(parts[13]), int(parts[14])
    except (OSError, ValueError, IndexError):
        return 0, 0


def _process_group_members(pgid: int) -> list[int]:
    members: list[int] = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        pid = int(entry.name)
        try:
            if os.getpgid(pid) == pgid:
                members.append(pid)
        except (ProcessLookupError, PermissionError):
            continue
    return members


def _process_activity_signature(pgid: int, log_path: Path) -> tuple[int, ...]:
    try:
        stat = log_path.stat()
        log_size = stat.st_size
        log_mtime_ns = stat.st_mtime_ns
    except OSError:
        log_size = 0
        log_mtime_ns = 0

    cpu_user = cpu_sys = rchar = wchar = read_bytes = write_bytes = 0
    for pid in _process_group_members(pgid):
        user, system = _read_proc_cpu(pid)
        io = _read_proc_io(pid)
        cpu_user += user
        cpu_sys += system
        rchar += io[0]
        wchar += io[1]
        read_bytes += io[2]
        write_bytes += io[3]
    return (
        log_size,
        log_mtime_ns,
        cpu_user,
        cpu_sys,
        rchar,
        wchar,
        read_bytes,
        write_bytes,
    )


def _guarded_prompt(user_prompt: str, *, retry: bool) -> str:
    recovery = ""
    if retry:
        recovery = (
            "\n\n[Automatic recovery]\n"
            "The previous fresh attempt became inactive and was terminated by the server guard. "
            "Continue from the actual on-disk repository state. Re-read all files you intend to touch. "
            "Do not assume the previous attempt finished any edit or test."
        )
    return f"{GUARD_INSTRUCTION}{recovery}\n\n[User task]\n{user_prompt.strip()}"


def _base_state(
    *, repo: Path, label: str, attempt: int, checkpoint: Path, log_path: Path, last_message_path: Path
) -> dict[str, Any]:
    now = _now()
    return {
        "schema_version": "1.0",
        "guard": "NOVEL_CODEX_FRESH_EXEC_WATCHDOG_V1",
        "status": "STARTING",
        "phase": "LAUNCHING",
        "repo": str(repo),
        "label": label,
        "attempt": attempt,
        "pid": None,
        "checkpoint": str(checkpoint),
        "log_path": str(log_path),
        "last_message_path": str(last_message_path),
        "started_at": now,
        "heartbeat_at": now,
        "last_activity_at": now,
        "finished_at": None,
        "exit_code": None,
        "reason": None,
    }


def _run_attempt(
    *,
    codex_bin: Path,
    repo: Path,
    state_path: Path,
    state_root: Path,
    label: str,
    prompt: str,
    attempt: int,
    checkpoint: Path,
    inactivity_seconds: int,
    wall_seconds: int,
    heartbeat_seconds: int,
    poll_seconds: float,
    model: str | None,
) -> tuple[str, dict[str, Any]]:
    logs = state_root / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_path = logs / f"{stamp}-{_safe_label(label)}-a{attempt}.jsonl"
    last_message_path = logs / f"{stamp}-{_safe_label(label)}-a{attempt}-last.txt"
    state = _base_state(
        repo=repo,
        label=label,
        attempt=attempt,
        checkpoint=checkpoint,
        log_path=log_path,
        last_message_path=last_message_path,
    )
    _atomic_json(state_path, state)

    command = [
        str(codex_bin),
        "--no-daemon",
        "exec",
        "--json",
        "--color",
        "never",
        "-C",
        str(repo),
        "--dangerously-bypass-approvals-and-sandbox",
        "-o",
        str(last_message_path),
    ]
    if model:
        command.extend(["-m", model])
    command.append(prompt)

    with log_path.open("ab", buffering=0) as log:
        try:
            process = subprocess.Popen(
                command,
                cwd=repo,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                start_new_session=True,
                close_fds=True,
            )
        except OSError as exc:
            state.update(
                status="FAILED",
                phase="LAUNCH_FAILED",
                finished_at=_now(),
                reason=f"CODEX_LAUNCH_FAILED:{exc}",
            )
            _atomic_json(state_path, state)
            return "FAILED", state

        state["status"] = "RUNNING"
        state["phase"] = "CODEX_EXEC"
        state["pid"] = process.pid
        state["heartbeat_at"] = _now()
        _atomic_json(state_path, state)

        start_mono = time.monotonic()
        last_activity_mono = start_mono
        last_heartbeat_mono = start_mono
        signature = _process_activity_signature(process.pid, log_path)

        try:
            while True:
                rc = process.poll()
                now_mono = time.monotonic()
                current_signature = _process_activity_signature(process.pid, log_path)
                if current_signature != signature:
                    signature = current_signature
                    last_activity_mono = now_mono
                    state["last_activity_at"] = _now()

                if now_mono - last_heartbeat_mono >= heartbeat_seconds:
                    state["heartbeat_at"] = _now()
                    state["idle_seconds"] = round(now_mono - last_activity_mono, 1)
                    state["elapsed_seconds"] = round(now_mono - start_mono, 1)
                    _atomic_json(state_path, state)
                    last_heartbeat_mono = now_mono

                if rc is not None:
                    state["exit_code"] = rc
                    state["finished_at"] = _now()
                    state["heartbeat_at"] = _now()
                    if rc == 0:
                        state["status"] = "PASS"
                        state["phase"] = "COMPLETE"
                        state["reason"] = None
                        outcome = "PASS"
                    else:
                        state["status"] = "FAILED"
                        state["phase"] = "CODEX_NONZERO_EXIT"
                        state["reason"] = f"CODEX_EXIT_{rc}"
                        outcome = "FAILED"
                    _atomic_json(state_path, state)
                    return outcome, state

                if now_mono - start_mono >= wall_seconds:
                    _terminate_group(process)
                    state.update(
                        status="WALL_TIMEOUT",
                        phase="TERMINATED",
                        finished_at=_now(),
                        heartbeat_at=_now(),
                        reason=f"NO_COMPLETION_WITHIN_{wall_seconds}_SECONDS",
                    )
                    _atomic_json(state_path, state)
                    return "WALL_TIMEOUT", state

                if now_mono - last_activity_mono >= inactivity_seconds:
                    _terminate_group(process)
                    state.update(
                        status="STALLED",
                        phase="TERMINATED",
                        finished_at=_now(),
                        heartbeat_at=_now(),
                        reason=f"NO_PROCESS_OR_OUTPUT_ACTIVITY_FOR_{inactivity_seconds}_SECONDS",
                    )
                    _atomic_json(state_path, state)
                    return "STALLED", state

                time.sleep(poll_seconds)
        except BaseException:
            _terminate_group(process)
            raise


def _acquire_lock(lock_path: Path):
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    handle = lock_path.open("a+")
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        return None
    return handle


def _read_prompt(args: argparse.Namespace) -> str:
    if args.prompt is not None:
        value = args.prompt
    elif not sys.stdin.isatty():
        value = sys.stdin.read()
    else:
        raise SystemExit("PROMPT_REQUIRED")
    if not value.strip():
        raise SystemExit("PROMPT_REQUIRED")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run novel-repository Codex maintenance in fresh bounded sessions with checkpointing."
    )
    parser.add_argument("--repo", default="/home/admin/chatgpt-novel-production-system")
    parser.add_argument("--label", default="maintenance")
    parser.add_argument("--prompt")
    parser.add_argument("--codex-bin", default=str(DEFAULT_CODEX))
    parser.add_argument("--state-root", default=str(DEFAULT_STATE_ROOT))
    parser.add_argument("--inactivity-seconds", type=int, default=DEFAULT_INACTIVITY_SECONDS)
    parser.add_argument("--wall-seconds", type=int, default=DEFAULT_WALL_SECONDS)
    parser.add_argument("--heartbeat-seconds", type=int, default=DEFAULT_HEARTBEAT_SECONDS)
    parser.add_argument("--poll-seconds", type=float, default=DEFAULT_POLL_SECONDS)
    parser.add_argument("--max-attempts", type=int, default=DEFAULT_MAX_ATTEMPTS)
    parser.add_argument("--model")
    parser.add_argument("--status", action="store_true")
    return parser


def main() -> int:
    args = _parser().parse_args()
    state_root = Path(args.state_root).expanduser().resolve()
    state_path = state_root / "status.json"

    if args.status:
        try:
            print(state_path.read_text(encoding="utf-8"), end="")
        except OSError:
            print(json.dumps({"status": "NOT_FOUND", "state_path": str(state_path)}, ensure_ascii=False))
        return 0

    if args.inactivity_seconds < 30:
        raise SystemExit("INACTIVITY_SECONDS_MUST_BE_AT_LEAST_30")
    if args.wall_seconds <= args.inactivity_seconds:
        raise SystemExit("WALL_SECONDS_MUST_EXCEED_INACTIVITY_SECONDS")
    if args.max_attempts not in {1, 2}:
        raise SystemExit("MAX_ATTEMPTS_MUST_BE_1_OR_2")
    if args.heartbeat_seconds < 1 or args.poll_seconds <= 0:
        raise SystemExit("INVALID_HEARTBEAT_OR_POLL_INTERVAL")

    repo = Path(args.repo).expanduser().resolve()
    codex_bin = Path(args.codex_bin).expanduser().resolve()
    if not (repo / ".git").exists():
        raise SystemExit(f"GIT_REPOSITORY_REQUIRED:{repo}")
    if not codex_bin.is_file():
        raise SystemExit(f"CODEX_BINARY_MISSING:{codex_bin}")

    prompt = _read_prompt(args)
    label = _safe_label(args.label)
    lock = _acquire_lock(state_root / "guard.lock")
    if lock is None:
        payload = {
            "schema_version": "1.0",
            "status": "BUSY",
            "reason": "ANOTHER_NOVEL_CODEX_MAINTENANCE_TASK_IS_RUNNING",
            "state_path": str(state_path),
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 3

    try:
        final_state: dict[str, Any] = {}
        for attempt in range(1, args.max_attempts + 1):
            checkpoint = _checkpoint(repo, state_root, label=label, attempt=attempt)
            if attempt > 1:
                retry_state = {
                    "schema_version": "1.0",
                    "guard": "NOVEL_CODEX_FRESH_EXEC_WATCHDOG_V1",
                    "status": "RETRYING",
                    "phase": "FRESH_SESSION_AFTER_STALL",
                    "repo": str(repo),
                    "label": label,
                    "attempt": attempt,
                    "checkpoint": str(checkpoint),
                    "heartbeat_at": _now(),
                    "reason": "PREVIOUS_ATTEMPT_STALLED_OR_TIMED_OUT",
                }
                _atomic_json(state_path, retry_state)
            outcome, final_state = _run_attempt(
                codex_bin=codex_bin,
                repo=repo,
                state_path=state_path,
                state_root=state_root,
                label=label,
                prompt=_guarded_prompt(prompt, retry=attempt > 1),
                attempt=attempt,
                checkpoint=checkpoint,
                inactivity_seconds=args.inactivity_seconds,
                wall_seconds=args.wall_seconds,
                heartbeat_seconds=args.heartbeat_seconds,
                poll_seconds=args.poll_seconds,
                model=args.model,
            )
            if outcome == "PASS":
                break
            if outcome not in {"STALLED", "WALL_TIMEOUT"}:
                break
            if attempt == args.max_attempts:
                final_state["status"] = "FAILED_STALLED"
                final_state["phase"] = "FRESH_RETRY_EXHAUSTED"
                final_state["heartbeat_at"] = _now()
                final_state["reason"] = (
                    "FRESH_RETRY_EXHAUSTED_AFTER_STALL"
                    if outcome == "STALLED"
                    else "FRESH_RETRY_EXHAUSTED_AFTER_WALL_TIMEOUT"
                )
                _atomic_json(state_path, final_state)

        print(json.dumps(final_state, ensure_ascii=False, indent=2))
        return 0 if final_state.get("status") == "PASS" else 2
    finally:
        fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        lock.close()


if __name__ == "__main__":
    raise SystemExit(main())
