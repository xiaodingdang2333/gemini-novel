from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.novel_automation.ai_texture import scan_ai_texture
from scripts.novel_automation.chapter_title_gate import analyze_directory_rhythm
from scripts.novel_automation.isolated_review import _current_metadata, _review_contract_metadata
from scripts.novel_automation.isolated_review_resilience import run_resilient_isolated_review
from scripts.novel_automation.project_requirements import collect_project_requirements
from scripts.novel_automation.quality_extension_common import (
    _atomic_write_json, _load_chapters, _safe_relative, _sha256_bytes,
)
from scripts.novel_automation.workflow_400_cycle import is_four_zero
from scripts.novel_quality_runtime.workflow_common import read_json

POLICY_REF = "workflow/current/ISOLATED_CODEX_REVIEW_POLICY.json"
RECEIPT_REF = "工程元数据/QUALITY_POLICY_REBASELINE.json"
ENGINE_REF = "工程元数据/FIRST_100K_STORY_ENGINE.json"
WINDOW_RECEIPT_PREFIX = "工程元数据/QUALITY_POLICY_REBASELINE_WINDOW_"
HUMAN_APPROVAL_PREFIX = "audits/HUMAN_REBASELINE_APPROVAL_"


def _repo_root(project_root: Path) -> Path:
    resolved = project_root.resolve()
    candidate = Path(__file__).resolve().parents[2]
    if candidate in resolved.parents:
        return candidate
    return candidate


def current_quality_policy_epoch(project_root: Path) -> str:
    policy = read_json(_repo_root(project_root) / POLICY_REF)
    value = str(policy.get("quality_policy_epoch") or "").strip()
    if not value:
        raise ValueError("QUALITY_POLICY_EPOCH_MISSING")
    return value


def _formal_paths(project_root: Path, formal_directory: str, start: int, end: int) -> list[Path]:
    paths: list[Path] = []
    root = project_root / formal_directory
    for number in range(start, end + 1):
        matches = sorted(root.glob(f"CH{number:03d}_*.md"))
        if len(matches) != 1:
            raise ValueError(f"QUALITY_REBASELINE_FORMAL_CHAPTER_INVALID:CH{number:03d}:{len(matches)}")
        paths.append(matches[0])
    return paths


def _cross_window_ranges(formal_until: int) -> list[tuple[int, int]]:
    if formal_until < 10:
        return []
    ends = list(range(20, formal_until + 1, 20))
    remainder = formal_until % 20
    if not ends:
        ends.append(formal_until)
    elif remainder >= 10 and ends[-1] != formal_until:
        ends.append(formal_until)
    return [(max(1, end - 19), end) for end in ends]



def _stable_scan_write(path: Path, payload: dict[str, Any]) -> dict[str, Any]:
    """Do not invalidate a review contract just because scan_ai_texture refreshed generated_at."""
    if path.is_file():
        try:
            existing = read_json(path)
        except Exception:
            existing = None
        if isinstance(existing, dict):
            current_cmp = dict(payload)
            existing_cmp = dict(existing)
            current_cmp.pop("generated_at", None)
            existing_cmp.pop("generated_at", None)
            if existing_cmp == current_cmp:
                return existing
    _atomic_write_json(path, payload)
    return payload


