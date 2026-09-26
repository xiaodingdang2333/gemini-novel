from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .isolated_review_resilience import run_resilient_isolated_review
from .project_requirements import collect_project_requirements
from .quality_extension_common import _load_chapters
from .quality_policy_rebaseline import _formal_paths
from .workflow_400_cycle import is_four_zero


HEARTBEAT_SECONDS = 10
ACTIVE_STATUSES = {"STARTING", "RUNNING"}
FINAL_STATUSES = {"PASS", "BLOCKED", "BUSY", "FAILED"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _state_root() -> Path:
    configured = os.environ.get("NOVEL_REVIEW_JOB_STATE_DIR", "").strip()
    breaker = os.environ.get("NOVEL_ISOLATED_REVIEW_BREAKER_STATE", "").strip()
    if configured:
        root = Path(configured)
    elif breaker:
        root = Path(breaker).parent / "review-jobs"
    else:
        root = Path("/tmp/novel-production-review-jobs")
    root.mkdir(parents=True, exist_ok=True)
    return root


def _job_key(project_root: Path, start: int, end: int) -> str:
    payload = json.dumps(
        {"project_root": str(project_root.resolve()), "start": start, "end": end},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:20]


def _job_paths(project_root: Path, start: int, end: int) -> tuple[Path, Path, Path]:
    root = _state_root() / _job_key(project_root, start, end)
    root.mkdir(parents=True, exist_ok=True)
    return root / "status.json", root / "worker.log", root / "launch.lock"


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _pid_alive(pid: Any) -> bool:
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _base_status(
    *, project_root: Path, start: int, end: int, review_reason: str, pid: int | None,
) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "job_type": "ISOLATED_REVIEW_BACKGROUND_JOB",
        "job_key": _job_key(project_root, start, end),
        "project_root": str(project_root.resolve()),
        "range": f"CH{start:03d}_CH{end:03d}",
        "review_reason": review_reason,
        "pid": pid,
        "status": "STARTING",
        "phase": "LAUNCHING",
        "started_at": _now(),
        "heartbeat_at": _now(),
        "finished_at": None,
        "reasons": [],
        "evidence": None,
    }


def _write_phase(path: Path, payload: dict[str, Any], *, status: str, phase: str) -> None:
    payload["status"] = status
    payload["phase"] = phase
    payload["heartbeat_at"] = _now()
    _atomic_json(path, payload)


def _heartbeat(path: Path, payload: dict[str, Any], stop: threading.Event) -> None:
    while not stop.wait(HEARTBEAT_SECONDS):
        if payload.get("status") not in ACTIVE_STATUSES:
            return
        payload["heartbeat_at"] = _now()
        _atomic_json(path, payload)


def _load_review_inputs(project_root: Path, start: int, end: int):
    manifest_path = project_root / "工程元数据/AUTOMATION_MANIFEST.json"
    state_path = project_root / "工程元数据/PROJECT_STATE.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    formal_directory = str(manifest.get("formal_directory") or "正文")
    requirements = collect_project_requirements(project_root=project_root, manifest=manifest)
    chapters = _load_chapters(_formal_paths(project_root, formal_directory, start, end))
    return manifest, state, formal_directory, requirements, chapters


