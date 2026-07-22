#!/usr/bin/env python3
"""Canonical parser and validator for novel teardown 5N tasks.

5N means:
- N independent research directions;
- exactly five ordered candidate books in each direction;
- exactly one effective teardown required in every direction;
- no cross-direction substitution;
- stop trying candidates in a direction after the first effective result.

All server-side teardown workers and orchestrators should import this module rather
than parsing task JSON ad hoc.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

TASK_SCHEMA_VERSION = "2.0"
TASK_TYPE = "novel_teardown_5n"
CANDIDATES_PER_DIRECTION = 5
REQUIRED_EFFECTIVE_PER_DIRECTION = 1
VALID_MATERIAL_SCOPES = {"key_chapter_packet", "full_authorized_text"}
VALID_STATUSES = {
    "pending",
    "running",
    "partially_completed",
    "completed",
    "manual_material_required",
    "failed",
}


class TaskFormatError(ValueError):
    """Raised when a task violates the canonical 5N format."""


@dataclass(frozen=True)
class Candidate:
    rank: int
    title: str
    author: str
    channel: str
    identity_confidence: str
    legal_access_basis: str
    automation_allowed: bool
    source_hint: str = ""
    source_url: str = ""
    notes: str = ""


@dataclass(frozen=True)
class Direction:
    direction_id: str
    name: str
    functional_duty: str
    research_questions: tuple[str, ...]
    material_scope: str
    material_scope_reason: str
    full_text_required: bool
    required_teardown_fields: tuple[str, ...]
    candidates: tuple[Candidate, ...]
    packet_plan: dict[str, int]


@dataclass(frozen=True)
class Teardown5NTask:
    raw: dict[str, Any]
    task_id: str
    status: str
    requested_by: str
    execution_origin: str
    session_owner: str
    target_platform: str
    genre: str
    research_purpose: str
    priority: str
    directions: tuple[Direction, ...]

    @property
    def direction_count(self) -> int:
        return len(self.directions)

    @property
    def candidate_count(self) -> int:
        return self.direction_count * CANDIDATES_PER_DIRECTION

    @property
    def required_effective_count(self) -> int:
        return self.direction_count * REQUIRED_EFFECTIVE_PER_DIRECTION


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise TaskFormatError(message)


def _require_str(value: Any, field: str) -> str:
    _require(isinstance(value, str) and value.strip() != "", f"{field} must be a non-empty string")
    return value


def _require_string_list(value: Any, field: str) -> tuple[str, ...]:
    _require(isinstance(value, list) and value, f"{field} must be a non-empty array")
    result: list[str] = []
    for index, item in enumerate(value, start=1):
        result.append(_require_str(item, f"{field}[{index}]") )
    return tuple(result)


def load_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        raise TaskFormatError(f"Invalid JSON in {path}: {exc}") from exc
    _require(isinstance(data, dict), "task root must be an object")
    return data


def parse_candidate(raw: Any, direction_id: str, index: int) -> Candidate:
    field = f"directions[{direction_id}].candidates[{index}]"
    _require(isinstance(raw, dict), f"{field} must be an object")
    rank = raw.get("rank")
    _require(isinstance(rank, int), f"{field}.rank must be an integer")
    _require(rank == index, f"{field}.rank must equal its 1-based list position ({index})")
    return Candidate(
        rank=rank,
        title=_require_str(raw.get("title"), f"{field}.title"),
        author=_require_str(raw.get("author"), f"{field}.author"),
        channel=_require_str(raw.get("channel"), f"{field}.channel"),
        identity_confidence=_require_str(raw.get("identity_confidence"), f"{field}.identity_confidence"),
        legal_access_basis=_require_str(raw.get("legal_access_basis"), f"{field}.legal_access_basis"),
        automation_allowed=bool(raw.get("automation_allowed")),
        source_hint=str(raw.get("source_hint", "")),
        source_url=str(raw.get("source_url", "")),
        notes=str(raw.get("notes", "")),
    )


def parse_direction(raw: Any, defaults: dict[str, Any], index: int) -> Direction:
    field = f"directions[{index}]"
    _require(isinstance(raw, dict), f"{field} must be an object")
    direction_id = _require_str(raw.get("direction_id"), f"{field}.direction_id")
    material_scope = raw.get("material_scope", defaults.get("material_scope"))
    _require(material_scope in VALID_MATERIAL_SCOPES, f"{field}.material_scope is invalid: {material_scope}")
    full_text_required = raw.get("full_text_required")
    _require(isinstance(full_text_required, bool), f"{field}.full_text_required must be boolean")
    _require(
        full_text_required == (material_scope == "full_authorized_text"),
        f"{field}.full_text_required conflicts with material_scope",
    )

    candidates_raw = raw.get("candidates")
    _require(isinstance(candidates_raw, list), f"{field}.candidates must be an array")
    _require(
        len(candidates_raw) == CANDIDATES_PER_DIRECTION,
        f"{field}.candidates must contain exactly {CANDIDATES_PER_DIRECTION} books under 5N; got {len(candidates_raw)}",
    )
    candidates = tuple(
        parse_candidate(candidate, direction_id, candidate_index)
        for candidate_index, candidate in enumerate(candidates_raw, start=1)
    )
    identities = [(candidate.title, candidate.author) for candidate in candidates]
    _require(len(identities) == len(set(identities)), f"{field} contains duplicate title/author candidates")

    packet_plan = raw.get("packet_plan", defaults.get("packet_plan", {}))
    _require(isinstance(packet_plan, dict), f"{field}.packet_plan must be an object")

    return Direction(
        direction_id=direction_id,
        name=_require_str(raw.get("name"), f"{field}.name"),
        functional_duty=_require_str(raw.get("functional_duty"), f"{field}.functional_duty"),
        research_questions=_require_string_list(raw.get("research_questions"), f"{field}.research_questions"),
        material_scope=material_scope,
        material_scope_reason=_require_str(raw.get("material_scope_reason"), f"{field}.material_scope_reason"),
        full_text_required=full_text_required,
        required_teardown_fields=_require_string_list(raw.get("required_teardown_fields"), f"{field}.required_teardown_fields"),
        candidates=candidates,
        packet_plan={
            "front_chapters": int(packet_plan.get("front_chapters", 6)),
            "middle_chapters": int(packet_plan.get("middle_chapters", 2)),
            "tail_chapters": int(packet_plan.get("tail_chapters", 2)),
            "chapter_concurrency": int(packet_plan.get("chapter_concurrency", 4)),
        },
    )


def parse_task(raw: dict[str, Any]) -> Teardown5NTask:
    _require(raw.get("schema_version") == TASK_SCHEMA_VERSION, f"schema_version must be {TASK_SCHEMA_VERSION}")
    _require(raw.get("task_type") == TASK_TYPE, f"task_type must be {TASK_TYPE}")
    status = raw.get("status")
    _require(status in VALID_STATUSES, f"invalid status: {status}")

    policy = raw.get("five_n_policy")
    _require(isinstance(policy, dict), "five_n_policy must be an object")
    _require(policy.get("candidates_per_direction") == 5, "five_n_policy.candidates_per_direction must be 5")
    _require(policy.get("required_effective_books_per_direction") == 1, "five_n_policy.required_effective_books_per_direction must be 1")
    _require(policy.get("all_directions_must_pass") is True, "five_n_policy.all_directions_must_pass must be true")
    _require(policy.get("cross_direction_substitution_allowed") is False, "cross_direction_substitution_allowed must be false")
    _require(policy.get("stop_after_first_effective_candidate") is True, "stop_after_first_effective_candidate must be true")

    material_defaults = raw.get("material_defaults")
    _require(isinstance(material_defaults, dict), "material_defaults must be an object")

    legal_policy = raw.get("legal_policy")
    _require(isinstance(legal_policy, dict), "legal_policy must be an object")
    _require(legal_policy.get("on_unavailable") == "manual_material_required", "legal_policy.on_unavailable must be manual_material_required")

    directions_raw = raw.get("directions")
    _require(isinstance(directions_raw, list) and directions_raw, "directions must be a non-empty array")
    directions = tuple(
        parse_direction(direction, material_defaults, index)
        for index, direction in enumerate(directions_raw, start=1)
    )
    direction_ids = [direction.direction_id for direction in directions]
    _require(len(direction_ids) == len(set(direction_ids)), "direction_id values must be unique")

    return Teardown5NTask(
        raw=raw,
        task_id=_require_str(raw.get("task_id"), "task_id"),
        status=status,
        requested_by=_require_str(raw.get("requested_by"), "requested_by"),
        execution_origin=_require_str(raw.get("execution_origin"), "execution_origin"),
        session_owner=_require_str(raw.get("session_owner"), "session_owner"),
        target_platform=_require_str(raw.get("target_platform"), "target_platform"),
        genre=_require_str(raw.get("genre"), "genre"),
        research_purpose=_require_str(raw.get("research_purpose"), "research_purpose"),
        priority=_require_str(raw.get("priority"), "priority"),
        directions=directions,
    )


def load_task(path: Path) -> Teardown5NTask:
    return parse_task(load_json(path))


def build_child_request(task: Teardown5NTask, direction: Direction) -> dict[str, Any]:
    """Convert one canonical direction into an ordinary sample worker request."""
    defaults = task.raw["material_defaults"]
    request: dict[str, Any] = {
        "schema_version": "1.2",
        "request_id": f"{task.task_id}-{direction.direction_id}",
        "status": "pending",
        "created_at": task.raw["created_at"],
        "requested_by": task.requested_by,
        "requesting_book_branch": task.raw.get("requesting_book_branch", "main"),
        "target_platform": task.target_platform,
        "genre": f"{task.genre} / {direction.name}",
        "research_purpose": (
            f"5N parent={task.task_id}; direction={direction.direction_id}; "
            f"try exactly five candidates in rank order and stop after the first effective teardown. "
            f"No result from another direction may satisfy this direction. Functional duty: {direction.functional_duty}"
        ),
        "priority": task.priority,
        "min_effective_samples": 1,
        "max_attempts": 5,
        "fallback_round": 0,
        "parent_request_id": task.task_id,
        "analysis_engine": defaults["analysis_engine"],
        "allow_codex": defaults["codex_scope"] != "none",
        "codex_scope": defaults["codex_scope"],
        "material_scope": direction.material_scope,
        "acquisition_provider": "auto",
        "legal_access_basis": task.raw["legal_policy"]["legal_access_basis"],
        "automation_allowed": task.raw["legal_policy"]["automation_allowed"],
        "books": [],
    }
    if direction.material_scope == "key_chapter_packet":
        request.update(
            {
                "packet_front_chapters": direction.packet_plan["front_chapters"],
                "packet_middle_chapters": direction.packet_plan["middle_chapters"],
                "packet_tail_chapters": direction.packet_plan["tail_chapters"],
                "packet_chapter_concurrency": direction.packet_plan["chapter_concurrency"],
            }
        )
    for candidate in direction.candidates:
        request["books"].append(
            {
                "title": candidate.title,
                "author": candidate.author,
                "channel": candidate.channel,
                "identity_confidence": candidate.identity_confidence,
                "legal_access_basis": candidate.legal_access_basis,
                "automation_allowed": candidate.automation_allowed,
                "source_hint": candidate.source_hint,
                "source_url": candidate.source_url,
                "notes": f"5N rank={candidate.rank}. {candidate.notes}".strip(),
            }
        )
    return request


def success_from_direction_statuses(task: Teardown5NTask, statuses: Iterable[dict[str, Any]]) -> bool:
    """Return true only when every direction has exactly one accepted effective result."""
    accepted: set[str] = set()
    for status in statuses:
        direction_id = status.get("direction_id")
        if direction_id not in {direction.direction_id for direction in task.directions}:
            continue
        if status.get("status") == "completed" and status.get("effective_book_count") == 1:
            accepted.add(direction_id)
    return len(accepted) == task.direction_count


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and parse a canonical novel teardown 5N task")
    parser.add_argument("task", type=Path)
    parser.add_argument("--summary", action="store_true", help="print normalized task summary")
    parser.add_argument("--emit-child", metavar="DIRECTION_ID", help="emit one ordinary sample child request as JSON")
    args = parser.parse_args()

    task = load_task(args.task)
    if args.emit_child:
        direction = next((item for item in task.directions if item.direction_id == args.emit_child), None)
        if direction is None:
            raise TaskFormatError(f"Unknown direction_id: {args.emit_child}")
        print(json.dumps(build_child_request(task, direction), ensure_ascii=False, indent=2))
        return 0

    if args.summary:
        print(
            json.dumps(
                {
                    "task_id": task.task_id,
                    "direction_count": task.direction_count,
                    "candidate_count": task.candidate_count,
                    "required_effective_count": task.required_effective_count,
                    "directions": [
                        {
                            "direction_id": direction.direction_id,
                            "name": direction.name,
                            "candidate_count": len(direction.candidates),
                            "required_effective_books": 1,
                        }
                        for direction in task.directions
                    ],
                    "success_rule": "every direction completed with exactly one effective teardown",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"PASS {task.task_id}: {task.direction_count} directions, {task.candidate_count} candidates, require {task.required_effective_count} effective teardowns")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (TaskFormatError, OSError) as exc:
        print(f"ERROR: {exc}", file=__import__("sys").stderr)
        raise SystemExit(2)
