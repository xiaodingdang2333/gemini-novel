from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from .discovery import (
    continuous_draft_range,
    detect_gap_after_start,
    discover_chapter_files,
    format_range,
)
from .length_contract import (
    LengthContract,
    count_english_words,
    count_non_whitespace_characters,
    load_length_contract,
    validate_length,
)
from .length_contract import chapter_body
from .length_contract import LengthResult
import hashlib
import json
from .git_review_receipt import GIT_REVIEW_RECEIPT, REQUIRED_DIMENSIONS, load_and_validate_receipt
from .semantic_review import SemanticReviewer, UnavailableSemanticReviewer, validate_semantic_result
from .status import build_status
from .validation_plan import build_validation_plan, validate_prerequisites


class ProjectValidationError(ValueError):
    pass


def _retrospective_length_contract(manifest: dict[str, Any]) -> LengthContract:
    config = manifest.get("retrospective_import")
    if not isinstance(config, dict):
        raise ProjectValidationError("RETROSPECTIVE_IMPORT_CONFIG_MISSING")
    minimum = config.get("minimum")
    maximum = config.get("maximum")
    measurement = config.get("measurement")
    if measurement not in {"BODY_NON_WHITESPACE_CHARACTERS", "WORD_COUNT"}:
        raise ProjectValidationError("RETROSPECTIVE_IMPORT_MEASUREMENT_INVALID")
    if not isinstance(minimum, int) or minimum < 1:
        raise ProjectValidationError("RETROSPECTIVE_IMPORT_MINIMUM_INVALID")
    if not isinstance(maximum, int) or maximum < minimum:
        raise ProjectValidationError("RETROSPECTIVE_IMPORT_MAXIMUM_INVALID")
    return LengthContract(
        measurement=measurement,
        minimum=minimum,
        maximum=maximum,
        source_ref="AUTOMATION_MANIFEST.retrospective_import",
        version="retrospective-import-v1",
    )


def _retrospective_length_exception(project_root: Path, manifest: dict[str, Any], chapter: str, text: str) -> bool:
    refs = ((manifest.get("retrospective_import") or {}).get("length_exception_refs") or {})
    ref = refs.get(chapter)
    if not isinstance(ref, str):
        return False
    path = (project_root / ref).resolve()
    if project_root.resolve() not in path.parents or not path.is_file():
        return False
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    exact = hashlib.sha256(chapter_body(text).encode("utf-8")).hexdigest()
    return (
        payload.get("chapter") == chapter
        and payload.get("scope") == "CANDIDATE_ONLY"
        and payload.get("result") == "HUMAN_APPROVED_LENGTH_EXCEPTION"
        and payload.get("retrospective") is True
        and payload.get("created_after_draft") is True
        and payload.get("preserve_current_prose") is True
        and payload.get("prewrite_authorization_claimed") is False
        and payload.get("owner_approved_for_import") is True
        and payload.get("exact_candidate_body_sha256") == exact
    )


def _chapter_result_range(rows: list[dict[str, Any]]) -> str | None:
    if not rows:
        return None
    return f"{rows[0]['chapter']}-{rows[-1]['chapter']}"