def run_worker(
    *, project_root: Path, start: int, end: int, review_reason: str,
) -> dict[str, Any]:
    status_path, _, _ = _job_paths(project_root, start, end)
    payload = _base_status(
        project_root=project_root,
        start=start,
        end=end,
        review_reason=review_reason,
        pid=os.getpid(),
    )
    _write_phase(status_path, payload, status="RUNNING", phase="PREPARING_REVIEW")
    stop = threading.Event()
    beat = threading.Thread(target=_heartbeat, args=(status_path, payload, stop), daemon=True)
    beat.start()
    try:
        manifest, state, formal_directory, requirements, chapters = _load_review_inputs(
            project_root, start, end
        )
        _write_phase(status_path, payload, status="RUNNING", phase="LUNA_MAX_REVIEW")
        reasons, evidence = run_resilient_isolated_review(
            project_root=project_root,
            chapters=chapters,
            requirements=requirements,
            receipt_directory=str(manifest.get("receipt_directory") or "audits"),
            review_reason=review_reason,
            four_zero_project=is_four_zero(manifest, state),
            formal_directory=formal_directory,
        )
        payload["reasons"] = reasons
        payload["evidence"] = evidence
        if not reasons:
            final_status, phase = "PASS", "COMPLETE"
        elif reasons in (["REVIEW_GLOBAL_BUSY"], ["DUPLICATE_REVIEW_IN_PROGRESS"]):
            final_status, phase = "BUSY", "NOT_STARTED"
        else:
            final_status, phase = "BLOCKED", "COMPLETE_WITH_REASONS"
        payload["finished_at"] = _now()
        _write_phase(status_path, payload, status=final_status, phase=phase)
        return payload
    except Exception as exc:
        payload["reasons"] = [f"REVIEW_JOB_EXCEPTION:{type(exc).__name__}:{exc}"]
        payload["finished_at"] = _now()
        _write_phase(status_path, payload, status="FAILED", phase="CRASHED")
        return payload
    finally:
        stop.set()
        beat.join(timeout=1)


def launch_job(
    *, project_root: Path, start: int, end: int, review_reason: str,
) -> dict[str, Any]:
    status_path, log_path, lock_path = _job_paths(project_root, start, end)
    with lock_path.open("a+") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        current = _read_json(status_path)
        if current and current.get("status") in ACTIVE_STATUSES and _pid_alive(current.get("pid")):
            return {"launch": "ALREADY_RUNNING", **current}

        repo_root = Path(__file__).resolve().parents[2]
        command = [
            sys.executable,
            "-m",
            "scripts.novel_automation.isolated_review_job",
            "worker",
            "--project-root",
            str(project_root),
            "--start",
            str(start),
            "--end",
            str(end),
            "--review-reason",
            review_reason,
        ]
        env = dict(os.environ)
        existing_pythonpath = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = (
            str(repo_root) if not existing_pythonpath else f"{repo_root}:{existing_pythonpath}"
        )
        log = log_path.open("ab", buffering=0)
        try:
            child = subprocess.Popen(
                command,
                cwd=repo_root,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                start_new_session=True,
                close_fds=True,
            )
        finally:
            log.close()
        payload = _base_status(
            project_root=project_root,
            start=start,
            end=end,
            review_reason=review_reason,
            pid=child.pid,
        )
        _atomic_json(status_path, payload)
        return {"launch": "STARTED", **payload}


def read_status(*, project_root: Path, start: int, end: int) -> dict[str, Any]:
    status_path, log_path, _ = _job_paths(project_root, start, end)
    payload = _read_json(status_path)
    if payload is None:
        return {
            "status": "NOT_FOUND",
            "job_key": _job_key(project_root, start, end),
            "status_path": str(status_path),
            "log_path": str(log_path),
        }
    if payload.get("status") in ACTIVE_STATUSES and not _pid_alive(payload.get("pid")):
        payload["status"] = "FAILED"
        payload["phase"] = "WORKER_EXITED"
        payload["finished_at"] = _now()
        payload["heartbeat_at"] = _now()
        payload["reasons"] = ["REVIEW_JOB_WORKER_NOT_RUNNING"]
        _atomic_json(status_path, payload)
    return {**payload, "status_path": str(status_path), "log_path": str(log_path)}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("start", "status", "worker"))
    parser.add_argument("--project-root", required=True)
    parser.add_argument("--start", required=True, type=int)
    parser.add_argument("--end", required=True, type=int)
    parser.add_argument("--review-reason", default="BACKGROUND_ISOLATED_REVIEW")
    return parser


def main() -> int:
    args = _parser().parse_args()
    project_root = Path(args.project_root).resolve()
    if args.start < 1 or args.end < args.start:
        raise SystemExit("INVALID_CHAPTER_RANGE")
    if args.action == "start":
        payload = launch_job(
            project_root=project_root,
            start=args.start,
            end=args.end,
            review_reason=args.review_reason,
        )
    elif args.action == "status":
        payload = read_status(project_root=project_root, start=args.start, end=args.end)
    else:
        payload = run_worker(
            project_root=project_root,
            start=args.start,
            end=args.end,
            review_reason=args.review_reason,
        )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
