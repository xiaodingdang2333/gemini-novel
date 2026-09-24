from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scripts.novel_automation.ai_texture import scan_ai_texture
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
    return []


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
        _atomic_write_json(scan_path, scan)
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

    payload = {
        "schema_version": "1.0",
        "project_id": manifest.get("project_id"),
        "workflow_version": str(state.get("workflow_migration_version") or state.get("workflow_version") or manifest.get("workflow_version") or ""),
        "quality_policy_epoch": epoch,
        "baseline_through": formal_until,
        "formal_chapter_sha256": formal_map,
        "first_100k_story_engine_ref": ENGINE_REF,
        "first_100k_story_engine_sha256": hashlib.sha256(engine.read_bytes()).hexdigest(),
        "windows": windows,
        "result": "PASS",
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }
    _atomic_write_json(project_root / RECEIPT_REF, payload)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("project_root")
    args = parser.parse_args()
    payload = run_quality_policy_rebaseline(Path(args.project_root))
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
