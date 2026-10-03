from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from scripts.novel_quality_runtime.review_evidence import (
    ReviewEvidenceError,
    due_review_names,
    find_due_review,
    read_json as read_review_json,
)

from .discovery import (
    continuous_draft_range,
    detect_gap_after_start,
    discover_chapter_files,
    format_range,
)
from .git_review_receipt import GIT_REVIEW_RECEIPT, REQUIRED_DIMENSIONS, load_and_validate_receipt
from .length_contract import (
    LengthContract,
    LengthResult,
    chapter_body,
    count_english_words,
    count_non_whitespace_characters,
    load_length_contract,
    validate_length,
)
from .prewrite_integrity import validate_prewrite_integrity
from .semantic_review import SemanticReviewer, UnavailableSemanticReviewer, validate_semantic_result
from .status import build_status, validate_formal_state_consistency
from .validation_plan import build_validation_plan, validate_prerequisites
from .workflow_400_cycle import effective_workflow_version, is_four_zero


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


def _retrospective_length_exception(
    project_root: Path,
    manifest: dict[str, Any],
    chapter: str,
    text: str,
) -> bool:
    refs = manifest.get("length_exception_refs") or ((manifest.get("retrospective_import") or {}).get("length_exception_refs") or {})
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
        and isinstance(payload.get("retrospective"), bool)
        and payload.get("created_after_draft") is True
        and payload.get("preserve_current_prose") is True
        and payload.get("prewrite_authorization_claimed") is False
        and payload.get("exact_candidate_body_sha256") == exact
    )


def _candidate_due_review_reasons(
    *,
    project_root: Path,
    manifest: dict[str, Any],
    plan: Any,
    candidate_sha256: dict[str, str],
    project_state: dict[str, Any],
) -> list[str]:
    if is_four_zero(manifest, project_state):
        return []
    if plan.retrospective_import or not plan.task_path.is_file():
        return []
    try:
        contract = read_review_json(plan.task_path)
        stage_ref = str(contract.get("story_stage_ref") or "")
        if not stage_ref:
            # Legacy/generic task artifacts do not claim the current story-stage
            # due-review model. Preserve their compatibility path.
            return []
        stage_path = project_root / stage_ref
        if not stage_path.is_file():
            return ["DUE_REVIEW_STAGE_BINDING_INVALID"]
        stage = read_review_json(stage_path)
        number = int(plan.chapter[2:])
        expected = due_review_names(project_root, number=number, stage=stage)
    except (ReviewEvidenceError, OSError, ValueError) as exc:
        return [f"DUE_REVIEW_SCHEDULE_INVALID:{exc}"]

    reasons: list[str] = []
    for review_name in expected:
        try:
            find_due_review(
                project=project_root,
                project_id=str(manifest["project_id"]),
                number=number,
                stage=stage,
                review_name=review_name,
                chapter_sha256_override=candidate_sha256,
            )
        except ReviewEvidenceError as exc:
            reasons.append(f"DUE_CYCLE_REVIEW_MISSING_OR_INVALID:{review_name}:{exc}")
    return reasons


def _is_four_zero_migration_preserved_candidate(
    manifest: dict[str, Any],
    project_state: dict[str, Any],
    chapter: str,
) -> bool:
    if not is_four_zero(manifest, project_state):
        return False
    migrated_to = str(project_state.get("workflow_migration_version") or "")
    if migrated_to not in {"4.0.0", "4.1.0", "4.2.0"}:
        return False
    if str(project_state.get("workflow_version") or "") == migrated_to:
        return False
    boundary = project_state.get("migration_boundary") or {}
    last = str(boundary.get("last_historical_chapter") or "")
    first = str(boundary.get("first_current_workflow_chapter") or "")
    if not (last.startswith("CH") and first.startswith("CH") and chapter.startswith("CH")):
        return False
    try:
        last_number = int(last[2:])
        first_number = int(first[2:])
        chapter_number = int(chapter[2:])
        formal_until = int(project_state.get("formal_until", 0) or 0)
    except ValueError:
        return False
    if first_number != last_number + 1:
        return False
    return formal_until < chapter_number <= last_number


