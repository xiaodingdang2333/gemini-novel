from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any


class ReviewEvidenceError(ValueError):
    pass


_RANGE_RE = re.compile(r"^CH(\d{3})-CH(\d{3})$")


def read_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(payload, dict):
        raise ReviewEvidenceError(f"REVIEW_JSON_OBJECT_REQUIRED:{path}")
    return payload


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def formal_path(project: Path, chapter: str) -> Path:
    matches = sorted((project / "正文").glob(f"{chapter}_*.md"))
    if len(matches) != 1:
        raise ReviewEvidenceError(f"REVIEW_FORMAL_UNIQUE_FAIL:{chapter}:{len(matches)}")
    return matches[0]


def exact_chapter_sha_map(
    project: Path,
    start: int,
    end: int,
    *,
    chapter_sha256_override: dict[str, str] | None = None,
) -> dict[str, str]:
    if start < 1 or end < start:
        raise ReviewEvidenceError(f"REVIEW_RANGE_INVALID:{start}:{end}")
    overrides = chapter_sha256_override or {}
    result: dict[str, str] = {}
    for number in range(start, end + 1):
        chapter = f"CH{number:03d}"
        override = overrides.get(chapter)
        result[chapter] = override if override is not None else sha256_file(formal_path(project, chapter))
    return result


def parse_range(value: object) -> tuple[int, int]:
    match = _RANGE_RE.fullmatch(str(value or ""))
    if not match:
        raise ReviewEvidenceError(f"REVIEW_RANGE_FORMAT_INVALID:{value}")
    start, end = int(match.group(1)), int(match.group(2))
    if start < 1 or end < start:
        raise ReviewEvidenceError(f"REVIEW_RANGE_INVALID:{value}")
    return start, end


def _pass_section(payload: dict[str, Any], key: str) -> bool:
    value = payload.get(key)
    return isinstance(value, dict) and value.get("result") == "PASS"


def validate_range_review(
    *,
    project: Path,
    path: Path,
    project_id: str,
    expected_type: str,
    expected_start: int | None = None,
    expected_end: int | None = None,
    formal_until: int | None = None,
    chapter_sha256_override: dict[str, str] | None = None,
) -> dict[str, Any]:
    if not path.is_file():
        raise ReviewEvidenceError(f"REVIEW_FILE_MISSING:{path}")
    payload = read_json(path)
    if payload.get("project_id") != project_id:
        raise ReviewEvidenceError(f"REVIEW_PROJECT_MISMATCH:{path.name}")
    if payload.get("review_type") != expected_type:
        raise ReviewEvidenceError(
            f"REVIEW_TYPE_MISMATCH:{path.name}:{payload.get('review_type')}:{expected_type}"
        )
    if payload.get("result") != "PASS":
        raise ReviewEvidenceError(f"REVIEW_NOT_PASS:{path.name}")
    start, end = parse_range(payload.get("chapter_range"))
    if expected_start is not None and start != expected_start:
        raise ReviewEvidenceError(f"REVIEW_RANGE_START_MISMATCH:{path.name}:{start}:{expected_start}")
    if expected_end is not None and end != expected_end:
        raise ReviewEvidenceError(f"REVIEW_RANGE_END_MISMATCH:{path.name}:{end}:{expected_end}")
    if formal_until is not None and end > formal_until:
        raise ReviewEvidenceError(f"REVIEW_RANGE_EXCEEDS_FORMAL:{path.name}:{end}:{formal_until}")
    expected_sha = exact_chapter_sha_map(
        project,
        start,
        end,
        chapter_sha256_override=chapter_sha256_override,
    )
    if payload.get("chapter_sha256") != expected_sha:
        raise ReviewEvidenceError(f"REVIEW_CHAPTER_SHA_MISMATCH:{path.name}")

    if expected_type == "FIVE_CHAPTER_SMALL_REVIEW":
        if end - start != 4:
            raise ReviewEvidenceError(f"SMALL_REVIEW_RANGE_NOT_FIVE:{path.name}")
        for key in ("progression", "repetition", "unresolved_information", "length_exception_impact"):
            if not _pass_section(payload, key):
                raise ReviewEvidenceError(f"SMALL_REVIEW_SECTION_NOT_PASS:{path.name}:{key}")
        if not isinstance(payload.get("next_group_adjustment"), str) or not payload["next_group_adjustment"].strip():
            raise ReviewEvidenceError(f"SMALL_REVIEW_NEXT_ADJUSTMENT_MISSING:{path.name}")
    elif expected_type == "FULL_RANGE_CONTENT_CONTINUITY_REVIEW":
        for key in ("continuity", "character", "stage_transition"):
            if not _pass_section(payload, key):
                raise ReviewEvidenceError(f"CONTENT_REVIEW_SECTION_NOT_PASS:{path.name}:{key}")
        if not isinstance(payload.get("open_facts"), list) or not isinstance(payload.get("open_debts"), list):
            raise ReviewEvidenceError(f"CONTENT_REVIEW_STATE_LISTS_MISSING:{path.name}")
    elif expected_type == "FULL_RANGE_SOURCE_CONTAMINATION_REVIEW":
        for key in ("source_contamination", "originality"):
            if not _pass_section(payload, key):
                raise ReviewEvidenceError(f"SOURCE_REVIEW_SECTION_NOT_PASS:{path.name}:{key}")
        basis = payload.get("evidence_basis")
        if not isinstance(basis, list) or not basis:
            raise ReviewEvidenceError(f"SOURCE_REVIEW_EVIDENCE_BASIS_MISSING:{path.name}")

    return payload


