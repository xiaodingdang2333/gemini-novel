from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .ai_texture import scan_ai_texture
from .chapter_title_gate import analyze_directory_rhythm
from .paragraph_formatting_gate import check_paragraph_formatting
from .isolated_review_resilience import run_resilient_isolated_review
from .project_requirements import collect_project_requirements
from .quality_extension_common import ChapterInput, _canonical_sha256, _load_chapters
from .workflow_400_cycle import merge_working_memory
from .promotion_finalize import _state_after_chapter

WORKFLOW_VERSION = "4.2.0"
BATCH_SIZE = 5
PACKAGE_REL = Path("工程元数据/AGY_BATCH_PACKAGE.json")
LONG_TERM_REL = Path("工程元数据/长期记忆.json")
WORKING_MEMORY_REL = Path("工程元数据/批次工作记忆.json")
STATE_REL = Path("工程元数据/PROJECT_STATE.json")
DEFAULT_SOURCE_REPO = Path(__file__).resolve().parents[2]
DEFAULT_RUNNER_ROOT = Path.home() / ".local/state/gemini-novel/batches"
HUMAN_APPROVAL_REQUEST_DIR = "human-approval-requests"
HUMAN_APPROVAL_STATUS_AWAITING = "AWAITING_HUMAN_APPROVAL"
HUMAN_APPROVAL_STATUS_APPROVED = "APPROVED"


class BatchIntakeError(RuntimeError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        raise BatchIntakeError(f"JSON_INVALID:{path}") from exc
    if not isinstance(payload, dict):
        raise BatchIntakeError(f"JSON_OBJECT_REQUIRED:{path}")
    return payload


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _git(repo: Path, *args: str, check: bool = True, text: bool = True) -> str:
    cp = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=text, check=False)
    if check and cp.returncode != 0:
        stderr = cp.stderr.strip() if text else cp.stderr.decode(errors="replace").strip()
        raise BatchIntakeError(f"GIT_FAILED:{args[0] if args else 'git'}:{stderr}")
    return cp.stdout.strip() if text else cp.stdout


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _validate_confirmation_actor(confirmation: dict, project_root: Path) -> None:
    actor = confirmation.get("actor", "HUMAN_OWNER")
    if actor == "HUMAN_OWNER":
        return
    if actor != "CODEX_OWNER_DELEGATE":
        raise BatchIntakeError("OPERATOR_CONFIRMATION_ACTOR_INVALID")
    ref = confirmation.get("delegation_authority_ref")
    if not isinstance(ref, str) or not ref or Path(ref).is_absolute() or ".." in Path(ref).parts:
        raise BatchIntakeError("OPERATOR_DELEGATION_AUTHORITY_REF_INVALID")
    authority = (project_root / ref).resolve()
    canonical = Path(__file__).resolve().parents[2] / "migration/OWNER_OPERATOR_DELEGATION.json"
    if (not authority.is_relative_to(project_root.resolve()) or not authority.is_file()
            or not canonical.is_file() or authority.read_bytes() != canonical.read_bytes()
            or _sha(authority) != confirmation.get("delegation_authority_sha256")):
        raise BatchIntakeError("OPERATOR_DELEGATION_AUTHORITY_BINDING_INVALID")
    policy = _json(authority)
    if (policy.get("status") != "OWNER_EXPLICITLY_AUTHORIZED"
            or policy.get("actor") != actor or policy.get("quality_gates_still_mandatory") is not True):
        raise BatchIntakeError("OPERATOR_DELEGATION_NOT_AUTHORIZED")


def _body_non_whitespace_chars(path: Path) -> int:
    text = path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        lines = lines[1:]
    return len(re.sub(r"\s+", "", "".join(lines)))


def _validate_human_review_briefing(*, briefing: dict[str, Any], project_root: Path, batch_range: str) -> None:
    for key in ("previous_story_summary", "next_five_plan"):
        value = briefing.get(key)
        if not isinstance(value, str) or len(value.strip()) < 20 or len(value.strip()) > 1200:
            raise BatchIntakeError(f"HUMAN_APPROVAL_BRIEFING_FIELD_INVALID:{key}")

    match = re.fullmatch(r"CH(\d{3})_CH(\d{3})", batch_range)
    if not match:
        raise BatchIntakeError("HUMAN_APPROVAL_BATCH_RANGE_INVALID")
    start_num, end_num = int(match.group(1)), int(match.group(2))

    summary_scope = briefing.get("previous_story_summary_scope")
    if summary_scope != "ALL_PRIOR_FORMAL_CHAPTERS":
        raise BatchIntakeError("HUMAN_APPROVAL_PREVIOUS_SUMMARY_SCOPE_INVALID")
    expected_through = "NONE" if start_num == 1 else f"CH{start_num - 1:03d}"
    if briefing.get("previous_story_summary_through_chapter") != expected_through:
        raise BatchIntakeError(
            f"HUMAN_APPROVAL_PREVIOUS_SUMMARY_COVERAGE_INVALID:"
            f"{briefing.get('previous_story_summary_through_chapter')}:{expected_through}"
        )

    expected = [f"CH{number:03d}" for number in range(start_num, end_num + 1)]
    if not (1 <= len(expected) <= BATCH_SIZE):
        raise BatchIntakeError("HUMAN_APPROVAL_BATCH_RANGE_SIZE_INVALID")
    rows = briefing.get("current_five_chapters")
    if not isinstance(rows, list) or len(rows) != len(expected):
        raise BatchIntakeError("HUMAN_APPROVAL_CHAPTER_SUMMARIES_INVALID")
    if [str(row.get("chapter") or "") for row in rows if isinstance(row, dict)] != expected:
        raise BatchIntakeError("HUMAN_APPROVAL_CHAPTER_SUMMARY_ORDER_INVALID")

    total_summary_chars = 0
    for row, chapter in zip(rows, expected):
        if not isinstance(row, dict):
            raise BatchIntakeError("HUMAN_APPROVAL_CHAPTER_SUMMARIES_INVALID")
        title = row.get("title")
        summary = row.get("summary")
        actual = row.get("actual_char_count")
        if not isinstance(title, str) or not title.strip():
            raise BatchIntakeError(f"HUMAN_APPROVAL_CHAPTER_TITLE_INVALID:{chapter}")
        if not isinstance(summary, str) or len(summary.strip()) < 10 or len(summary.strip()) > 700:
            raise BatchIntakeError(f"HUMAN_APPROVAL_CHAPTER_SUMMARY_INVALID:{chapter}")
        if not isinstance(actual, int) or isinstance(actual, bool) or actual <= 0:
            raise BatchIntakeError(f"HUMAN_APPROVAL_CHAPTER_CHAR_COUNT_INVALID:{chapter}")
        matches = sorted((project_root / "正文").glob(f"{chapter}_*.md"))
        if len(matches) != 1:
            raise BatchIntakeError(f"HUMAN_APPROVAL_PENDING_FORMAL_INVALID:{chapter}:{len(matches)}")
        prose = matches[0]
        if actual != _body_non_whitespace_chars(prose):
            raise BatchIntakeError(f"HUMAN_APPROVAL_CHAPTER_CHAR_COUNT_MISMATCH:{chapter}")
        total_summary_chars += len(summary.strip())

    total = len(str(briefing["previous_story_summary"]).strip()) + len(str(briefing["next_five_plan"]).strip()) + total_summary_chars
    if total < 120 or total > 5000:
        raise BatchIntakeError("HUMAN_APPROVAL_BRIEFING_TOTAL_LENGTH_INVALID")