def _current_pass_review_evidence(
    *,
    project_root: Path,
    chapters: list[Any],
    requirements: dict[str, Any],
    review_reason: str,
    receipt_directory: str,
    formal_directory: str,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Consume an already-completed background PASS only when its full review contract is current."""
    contract = _review_contract_metadata(
        project_root=project_root,
        chapters=chapters,
        requirements=requirements,
        review_reason=review_reason,
        receipt_directory=receipt_directory,
        four_zero_project=True,
        formal_directory=formal_directory,
    )
    metadata = _current_metadata(
        chapters=chapters,
        requirements=requirements,
        review_reason=review_reason,
        contract_metadata=contract,
    )
    range_name = str(metadata.get("range") or "")
    candidates = (
        project_root / receipt_directory / f"ISOLATED_REVIEW_WARNING_ONLY_NORMALIZATION_{range_name}.json",
        project_root / receipt_directory / f"ISOLATED_CODEX_REVIEW_{range_name}.json",
    )
    for path in candidates:
        if not path.is_file():
            continue
        try:
            payload = read_json(path)
        except Exception:
            continue
        if not isinstance(payload, dict) or payload.get("result") != "PASS":
            continue
        if any(payload.get(key) != value for key, value in metadata.items()):
            continue
        return (
            {
                "ref": _safe_relative(project_root, path),
                "sha256": _sha256_bytes(path.read_bytes()),
                "result": "PASS",
                "review_reason": review_reason,
                "executor": payload.get("executor"),
                "reviewer_type": payload.get("reviewer_type"),
            },
            payload,
        )
    return None, None


def validate_quality_policy_rebaseline(
    *, project_root: Path, project_state: dict[str, Any], formal_directory: str = "正文"
) -> list[str]:
    workflow_version = str(
        project_state.get("workflow_migration_version")
        or project_state.get("workflow_version")
        or ""
    )
    formal_until = int(project_state.get("formal_until", 0) or 0)
    if workflow_version not in {"4.0.0", "4.1.0", "4.2.0"} or formal_until < 1:
        return []

    path = project_root / RECEIPT_REF
    if not path.is_file():
        return ["QUALITY_POLICY_REBASELINE_REQUIRED"]
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return ["QUALITY_POLICY_REBASELINE_RECEIPT_INVALID"]
    if not isinstance(payload, dict) or payload.get("schema_version") != "1.0" or payload.get("result") != "PASS":
        return ["QUALITY_POLICY_REBASELINE_RECEIPT_INVALID"]
    try:
        epoch = current_quality_policy_epoch(project_root)
    except Exception:
        return ["QUALITY_POLICY_EPOCH_INVALID"]
    if payload.get("quality_policy_epoch") != epoch:
        return ["QUALITY_POLICY_REBASELINE_EPOCH_STALE"]

    baseline_through = int(payload.get("baseline_through", 0) or 0)
    if baseline_through < 1 or baseline_through > formal_until:
        return ["QUALITY_POLICY_REBASELINE_RANGE_INVALID"]

    recorded = payload.get("formal_chapter_sha256")
    if not isinstance(recorded, dict):
        return ["QUALITY_POLICY_REBASELINE_SHA_MAP_INVALID"]
    try:
        current_paths = _formal_paths(project_root, formal_directory, 1, baseline_through)
    except ValueError:
        return ["QUALITY_POLICY_REBASELINE_FORMAL_SET_INVALID"]
    current = {
        path.name[:5]: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in current_paths
    }
    if current != recorded:
        return ["QUALITY_POLICY_REBASELINE_FORMAL_SHA_STALE"]

    engine = project_root / ENGINE_REF
    if not engine.is_file():
        return ["QUALITY_POLICY_REBASELINE_FIRST_100K_ENGINE_MISSING"]
    if payload.get("first_100k_story_engine_sha256") != hashlib.sha256(engine.read_bytes()).hexdigest():
        return ["QUALITY_POLICY_REBASELINE_FIRST_100K_ENGINE_STALE"]

    windows = payload.get("windows")
    if not isinstance(windows, list) or not windows:
        return ["QUALITY_POLICY_REBASELINE_WINDOWS_INVALID"]
    covered: list[str] = []
    for row in windows:
        if not isinstance(row, dict) or row.get("result") != "PASS":
            return ["QUALITY_POLICY_REBASELINE_WINDOW_NOT_PASS"]
        chapter_sha = row.get("chapter_sha256")
        if not isinstance(chapter_sha, dict):
            return ["QUALITY_POLICY_REBASELINE_WINDOW_SHA_INVALID"]
        covered.extend(chapter_sha)
        for kind in ("ai_texture_scan", "isolated_review"):
            evidence = row.get(kind)
            if not isinstance(evidence, dict) or evidence.get("result") != "PASS":
                return [f"QUALITY_POLICY_REBASELINE_{kind.upper()}_NOT_PASS"]
            ref = str(evidence.get("ref") or "")
            if not ref or Path(ref).is_absolute() or ".." in Path(ref).parts:
                return [f"QUALITY_POLICY_REBASELINE_{kind.upper()}_REF_INVALID"]
            target = project_root / ref
            if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != evidence.get("sha256"):
                return [f"QUALITY_POLICY_REBASELINE_{kind.upper()}_SHA_INVALID"]
            if kind == "isolated_review" and not str(evidence.get("review_contract_sha256") or ""):
                return ["QUALITY_POLICY_REBASELINE_REVIEW_CONTRACT_MISSING"]
    expected = [f"CH{number:03d}" for number in range(1, baseline_through + 1)]
    if covered != expected:
        return ["QUALITY_POLICY_REBASELINE_WINDOW_COVERAGE_INVALID"]

    if workflow_version == "4.2.0":
        expected_cross = _cross_window_ranges(baseline_through)
        rows = payload.get("cross_windows")
        if expected_cross and not isinstance(rows, list):
            return ["QUALITY_POLICY_REBASELINE_CROSS_WINDOWS_REQUIRED"]
        if expected_cross:
            actual_ranges: list[tuple[int, int]] = []
            for row in rows or []:
                if not isinstance(row, dict) or row.get("result") != "PASS":
                    return ["QUALITY_POLICY_REBASELINE_CROSS_WINDOW_NOT_PASS"]
                rng = str(row.get("range") or "")
                match = __import__("re").fullmatch(r"CH(\d{3})_CH(\d{3})", rng)
                if not match:
                    return ["QUALITY_POLICY_REBASELINE_CROSS_WINDOW_RANGE_INVALID"]
                actual_ranges.append((int(match.group(1)), int(match.group(2))))
                evidence = row.get("isolated_review")
                if not isinstance(evidence, dict) or evidence.get("result") != "PASS":
                    return ["QUALITY_POLICY_REBASELINE_CROSS_WINDOW_REVIEW_NOT_PASS"]
                ref = str(evidence.get("ref") or "")
                if not ref or Path(ref).is_absolute() or ".." in Path(ref).parts:
                    return ["QUALITY_POLICY_REBASELINE_CROSS_WINDOW_REVIEW_REF_INVALID"]
                target = project_root / ref
                if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != evidence.get("sha256"):
                    return ["QUALITY_POLICY_REBASELINE_CROSS_WINDOW_REVIEW_SHA_INVALID"]
            if actual_ranges != expected_cross:
                return ["QUALITY_POLICY_REBASELINE_CROSS_WINDOW_COVERAGE_INVALID"]
    return []


def _human_rebaseline_approval_path(project_root: Path, start: int, end: int) -> Path:
    return project_root / f"{HUMAN_APPROVAL_PREFIX}CH{start:03d}_CH{end:03d}.json"


def _body_non_whitespace_chars(path: Path) -> int:
    text = path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        lines = lines[1:]
    return len(re.sub(r"\s+", "", "".join(lines)))


def _new_review_package_valid(payload: dict[str, Any], project_root: Path, start: int, end: int) -> bool:
    briefing = payload.get("briefing")
    if not isinstance(briefing, dict):
        return False
    for key in ("previous_story_summary", "next_five_plan"):
        value = briefing.get(key)
        if not isinstance(value, str) or len(value.strip()) < 20:
            return False
    rows = briefing.get("current_five_chapters")
    expected = [f"CH{n:03d}" for n in range(start, end + 1)]
    if not isinstance(rows, list) or len(rows) != len(expected):
        return False
    if [str(row.get("chapter") or "") for row in rows if isinstance(row, dict)] != expected:
        return False
    formal = _formal_paths(project_root, "正文", start, end)
    for row, chapter, prose in zip(rows, expected, formal):
        if not isinstance(row, dict):
            return False
        summary = row.get("summary")
        actual = row.get("actual_char_count")
        title = row.get("title")
        if not isinstance(summary, str) or len(summary.strip()) < 10:
            return False
        if not isinstance(actual, int) or isinstance(actual, bool) or actual != _body_non_whitespace_chars(prose):
            return False
        if not isinstance(title, str) or not title.strip():
            return False
    return payload.get("review_package_displayed_before_confirmation") is True


def _require_previous_human_rebaseline_approval(project_root: Path, start: int) -> None:
    if start <= 1:
        return
    prev_start = start - 5
    prev_end = start - 1
    range_name = f"CH{prev_start:03d}_CH{prev_end:03d}"
    path = _human_rebaseline_approval_path(project_root, prev_start, prev_end)
    if not path.is_file():
        raise ValueError(
            f"QUALITY_POLICY_REBASELINE_HUMAN_APPROVAL_REQUIRED:{range_name}"
        )
    try:
        payload = read_json(path)
    except Exception as exc:
        raise ValueError("QUALITY_POLICY_REBASELINE_HUMAN_APPROVAL_INVALID") from exc

    briefing = payload.get("briefing")
    if not isinstance(briefing, dict):
        raise ValueError("QUALITY_POLICY_REBASELINE_HUMAN_APPROVAL_INVALID")
    new_package = _new_review_package_valid(payload, project_root, prev_start, prev_end)
    legacy_package = all(
        isinstance(briefing.get(key), str) and len(str(briefing.get(key)).strip()) >= 20
        for key in ("previous_story_summary", "current_five_summary", "next_five_plan")
    ) and payload.get("full_text_displayed_before_confirmation") is True
    if not (new_package or legacy_package):
        raise ValueError("QUALITY_POLICY_REBASELINE_HUMAN_APPROVAL_INVALID")

    chapter_sha = payload.get("chapter_sha256")
    expected_chapters = [f"CH{n:03d}" for n in range(prev_start, prev_end + 1)]
    if not isinstance(chapter_sha, dict) or list(chapter_sha.keys()) != expected_chapters:
        raise ValueError("QUALITY_POLICY_REBASELINE_HUMAN_APPROVAL_INVALID")

    current_paths = _formal_paths(project_root, "正文", prev_start, prev_end)
    current_sha = {
        path.name[:5]: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in current_paths
    }
    if chapter_sha != current_sha:
        raise ValueError("QUALITY_POLICY_REBASELINE_HUMAN_APPROVAL_TEXT_CHANGED")

    window_path = project_root / f"{WINDOW_RECEIPT_PREFIX}{range_name}.json"
    if not window_path.is_file():
        raise ValueError("QUALITY_POLICY_REBASELINE_WINDOW_RECEIPT_MISSING")
    if payload.get("window_receipt_sha256") != hashlib.sha256(window_path.read_bytes()).hexdigest():
        raise ValueError("QUALITY_POLICY_REBASELINE_HUMAN_APPROVAL_WINDOW_CHANGED")

    if (
        payload.get("schema_version") != "1.0"
        or payload.get("result") != "APPROVED"
        or payload.get("batch_range") != range_name
        or payload.get("explicit") is not True
        or (
            payload.get("review_package_displayed_before_confirmation") is not True
            and payload.get("briefing_displayed_before_confirmation") is not True
        )
        or not str(payload.get("confirmation_text") or "").strip()
    ):
        raise ValueError("QUALITY_POLICY_REBASELINE_HUMAN_APPROVAL_INVALID")


def run_quality_policy_rebaseline_window(
    project_root: Path, *, start: int,
) -> dict[str, Any]:
    project_root = project_root.resolve()
    manifest = read_json(project_root / "工程元数据/AUTOMATION_MANIFEST.json")
    state = read_json(project_root / "工程元数据/PROJECT_STATE.json")
    if not is_four_zero(manifest, state):
        raise ValueError("QUALITY_POLICY_REBASELINE_REQUIRES_4X_PROJECT")

    workflow_version = str(
        state.get("workflow_migration_version")
        or state.get("workflow_version")
        or manifest.get("workflow_version")
        or ""
    )
    if workflow_version != "4.2.0":
        raise ValueError("QUALITY_POLICY_REBASELINE_WINDOW_REQUIRES_4_2_0")
    formal_until = int(state.get("formal_until", 0) or 0)
    if start < 1 or start > formal_until or (start - 1) % 5 != 0:
        raise ValueError("QUALITY_POLICY_REBASELINE_WINDOW_START_INVALID")
    end = min(start + 4, formal_until)
    window_size = end - start + 1
    if window_size < 1 or window_size > 5:
        raise ValueError("QUALITY_POLICY_REBASELINE_WINDOW_SIZE_INVALID")
    if window_size != 5 and end != formal_until:
        raise ValueError("QUALITY_POLICY_REBASELINE_PARTIAL_WINDOW_MUST_BE_TERMINAL")

    _require_previous_human_rebaseline_approval(project_root, start)

    engine = project_root / ENGINE_REF
    if not engine.is_file():
        raise ValueError("QUALITY_POLICY_REBASELINE_FIRST_100K_ENGINE_MISSING")
    formal_directory = str(manifest.get("formal_directory") or "正文")
    receipt_directory = str(manifest.get("receipt_directory") or "audits")
    requirements = collect_project_requirements(project_root=project_root, manifest=manifest)
    if requirements.get("blocking_reasons"):
        raise ValueError("QUALITY_POLICY_REBASELINE_PROJECT_REQUIREMENTS_BLOCKED")

    epoch = current_quality_policy_epoch(project_root)
    paths = _formal_paths(project_root, formal_directory, start, end)
    chapters = _load_chapters(paths)
    range_name = f"{chapters[0].chapter}_{chapters[-1].chapter}"

    recent_paths: list[Path] = []
    recent_start = max(1, start - 20)
    if recent_start < start:
        recent_paths = _formal_paths(project_root, formal_directory, recent_start, start - 1)
    scan = scan_ai_texture(
        project_root=project_root,
        candidate_chapters=chapters,
        recent_formal_paths=recent_paths,
    )
    scan_path = project_root / receipt_directory / f"AI_TEXTURE_SCAN_{range_name}.json"
    scan = _stable_scan_write(scan_path, scan)
    if scan.get("result") != "PASS":
        raise ValueError(f"QUALITY_POLICY_REBASELINE_AI_TEXTURE_BLOCKED:{range_name}")

    recent_titles = [path.stem.split("_", 1)[1] for path in recent_paths[-4:] if "_" in path.stem]
    current_titles = [path.stem.split("_", 1)[1] for path in paths if "_" in path.stem]
    title_rhythm = analyze_directory_rhythm(recent_titles + current_titles)
    title_rhythm_path = project_root / receipt_directory / f"TITLE_DIRECTORY_RHYTHM_{range_name}.json"
    _atomic_write_json(title_rhythm_path, title_rhythm)
    if title_rhythm.get("blocking_reasons"):
        raise ValueError(f"QUALITY_POLICY_REBASELINE_TITLE_DIRECTORY_BLOCKED:{range_name}")

    review_reason = f"QUALITY_POLICY_REBASELINE:{epoch}:{range_name}"
    review_evidence, review_payload = _current_pass_review_evidence(
        project_root=project_root,
        chapters=chapters,
        requirements=requirements,
        review_reason=review_reason,
        receipt_directory=receipt_directory,
        formal_directory=formal_directory,
    )
    if not review_evidence or not review_payload:
        raise ValueError(
            f"QUALITY_POLICY_REBASELINE_BACKGROUND_REVIEW_REQUIRED:{range_name}"
        )

    cross_window: dict[str, Any] | None = None
    if end % 20 == 0:
        cross_start = max(1, end - 19)
        cross_paths = _formal_paths(project_root, formal_directory, cross_start, end)
        cross_chapters = _load_chapters(cross_paths)
        cross_range = f"{cross_chapters[0].chapter}_{cross_chapters[-1].chapter}"
        cross_reason = f"CROSS_WINDOW_QUALITY_REBASELINE:{epoch}:{cross_range}"
        cross_evidence, cross_payload = _current_pass_review_evidence(
            project_root=project_root,
            chapters=cross_chapters,
            requirements=requirements,
            review_reason=cross_reason,
            receipt_directory=receipt_directory,
            formal_directory=formal_directory,
        )
        if not cross_evidence or not cross_payload:
            raise ValueError(
                f"QUALITY_POLICY_REBASELINE_CROSS_WINDOW_BACKGROUND_REVIEW_REQUIRED:{cross_range}"
            )
        cross_window = {
            "range": cross_range,
            "result": "PASS",
            "isolated_review": {
                "ref": str(cross_evidence["ref"]),
                "sha256": str(cross_evidence["sha256"]),
                "result": "PASS",
                "review_contract_sha256": cross_payload.get("review_contract_sha256"),
            },
        }

    payload = {
        "schema_version": "1.0",
        "project_id": manifest.get("project_id"),
        "workflow_version": workflow_version,
        "quality_policy_epoch": epoch,
        "range": range_name,
        "chapter_sha256": {chapter.chapter: chapter.raw_sha256 for chapter in chapters},
        "first_100k_story_engine_ref": ENGINE_REF,
        "first_100k_story_engine_sha256": hashlib.sha256(engine.read_bytes()).hexdigest(),
        "ai_texture_scan": {
            "ref": _safe_relative(project_root, scan_path),
            "sha256": _sha256_bytes(scan_path.read_bytes()),
            "result": "PASS",
        },
        "title_directory_rhythm": {
            "ref": _safe_relative(project_root, title_rhythm_path),
            "sha256": _sha256_bytes(title_rhythm_path.read_bytes()),
            "result": "PASS",
        },
        "isolated_review": {
            "ref": str(review_evidence["ref"]),
            "sha256": str(review_evidence["sha256"]),
            "result": "PASS",
            "review_contract_sha256": review_payload.get("review_contract_sha256"),
        },
        "cross_window_review": cross_window,
        "result": "PASS_AWAITING_HUMAN_APPROVAL",
        "human_review_package_required": [
            "previous_story_summary",
            "current_five_chapters_with_actual_char_count",
            "next_five_plan",
        ],
        "next_action": "SHOW_HUMAN_REVIEW_PACKAGE_THEN_RECORD_APPROVAL_BEFORE_GIT",
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }
    window_receipt = project_root / f"{WINDOW_RECEIPT_PREFIX}{range_name}.json"
    _atomic_write_json(window_receipt, payload)
    return payload


def run_quality_policy_rebaseline(project_root: Path) -> dict[str, Any]:
    project_root = project_root.resolve()
    manifest = read_json(project_root / "工程元数据/AUTOMATION_MANIFEST.json")
    state = read_json(project_root / "工程元数据/PROJECT_STATE.json")
    if not is_four_zero(manifest, state):
        raise ValueError("QUALITY_POLICY_REBASELINE_REQUIRES_4X_PROJECT")

    formal_until = int(state.get("formal_until", 0) or 0)
    if formal_until < 1:
        raise ValueError("QUALITY_POLICY_REBASELINE_NO_FORMAL_CHAPTERS")
    engine = project_root / ENGINE_REF
    if not engine.is_file():
        raise ValueError("QUALITY_POLICY_REBASELINE_FIRST_100K_ENGINE_MISSING")

    formal_directory = str(manifest.get("formal_directory") or "正文")
    receipt_directory = str(manifest.get("receipt_directory") or "audits")
    requirements = collect_project_requirements(project_root=project_root, manifest=manifest)
    if requirements.get("blocking_reasons"):
        raise ValueError("QUALITY_POLICY_REBASELINE_PROJECT_REQUIREMENTS_BLOCKED")

    epoch = current_quality_policy_epoch(project_root)
    all_paths = _formal_paths(project_root, formal_directory, 1, formal_until)
    formal_map = {
        path.name[:5]: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in all_paths
    }
    windows: list[dict[str, Any]] = []
    workflow_version = str(state.get("workflow_migration_version") or state.get("workflow_version") or manifest.get("workflow_version") or "")
    window_size = 5 if workflow_version == "4.2.0" else 10
    for start in range(1, formal_until + 1, window_size):
        end = min(start + window_size - 1, formal_until)
        paths = _formal_paths(project_root, formal_directory, start, end)
        chapters = _load_chapters(paths)
        range_name = chapters[0].chapter if len(chapters) == 1 else f"{chapters[0].chapter}_{chapters[-1].chapter}"

        recent_paths: list[Path] = []
        recent_start = max(1, start - 20)
        if recent_start < start:
            recent_paths = _formal_paths(project_root, formal_directory, recent_start, start - 1)
        scan = scan_ai_texture(
            project_root=project_root,
            candidate_chapters=chapters,
            recent_formal_paths=recent_paths,
        )
        scan_path = project_root / receipt_directory / f"AI_TEXTURE_SCAN_{range_name}.json"
        scan = _stable_scan_write(scan_path, scan)
        if scan.get("result") != "PASS":
            raise ValueError(f"QUALITY_POLICY_REBASELINE_AI_TEXTURE_BLOCKED:{range_name}")

        review_reason = f"QUALITY_POLICY_REBASELINE:{epoch}:{range_name}"
        review_reasons, review_evidence = run_resilient_isolated_review(
            project_root=project_root,
            chapters=chapters,
            requirements=requirements,
            receipt_directory=receipt_directory,
            review_reason=review_reason,
            four_zero_project=True,
            formal_directory=formal_directory,
        )
        if review_reasons or not review_evidence or review_evidence.get("result") != "PASS":
            raise ValueError(
                f"QUALITY_POLICY_REBASELINE_ISOLATED_REVIEW_BLOCKED:{range_name}:"
                + ",".join(review_reasons)
            )
        review_path = project_root / str(review_evidence["ref"])
        review_payload = read_json(review_path)
        windows.append({
            "range": range_name,
            "chapter_sha256": {chapter.chapter: chapter.raw_sha256 for chapter in chapters},
            "result": "PASS",
            "ai_texture_scan": {
                "ref": _safe_relative(project_root, scan_path),
                "sha256": _sha256_bytes(scan_path.read_bytes()),
                "result": "PASS",
            },
            "isolated_review": {
                "ref": str(review_evidence["ref"]),
                "sha256": str(review_evidence["sha256"]),
                "result": "PASS",
                "review_contract_sha256": review_payload.get("review_contract_sha256"),
            },
        })

    cross_windows: list[dict[str, Any]] = []
    if workflow_version == "4.2.0":
        for start, end in _cross_window_ranges(formal_until):
            paths = _formal_paths(project_root, formal_directory, start, end)
            chapters = _load_chapters(paths)
            range_name = f"{chapters[0].chapter}_{chapters[-1].chapter}"
            review_reason = f"CROSS_WINDOW_QUALITY_REBASELINE:{epoch}:{range_name}"
            review_reasons, review_evidence = run_resilient_isolated_review(
                project_root=project_root,
                chapters=chapters,
                requirements=requirements,
                receipt_directory=receipt_directory,
                review_reason=review_reason,
                four_zero_project=True,
                formal_directory=formal_directory,
            )
            if review_reasons or not review_evidence or review_evidence.get("result") != "PASS":
                raise ValueError(
                    f"QUALITY_POLICY_REBASELINE_CROSS_WINDOW_BLOCKED:{range_name}:"
                    + ",".join(review_reasons)
                )
            review_path = project_root / str(review_evidence["ref"])
            review_payload = read_json(review_path)
            cross_windows.append({
                "range": range_name,
                "result": "PASS",
                "isolated_review": {
                    "ref": str(review_evidence["ref"]),
                    "sha256": str(review_evidence["sha256"]),
                    "result": "PASS",
                    "review_contract_sha256": review_payload.get("review_contract_sha256"),
                },
            })

    payload = {
        "schema_version": "1.0",
        "project_id": manifest.get("project_id"),
        "workflow_version": workflow_version,
        "quality_policy_epoch": epoch,
        "baseline_through": formal_until,
        "formal_chapter_sha256": formal_map,
        "first_100k_story_engine_ref": ENGINE_REF,
        "first_100k_story_engine_sha256": hashlib.sha256(engine.read_bytes()).hexdigest(),
        "windows": windows,
        "cross_windows": cross_windows,
        "result": "PASS",
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }
    _atomic_write_json(project_root / RECEIPT_REF, payload)

    state["quality_rebaseline_status"] = "PASS"
    state["quality_rebaseline_epoch"] = epoch
    state["server_approved_until_4_2"] = formal_until
    state["server_approved_until"] = formal_until
    state["status"] = f"QUALITY_REBASELINE_PASS_THROUGH_CH{formal_until:03d}"
    state["status_中文"] = f"现有正文已按当前 4.2.0 五章和跨窗口质量标准重基线通过至 CH{formal_until:03d}。"
    state["next_action"] = f"WRITE_CH{formal_until+1:03d}_CH{formal_until+5:03d}_WEB_BATCH"
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    _atomic_write_json(project_root / "工程元数据/PROJECT_STATE.json", state)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("project_root")
    parser.add_argument(
        "--window-start",
        type=int,
        help="For workflow 4.2.0, review exactly one five-chapter historical window and stop for human approval before any Git publication.",
    )
    parser.add_argument(
        "--legacy-all-windows",
        action="store_true",
        help="Explicitly run the legacy multi-window rebaseline path. Forbidden for workflow 4.2.0.",
    )
    args = parser.parse_args()
    project_root = Path(args.project_root)
    state = read_json(project_root / "工程元数据/PROJECT_STATE.json")
    workflow_version = str(
        state.get("workflow_migration_version") or state.get("workflow_version") or ""
    )
    if workflow_version == "4.2.0":
        if args.legacy_all_windows:
            raise ValueError("QUALITY_POLICY_REBASELINE_4_2_MULTI_WINDOW_AUTO_RUN_FORBIDDEN")
        if args.window_start is None:
            raise ValueError("QUALITY_POLICY_REBASELINE_4_2_EXPLICIT_WINDOW_REQUIRED")
        payload = run_quality_policy_rebaseline_window(
            project_root, start=args.window_start,
        )
    else:
        if args.window_start is not None:
            raise ValueError("QUALITY_POLICY_REBASELINE_WINDOW_ONLY_FOR_4_2_0")
        payload = run_quality_policy_rebaseline(project_root)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
