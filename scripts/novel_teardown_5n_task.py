#!/usr/bin/env python3
"""Canonical parser for novel teardown 5N tasks.

For each research direction, N is ``required_effective_books``. The direction
must provide exactly 5N ordered candidates and completes after N effective
teardowns. Results cannot be substituted across directions.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TASK_SCHEMA_VERSION = "2.1"
TASK_TYPE = "novel_teardown_5n"
CANDIDATE_MULTIPLIER = 5
VALID_MATERIAL_SCOPES = {"key_chapter_packet", "full_authorized_text"}
VALID_STATUSES = {"pending", "running", "partially_completed", "completed", "manual_material_required", "failed"}


class TaskFormatError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise TaskFormatError(message)


def require_str(value: Any, field: str) -> str:
    require(isinstance(value, str) and value.strip() != "", f"{field} must be a non-empty string")
    return value


def require_string_list(value: Any, field: str) -> tuple[str, ...]:
    require(isinstance(value, list) and value, f"{field} must be a non-empty array")
    return tuple(require_str(item, f"{field}[]") for item in value)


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
    required_effective_books: int
    material_scope: str
    material_scope_reason: str
    full_text_required: bool
    required_teardown_fields: tuple[str, ...]
    candidates: tuple[Candidate, ...]
    packet_plan: dict[str, int]

    @property
    def required_candidate_count(self) -> int:
        return self.required_effective_books * CANDIDATE_MULTIPLIER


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
        return sum(len(direction.candidates) for direction in self.directions)

    @property
    def required_effective_count(self) -> int:
        return sum(direction.required_effective_books for direction in self.directions)


def load_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            value = json.load(handle)
    except json.JSONDecodeError as exc:
        raise TaskFormatError(f"Invalid JSON in {path}: {exc}") from exc
    require(isinstance(value, dict), "task root must be an object")
    return value


def parse_candidate(raw: Any, direction_id: str, index: int) -> Candidate:
    field = f"direction {direction_id} candidate {index}"
    require(isinstance(raw, dict), f"{field} must be an object")
    require(raw.get("rank") == index, f"{field}.rank must equal {index}")
    require(isinstance(raw.get("automation_allowed"), bool), f"{field}.automation_allowed must be boolean")
    return Candidate(
        rank=index,
        title=require_str(raw.get("title"), f"{field}.title"),
        author=require_str(raw.get("author"), f"{field}.author"),
        channel=require_str(raw.get("channel"), f"{field}.channel"),
        identity_confidence=require_str(raw.get("identity_confidence"), f"{field}.identity_confidence"),
        legal_access_basis=require_str(raw.get("legal_access_basis"), f"{field}.legal_access_basis"),
        automation_allowed=raw["automation_allowed"],
        source_hint=str(raw.get("source_hint", "")),
        source_url=str(raw.get("source_url", "")),
        notes=str(raw.get("notes", "")),
    )


def parse_direction(raw: Any, defaults: dict[str, Any], index: int) -> Direction:
    field = f"directions[{index}]"
    require(isinstance(raw, dict), f"{field} must be an object")
    direction_id = require_str(raw.get("direction_id"), f"{field}.direction_id")
    required_effective = raw.get("required_effective_books")
    require(isinstance(required_effective, int) and required_effective >= 1, f"{field}.required_effective_books must be >= 1")

    candidates_raw = raw.get("candidates")
    require(isinstance(candidates_raw, list), f"{field}.candidates must be an array")
    expected = required_effective * CANDIDATE_MULTIPLIER
    require(len(candidates_raw) == expected, f"{field} requires N={required_effective}; candidates must equal 5N={expected}, got {len(candidates_raw)}")
    candidates = tuple(parse_candidate(item, direction_id, position) for position, item in enumerate(candidates_raw, start=1))
    identities = [(item.title, item.author) for item in candidates]
    require(len(identities) == len(set(identities)), f"{field} contains duplicate title/author candidates")

    material_scope = raw.get("material_scope", defaults.get("material_scope"))
    require(material_scope in VALID_MATERIAL_SCOPES, f"{field}.material_scope is invalid: {material_scope}")
    full_text_required = raw.get("full_text_required")
    require(isinstance(full_text_required, bool), f"{field}.full_text_required must be boolean")
    require(full_text_required == (material_scope == "full_authorized_text"), f"{field}.full_text_required conflicts with material_scope")
    packet_plan = raw.get("packet_plan", defaults.get("packet_plan", {}))
    require(isinstance(packet_plan, dict), f"{field}.packet_plan must be an object")

    return Direction(
        direction_id=direction_id,
        name=require_str(raw.get("name"), f"{field}.name"),
        functional_duty=require_str(raw.get("functional_duty"), f"{field}.functional_duty"),
        research_questions=require_string_list(raw.get("research_questions"), f"{field}.research_questions"),
        required_effective_books=required_effective,
        material_scope=material_scope,
        material_scope_reason=require_str(raw.get("material_scope_reason"), f"{field}.material_scope_reason"),
        full_text_required=full_text_required,
        required_teardown_fields=require_string_list(raw.get("required_teardown_fields"), f"{field}.required_teardown_fields"),
        candidates=candidates,
        packet_plan={
            "front_chapters": int(packet_plan.get("front_chapters", 6)),
            "middle_chapters": int(packet_plan.get("middle_chapters", 2)),
            "tail_chapters": int(packet_plan.get("tail_chapters", 2)),
            "chapter_concurrency": int(packet_plan.get("chapter_concurrency", 4)),
        },
    )


def parse_task(raw: dict[str, Any]) -> Teardown5NTask:
    require(raw.get("schema_version") == TASK_SCHEMA_VERSION, f"schema_version must be {TASK_SCHEMA_VERSION}")
    require(raw.get("task_type") == TASK_TYPE, f"task_type must be {TASK_TYPE}")
    require(raw.get("status") in VALID_STATUSES, f"invalid status: {raw.get('status')}")

    policy = raw.get("five_n_policy")
    require(isinstance(policy, dict), "five_n_policy must be an object")
    require(policy.get("candidate_multiplier") == 5, "five_n_policy.candidate_multiplier must be 5")
    require(policy.get("all_directions_must_pass") is True, "all_directions_must_pass must be true")
    require(policy.get("cross_direction_substitution_allowed") is False, "cross_direction_substitution_allowed must be false")
    require(policy.get("stop_after_direction_quota_met") is True, "stop_after_direction_quota_met must be true")

    defaults = raw.get("material_defaults")
    require(isinstance(defaults, dict), "material_defaults must be an object")
    legal = raw.get("legal_policy")
    require(isinstance(legal, dict), "legal_policy must be an object")
    require(legal.get("on_unavailable") == "manual_material_required", "legal_policy.on_unavailable must be manual_material_required")

    directions_raw = raw.get("directions")
    require(isinstance(directions_raw, list) and directions_raw, "directions must be a non-empty array")
    directions = tuple(parse_direction(item, defaults, index) for index, item in enumerate(directions_raw, start=1))
    ids = [item.direction_id for item in directions]
    require(len(ids) == len(set(ids)), "direction_id values must be unique")

    return Teardown5NTask(
        raw=raw,
        task_id=require_str(raw.get("task_id"), "task_id"),
        status=raw["status"],
        requested_by=require_str(raw.get("requested_by"), "requested_by"),
        execution_origin=require_str(raw.get("execution_origin"), "execution_origin"),
        session_owner=require_str(raw.get("session_owner"), "session_owner"),
        target_platform=require_str(raw.get("target_platform"), "target_platform"),
        genre=require_str(raw.get("genre"), "genre"),
        research_purpose=require_str(raw.get("research_purpose"), "research_purpose"),
        priority=require_str(raw.get("priority"), "priority"),
        directions=directions,
    )


def load_task(path: Path) -> Teardown5NTask:
    return parse_task(load_json(path))


def build_child_request(task: Teardown5NTask, direction: Direction) -> dict[str, Any]:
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
        "research_purpose": f"5N parent={task.task_id}; direction={direction.direction_id}; require {direction.required_effective_books} effective books from {len(direction.candidates)} ordered candidates; stop when quota is met; no cross-direction substitution. {direction.functional_duty}",
        "priority": task.priority,
        "min_effective_samples": direction.required_effective_books,
        "max_attempts": len(direction.candidates),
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
        request.update({
            "packet_front_chapters": direction.packet_plan["front_chapters"],
            "packet_middle_chapters": direction.packet_plan["middle_chapters"],
            "packet_tail_chapters": direction.packet_plan["tail_chapters"],
            "packet_chapter_concurrency": direction.packet_plan["chapter_concurrency"],
        })
    for item in direction.candidates:
        book = {
            "title": item.title,
            "author": item.author,
            "channel": item.channel,
            "identity_confidence": item.identity_confidence,
            "legal_access_basis": item.legal_access_basis,
            "automation_allowed": item.automation_allowed,
            "notes": f"5N rank={item.rank}. {item.notes}".strip(),
        }
        if item.source_hint:
            book["source_hint"] = item.source_hint
        if item.source_url:
            book["source_url"] = item.source_url
        request["books"].append(book)
    return request


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and parse a canonical novel teardown 5N task")
    parser.add_argument("task", type=Path)
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--emit-child", metavar="DIRECTION_ID")
    args = parser.parse_args()
    task = load_task(args.task)

    if args.emit_child:
        direction = next((item for item in task.directions if item.direction_id == args.emit_child), None)
        require(direction is not None, f"Unknown direction_id: {args.emit_child}")
        print(json.dumps(build_child_request(task, direction), ensure_ascii=False, indent=2))
        return 0

    summary = {
        "task_id": task.task_id,
        "direction_count": task.direction_count,
        "candidate_count": task.candidate_count,
        "required_effective_count": task.required_effective_count,
        "directions": [
            {
                "direction_id": item.direction_id,
                "name": item.name,
                "required_effective_books": item.required_effective_books,
                "candidate_count": len(item.candidates),
                "formula": f"5×{item.required_effective_books}={len(item.candidates)}",
            }
            for item in task.directions
        ],
        "success_rule": "every direction reaches its own required_effective_books quota",
    }
    if args.summary:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"PASS {task.task_id}: {task.direction_count} directions, {task.candidate_count} candidates, require {task.required_effective_count} effective teardowns")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (TaskFormatError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
