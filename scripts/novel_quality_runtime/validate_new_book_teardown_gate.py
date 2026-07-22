#!/usr/bin/env python3
"""Fail-closed validator for the 2.2-LTS new-book teardown 5N gate."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from novel_teardown_5n_task import TaskFormatError, load_task  # noqa: E402


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"JSON root must be object: {path}")
    return value


def fail(code: str, message: str, **details: Any) -> int:
    payload: dict[str, Any] = {"status": "FAIL", "error_code": code, "message": message}
    if details:
        payload["details"] = details
    print(json.dumps(payload, ensure_ascii=False))
    return 2


def repo_path(value: Any, repo: Path, field: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} missing")
    path = Path(value)
    return path if path.is_absolute() else repo / path


def validate_effective_book(book: Any, repo: Path, direction_id: str, index: int) -> str | None:
    if not isinstance(book, dict):
        return f"{direction_id} effective_books[{index}] is not object"
    title = book.get("title")
    author = book.get("author")
    if not isinstance(title, str) or not title.strip() or not isinstance(author, str) or not author.strip():
        return f"{direction_id} effective_books[{index}] missing title/author"
    if book.get("quality_status", "effective") != "effective":
        return f"《{title}》—作者：{author} quality_status is not effective"
    if book.get("teardown_validation_status", "passed") != "passed":
        return f"《{title}》—作者：{author} teardown validation not passed"
    if book.get("kb_merge_eligible", True) is not True:
        return f"《{title}》—作者：{author} kb_merge_eligible is not true"
    try:
        teardown_path = repo_path(book.get("teardown_path"), repo, "teardown_path")
    except ValueError as exc:
        return f"《{title}》—作者：{author} {exc}"
    if not teardown_path.is_file():
        return f"《{title}》—作者：{author} teardown file missing: {teardown_path}"
    packet_value = book.get("packet_path")
    if packet_value:
        packet_path = repo_path(packet_value, repo, "packet_path")
        if not packet_path.exists():
            return f"《{title}》—作者：{author} packet missing: {packet_path}"
    if book.get("web_readable") is False:
        return f"《{title}》—作者：{author} is not web readable"
    return None


def validate_collision_matrix(path: Path, expected_task_id: str | None) -> str | None:
    if not path.is_file():
        return "structural collision matrix missing"
    try:
        matrix = read_json(path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return f"collision matrix invalid JSON: {exc}"
    if matrix.get("status") not in {"PASS", "COMPLETED", "completed"}:
        return "collision matrix status is not PASS/COMPLETED"
    if expected_task_id and matrix.get("task_id") not in {None, expected_task_id}:
        return "collision matrix task_id does not match teardown task"
    decision = matrix.get("decision") or matrix.get("final_decision")
    if decision not in {"KEEP", "REBUILD", "DISCARD", "保留", "重构", "废弃"}:
        return "collision matrix missing KEEP/REBUILD/DISCARD decision"
    if not matrix.get("directions") and not matrix.get("comparisons") and not matrix.get("collision_items"):
        return "collision matrix has no direction/comparison/collision evidence"
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--task", type=Path)
    parser.add_argument("--result", type=Path)
    parser.add_argument("--reuse-receipt", type=Path)
    parser.add_argument("--collision-matrix", type=Path, required=True)
    args = parser.parse_args()
    repo = args.repo.resolve()
    expected_task_id: str | None = None

    if args.reuse_receipt:
        receipt_path = args.reuse_receipt if args.reuse_receipt.is_absolute() else repo / args.reuse_receipt
        if not receipt_path.is_file():
            return fail("TEARDOWN_REUSE_VALIDATION_MISSING_OR_FAILED", "reuse receipt missing")
        try:
            receipt = read_json(receipt_path)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            return fail("TEARDOWN_REUSE_VALIDATION_MISSING_OR_FAILED", f"reuse receipt invalid: {exc}")
        if receipt.get("status") != "PASS":
            return fail("TEARDOWN_REUSE_VALIDATION_MISSING_OR_FAILED", "reuse receipt not PASS")
        required = ["reused_books", "reused_data", "applicability_reason", "remaining_gaps"]
        missing = [field for field in required if not receipt.get(field)]
        if missing:
            return fail("TEARDOWN_REUSE_VALIDATION_MISSING_OR_FAILED", "reuse receipt missing required evidence", missing_fields=missing)
        books = receipt.get("reused_books")
        if not isinstance(books, list) or not all(isinstance(item, dict) and item.get("title") and item.get("author") for item in books):
            return fail("TEARDOWN_REUSE_VALIDATION_MISSING_OR_FAILED", "reused_books must contain title and author")
        expected_task_id = receipt.get("task_id")
    else:
        if not args.task:
            return fail("TEARDOWN_TASK_MISSING", "canonical 5N task missing")
        if not args.result:
            return fail("TEARDOWN_DIRECTION_QUOTA_INCOMPLETE", "parent result missing")
        task_path = args.task if args.task.is_absolute() else repo / args.task
        result_path = args.result if args.result.is_absolute() else repo / args.result
        if not task_path.is_file():
            return fail("TEARDOWN_TASK_MISSING", f"task missing: {task_path}")
        if not result_path.is_file():
            return fail("TEARDOWN_DIRECTION_QUOTA_INCOMPLETE", f"result missing: {result_path}")
        try:
            task = load_task(task_path)
        except (TaskFormatError, OSError, json.JSONDecodeError) as exc:
            return fail("TEARDOWN_TASK_SCHEMA_INVALID", str(exc))
        try:
            result = read_json(result_path)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            return fail("TEARDOWN_DIRECTION_QUOTA_INCOMPLETE", f"result invalid: {exc}")
        expected_task_id = task.task_id
        if result.get("task_id") != task.task_id:
            return fail("TEARDOWN_RESULT_TASK_MISMATCH", "result task_id does not match task")
        if result.get("status") != "completed":
            return fail("TEARDOWN_DIRECTION_QUOTA_INCOMPLETE", "parent result not completed")
        states = {item.get("direction_id"): item for item in result.get("directions", []) if isinstance(item, dict)}
        accepted_identities: set[tuple[str, str]] = set()
        for direction in task.directions:
            state = states.get(direction.direction_id)
            if not isinstance(state, dict):
                return fail("TEARDOWN_DIRECTION_QUOTA_INCOMPLETE", f"{direction.direction_id} result missing")
            if state.get("status") != "completed":
                return fail("TEARDOWN_DIRECTION_QUOTA_INCOMPLETE", f"{direction.direction_id} not completed")
            books = state.get("effective_books")
            if not isinstance(books, list) or len(books) < direction.required_effective_books:
                return fail("TEARDOWN_DIRECTION_QUOTA_INCOMPLETE", f"{direction.direction_id} effective book quota incomplete")
            for index, book in enumerate(books[: direction.required_effective_books], start=1):
                error = validate_effective_book(book, repo, direction.direction_id, index)
                if error:
                    return fail("TEARDOWN_EFFECTIVE_BOOK_EVIDENCE_INVALID", error)
                identity = (book["title"], book["author"])
                if identity in accepted_identities:
                    return fail("TEARDOWN_CROSS_DIRECTION_DUPLICATE", f"duplicate effective book across directions: {identity}")
                accepted_identities.add(identity)

    collision_path = args.collision_matrix if args.collision_matrix.is_absolute() else repo / args.collision_matrix
    collision_error = validate_collision_matrix(collision_path, expected_task_id)
    if collision_error:
        return fail("STRUCTURAL_COLLISION_MATRIX_INVALID", collision_error)

    print(json.dumps({"status": "PASS", "gate": "NEW_BOOK_TEARDOWN_5N_GATE_20260722", "task_id": expected_task_id}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