def _volume_range(project: Path, stage: dict[str, Any]) -> tuple[int, int]:
    volume_id = str(stage.get("volume_id") or "")
    ranges: list[tuple[int, int]] = []
    for path in sorted((project / "L2_故事阶段").glob(f"{volume_id}_STAGE*.json")):
        item = read_json(path)
        rng = item.get("chapter_range") or {}
        try:
            ranges.append((int(rng["from"]), int(rng["to"])))
        except (KeyError, TypeError, ValueError) as exc:
            raise ReviewEvidenceError(f"STORY_STAGE_RANGE_INVALID:{path.name}") from exc
    if not ranges:
        raise ReviewEvidenceError(f"VOLUME_STAGE_RANGE_MISSING:{volume_id}")
    return min(row[0] for row in ranges), max(row[1] for row in ranges)


def due_review_names(project: Path, *, number: int, stage: dict[str, Any]) -> tuple[str, ...]:
    expected: list[str] = []
    if number % 5 == 0:
        expected.append("SMALL_REVIEW")
    _, volume_end = _volume_range(project, stage)
    if number == volume_end:
        expected.append("VOLUME_DEEP_REVIEW")
    if number % 100 == 0:
        expected.append("GLOBAL_REVIEW")
    return tuple(expected)


def due_review_spec(project: Path, *, number: int, review_name: str, stage: dict[str, Any]) -> tuple[str, int, int]:
    if review_name == "SMALL_REVIEW":
        return "FIVE_CHAPTER_SMALL_REVIEW", number - 4, number
    if review_name == "VOLUME_DEEP_REVIEW":
        start, end = _volume_range(project, stage)
        if number != end:
            raise ReviewEvidenceError(f"VOLUME_REVIEW_NOT_DUE:CH{number:03d}:CH{end:03d}")
        return "VOLUME_DEEP_REVIEW", start, end
    if review_name == "GLOBAL_REVIEW":
        return "GLOBAL_REVIEW", 1, number
    raise ReviewEvidenceError(f"UNKNOWN_DUE_REVIEW:{review_name}")


def validate_due_review_binding(
    *,
    project: Path,
    project_id: str,
    number: int,
    stage: dict[str, Any],
    review_name: str,
    binding: dict[str, Any],
) -> dict[str, Any]:
    expected_type, start, end = due_review_spec(project, number=number, review_name=review_name, stage=stage)
    ref = str(binding.get("ref") or "")
    if not ref or ref.startswith("/") or ".." in Path(ref).parts:
        raise ReviewEvidenceError(f"DUE_REVIEW_REF_INVALID:{review_name}:CH{number:03d}")
    path = project / ref
    payload = validate_range_review(
        project=project,
        path=path,
        project_id=project_id,
        expected_type=expected_type,
        expected_start=start,
        expected_end=end,
    )
    if binding.get("result") != "PASS":
        raise ReviewEvidenceError(f"DUE_REVIEW_BINDING_NOT_PASS:{review_name}:CH{number:03d}")
    if binding.get("sha256") is not None and binding.get("sha256") != sha256_file(path):
        raise ReviewEvidenceError(f"DUE_REVIEW_BINDING_SHA_MISMATCH:{review_name}:CH{number:03d}")
    if binding.get("review_type") is not None and binding.get("review_type") != expected_type:
        raise ReviewEvidenceError(f"DUE_REVIEW_BINDING_TYPE_MISMATCH:{review_name}:CH{number:03d}")
    expected_range = f"CH{start:03d}-CH{end:03d}"
    if binding.get("chapter_range") is not None and binding.get("chapter_range") != expected_range:
        raise ReviewEvidenceError(f"DUE_REVIEW_BINDING_RANGE_MISMATCH:{review_name}:CH{number:03d}")
    return payload


def find_due_review(
    *,
    project: Path,
    project_id: str,
    number: int,
    stage: dict[str, Any],
    review_name: str,
    chapter_sha256_override: dict[str, str] | None = None,
) -> tuple[Path, dict[str, Any]]:
    expected_type, start, end = due_review_spec(project, number=number, review_name=review_name, stage=stage)
    audits = project / "audits"
    if review_name == "SMALL_REVIEW":
        candidates = [
            audits / f"CH{start:03d}_CH{end:03d}_SMALL_REVIEW.json",
            audits / f"CH{start:03d}-CH{end:03d}_SMALL_REVIEW.json",
        ]
    elif review_name == "VOLUME_DEEP_REVIEW":
        candidates = sorted(audits.glob("*DEEP_REVIEW*.json"))
    else:
        candidates = sorted(audits.glob("*GLOBAL_REVIEW*.json"))
    valid: list[tuple[Path, dict[str, Any]]] = []
    for path in candidates:
        if not path.is_file():
            continue
        try:
            payload = validate_range_review(
                project=project,
                path=path,
                project_id=project_id,
                expected_type=expected_type,
                expected_start=start,
                expected_end=end,
                chapter_sha256_override=chapter_sha256_override,
            )
        except ReviewEvidenceError:
            continue
        valid.append((path, payload))
    if len(valid) != 1:
        raise ReviewEvidenceError(
            f"DUE_REVIEW_EXACT_MATCH_COUNT:{review_name}:CH{number:03d}:{len(valid)}"
        )
    return valid[0]


def exact_review_binding(project: Path, path: Path, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "result": "PASS",
        "ref": path.relative_to(project).as_posix(),
        "sha256": sha256_file(path),
        "review_type": str(payload.get("review_type") or ""),
        "chapter_range": str(payload.get("chapter_range") or ""),
    }
