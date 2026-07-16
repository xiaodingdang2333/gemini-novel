#!/usr/bin/env python3
"""Sequentially orchestrate directional novel sample acquisition tasks.

The coordinator does not download content. It emits one standard sample request
at a time for the existing sample worker, and advances only after the current
direction has one effective result at the exact required material scope.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

TERMINAL_CHILD_STATUSES = {
    "completed",
    "failed",
    "manual_material_required",
    "partially_completed",
}


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    temporary.replace(path)


def child_id(task_id: str, direction_id: str) -> str:
    return f"{task_id}-{direction_id}"


def build_child_request(task: dict[str, Any], direction: dict[str, Any]) -> dict[str, Any]:
    scope = direction["material_scope"]
    request: dict[str, Any] = {
        "schema_version": "1.2",
        "request_id": child_id(task["task_id"], direction["direction_id"]),
        "status": "pending",
        "created_at": now_iso(),
        "requested_by": task["requested_by"],
        "requesting_book_branch": "main",
        "target_platform": task["target_platform"],
        "genre": f"{direction['direction_id']} {direction['name']}",
        "research_purpose": (
            f"Parent directional task {task['task_id']}. "
            f"Functional duty: {direction['functional_duty']} "
            "Try the five candidates strictly in listed order and stop after the first "
            "identity-verified, quality-cleared result at the required material scope. "
            "If a candidate fails, continue to the next candidate in this same direction. "
            "Do not treat another direction as satisfying this request. "
            f"Required material scope: {scope}. Reason: {direction['material_scope_reason']}"
        ),
        "priority": "urgent",
        "min_effective_samples": 1,
        "max_attempts": 5,
        "fallback_round": 0,
        "parent_request_id": task["task_id"],
        "analysis_engine": "server_codex",
        "allow_codex": True,
        "codex_scope": "packet_deep_teardown",
        "material_scope": scope,
        "acquisition_provider": "auto",
        "legal_access_basis": "user_authorized_material",
        "automation_allowed": True,
        "books": [],
    }
    if scope == "key_chapter_packet":
        request.update(
            {
                "packet_front_chapters": 6,
                "packet_middle_chapters": 2,
                "packet_tail_chapters": 2,
                "packet_chapter_concurrency": 4,
            }
        )

    for candidate in direction["candidates"]:
        request["books"].append(
            {
                "title": candidate["title"],
                "author": candidate["author"],
                "channel": candidate["channel"],
                "identity_confidence": candidate["identity_confidence"],
                "legal_access_basis": "user_authorized_material",
                "automation_allowed": True,
                "source_hint": (
                    "Use official public content or a publicly accessible third-party source. "
                    "Verify title, author, opening identity and large-scale text quality."
                ),
                "notes": candidate.get("notes", ""),
            }
        )
    return request


def effective_book_for_direction(
    child_status: dict[str, Any], required_scope: str
) -> dict[str, Any] | None:
    for book in child_status.get("books", []):
        if book.get("quality_status") != "effective":
            continue
        if book.get("material_scope") != required_scope:
            continue
        if required_scope == "full_authorized_text":
            if book.get("acquisition_status") not in {"downloaded", "teardown_ready"}:
                continue
            # A key-chapter Packet never satisfies a full-book direction.
            if not book.get("teardown_path"):
                continue
        else:
            if book.get("acquisition_status") not in {"packet_ready", "teardown_ready"}:
                continue
            if not book.get("packet_path") and not book.get("teardown_path"):
                continue
        if book.get("packet_git_push_status") not in {None, "pushed"}:
            continue
        return book
    return None


def default_parent_status(task: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "task_id": task["task_id"],
        "status": "running",
        "updated_at": now_iso(),
        "current_direction_index": 0,
        "required_direction_count": len(task["directions"]),
        "completed_direction_count": 0,
        "directions": [
            {
                "direction_id": direction["direction_id"],
                "name": direction["name"],
                "required_material_scope": direction["material_scope"],
                "status": "waiting",
                "child_request_id": child_id(task["task_id"], direction["direction_id"]),
            }
            for direction in task["directions"]
        ],
    }


def git_commit(repo: Path, paths: list[Path], message: str, push: bool) -> None:
    relative_paths = [str(path.relative_to(repo)) for path in paths]
    subprocess.run(["git", "add", "--", *relative_paths], cwd=repo, check=True)
    diff = subprocess.run(
        ["git", "diff", "--cached", "--quiet"], cwd=repo, check=False
    )
    if diff.returncode == 0:
        return
    subprocess.run(["git", "commit", "-m", message], cwd=repo, check=True)
    if push:
        subprocess.run(["git", "push"], cwd=repo, check=True)


def run(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    task_path = repo / "sample-orchestrations" / "pending" / f"{args.task_id}.json"
    if not task_path.exists():
        raise FileNotFoundError(f"Directional task not found: {task_path}")

    task = read_json(task_path)
    result_path = (
        repo / "sample-orchestrations" / "results" / args.task_id / "status.json"
    )
    parent_status = read_json(result_path) if result_path.exists() else default_parent_status(task)
    changed: list[Path] = []
    directions = task["directions"]

    for index, direction in enumerate(directions):
        direction_state = parent_status["directions"][index]
        if direction_state["status"] == "completed":
            continue

        parent_status["current_direction_index"] = index
        request_id = child_id(task["task_id"], direction["direction_id"])
        child_request_path = repo / "sample-requests" / "pending" / f"{request_id}.json"
        child_result_path = repo / "sample-results" / request_id / "status.json"

        if child_result_path.exists():
            child_status = read_json(child_result_path)
            effective = effective_book_for_direction(child_status, direction["material_scope"])
            if effective is not None:
                teardown_path = effective.get("teardown_path")
                if not teardown_path:
                    codex = child_status.get("server_codex_deep_teardown")
                    if isinstance(codex, dict) and codex.get("status") == "completed":
                        teardown_path = codex.get("teardown_path")
                direction_state.update(
                    {
                        "status": "completed",
                        "completed_at": now_iso(),
                        "effective_title": effective["title"],
                        "effective_author": effective["author"],
                        "material_scope": effective["material_scope"],
                        "packet_path": effective.get("packet_path"),
                        "teardown_path": teardown_path,
                    }
                )
                parent_status["completed_direction_count"] = sum(
                    1 for item in parent_status["directions"]
                    if item["status"] == "completed"
                )
                continue

            if child_status.get("status") in TERMINAL_CHILD_STATUSES:
                direction_state.update(
                    {
                        "status": "manual_material_required",
                        "manual_material_required_at": now_iso(),
                        "manual_material_reason": (
                            "All five candidates failed, or no result matched required scope "
                            f"{direction['material_scope']}."
                        ),
                    }
                )
                # A failed direction is never allowed to satisfy another one,
                # but it also must not idle later independent directions while
                # waiting for a human-supplied complete text.
                continue

            direction_state["status"] = "running"
            direction_state["child_status"] = child_status.get("status", "unknown")
            parent_status["updated_at"] = now_iso()
            if args.execute:
                write_json(result_path, parent_status)
                changed.append(result_path)
            break

        if not child_request_path.exists():
            direction_state["status"] = "queued"
            direction_state["queued_at"] = now_iso()
            if args.execute:
                write_json(child_request_path, build_child_request(task, direction))
                changed.append(child_request_path)

        parent_status["status"] = "running"
        parent_status["updated_at"] = now_iso()
        if args.execute:
            write_json(result_path, parent_status)
            changed.append(result_path)
        break
    else:
        completed_count = sum(1 for item in parent_status["directions"] if item["status"] == "completed")
        parent_status["completed_direction_count"] = completed_count
        parent_status["updated_at"] = now_iso()
        if completed_count == len(directions):
            parent_status["status"] = "completed"
            parent_status["completed_at"] = now_iso()
        else:
            parent_status["status"] = "manual_material_required"
            parent_status["manual_direction_ids"] = [
                item["direction_id"] for item in parent_status["directions"]
                if item.get("status") == "manual_material_required"
            ]
        if args.execute:
            write_json(result_path, parent_status)
            changed.append(result_path)

    if args.execute and args.git_commit and changed:
        git_commit(
            repo,
            list(dict.fromkeys(changed)),
            f"sample(orchestrator): advance {args.task_id}",
            args.git_push,
        )

    print(json.dumps(parent_status, ensure_ascii=False, indent=2))
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--git-commit", action="store_true")
    parser.add_argument("--git-push", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    try:
        raise SystemExit(run(parse_args()))
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        raise