def validate_project(
    *,
    project_root: Path,
    manifest: dict[str, Any],
    project_state: dict[str, Any],
    branch: str,
    input_commit: str | None,
    reviewer: SemanticReviewer | None = None,
) -> dict[str, Any]:
    reviewer = reviewer or UnavailableSemanticReviewer()
    formal_until = int(project_state.get("formal_until", 0))
    drafts_root = project_root / manifest["draft_directory"]
    draft_chapters = discover_chapter_files(drafts_root)
    gap = detect_gap_after_start(formal_until=formal_until, draft_chapters=draft_chapters)
    chapters = continuous_draft_range(formal_until=formal_until, draft_chapters=draft_chapters)
    discovered_range = format_range(chapters)

    if gap is not None:
        expected, found = gap
        chapter = f"CH{expected:03d}"
        return build_status(
            project_id=manifest["project_id"], project_path=manifest["project_path"], branch=branch,
            input_commit=input_commit, workflow_version=manifest["workflow_version"],
            validation_profile=manifest["validation_profile"], formal_until_before=formal_until,
            formal_until_after=formal_until, discovered_range=discovered_range,
            processed_range=None, status="BLOCKED", first_blocked_chapter=chapter,
            blocking_reasons=(f"MISSING_CONTIGUOUS_CHAPTER_BEFORE_CH{found:03d}",),
            chapter_results=(), retryable=True,
        )
    if not chapters:
        return build_status(
            project_id=manifest["project_id"], project_path=manifest["project_path"], branch=branch,
            input_commit=input_commit, workflow_version=manifest["workflow_version"],
            validation_profile=manifest["validation_profile"], formal_until_before=formal_until,
            formal_until_after=formal_until, status="IDLE", chapter_results=(), retryable=True,
        )

    plans = build_validation_plan(project_root, manifest, [chapter.path for chapter in chapters])
    chapter_results: list[dict[str, Any]] = []
    first_blocked: str | None = None
    blocking_reasons: list[str] = []
    for plan in plans:
        reasons = validate_prerequisites(plan)
        text = plan.draft_path.read_text(encoding="utf-8-sig")
        observed_length = {
            "measurement": "WORD_COUNT" if manifest.get("language") == "en" else "BODY_NON_WHITESPACE_CHARACTERS",
            "measured": count_english_words(text) if manifest.get("language") == "en" else count_non_whitespace_characters(text),
            "contract_bound": False,
        }
        contract_path = plan.length_contract_path
        try:
            if plan.retrospective_import:
                contract = _retrospective_length_contract(manifest)
                observed_length["contract_bound"] = True
                observed_length["contract_source"] = "RETROSPECTIVE_IMPORT_POLICY"
            else:
                length_layout = (manifest.get("artifact_layout") or {}).get("length_contract") or {}
                contract = load_length_contract(contract_path, provenance=length_layout.get("provenance"))
                observed_length["contract_bound"] = True
                observed_length["contract_source"] = "IMMUTABLE_CHAPTER_CONTRACT"
            length_result = validate_length(text, contract)
            exception_applied = length_result.result == "BLOCKED" and plan.retrospective_import and _retrospective_length_exception(project_root, manifest, plan.chapter, text)
            if exception_applied:
                length_result = LengthResult(
                    measured=length_result.measured,
                    minimum=length_result.minimum,
                    maximum=length_result.maximum,
                    measurement=length_result.measurement,
                    result="PASS",
                    reasons=(),
                    body_sha256=length_result.body_sha256,
                )
            if not exception_applied:
                reasons.extend(length_result.reasons)
        except (OSError, ValueError) as exc:
            reasons.append(str(exc) if str(exc) else "LENGTH_CONTRACT_MISSING")
            length_result = None

        semantic_gates = tuple(g for g in plan.required_gates if g not in {
            "chapter_task", "write_authorization", "length_contract"
        })
        review_mode = manifest.get("semantic_review_mode")
        if review_mode == GIT_REVIEW_RECEIPT:
            receipt_dimensions = tuple(dict.fromkeys((*REQUIRED_DIMENSIONS, *semantic_gates)))
            semantic = load_and_validate_receipt(
                project_root=project_root, manifest=manifest, chapter=plan.chapter,
                draft_path=plan.draft_path, required_dimensions=receipt_dimensions,
            )
            semantic_gates = receipt_dimensions
        elif review_mode is not None:
            from .semantic_review import SemanticReviewResult
            semantic = SemanticReviewResult(
                status="BLOCKED", review_mode=str(review_mode), executor=None, dimensions={},
                required_revisions=("SEMANTIC_REVIEW_MODE_INVALID",),
            )
        else:
            semantic = reviewer.review(
                text=text,
                language=manifest["language"],
                profile=manifest["validation_profile"],
                dimensions=semantic_gates,
            )
        reasons.extend(validate_semantic_result(semantic, semantic_gates))
        if semantic.status != "PASS":
            reasons.extend(x for x in semantic.required_revisions if x not in reasons)

        result = "PASS" if not reasons else "BLOCKED"
        chapter_results.append({
            "chapter": plan.chapter,
            "draft_path": plan.draft_path.relative_to(project_root).as_posix(),
            "task_path": plan.task_path.relative_to(project_root).as_posix(),
            "authorization_path": plan.authorization_path.relative_to(project_root).as_posix(),
            "length_contract_path": plan.length_contract_path.relative_to(project_root).as_posix(),
            "retrospective_import": plan.retrospective_import,
            "prewrite_authorization_claimed": False if plan.retrospective_import else True,
            "length": asdict(length_result) if length_result is not None else None,
            "observed_length": observed_length,
            "semantic_review": asdict(semantic),
            "result": result,
            "reasons": reasons,
        })
        if reasons and first_blocked is None:
            first_blocked = plan.chapter
            blocking_reasons = list(reasons)

    passing_prefix: list[dict[str, Any]] = []
    for row in chapter_results:
        if row["result"] != "PASS":
            break
        passing_prefix.append(row)

    if first_blocked is None:
        status = "PASS"
        promoted_rows = chapter_results
        formal_after = chapters[-1].number
        processed_range = discovered_range
        output_first_blocked = None
        output_blocking_reasons: list[str] = []
    elif passing_prefix:
        status = "PASS"
        promoted_rows = passing_prefix
        formal_after = int(str(passing_prefix[-1]["chapter"])[2:])
        processed_range = _chapter_result_range(passing_prefix)
        output_first_blocked = None
        output_blocking_reasons = []
    else:
        status = "BLOCKED"
        promoted_rows = chapter_results
        formal_after = formal_until
        processed_range = discovered_range
        output_first_blocked = first_blocked
        output_blocking_reasons = blocking_reasons

    return build_status(
        project_id=manifest["project_id"], project_path=manifest["project_path"], branch=branch,
        input_commit=input_commit, workflow_version=manifest["workflow_version"],
        validation_profile=manifest["validation_profile"], formal_until_before=formal_until,
        formal_until_after=formal_after, discovered_range=discovered_range,
        processed_range=processed_range, status=status,
        first_blocked_chapter=output_first_blocked, blocking_reasons=output_blocking_reasons,
        chapter_results=promoted_rows, validation_results=chapter_results,
        batch_first_blocked_chapter=first_blocked,
        batch_blocking_reasons=blocking_reasons,
        needs_owner_action=False, retryable=True,
    )
