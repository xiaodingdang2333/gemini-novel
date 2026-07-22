#!/usr/bin/env python3
"""Quota-aware parent orchestrator for canonical 5N teardown tasks."""
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from novel_teardown_5n_task import Teardown5NTask, build_child_request, load_task

TERMINAL = {"completed", "failed", "manual_material_required", "partially_completed"}


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    temp.replace(path)


def effective_books(child_status: dict[str, Any], required_scope: str) -> list[dict[str, Any]]:
    accepted: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for book in child_status.get("books", []):
        identity = (str(book.get("title", "")), str(book.get("author", "")))
        if identity in seen:
            continue
        if book.get("quality_status") != "effective":
            continue
        if book.get("material_scope") != required_scope:
            continue
        if book.get("teardown_validation_status") != "passed":
            continue
        if book.get("kb_merge_eligible") is not True:
            continue
        if not book.get("teardown_path"):
            continue
        if required_scope == "key_chapter_packet" and not book.get("packet_path"):
            continue
        if book.get("packet_git_push_status") not in {None, "pushed"}:
            continue
        if book.get("web_readable") is False:
            continue
        accepted.append(book)
        seen.add(identity)
    return accepted


def initial_status(task: Teardown5NTask) -> dict[str, Any]:
    return {
        "schema_version": "2.1",
        "task_type": "novel_teardown_5n_result",
        "task_id": task.task_id,
        "status": "running",
        "updated_at": now_iso(),
        "direction_count": task.direction_count,
        "candidate_count": task.candidate_count,
        "required_effective_count": task.required_effective_count,
        "completed_direction_count": 0,
        "directions": [
            {
                "direction_id": direction.direction_id,
                "name": direction.name,
                "status": "waiting",
                "required_effective_books": direction.required_effective_books,
                "candidate_count": len(direction.candidates),
                "attempted_candidate_count": 0,
                "effective_book_count": 0,
                "remaining_effective_books": direction.required_effective_books,
                "effective_books": [],
                "child_request_id": f"{task.task_id}-{direction.direction_id}",
            }
            for direction in task.directions
        ],
    }


def commit(repo: Path, paths: list[Path], message: str, push: bool) -> None:
    if not paths:
        return
    relative = [str(path.relative_to(repo)) for path in paths]
    subprocess.run(["git", "add", "--", *relative], cwd=repo, check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=repo).returncode == 0:
        return
    subprocess.run(["git", "commit", "-m", message], cwd=repo, check=True)
    if push:
        subprocess.run(["git", "push"], cwd=repo, check=True)


def run(repo: Path, task_id: str, execute: bool, push: bool) -> int:
    task_path = repo / "sample-orchestrations" / "pending" / f"{task_id}.json"
    task = load_task(task_path)
    result_path = repo / "sample-orchestrations" / "results" / task_id / "status.json"
    parent = read_json(result_path) if result_path.exists() else initial_status(task)
    changed: list[Path] = []

    for index, direction in enumerate(task.directions):
        state = parent["directions"][index]
        if state.get("status") == "completed":
            continue

        child_id = f"{task.task_id}-{direction.direction_id}"
        child_request_path = repo / "sample-requests" / "pending" / f"{child_id}.json"
        child_result_path = repo / "sample-results" / child_id / "status.json"

        if not child_request_path.exists():
            state["status"] = "queued"
            state["queued_at"] = now_iso()
            if execute:
                write_json(child_request_path, build_child_request(task, direction))
                changed.append(child_request_path)
        elif child_result_path.exists():
            child = read_json(child_result_path)
            accepted = effective_books(child, direction.material_scope)
            accepted = accepted[: direction.required_effective_books]
            attempted = child.get("attempted_candidate_count")
            if not isinstance(attempted, int):
                attempted = len(child.get("books", []))
            state.update(
                {
                    "attempted_candidate_count": attempted,
                    "effective_book_count": len(accepted),
                    "remaining_effective_books": max(0, direction.required_effective_books - len(accepted)),
                    "effective_books": [
                        {
                            "title": book.get("title"),
                            "author": book.get("author"),
                            "packet_path": book.get("packet_path"),
                            "teardown_path": book.get("teardown_path"),
                        }
                        for book in accepted
                    ],
                }
            )
            if len(accepted) >= direction.required_effective_books:
                state["status"] = "completed"
                state["completed_at"] = now_iso()
            elif child.get("status") in TERMINAL:
                state["status"] = "manual_material_required"
                state["manual_material_reason"] = (
                    f"Direction requires {direction.required_effective_books} effective books but only "
                    f"{len(accepted)} passed after up to {len(direction.candidates)} candidates."
                )
            else:
                state["status"] = "running"
        else:
            state["status"] = "queued"

        parent["updated_at"] = now_iso()
        if state.get("status") != "completed":
            break

    completed = sum(1 for item in parent["directions"] if item.get("status") == "completed")
    parent["completed_direction_count"] = completed
    if completed == task.direction_count:
        parent["status"] = "completed"
        parent["completed_at"] = now_iso()
    elif any(item.get("status") == "manual_material_required" for item in parent["directions"]):
        parent["status"] = "manual_material_required"
        parent["manual_direction_ids"] = [item["direction_id"] for item in parent["directions"] if item.get("status") == "manual_material_required"]
    else:
        parent["status"] = "running"

    if execute:
        write_json(result_path, parent)
        changed.append(result_path)
        commit(repo, changed, f"orchestrate 5N teardown {task_id}", push)
    else:
        print(json.dumps(parent, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=".")
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--push", action="store_true")
    args = parser.parse_args()
    return run(Path(args.repo).resolve(), args.task_id, args.execute, args.push)


if __name__ == "__main__":
    raise SystemExit(main())