def _safe_name(project_id: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", project_id).strip("_")
    if not value:
        raise BatchIntakeError("PROJECT_ID_UNSAFE")
    return value


def _project_row(repo: Path, project_id: str) -> dict[str, Any]:
    registry = _json(repo / "workflow/PROJECT_REGISTRY.json")
    rows = [row for row in registry.get("projects", []) if isinstance(row, dict) and row.get("project_id") == project_id]
    if len(rows) != 1:
        raise BatchIntakeError(f"PROJECT_REGISTRY_MATCH_REQUIRED:{project_id}:{len(rows)}")
    row = rows[0]
    project_path = str(row.get("project_path") or "")
    if not project_path or Path(project_path).is_absolute() or ".." in Path(project_path).parts:
        raise BatchIntakeError("PROJECT_PATH_INVALID")
    return row


def _approved_until(state: dict[str, Any]) -> int:
    value = state.get("server_approved_until", state.get("formal_until", 0))
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise BatchIntakeError("APPROVED_UNTIL_INVALID") from exc


def _expected_chapters(approved_until: int) -> list[str]:
    return [f"CH{n:03d}" for n in range(approved_until + 1, approved_until + BATCH_SIZE + 1)]


def _human_approval_request_path(runner_root: Path, project_id: str) -> Path:
    return runner_root / HUMAN_APPROVAL_REQUEST_DIR / f"{_safe_name(project_id)}.json"


def _require_previous_human_gate_clear(state: dict[str, Any]) -> None:
    rebaseline = str(state.get("quality_rebaseline_status") or "")
    if rebaseline == "REQUIRED":
        raise BatchIntakeError("QUALITY_REBASELINE_REQUIRED_BEFORE_NEW_BATCH")
    gate = state.get("human_batch_gate")
    if isinstance(gate, dict) and gate.get("status") == HUMAN_APPROVAL_STATUS_AWAITING:
        raise BatchIntakeError(
            f"HUMAN_BATCH_APPROVAL_REQUIRED:{gate.get('batch_range') or 'UNKNOWN'}"
        )


def _story_stage_ends_at(project_root: Path, state: dict[str, Any], chapter_number: int) -> bool:
    ref = str(state.get("current_story_stage_ref") or "")
    if not ref:
        return False
    path = (project_root / ref).resolve()
    try:
        path.relative_to(project_root.resolve())
    except ValueError:
        return False
    if not path.is_file():
        return False
    try:
        stage = _json(path)
        end = int(((stage.get("chapter_range") or {}).get("to")) or 0)
    except (TypeError, ValueError, BatchIntakeError):
        return False
    return end == chapter_number


def _cross_window_triggers(project_root: Path, state: dict[str, Any], after: int) -> list[str]:
    triggers: list[str] = []
    if after > 0 and after % 20 == 0:
        triggers.append("TWENTY_CHAPTER_BOUNDARY")
    if after >= 10 and _story_stage_ends_at(project_root, state, after):
        triggers.append("STORY_STAGE_END")
    return triggers


def _native_original_workflow_preflight(*, source_repo: Path, workspace: Path,
                                       marker: dict, runner_root: Path) -> list[str]:
    project = workspace / marker["project_path"]
    state = _json(project / STATE_REL)
    native_bundle = (source_repo / "workflow/current/TARGET_EXECUTION_AUTHORITY.json").is_file()
    if not native_bundle and state.get("execution_owner") != "antigravity":
        return []  # Historical source-engine compatibility, not native authority.
    if (state.get("execution_owner") != "antigravity"
            or state.get("execution_origin") != "antigravity"):
        return ["NATIVE_BATCH_PROJECT_EXECUTION_AUTHORITY_INVALID"]
    if (state.get("chapter_production_authorized") is not True or state.get("phase") not in {
            "P7_CHAPTER_PRODUCTION", "CURRENT_VOLUME_READY", "CHAPTER_PRODUCTION", "READY_TO_WRITE"}):
        return ["NATIVE_BATCH_CHAPTER_PRODUCTION_NOT_AUTHORIZED"]
    validator = source_repo / "scripts/novel_quality_runtime/validate_workflow.py"
    if not validator.is_file():
        return ["NATIVE_BATCH_ORIGINAL_WORKFLOW_VALIDATOR_MISSING"]
    try:
        completed = subprocess.run([
            sys.executable, str(validator), str(workspace), "--project-path", marker["project_path"],
        ], capture_output=True, text=True, timeout=180, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return ["NATIVE_BATCH_ORIGINAL_WORKFLOW_PREFLIGHT_EXECUTION_FAILED"]
    log = runner_root / "results" / f"{_safe_name(marker['project_id'])}-workflow-preflight.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(completed.stdout + completed.stderr, encoding="utf-8")
    return [] if completed.returncode == 0 else ["NATIVE_BATCH_ORIGINAL_WORKFLOW_PREFLIGHT_FAILED"]


def _cross_window_paths(
    *, project_root: Path, draft_paths: list[Path], approved_until: int, after: int,
) -> list[Path]:
    start = max(1, after - 19)
    paths: list[Path] = []
    for number in range(start, approved_until + 1):
        matches = sorted((project_root / "正文").glob(f"CH{number:03d}_*.md"))
        if len(matches) != 1:
            raise BatchIntakeError(f"CROSS_WINDOW_FORMAL_CHAPTER_INVALID:CH{number:03d}:{len(matches)}")
        paths.append(matches[0])
    paths.extend(draft_paths)
    if len(paths) < 10:
        raise BatchIntakeError("CROSS_WINDOW_REQUIRES_AT_LEAST_TEN_CHAPTERS")
    if len(paths) > 20:
        raise BatchIntakeError("CROSS_WINDOW_EXCEEDS_TWENTY_CHAPTERS")
    return paths


def _workspace_paths(runner_root: Path, project_id: str) -> tuple[Path, Path, Path]:
    safe = _safe_name(project_id)
    return (
        runner_root / "worktrees" / safe,
        runner_root / "state" / f"{safe}.json",
        runner_root / "results" / f"{safe}.json",
    )


def prepare_workspace(*, source_repo: Path, runner_root: Path, project_id: str) -> dict[str, Any]:
    source_repo = source_repo.resolve()
    runner_root.mkdir(parents=True, exist_ok=True)
    _git(source_repo, "fetch", "--prune", "origin")
    current_branch = _git(source_repo, "branch", "--show-current")
    if current_branch != "main":
        raise BatchIntakeError(f"SOURCE_REPO_MAIN_REQUIRED:{current_branch}")
    if _git(source_repo, "-c", "core.quotePath=false", "status", "--porcelain"):
        raise BatchIntakeError("SOURCE_REPO_DIRTY")
    _git(source_repo, "merge", "--ff-only", "origin/main")
    base = _git(source_repo, "rev-parse", "origin/main")
    row = _project_row(source_repo, project_id)
    project_path = str(row["project_path"])
    state = _json(source_repo / project_path / STATE_REL)
    _require_previous_human_gate_clear(state)
    if (state.get("production_pause") or {}).get("status") == "PAUSED_BY_USER":
        raise BatchIntakeError("PRODUCTION_PAUSED_BY_USER_EXPLICIT_RESUME_REQUIRED")
    approved = _approved_until(state)
    try:
        batch_anchor = int(state.get("five_chapter_batch_anchor", 1) or 1)
    except (TypeError, ValueError) as exc:
        raise BatchIntakeError("FIVE_CHAPTER_BATCH_ANCHOR_INVALID") from exc
    if batch_anchor < 1:
        raise BatchIntakeError("FIVE_CHAPTER_BATCH_ANCHOR_INVALID")
    boundary_base = batch_anchor - 1
    if approved < boundary_base or (approved - boundary_base) % BATCH_SIZE != 0:
        raise BatchIntakeError(
            f"APPROVED_BOUNDARY_NOT_ON_FIVE_CHAPTER_CADENCE:{approved}:anchor={batch_anchor}"
        )
    workspace, marker_path, result_path = _workspace_paths(runner_root, project_id)
    if result_path.is_file():
        pending = _json(result_path)
        if pending.get("status") == "PASS_AWAITING_HUMAN_APPROVAL":
            raise BatchIntakeError(
                f"HUMAN_BATCH_APPROVAL_REQUIRED:{pending.get('range') or 'UNKNOWN'}"
            )
    workspace.parent.mkdir(parents=True, exist_ok=True)
    marker_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.parent.mkdir(parents=True, exist_ok=True)

    if workspace.exists():
        if not (workspace / ".git").exists():
            raise BatchIntakeError(f"WORKSPACE_NOT_GIT_WORKTREE:{workspace}")
        dirty = _git(workspace, "-c", "core.quotePath=false", "status", "--porcelain")
        if dirty:
            raise BatchIntakeError("PENDING_SERVER_BATCH_EXISTS")
        _git(workspace, "reset", "--hard", "origin/main")
        _git(workspace, "clean", "-fd")
    else:
        _git(source_repo, "worktree", "add", "--detach", str(workspace), "origin/main")

    marker = {
        "schema_version": "1.0", "workflow_version": WORKFLOW_VERSION,
        "project_id": project_id, "project_path": project_path,
        "base_main_commit": base, "base_approved_until": approved,
        "expected_chapters": _expected_chapters(approved),
        "workspace": str(workspace), "prepared_at": _now(),
    }
    marker["quality_version"] = "4.2.1"  # New batches only; historical markers remain valid.
    _write_json(marker_path, marker)
    if result_path.exists():
        result_path.unlink()
    return marker


def _validate_fact_delta(delta: Any, chapter: str) -> list[str]:
    keys = (
        "facts_added", "debts_opened", "debts_resolved", "character_state_changes",
        "relationship_state_changes", "knowledge_changes", "tasks_opened", "tasks_resolved",
        "foreshadowing_opened", "foreshadowing_resolved", "promises_opened",
        "promises_resolved", "causal_links_added",
    )
    if not isinstance(delta, dict):
        return [f"FACT_DELTA_INVALID:{chapter}"]
    reasons: list[str] = []
    for key in keys:
        value = delta.get(key)
        if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
            reasons.append(f"FACT_DELTA_FIELD_INVALID:{chapter}:{key}")
    return reasons


def validate_package(*, workspace: Path, marker: dict[str, Any]) -> tuple[dict[str, Any], Path, list[Path], list[str]]:
    project_root = workspace / str(marker["project_path"])
    package_path = project_root / PACKAGE_REL
    if not package_path.is_file():
        raise BatchIntakeError("AGY_BATCH_PACKAGE_MISSING")
    package = _json(package_path)
    reasons: list[str] = []
    if package.get("schema_version") != "1.0" or package.get("workflow_version") != WORKFLOW_VERSION:
        reasons.append("AGY_BATCH_PACKAGE_VERSION_INVALID")
    if package.get("project_id") != marker.get("project_id"):
        reasons.append("AGY_BATCH_PACKAGE_PROJECT_MISMATCH")
    if package.get("base_main_commit") != marker.get("base_main_commit"):
        reasons.append("AGY_BATCH_PACKAGE_BASE_COMMIT_MISMATCH")
    if package.get("base_approved_until") != marker.get("base_approved_until"):
        reasons.append("AGY_BATCH_PACKAGE_BASE_BOUNDARY_MISMATCH")
    quality_421 = marker.get("quality_version") == "4.2.1"
    if quality_421 and package.get("quality_version") != "4.2.1":
        reasons.append("WEB_BATCH_421_QUALITY_VERSION_REQUIRED")
    rows = package.get("chapters")
    if not isinstance(rows, list) or len(rows) != BATCH_SIZE:
        reasons.append("AGY_BATCH_PACKAGE_MUST_HAVE_EXACTLY_FIVE_CHAPTERS")
        rows = []
    expected = list(marker.get("expected_chapters") or [])
    actual = [str(row.get("chapter") or "") for row in rows if isinstance(row, dict)]
    if actual != expected:
        reasons.append(f"AGY_BATCH_CHAPTER_RANGE_INVALID:{actual}:{expected}")

    draft_paths: list[Path] = []
    contract_rows: list[tuple[str, dict[str, str]]] = []
    for row in rows:
        if not isinstance(row, dict):
            reasons.append("AGY_BATCH_CHAPTER_ROW_INVALID")
            continue
        chapter = str(row.get("chapter") or "")
        ref = str(row.get("draft_ref") or "")
        if not ref or Path(ref).is_absolute() or ".." in Path(ref).parts:
            reasons.append(f"DRAFT_REF_INVALID:{chapter}")
            continue
        path = project_root / ref
        try:
            relative = path.resolve().relative_to(project_root.resolve())
        except ValueError:
            reasons.append(f"DRAFT_REF_ESCAPES_PROJECT:{chapter}")
            continue
        if not relative.as_posix().startswith("草稿/") or not path.is_file():
            reasons.append(f"DRAFT_FILE_MISSING_OR_WRONG_DIRECTORY:{chapter}:{ref}")
            continue
        if not path.name.startswith(f"{chapter}_"):
            reasons.append(f"DRAFT_FILENAME_CHAPTER_MISMATCH:{chapter}:{path.name}")
        title = str(row.get("title") or "").strip()
        filename_title = path.stem.split("_", 1)[1] if "_" in path.stem else ""
        if title != filename_title:
            reasons.append(f"TITLE_FILENAME_MISMATCH:{chapter}")
        self_check = row.get("author_self_check")
        if (
            not isinstance(self_check, dict)
            or self_check.get("result") != "PASS"
            or self_check.get("completed_before_advance") is not True
        ):
            reasons.append(f"AUTHOR_SELF_CHECK_PASS_REQUIRED:{chapter}")
        text = path.read_text(encoding="utf-8-sig")
        lines = text.splitlines()
        # Match the actual chapter number and complete title, not a title substring.
        if not lines or not lines[0].lstrip().startswith("#"):
            reasons.append(f"TITLE_H1_MISMATCH:{chapter}")
        else:
            h1 = lines[0].lstrip("#").strip()
            parsed = re.fullmatch(r"第\s*0*(\d+)\s*章\s*(.+)", h1)
            if parsed is None:
                parsed = re.fullmatch(r"CH\s*0*(\d+)\s*(?:[｜|:：\-]\s*)?(.+)", h1, re.I)
            expected_num = int(chapter[2:]) if re.fullmatch(r"CH\d{3}", chapter) else -1
            if not parsed or int(parsed.group(1)) != expected_num or parsed.group(2).strip() != title:
                reasons.append(f"TITLE_H1_MISMATCH:{chapter}")

        if quality_421:
            # This is prospective. Do not require contracts for already approved prose.
            contract = row.get("reader_contract")
            keys = ("material_event", "character_choice", "story_state_change", "reader_payoff", "next_reader_question")
            if not isinstance(contract, dict) or any(
                not isinstance(contract.get(k), str) or len(contract[k].strip()) < 8 for k in keys
            ):
                reasons.append(f"READER_CONTRACT_421_REQUIRED:{chapter}")
            else:
                contract_rows.append((chapter, contract))

        # Workflow 4.2.0 separates an advisory target range from a mandatory
        # minimum floor for *new candidates*.  The target range must never cause
        # padding, but a candidate below 2000 body non-whitespace characters may
        # not enter isolated review.  The only allowed fixes are a natural
        # merge/rechapter or filling a concrete missing story/scene/character/
        # causal function.  Already-promoted formal history is grandfathered.
        body_lines = lines[1:] if lines and lines[0].lstrip().startswith("#") else lines
        body_non_whitespace_chars = len(re.sub(r"\s+", "", "".join(body_lines)))
        if body_non_whitespace_chars < 2000:
            reasons.append(
                f"DRAFT_BODY_BELOW_2000_MINIMUM:{chapter}:{body_non_whitespace_chars}"
            )

        # Preserve the upstream 2000 non-whitespace gate and separately enforce
        # the user's Chinese chapter requirement; punctuation cannot count.
        hanzi = len(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]", "\n".join(lines[1:])))
        if hanzi < 2500:
            reasons.append(f"DRAFT_CHINESE_HANZI_BELOW_2500:{chapter}:{hanzi}")
        reasons.extend(_validate_fact_delta(row.get("fact_delta"), chapter))
        draft_paths.append(path)

    if quality_421 and len(contract_rows) >= 3:
        for field in ("material_event", "reader_payoff"):
            counts: dict[str, int] = {}
            for _chapter, contract in contract_rows:
                claim = re.sub(r"\s+", "", contract[field])
                counts[claim] = counts.get(claim, 0) + 1
            if any(count >= 3 for count in counts.values()):
                reasons.append(f"READER_CONTRACT_REPEATED_CLAIM:{field}")

    # Porcelain's leading status columns are significant. _git's text mode
    # strips the first line's leading space, shifting its path by one byte.
    status_lines = _git(workspace, "-c", "core.quotePath=false", "status", "--porcelain", "--untracked-files=all", text=False).decode("utf-8").splitlines()
    declared_drafts = {str(row.get("draft_ref") or "") for row in rows if isinstance(row, dict)}
    project_prefix = str(marker["project_path"]).rstrip("/") + "/"
    for line in status_lines:
        changed = line[3:].strip()
        if " -> " in changed:
            changed = changed.split(" -> ", 1)[1]
        if not changed.startswith(project_prefix):
            reasons.append(f"UNRELATED_WORKSPACE_CHANGE:{changed}")
            continue
        rel = changed[len(project_prefix):]
        if rel.startswith("草稿/") and rel not in declared_drafts:
            reasons.append(f"UNDECLARED_CANDIDATE_FILE_MAY_NOT_ENTER_APPROVED_GIT:{rel}")
        if rel.startswith("正文/") or rel.startswith("evidence/"):
            reasons.append(f"AUTHOR_MAY_NOT_PREWRITE_SERVER_AUTHORITY:{rel}")
        if rel.startswith("audits/"):
            name = Path(rel).name
            server_review_artifact = (
                name.startswith("AI_TEXTURE_SCAN_")
                # This current-range scratch scan is always recomputed by
                # _machine_check; its previous verdict grants no authority.
                # Keep a failed check from rejecting its own output on retry.
                or (bool(expected) and name ==
                    f"TITLE_DIRECTORY_RHYTHM_{expected[0]}_{expected[-1]}.json")
                or (bool(expected) and name ==
                    f"PARAGRAPH_FORMATTING_{expected[0]}_{expected[-1]}.json")
                or name.startswith("ISOLATED_AGY_REVIEW_")
                or name.startswith("ISOLATED_REVIEW_CONVERGENCE_")
                or name.startswith("SERVER_BATCH_REVIEW_")
            )
            if not server_review_artifact:
                reasons.append(f"AUTHOR_MAY_NOT_PREWRITE_SERVER_AUTHORITY:{rel}")
        if rel in {STATE_REL.as_posix(), LONG_TERM_REL.as_posix(), WORKING_MEMORY_REL.as_posix()}:
            reasons.append(f"AUTHOR_MAY_NOT_MUTATE_APPROVED_STATE:{rel}")
    return package, project_root, draft_paths, list(dict.fromkeys(reasons))


def _recent_formal(project_root: Path, approved_until: int) -> list[Path]:
    root = project_root / "正文"
    rows: list[Path] = []
    for number in range(max(1, approved_until - 4), approved_until + 1):
        matches = sorted(root.glob(f"CH{number:03d}_*.md"))
        if len(matches) == 1:
            rows.append(matches[0])
    return rows


def _machine_check(*, project_root: Path, draft_paths: list[Path], approved_until: int) -> tuple[dict[str, Any], list[ChapterInput], list[str]]:
    chapters = _load_chapters(draft_paths)
    recent_formal = _recent_formal(project_root, approved_until)
    scan = scan_ai_texture(
        project_root=project_root,
        candidate_chapters=chapters,
        recent_formal_paths=recent_formal,
    )
    reasons: list[str] = []
    if scan.get("result") != "PASS":
        reasons.extend(str(row.get("code")) for row in scan.get("hard_findings", []) if isinstance(row, dict))
    audit_dir = project_root / "audits"
    audit_dir.mkdir(parents=True, exist_ok=True)
    range_name = f"{chapters[0].chapter}_{chapters[-1].chapter}"
    _write_json(audit_dir / f"AI_TEXTURE_SCAN_{range_name}.json", scan)

    recent_titles = [path.stem.split("_", 1)[1] for path in recent_formal[-4:] if "_" in path.stem]
    current_titles = [chapter.path.stem.split("_", 1)[1] for chapter in chapters if "_" in chapter.path.stem]
    title_rhythm = analyze_directory_rhythm(
        recent_titles + current_titles,
        protected_prefix_count=len(recent_titles),
    )
    _write_json(audit_dir / f"TITLE_DIRECTORY_RHYTHM_{range_name}.json", title_rhythm)
    reasons.extend(str(code) for code in title_rhythm.get("blocking_reasons", []))

    paragraph_audits: dict[str, Any] = {}
    for chapter in chapters:
        text = chapter.path.read_text(encoding="utf-8-sig")
        num = int(chapter.chapter[2:]) if re.fullmatch(r"CH\d{3}", chapter.chapter) else 1
        p_check = check_paragraph_formatting(text, chapter_num=num)
        paragraph_audits[chapter.chapter] = p_check
        if p_check.get("result") != "PASS":
            reasons.extend(f"{chapter.chapter}:{code}" for code in p_check.get("blocking_reasons", []))
    _write_json(audit_dir / f"PARAGRAPH_FORMATTING_{range_name}.json", paragraph_audits)

    return scan, chapters, list(dict.fromkeys(reasons))


def _result_path(runner_root: Path, project_id: str) -> Path:
    return _workspace_paths(runner_root, project_id)[2]


def _refresh_native_derived_authorities(
    *, source_repo: Path, workspace: Path, project_root: Path, state: dict[str, Any],
) -> None:
    """Derive numeric truth and the index from reviewed native formal blobs."""
    if state.get("execution_owner") != "antigravity":
        return
    from .agy_batch_evidence import validate_formal_batches
    reasons = validate_formal_batches(project_root, int(state["formal_until"]))
    if reasons:
        raise BatchIntakeError(f"NATIVE_DERIVED_AUTHORITIES_EVIDENCE_INVALID:{reasons}")
    from .agy_batch_intake import configure_reviewer
    from .agy_calibration_archive import archive_runtime_calibration
    calibration_path = configure_reviewer()
    archive_runtime_calibration(
        project=project_root, root=source_repo,
        command=os.environ["NOVEL_ISOLATED_REVIEW_COMMAND"], receipt_path=calibration_path,
    )
    entries = []
    for number in range(1, int(state["formal_until"]) + 1):
        chapter = f"CH{number:03d}"
        matches = sorted((project_root / "正文").glob(f"{chapter}_*.md"))
        if len(matches) != 1:
            raise BatchIntakeError(f"NATIVE_INDEX_FORMAL_RANGE_INVALID:{chapter}")
        prose = matches[0]
        bundle_path = project_root / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
        bundle = _json(bundle_path)
        formal_ref = prose.relative_to(project_root).as_posix()
        if (bundle.get("result") != "PASS" or bundle.get("formal_ref") != formal_ref
                or bundle.get("formal_utf8_sha256") != _sha(prose)):
            raise BatchIntakeError(f"NATIVE_INDEX_FORMAL_BUNDLE_MISMATCH:{chapter}")
        entries.append({
            "chapter": chapter, "formal_path": formal_ref,
            "formal_utf8_sha256": _sha(prose),
            "bundle_ref": bundle_path.relative_to(project_root).as_posix(),
            "bundle_sha256": _sha(bundle_path), "result": "PASS",
        })
    validator = source_repo / "scripts/novel_quality_runtime/validate_any_project_integrity.py"
    result = subprocess.run(
        [sys.executable, str(validator), str(workspace),
         project_root.relative_to(workspace).as_posix(), "--write-manifest"],
        capture_output=True, text=True, check=False,
    )
    if result.returncode:
        raise BatchIntakeError(f"NATIVE_EXACT_NUMERIC_INTEGRITY_FAILED:{result.stdout}:{result.stderr}")
    index_path = project_root / "工程元数据/EVIDENCE_INDEX.json"
    index = {
        "schema_version": "1.1", "index_model": "ONE_BUNDLE_PER_CHAPTER",
        "evidence_model": "4.2", "project_id": state["project_id"],
        "workflow_version": WORKFLOW_VERSION, "formal_until": state["formal_until"],
        "chapters": entries, "status": "CURRENT",
    }
    _write_json(index_path, index)
    inputs = {
        "evidence_index_sha256": _sha(index_path),
        "formal_blob_set_sha256": _canonical_sha256(entries),
        "long_term_memory_sha256": _sha(project_root / LONG_TERM_REL),
    }
    _write_json(project_root / "工程元数据/CONTINUITY_STATE.json", {
        "schema_version": "1.1", "evidence_model": "4.2",
        "project_id": state["project_id"], "formal_until": state["formal_until"],
        "current_volume": state.get("current_volume_id"),
        "current_story_stage": state.get("current_story_stage_id"),
        "content_review_model": "LONG_TERM_MEMORY_PLUS_ISOLATED_AGY_BATCH_REVIEW",
        "continuity_inputs": inputs, "ready_root": _canonical_sha256(inputs),
        "status": "CURRENT",
    })
    for original, human in (
        ("BOOK_VOICE_CARD.json", "作品声纹卡.json"),
        ("PUBLICATION_PACKAGE_LOCK.json", "发布资料锁.json"),
    ):
        original_path = project_root / "工程元数据" / original
        human_path = project_root / "工程元数据" / human
        if original_path.is_file():
            if original_path.is_symlink() or human_path.is_symlink():
                raise BatchIntakeError(f"NATIVE_HUMAN_ALIAS_SYMLINK:{human}")
            labels = {
                "schema_version": "结构版本", "workflow_version": "流程版本",
                "project_id": "项目编号", "status": "锁定状态", "actor": "确认者",
                "source_range": "来源章节范围", "narrative_distance": "叙述距离",
                "explanation_boundary": "解释边界",
                "character_observation_differences": "人物观察差异",
                "dialogue_boundaries": "对白边界", "forbidden_generic_patterns": "禁止通用模式",
                "locked_at": "锁定时间", "package_ref": "资料包路径",
                "package_sha256": "资料包SHA256", "confirmed_file_sha256": "已确认文件SHA256",
                "original_confirmation_at": "原确认时间",
                "confirmation_authority_ref": "确认授权路径",
                "confirmation_authority_sha256": "确认授权SHA256",
                "independent_review_ref": "独立审稿路径",
                "independent_review_sha256": "独立审稿SHA256",
                "record_type": "记录类型", "public_upload_authorized": "公开上传已授权",
            }
            _write_json(human_path, {
                **{labels.get(key, key): value for key, value in _json(original_path).items()},
                "机器权威文件": original_path.relative_to(project_root).as_posix(),
                "机器权威SHA256": _sha(original_path),
            })


def _write_result(runner_root: Path, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    _write_json(_result_path(runner_root, project_id), payload)
    return payload


def _formalize(
    *, project_root: Path, package: dict[str, Any], chapters: list[ChapterInput],
    isolated_evidence: dict[str, Any], base_commit: str,
) -> list[dict[str, Any]]:
    state_path = project_root / STATE_REL
    state = _json(state_path)
    before = _approved_until(state)
    after = before + BATCH_SIZE
    if [c.number for c in chapters] != list(range(before + 1, after + 1)):
        raise BatchIntakeError("FINALIZE_CHAPTER_RANGE_CHANGED")
    # Validate the complete target range and next chapter transition before
    # moving any drafts or applying their memory. A bad rollover must leave
    # the reviewed candidates and their prior formal state recoverable.
    new_state = _state_after_chapter(project_root, state, after)
    for row in package["chapters"]:
        target = project_root / "正文" / Path(row["draft_ref"]).name
        if target.exists():
            raise BatchIntakeError(f"FORMAL_TARGET_ALREADY_EXISTS:{row['chapter']}")
    long_path = project_root / LONG_TERM_REL
    if not long_path.is_file():
        raise BatchIntakeError("LONG_TERM_MEMORY_MISSING")
    long_term = _json(long_path)
    working = {
        "schema_version": "1.0", "project_id": package["project_id"], "base_formal_until": before,
        "chapters": [{"chapter": row["chapter"], "fact_delta": row["fact_delta"]} for row in package["chapters"]],
    }
    merged = merge_working_memory(long_term, working, new_formal_until=after)

    formal_root = project_root / "正文"
    formal_root.mkdir(parents=True, exist_ok=True)
    evidence_root = project_root / "evidence"
    range_name = f"{chapters[0].chapter}_{chapters[-1].chapter}"
    review_ref = str(isolated_evidence.get("ref") or "")
    review_sha = str(isolated_evidence.get("sha256") or "")
    chapter_results: list[dict[str, Any]] = []
    for chapter, row in zip(chapters, package["chapters"]):
        draft = project_root / row["draft_ref"]
        destination = formal_root / draft.name
        if destination.exists():
            raise BatchIntakeError(f"FORMAL_TARGET_ALREADY_EXISTS:{chapter.chapter}")
        shutil.copyfile(draft, destination)
        if _sha(destination) != chapter.raw_sha256:
            raise BatchIntakeError(f"FORMAL_COPY_SHA_MISMATCH:{chapter.chapter}")
        chapter_evidence_root = evidence_root / chapter.chapter
        formal_ref = destination.relative_to(project_root).as_posix()
        chapter_review = {
            "schema_version": "1.0", "workflow_version": WORKFLOW_VERSION,
            "project_id": package["project_id"], "chapter": chapter.chapter,
            "formal_ref": formal_ref, "formal_utf8_sha256": chapter.raw_sha256,
            "author_self_check": row["author_self_check"],
            "machine_check": "PASS", "isolated_review": "PASS",
            "server_batch_review_ref": review_ref, "server_batch_review_sha256": review_sha,
            "base_main_commit": base_commit, "result": "PASS", "reviewed_at": _now(),
        }
        chapter_review_path = chapter_evidence_root / "SERVER_CHAPTER_REVIEW_RESULT.json"
        _write_json(chapter_review_path, chapter_review)
        chapter_review_ref = chapter_review_path.relative_to(project_root).as_posix()
        chapter_review_sha = _sha(chapter_review_path)
        bundle = {
            "schema_version": "4.2", "workflow_version": WORKFLOW_VERSION,
            "project_id": package["project_id"], "chapter": chapter.chapter,
            "formal_ref": formal_ref, "formal_utf8_sha256": chapter.raw_sha256,
            "server_batch_review_ref": review_ref, "server_batch_review_sha256": review_sha,
            "server_chapter_review_ref": chapter_review_ref,
            "server_chapter_review_sha256": chapter_review_sha,
            "base_main_commit": base_commit, "result": "PASS",
        }
        _write_json(chapter_evidence_root / "CHAPTER_EVIDENCE_BUNDLE.json", bundle)
        chapter_results.append({
            "chapter": chapter.chapter, "result": "PASS",
            "chapter_sha256": chapter.raw_sha256,
            "server_chapter_review_ref": chapter_review_ref,
            "server_chapter_review_sha256": chapter_review_sha,
        })
        draft.unlink()

    _write_json(long_path, merged)
    _write_json(project_root / WORKING_MEMORY_REL, {
        "schema_version": "1.0", "project_id": package["project_id"],
        "base_formal_until": after, "chapters": [], "status": "EMPTY_AFTER_SERVER_BATCH_PROMOTION",
    })
    new_state.update({
        "workflow_migration_version": WORKFLOW_VERSION,
        "ruleset_id": _json(Path(__file__).resolve().parents[2] / "VERSION.json")["effective_ruleset_id"],
        "server_approved_until": after,
        "server_approved_until_4_2": after,
        "transport_mode": "SERVER_LOCAL_AGY_REVIEW_THEN_HUMAN_APPROVED_GIT_MAIN",
        "draft_until": after,
        "formal_until": after,
        "last_server_batch_range": range_name,
        "last_server_batch_review_ref": review_ref,
        "agy_review_status": f"PASSED_CH{before+1:03d}_CH{after:03d}_NEXT_DUE_CH{after+BATCH_SIZE:03d}",
        "human_batch_gate": {
            "status": HUMAN_APPROVAL_STATUS_AWAITING,
            "batch_range": range_name,
            "chapter_sha256": {chapter.chapter: chapter.raw_sha256 for chapter in chapters},
            "briefing_required": True,
            "briefing_sections": [
                "previous_story_summary",
                "current_five_chapters",
                "next_five_plan",
            ],
            "chapter_summaries_required": True,
            "actual_char_count_required_per_chapter": True,
            "full_text_required": False,
            "explicit_user_confirmation_required": True,
        },
        "status": f"SERVER_BATCH_APPROVED_THROUGH_CH{after:03d}_AWAITING_HUMAN_APPROVAL",
        "status_中文": f"服务器五章批次已审核通过；尚未提交 Git。必须先展示前情、逐章简介与每章实际字数、后五章规划，并取得人工确认。",
        "next_action": "AGY_SHOW_HUMAN_REVIEW_PACKAGE_AND_REQUEST_EXPLICIT_APPROVAL",
        "updated_at": _now(),
    })
    for key in ("current_candidate_chapter", "current_candidate_title", "current_candidate_ref", "promotion_allowed"):
        new_state.pop(key, None)
    _write_json(state_path, new_state)

    package_path = project_root / PACKAGE_REL
    immutable_package = project_root / "audits" / f"AGY_BATCH_PACKAGE_{range_name}.json"
    _write_json(immutable_package, package)
    if package_path.exists():
        package_path.unlink()
    return chapter_results


def _blob_sha256(repo: Path, commit: str, rel: str) -> str:
    cp = subprocess.run(["git", "-C", str(repo), "show", f"{commit}:{rel}"], capture_output=True, check=False)
    if cp.returncode != 0:
        raise BatchIntakeError(f"POST_PUSH_BLOB_MISSING:{rel}")
    return hashlib.sha256(cp.stdout).hexdigest()


def _bind_batch_audit(*, project_root: Path, chapters: list[ChapterInput], audit_path: Path) -> None:
    audit_ref = audit_path.relative_to(project_root).as_posix()
    audit_sha = _sha(audit_path)
    for chapter in chapters:
        path = project_root / f"evidence/{chapter.chapter}/CHAPTER_EVIDENCE_BUNDLE.json"
        bundle = _json(path)
        bundle.update(batch_audit_ref=audit_ref, batch_audit_sha256=audit_sha)
        _write_json(path, bundle)


def review_and_publish(*, source_repo: Path, runner_root: Path, project_id: str) -> dict[str, Any]:
    workspace, marker_path, _ = _workspace_paths(runner_root, project_id)
    if not marker_path.is_file() or not workspace.exists():
        raise BatchIntakeError("BATCH_WORKSPACE_NOT_PREPARED")
    marker = _json(marker_path)
    if marker.get("workflow_version") != WORKFLOW_VERSION or marker.get("project_id") != project_id:
        raise BatchIntakeError("BATCH_WORKSPACE_MARKER_INVALID")
    base = str(marker["base_main_commit"])
    _git(source_repo, "fetch", "--prune", "origin")
    current_main = _git(source_repo, "rev-parse", "origin/main")
    if current_main != base:
        payload = {
            "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":project_id,
            "range":"_".join(marker.get("expected_chapters") or []),"status":"BLOCKED",
            "base_main_commit":base,"chapter_sha256":{},
            "machine_check":{"result":"BLOCKED","reasons":["BASE_MAIN_MOVED_REPREPARE_BATCH"]},
            "isolated_review":{"result":"NOT_RUN"},"approved_commit":None,"origin_main_verified":False,"generated_at":_now(),
        }
        return _write_result(runner_root, project_id, payload)
    if _git(workspace, "rev-parse", "HEAD") != base:
        raise BatchIntakeError("BATCH_WORKSPACE_HEAD_MOVED_BEFORE_REVIEW")

    package, project_root, draft_paths, package_reasons = validate_package(workspace=workspace, marker=marker)
    range_label = "_".join(marker.get("expected_chapters") or [])
    if package_reasons:
        payload = {
            "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":project_id,
            "range":range_label,"status":"REVISION_REQUIRED","base_main_commit":base,"chapter_sha256":{},
            "machine_check":{"result":"BLOCKED","reasons":package_reasons},"isolated_review":{"result":"NOT_RUN"},
            "approved_commit":None,"origin_main_verified":False,"generated_at":_now(),
        }
        return _write_result(runner_root, project_id, payload)

    approved = int(marker["base_approved_until"])
    scan, chapters, machine_reasons = _machine_check(project_root=project_root, draft_paths=draft_paths, approved_until=approved)
    sha_map = {c.chapter: c.raw_sha256 for c in chapters}
    requirements = collect_project_requirements(project_root=project_root, manifest=_json(project_root / "工程元数据/AUTOMATION_MANIFEST.json"))
    machine_reasons.extend(str(reason) for reason in requirements.get("blocking_reasons", []))
    if not machine_reasons:
        machine_reasons.extend(_native_original_workflow_preflight(
            source_repo=source_repo, workspace=workspace, marker=marker, runner_root=runner_root))
    if machine_reasons:
        payload = {
            "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":project_id,
            "range":f"{chapters[0].chapter}_{chapters[-1].chapter}","status":"REVISION_REQUIRED","base_main_commit":base,
            "chapter_sha256":sha_map,"machine_check":{"result":"BLOCKED","reasons":machine_reasons,"scan":scan},
            "isolated_review":{"result":"NOT_RUN"},"approved_commit":None,"origin_main_verified":False,"generated_at":_now(),
        }
        return _write_result(runner_root, project_id, payload)

    state_before = _json(project_root / STATE_REL)
    state_sha_before = _sha(project_root / STATE_REL)
    stage_ref_before = state_before.get("current_story_stage_ref")
    stage_sha_before = None
    if stage_ref_before:
        stage_path = (project_root / stage_ref_before).resolve()
        if not stage_path.is_relative_to(project_root.resolve()):
            raise BatchIntakeError("PRE_REVIEW_STORY_STAGE_REF_INVALID")
        stage_sha_before = _sha(stage_path)
    review_reason = f"SERVER_FIVE_CHAPTER_BATCH_{chapters[0].chapter}_{chapters[-1].chapter}"
    review_reasons, evidence = run_resilient_isolated_review(
        project_root=project_root, chapters=chapters, requirements=requirements,
        receipt_directory="audits", review_reason=review_reason, four_zero_project=True,
        formal_directory="正文",
    )
    if review_reasons or not isinstance(evidence, dict) or evidence.get("result") != "PASS":
        payload = {
            "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":project_id,
            "range":f"{chapters[0].chapter}_{chapters[-1].chapter}","status":"REVISION_REQUIRED","base_main_commit":base,
            "chapter_sha256":sha_map,"machine_check":{"result":"PASS","reasons":[],"scan_ref":f"audits/AI_TEXTURE_SCAN_{chapters[0].chapter}_{chapters[-1].chapter}.json"},
            "isolated_review":{"result":evidence.get("result") if isinstance(evidence,dict) else "BLOCKED","reasons":review_reasons,"evidence":evidence},
            "cross_window_review":{"result":"NOT_RUN"},
            "approved_commit":None,"origin_main_verified":False,"generated_at":_now(),
        }
        return _write_result(runner_root, project_id, payload)

    approved_before = int(marker["base_approved_until"])
    after = approved_before + BATCH_SIZE
    triggers = _cross_window_triggers(project_root, state_before, after)
    cross_window_review: dict[str, Any] = {"result": "NOT_DUE", "triggers": []}
    if triggers:
        cross_paths = _cross_window_paths(
            project_root=project_root, draft_paths=draft_paths,
            approved_until=approved_before, after=after,
        )
        cross_chapters = _load_chapters(cross_paths)
        cross_range = f"{cross_chapters[0].chapter}_{cross_chapters[-1].chapter}"
        editable_range = f"{chapters[0].chapter}_{chapters[-1].chapter}"
        frozen_history = [
            row.chapter for row in cross_chapters if row.number <= approved_before
        ]
        cross_reason = (
            f"CROSS_WINDOW_{cross_range}_EDITABLE_{editable_range}_{'_'.join(triggers)}"
        )
        cross_reasons, cross_evidence = run_resilient_isolated_review(
            project_root=project_root, chapters=cross_chapters, requirements=requirements,
            receipt_directory="audits", review_reason=cross_reason, four_zero_project=True,
            formal_directory="正文",
        )
        cross_window_review = {
            "result": cross_evidence.get("result") if isinstance(cross_evidence, dict) else "BLOCKED",
            "triggers": triggers, "range": cross_range,
            "editable_revision_scope": [row.chapter for row in chapters],
            "frozen_history_read_only": frozen_history,
            "historical_findings_policy": "ADVISORY_ONLY_UNLESS_EXPLICIT_USER_UNLOCK",
            "reasons": cross_reasons, "evidence": cross_evidence,
        }
        if cross_reasons or not isinstance(cross_evidence, dict) or cross_evidence.get("result") != "PASS":
            payload = {
                "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":project_id,
                "range":f"{chapters[0].chapter}_{chapters[-1].chapter}",
                "status":"CROSS_WINDOW_REVISION_REQUIRED","base_main_commit":base,
                "chapter_sha256":sha_map,
                "machine_check":{"result":"PASS","reasons":[]},
                "isolated_review":{"result":"PASS","evidence":evidence},
                "cross_window_review":cross_window_review,
                "revision_scope": [row.chapter for row in chapters],
                "frozen_history_must_not_be_edited": True,
                "approved_commit":None,"origin_main_verified":False,"generated_at":_now(),
            }
            return _write_result(runner_root, project_id, payload)

    if _sha(project_root / STATE_REL) != state_sha_before:
        raise BatchIntakeError("PRE_REVIEW_STATE_CHANGED_DURING_REVIEW")
    if stage_ref_before and _sha(project_root / stage_ref_before) != stage_sha_before:
        raise BatchIntakeError("PRE_REVIEW_STORY_STAGE_CHANGED_DURING_REVIEW")
    chapter_results = _formalize(
        project_root=project_root, package=package, chapters=chapters,
        isolated_evidence=evidence, base_commit=base,
    )
    if len(chapter_results) != BATCH_SIZE or any(row.get("result") != "PASS" for row in chapter_results):
        raise BatchIntakeError("FIVE_CHAPTER_PASS_RESULTS_REQUIRED")
    audit_payload = {
        "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":project_id,
        "range":f"{chapters[0].chapter}_{chapters[-1].chapter}","base_main_commit":base,
        "chapter_sha256":sha_map,"machine_check":"PASS","isolated_review":evidence,
        "cross_window_review":cross_window_review,
        "pre_review_story_stage_ref": stage_ref_before,
        "pre_review_story_stage_sha256": stage_sha_before,
        "result":"PASS","reviewed_at":_now(),
    }
    review_audit = project_root / "audits" / f"SERVER_BATCH_REVIEW_{chapters[0].chapter}_{chapters[-1].chapter}.json"
    _write_json(review_audit, audit_payload)
    _bind_batch_audit(project_root=project_root, chapters=chapters, audit_path=review_audit)

    # Recheck the remote base after review. Human approval must happen before any Git commit/push.
    _git(source_repo, "fetch", "--prune", "origin")
    if _git(source_repo, "rev-parse", "origin/main") != base:
        _git(workspace, "reset", "--hard", base)
        _git(workspace, "clean", "-fd")
        raise BatchIntakeError("BASE_MAIN_MOVED_DURING_REVIEW_REPREPARE_REQUIRED")

    payload = {
        "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":project_id,
        "range":f"{chapters[0].chapter}_{chapters[-1].chapter}",
        "status":"PASS_AWAITING_HUMAN_APPROVAL","base_main_commit":base,
        "chapter_sha256":sha_map,"chapter_results":chapter_results,
        "machine_check":{"result":"PASS","reasons":[]},
        "isolated_review":{"result":"PASS","evidence":evidence},
        "cross_window_review":cross_window_review,
        "approved_commit":None,
        "origin_main_verified":False,
        "human_approval_required":True,
        "human_review_package_required":[
            "previous_story_summary",
            "current_five_chapters_with_actual_char_count",
            "next_five_plan",
        ],
        "continuation_allowed":False,
        "next_required_action":"AGY_SHOW_HUMAN_REVIEW_PACKAGE_AND_REQUEST_EXPLICIT_APPROVAL",
        "generated_at":_now(),
    }
    return _write_result(runner_root, project_id, payload)


def _exact_batch_commit_from_main(
    *, repo: Path, project_path: str, batch_range: str,
) -> str:
    match = re.fullmatch(r"CH(\d{3})_CH(\d{3})", batch_range)
    if not match:
        raise BatchIntakeError("HUMAN_APPROVAL_BATCH_RANGE_INVALID")
    start, end = int(match.group(1)), int(match.group(2))
    if end - start + 1 != BATCH_SIZE:
        raise BatchIntakeError("HUMAN_APPROVAL_BATCH_RANGE_NOT_FIVE")

    tree = _git(
        repo, "-c", "core.quotePath=false", "ls-tree", "-r", "--name-only",
        "origin/main", "--", f"{project_path}/正文",
    ).splitlines()
    commits: set[str] = set()
    for number in range(start, end + 1):
        prefix = f"{project_path}/正文/CH{number:03d}_"
        matches = [path for path in tree if path.startswith(prefix) and path.endswith(".md")]
        if len(matches) != 1:
            raise BatchIntakeError(
                f"HUMAN_APPROVAL_FORMAL_CHAPTER_INVALID:CH{number:03d}:{len(matches)}"
            )
        commit = _git(repo, "log", "-1", "--format=%H", "origin/main", "--", matches[0])
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise BatchIntakeError(f"HUMAN_APPROVAL_FORMAL_COMMIT_INVALID:CH{number:03d}")
        commits.add(commit)
    if len(commits) != 1:
        raise BatchIntakeError("HUMAN_APPROVAL_FIVE_CHAPTERS_NOT_ONE_APPROVED_COMMIT")
    return next(iter(commits))


def approve_human_gate(
    *, source_repo: Path, runner_root: Path, project_id: str,
) -> dict[str, Any]:
    source_repo = source_repo.resolve()
    workspace, marker_path, result_path = _workspace_paths(runner_root, project_id)
    if not marker_path.is_file() or not workspace.exists() or not result_path.is_file():
        raise BatchIntakeError("NO_PENDING_HUMAN_BATCH_APPROVAL")
    marker = _json(marker_path)
    pending = _json(result_path)
    if pending.get("status") != "PASS_AWAITING_HUMAN_APPROVAL":
        raise BatchIntakeError("NO_PENDING_HUMAN_BATCH_APPROVAL")
    base = str(marker.get("base_main_commit") or "")
    if pending.get("base_main_commit") != base:
        raise BatchIntakeError("PENDING_BATCH_BASE_MISMATCH")

    _git(source_repo, "fetch", "--prune", "origin")
    if _git(source_repo, "branch", "--show-current") != "main":
        raise BatchIntakeError("SOURCE_REPO_MAIN_REQUIRED_FOR_HUMAN_APPROVAL")
    if _git(source_repo, "-c", "core.quotePath=false", "status", "--porcelain"):
        raise BatchIntakeError("SOURCE_REPO_DIRTY")
    if _git(source_repo, "rev-parse", "origin/main") != base:
        raise BatchIntakeError("BASE_MAIN_MOVED_BEFORE_HUMAN_APPROVAL")
    if _git(workspace, "rev-parse", "HEAD") != base:
        raise BatchIntakeError("PENDING_WORKSPACE_HEAD_MOVED")

    row = _project_row(source_repo, project_id)
    project_root = workspace / str(row["project_path"])
    state_path = project_root / STATE_REL
    state = _json(state_path)
    gate = state.get("human_batch_gate")
    if not isinstance(gate, dict) or gate.get("status") != HUMAN_APPROVAL_STATUS_AWAITING:
        raise BatchIntakeError("NO_PENDING_HUMAN_BATCH_APPROVAL")
    batch_range = str(gate.get("batch_range") or "")
    if pending.get("range") != batch_range:
        raise BatchIntakeError("HUMAN_APPROVAL_PENDING_RANGE_MISMATCH")

    request_path = _human_approval_request_path(runner_root, project_id)
    if not request_path.is_file():
        raise BatchIntakeError("HUMAN_APPROVAL_REQUEST_MISSING")
    request = _json(request_path)
    if request.get("schema_version") != "1.0" or request.get("workflow_version") != WORKFLOW_VERSION:
        raise BatchIntakeError("HUMAN_APPROVAL_REQUEST_VERSION_INVALID")
    if request.get("project_id") != project_id:
        raise BatchIntakeError("HUMAN_APPROVAL_REQUEST_PROJECT_MISMATCH")
    if request.get("batch_range") != batch_range:
        raise BatchIntakeError("HUMAN_APPROVAL_REQUEST_RANGE_MISMATCH")

    expected_sha = pending.get("chapter_sha256")
    if not isinstance(expected_sha, dict) or len(expected_sha) != BATCH_SIZE:
        raise BatchIntakeError("PENDING_CHAPTER_SHA_INVALID")
    if request.get("displayed_chapter_sha256") != expected_sha:
        raise BatchIntakeError("HUMAN_APPROVAL_DISPLAYED_TEXT_SHA_MISMATCH")

    briefing = request.get("briefing")
    if not isinstance(briefing, dict):
        raise BatchIntakeError("HUMAN_APPROVAL_BRIEFING_INVALID")
    _validate_human_review_briefing(
        briefing=briefing, project_root=project_root, batch_range=batch_range,
    )

    confirmation = request.get("user_confirmation")
    if (
        not isinstance(confirmation, dict)
        or confirmation.get("result") != "APPROVED"
        or confirmation.get("explicit") is not True
        or confirmation.get("review_package_displayed_before_confirmation") is not True
        or not isinstance(confirmation.get("confirmation_text"), str)
        or not confirmation["confirmation_text"].strip()
    ):
        raise BatchIntakeError("EXPLICIT_HUMAN_CONFIRMATION_REQUIRED")
    _validate_confirmation_actor(confirmation, project_root)

    match = re.fullmatch(r"CH(\d{3})_CH(\d{3})", batch_range)
    if not match:
        raise BatchIntakeError("HUMAN_APPROVAL_BATCH_RANGE_INVALID")
    start_num, end_num = int(match.group(1)), int(match.group(2))
    if end_num - start_num + 1 != BATCH_SIZE:
        raise BatchIntakeError("HUMAN_APPROVAL_BATCH_RANGE_NOT_FIVE")
    for number in range(start_num, end_num + 1):
        chapter = f"CH{number:03d}"
        matches = sorted((project_root / "正文").glob(f"{chapter}_*.md"))
        if len(matches) != 1:
            raise BatchIntakeError(f"HUMAN_APPROVAL_PENDING_FORMAL_INVALID:{chapter}:{len(matches)}")
        if _sha(matches[0]) != expected_sha.get(chapter):
            raise BatchIntakeError(f"HUMAN_APPROVAL_PENDING_TEXT_CHANGED:{chapter}")

    receipt = {
        "schema_version": "1.0",
        "workflow_version": WORKFLOW_VERSION,
        "project_id": project_id,
        "batch_range": batch_range,
        "base_main_commit": base,
        "chapter_sha256": expected_sha,
        "briefing": briefing,
        "review_package_displayed_before_confirmation": True,
        "user_confirmation": confirmation,
        "result": "APPROVED",
        "created_at": _now(),
    }
    receipt_path = project_root / "audits" / f"HUMAN_BATCH_APPROVAL_{batch_range}.json"
    _write_json(receipt_path, receipt)
    receipt_sha = _sha(receipt_path)

    state["human_batch_gate"] = {
        "status": HUMAN_APPROVAL_STATUS_APPROVED,
        "batch_range": batch_range,
        "chapter_sha256": expected_sha,
        "approval_receipt_ref": receipt_path.relative_to(project_root).as_posix(),
        "approval_receipt_sha256": receipt_sha,
    }
    after = _approved_until(state)
    state["status"] = f"HUMAN_APPROVED_THROUGH_CH{after:03d}"
    state["status_中文"] = f"人工已确认 {batch_range} 的前情、逐章简介与实际字数、后续规划；允许提交 Git 并开始下一五章。"
    state["next_action"] = f"WRITE_CH{after+1:03d}_CH{after+BATCH_SIZE:03d}_AGY_BATCH"
    state["updated_at"] = _now()
    _write_json(state_path, state)

    _refresh_native_derived_authorities(
        source_repo=source_repo, workspace=workspace, project_root=project_root, state=state,
    )

    project_prefix = str(row["project_path"])
    _git(workspace, "config", "user.name", "Server Novel Review")
    _git(workspace, "config", "user.email", "server-novel-review@localhost")
    _git(workspace, "add", "--", project_prefix)
    if not _git(workspace, "diff", "--cached", "--name-only", "--", project_prefix):
        raise BatchIntakeError("NO_HUMAN_APPROVED_BATCH_CHANGES_TO_COMMIT")
    _git(workspace, "diff", "--cached", "--check")
    _git(workspace, "commit", "-m", f"novel({project_id}): human approve and publish {batch_range}")
    approved_batch_commit = _git(workspace, "rev-parse", "HEAD")
    _git(workspace, "push", "origin", "HEAD:main")
    _git(source_repo, "fetch", "origin", "main")
    remote = _git(source_repo, "rev-parse", "origin/main")
    if remote != approved_batch_commit:
        raise BatchIntakeError("HUMAN_APPROVAL_PUSH_VERIFICATION_FAILED")

    for number in range(start_num, end_num + 1):
        chapter = f"CH{number:03d}"
        local_path = sorted((project_root / "正文").glob(f"{chapter}_*.md"))[0]
        formal_rel = f"{project_prefix}/正文/{local_path.name}"
        if _blob_sha256(source_repo, remote, formal_rel) != expected_sha[chapter]:
            raise BatchIntakeError(f"POST_PUSH_REVIEWED_BLOB_MISMATCH:{chapter}")

    _git(source_repo, "merge", "--ff-only", "origin/main")
    request_path.unlink(missing_ok=True)

    payload = {
        "schema_version": "1.0", "workflow_version": WORKFLOW_VERSION,
        "project_id": project_id, "batch_range": batch_range,
        "status": "HUMAN_APPROVED_AND_PUSHED",
        "approved_batch_commit": approved_batch_commit,
        "approval_receipt_ref": receipt_path.relative_to(project_root).as_posix(),
        "approval_receipt_sha256": receipt_sha,
        "origin_main_verified": True,
        "continuation_allowed": True, "generated_at": _now(),
    }
    return _write_result(runner_root, project_id, payload)


def status(*, runner_root: Path, project_id: str) -> dict[str, Any]:
    path = _result_path(runner_root, project_id)
    if not path.is_file():
        return {"project_id": project_id, "status": "NO_SERVER_BATCH_RESULT"}
    return _json(path)


def _classify_batch_error(message: str) -> str:
    expected_gate_prefixes = (
        "QUALITY_REBASELINE_REQUIRED_BEFORE_NEW_BATCH",
        "HUMAN_BATCH_APPROVAL_REQUIRED:",
        "HUMAN_APPROVAL_REQUEST_MISSING",
        "NO_PENDING_HUMAN_BATCH_APPROVAL",
        "BASE_MAIN_MOVED_BEFORE_HUMAN_APPROVAL",
        "EXPLICIT_HUMAN_CONFIRMATION_REQUIRED",
        "PRE_REVIEW_STATE_CHANGED_DURING_REVIEW",
        "PRE_REVIEW_STORY_STAGE_CHANGED_DURING_REVIEW",
    )
    return "BLOCKED" if message.startswith(expected_gate_prefixes) else "INTERNAL_ERROR"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Workflow 4.2 server-local agy five-chapter batch intake")
    parser.add_argument("command", choices=["prepare", "review", "approve", "status"])
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--source-repo", default=str(DEFAULT_SOURCE_REPO))
    parser.add_argument("--runner-root", default=str(DEFAULT_RUNNER_ROOT))
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            payload = prepare_workspace(source_repo=Path(args.source_repo), runner_root=Path(args.runner_root), project_id=args.project_id)
        elif args.command == "review":
            payload = review_and_publish(source_repo=Path(args.source_repo), runner_root=Path(args.runner_root), project_id=args.project_id)
        elif args.command == "approve":
            payload = approve_human_gate(source_repo=Path(args.source_repo), runner_root=Path(args.runner_root), project_id=args.project_id)
        else:
            payload = status(runner_root=Path(args.runner_root), project_id=args.project_id)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if payload.get("status") not in {"BLOCKED", "INTERNAL_ERROR"} else 2
    except BatchIntakeError as exc:
        message = str(exc)
        payload = {
            "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,
            "project_id":args.project_id,"status":_classify_batch_error(message),
            "error":message,"generated_at":_now(),
        }
        try:
            _write_result(Path(args.runner_root), args.project_id, payload)
        except Exception:
            pass
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main())
