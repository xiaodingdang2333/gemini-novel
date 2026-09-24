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


def _single_formal(project_root: Path, formal_directory: str, chapter: str) -> Path:
    matches = sorted((project_root / formal_directory).glob(f"{chapter}_*.md"))
    if len(matches) != 1:
        raise ValueError(f"FORMAL_EDIT_REVALIDATION_CHAPTER_INVALID:{chapter}:{len(matches)}")
    return matches[0]


def _window_paths(project_root: Path, formal_directory: str, number: int, formal_until: int) -> list[Path]:
    start = ((number - 1) // 10) * 10 + 1
    end = min(start + 9, formal_until)
    paths: list[Path] = []
    for current in range(start, end + 1):
        paths.append(_single_formal(project_root, formal_directory, f"CH{current:03d}"))
    return paths


def run_formal_edit_revalidation(
    *, project_root: Path, chapter: str, prior_sha256: str,
) -> dict[str, Any]:
    project_root = project_root.resolve()
    if not chapter.startswith("CH") or len(chapter) != 5 or not chapter[2:].isdigit():
        raise ValueError("FORMAL_EDIT_REVALIDATION_CHAPTER_ID_INVALID")
    manifest = read_json(project_root / "工程元数据/AUTOMATION_MANIFEST.json")
    state = read_json(project_root / "工程元数据/PROJECT_STATE.json")
    formal_directory = str(manifest.get("formal_directory") or "正文")
    receipt_directory = str(manifest.get("receipt_directory") or "audits")
    formal_until = int(state.get("formal_until", 0) or 0)
    number = int(chapter[2:])
    if number < 1 or number > formal_until:
        raise ValueError("FORMAL_EDIT_REVALIDATION_NOT_CURRENT_FORMAL")

    target = _single_formal(project_root, formal_directory, chapter)
    proposed_sha256 = hashlib.sha256(target.read_bytes()).hexdigest()
    if prior_sha256 == proposed_sha256:
        raise ValueError("FORMAL_EDIT_REVALIDATION_TEXT_UNCHANGED")

    window_paths = _window_paths(project_root, formal_directory, number, formal_until)
    chapters = _load_chapters(window_paths)
    range_name = chapters[0].chapter if len(chapters) == 1 else f"{chapters[0].chapter}_{chapters[-1].chapter}"

    window_start = chapters[0].number
    recent_paths: list[Path] = []
    for current in range(max(1, window_start - 20), window_start):
        recent_paths.append(_single_formal(project_root, formal_directory, f"CH{current:03d}"))

    scan = scan_ai_texture(
        project_root=project_root,
        candidate_chapters=chapters,
        recent_formal_paths=recent_paths,
    )
    scan_path = project_root / receipt_directory / f"AI_TEXTURE_SCAN_{range_name}.json"
    _atomic_write_json(scan_path, scan)
    if scan.get("result") != "PASS":
        raise ValueError(f"FORMAL_EDIT_REVALIDATION_AI_TEXTURE_BLOCKED:{range_name}")

    requirements = collect_project_requirements(project_root=project_root, manifest=manifest)
    if requirements.get("blocking_reasons"):
        raise ValueError("FORMAL_EDIT_REVALIDATION_PROJECT_REQUIREMENTS_BLOCKED")
    four_zero = is_four_zero(manifest, state)
    review_reason = f"FORMAL_EDIT_REVALIDATION:{chapter}:{range_name}"
    review_reasons, review_evidence = run_resilient_isolated_review(
        project_root=project_root,
        chapters=chapters,
        requirements=requirements,
        receipt_directory=receipt_directory,
        review_reason=review_reason,
        four_zero_project=four_zero,
        formal_directory=formal_directory,
    )
    if review_reasons or not review_evidence or review_evidence.get("result") != "PASS":
        raise ValueError(
            f"FORMAL_EDIT_REVALIDATION_ISOLATED_REVIEW_BLOCKED:{range_name}:"
            + ",".join(review_reasons)
        )
    review_path = project_root / str(review_evidence["ref"])
    review_payload = read_json(review_path)
    review_contract_sha256 = str(review_payload.get("review_contract_sha256") or "")
    if len(review_contract_sha256) != 64:
        raise ValueError("FORMAL_EDIT_REVALIDATION_REVIEW_CONTRACT_MISSING")

    payload = {
        "schema_version": "1.0",
        "project_id": manifest.get("project_id"),
        "chapter": chapter,
        "prior_sha256": prior_sha256,
        "proposed_sha256": proposed_sha256,
        "result": "PASS",
        "ai_texture_scan": {
            "ref": _safe_relative(project_root, scan_path),
            "sha256": _sha256_bytes(scan_path.read_bytes()),
            "result": "PASS",
            "chapter_sha256": proposed_sha256,
        },
        "isolated_review": {
            "ref": str(review_evidence["ref"]),
            "sha256": str(review_evidence["sha256"]),
            "result": "PASS",
            "chapter_sha256": proposed_sha256,
            "review_contract_sha256": review_contract_sha256,
        },
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }
    receipt_path = project_root / "章节审查" / f"{chapter}_FORMAL_EDIT_REVALIDATION.json"
    _atomic_write_json(receipt_path, payload)
    return {
        **payload,
        "receipt_ref": _safe_relative(project_root, receipt_path),
        "receipt_sha256": _sha256_bytes(receipt_path.read_bytes()),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("project_root")
    parser.add_argument("chapter")
    parser.add_argument("prior_sha256")
    args = parser.parse_args()
    payload = run_formal_edit_revalidation(
        project_root=Path(args.project_root),
        chapter=args.chapter,
        prior_sha256=args.prior_sha256,
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