def _validate_one_plan(
    *,
    project_root: Path,
    manifest: dict[str, Any],
    plan: Any,
    reviewer: SemanticReviewer,
    candidate_sha256: dict[str, str],
    project_state: dict[str, Any],
) -> dict[str, Any]:
    reasons = list(validate_prerequisites(plan))
    migration_preserved = _is_four_zero_migration_preserved_candidate(
        manifest, project_state, plan.chapter
    )
    if not plan.retrospective_import:
        reasons.extend(validate_prewrite_integrity(
            project_root=project_root,
            chapter=plan.chapter,
            contract_path=plan.task_path,
            authorization_path=plan.authorization_path,
            project_state=project_state,
            four_zero_project=is_four_zero(manifest, project_state) and not migration_preserved,
            formal_directory=str(manifest["formal_directory"]),
            draft_directory=str(manifest["draft_directory"]),
        ))
        reasons.extend(_candidate_due_review_reasons(
            project_root=project_root,
            manifest=manifest,
            plan=plan,
            candidate_sha256=candidate_sha256,
            project_state=project_state,
        ))

    try:
        text = plan.draft_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        text = ""
        reasons.append("DRAFT_UNREADABLE")

    observed_length = {
        "measurement": "WORD_COUNT" if manifest.get("language") == "en" else "BODY_NON_WHITESPACE_CHARACTERS",
        "measured": count_english_words(text) if manifest.get("language") == "en" else count_non_whitespace_characters(text),
        "contract_bound": False,
    }
    length_result: LengthResult | None = None
    exception_applied = False
    try:
        if plan.retrospective_import:
            contract = _retrospective_length_contract(manifest)
            observed_length["contract_bound"] = True
            observed_length["contract_source"] = "RETROSPECTIVE_IMPORT_POLICY"
        else:
            length_layout = (manifest.get("artifact_layout") or {}).get("length_contract") or {}
            contract = load_length_contract(plan.length_contract_path, provenance=length_layout.get("provenance"))
            observed_length["contract_bound"] = True
            observed_length["contract_source"] = "IMMUTABLE_CHAPTER_CONTRACT"
        length_result = validate_length(text, contract)
        exception_applied = (
            length_result.result == "BLOCKED"
            and _retrospective_length_exception(project_root, manifest, plan.chapter, text)
        )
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
        else:
            # Workflow 4.2.0 keeps the chapter *target range* advisory, but new
            # candidates still have a mandatory 2000-body-character floor.
            effective_version = str(
                project_state.get("workflow_migration_version")
                or project_state.get("workflow_version")
                or manifest.get("workflow_version")
                or ""
            )
            if effective_version == "4.2.0":
                body_chars = count_non_whitespace_characters(text)
                if body_chars < 2000:
                    reasons.append(f"DRAFT_BODY_BELOW_2000_MINIMUM:{plan.chapter}:{body_chars}")
            else:
                reasons.extend(length_result.reasons)
    except (OSError, ValueError) as exc:
        reasons.append(str(exc) if str(exc) else "LENGTH_CONTRACT_MISSING")

    semantic_gates = tuple(
        gate for gate in plan.required_gates
        if gate not in {"chapter_task", "write_authorization", "length_contract"}
    )
    review_mode = manifest.get("semantic_review_mode")
    if review_mode == GIT_REVIEW_RECEIPT:
        semantic_gates = tuple(dict.fromkeys((*REQUIRED_DIMENSIONS, *semantic_gates)))
        semantic = load_and_validate_receipt(
            project_root=project_root,
            manifest=manifest,
            chapter=plan.chapter,
            draft_path=plan.draft_path,
            required_dimensions=semantic_gates,
            semantic_review_executor=(
                str(manifest.get("semantic_review_executor") or "")
                if migration_preserved
                else (
                    "WEB_CHATGPT" if is_four_zero(manifest, project_state)
                    else str(manifest.get("semantic_review_executor") or "")
                )
            ),
        )
    elif review_mode is not None:
        from .semantic_review import SemanticReviewResult
        semantic = SemanticReviewResult(
            status="BLOCKED",
            review_mode=str(review_mode),
            executor=None,
            dimensions={},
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
    if (
        is_four_zero(manifest, project_state)
        and not migration_preserved
        and semantic.receipt_schema_version != "2.2"
    ):
        reasons.append("FOUR_ZERO_FULL_FACT_DELTA_RECEIPT_REQUIRED")
    if semantic.status != "PASS":
        reasons.extend(item for item in semantic.required_revisions if item not in reasons)

    approval_scopes = set(semantic.owner_approval_scopes)
    if plan.retrospective_import and "RETROSPECTIVE_IMPORT" not in approval_scopes:
        reasons.append("RETROSPECTIVE_IMPORT_OWNER_APPROVAL_REQUIRED")
    if exception_applied and "LENGTH_EXCEPTION" not in approval_scopes:
        reasons.append("LENGTH_EXCEPTION_OWNER_APPROVAL_REQUIRED")

    reasons = list(dict.fromkeys(reasons))

    return {
        "chapter": plan.chapter,
        "draft_path": plan.draft_path.relative_to(project_root).as_posix(),
        "task_path": plan.task_path.relative_to(project_root).as_posix(),
        "authorization_path": plan.authorization_path.relative_to(project_root).as_posix(),
        "length_contract_path": plan.length_contract_path.relative_to(project_root).as_posix(),
        "retrospective_import": plan.retrospective_import,
        "prewrite_authorization_claimed": False if plan.retrospective_import else True,
        "length_exception_applied": exception_applied,
        "migration_preserved_historical_candidate": migration_preserved,
        "length": asdict(length_result) if length_result is not None else None,
        "observed_length": observed_length,
        "semantic_review": asdict(semantic),
        "result": "PASS" if not reasons else "BLOCKED",
        "reasons": reasons,
    }


def validate_project(
    *,
    project_root: Path,
    manifest: dict[str, Any],
    project_state: dict[str, Any],
    branch: str,
    input_commit: str | None,
    reviewer: SemanticReviewer | None = None,
) -> dict[str, Any]:
    """Validate a complete contiguous candidate batch.

    This function is deliberately fail-closed: one blocked, unreadable, missing,
    stale, or unreviewed chapter blocks the entire discovered batch. It never
    returns PASS for a passing prefix of a larger failed batch.
    """
    reviewer = reviewer or UnavailableSemanticReviewer()
    formal_until = int(project_state.get("formal_until", 0))
    status_workflow_version = effective_workflow_version(manifest, project_state) or str(manifest["workflow_version"])
    project_state_sha256 = hashlib.sha256(
        json.dumps(project_state, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    formal_errors = validate_formal_state_consistency(
        project_root=project_root, manifest=manifest, project_state=project_state
    )
    if formal_errors:
        return build_status(
            project_id=manifest["project_id"], project_path=manifest["project_path"], branch=branch,
            input_commit=input_commit, workflow_version=status_workflow_version,
            project_state_sha256=project_state_sha256,
            validation_profile=manifest["validation_profile"], formal_until_before=formal_until,
            formal_until_after=formal_until, status="BLOCKED", chapter_results=(), validation_results=(),
            blocking_reasons=formal_errors, batch_blocking_reasons=formal_errors,
            first_blocked_chapter=None, batch_first_blocked_chapter=None, retryable=False,
        )
    draft_chapters = discover_chapter_files(project_root / manifest["draft_directory"])
    gap = detect_gap_after_start(formal_until=formal_until, draft_chapters=draft_chapters)
    chapters = continuous_draft_range(formal_until=formal_until, draft_chapters=draft_chapters)
    discovered_range = format_range(chapters)

    if gap is not None:
        expected, found = gap
        blocked_chapter = f"CH{expected:03d}"
        return build_status(
            project_id=manifest["project_id"], project_path=manifest["project_path"], branch=branch,
            input_commit=input_commit, workflow_version=status_workflow_version,
            project_state_sha256=project_state_sha256,
            validation_profile=manifest["validation_profile"], formal_until_before=formal_until,
            formal_until_after=formal_until, discovered_range=discovered_range, processed_range=None,
            status="BLOCKED", first_blocked_chapter=blocked_chapter,
            blocking_reasons=(f"MISSING_CONTIGUOUS_CHAPTER_BEFORE_CH{found:03d}",),
            chapter_results=(), validation_results=(), batch_first_blocked_chapter=blocked_chapter,
            batch_blocking_reasons=(f"MISSING_CONTIGUOUS_CHAPTER_BEFORE_CH{found:03d}",),
            retryable=True,
        )
    if not chapters:
        return build_status(
            project_id=manifest["project_id"], project_path=manifest["project_path"], branch=branch,
            input_commit=input_commit, workflow_version=status_workflow_version,
            project_state_sha256=project_state_sha256,
            validation_profile=manifest["validation_profile"], formal_until_before=formal_until,
            formal_until_after=formal_until, status="IDLE", chapter_results=(), validation_results=(),
            retryable=True,
        )

    plans = build_validation_plan(project_root, manifest, [chapter.path for chapter in chapters])
    candidate_sha256: dict[str, str] = {}
    for plan in plans:
        try:
            candidate_sha256[plan.chapter] = hashlib.sha256(plan.draft_path.read_bytes()).hexdigest()
        except OSError:
            continue
    chapter_results = [
        _validate_one_plan(
            project_root=project_root,
            manifest=manifest,
            plan=plan,
            reviewer=reviewer,
            candidate_sha256=candidate_sha256,
            project_state=project_state,
        )
        for plan in plans
    ]
    first_blocked_row = next((row for row in chapter_results if row["result"] != "PASS"), None)

    if first_blocked_row is not None:
        needs_owner_action = any(
            reason.endswith("OWNER_APPROVAL_REQUIRED")
            for row in chapter_results
            for reason in row["reasons"]
        )
        return build_status(
            project_id=manifest["project_id"], project_path=manifest["project_path"], branch=branch,
            input_commit=input_commit, workflow_version=status_workflow_version,
            project_state_sha256=project_state_sha256,
            validation_profile=manifest["validation_profile"], formal_until_before=formal_until,
            formal_until_after=formal_until, discovered_range=discovered_range, processed_range=None,
            status="BLOCKED", first_blocked_chapter=first_blocked_row["chapter"],
            blocking_reasons=first_blocked_row["reasons"], chapter_results=(),
            validation_results=chapter_results, batch_first_blocked_chapter=first_blocked_row["chapter"],
            batch_blocking_reasons=first_blocked_row["reasons"], needs_owner_action=needs_owner_action,
            retryable=True,
        )

    return build_status(
        project_id=manifest["project_id"], project_path=manifest["project_path"], branch=branch,
        input_commit=input_commit, workflow_version=status_workflow_version,
        project_state_sha256=project_state_sha256,
        validation_profile=manifest["validation_profile"], formal_until_before=formal_until,
        formal_until_after=chapters[-1].number, discovered_range=discovered_range,
        processed_range=discovered_range, status="PASS", first_blocked_chapter=None,
        blocking_reasons=(), chapter_results=chapter_results, validation_results=chapter_results,
        batch_first_blocked_chapter=None, batch_blocking_reasons=(), needs_owner_action=False,
        retryable=True,
    )
