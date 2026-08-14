from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.novel_automation.promotion_preflight import (
    preflight_successful_promotion,
    restore_project_always,
)
from scripts.novel_automation.quality_extensions import attach_quality_extension_to_status
from scripts.novel_automation.validate_and_promote_project import validate_project

RUNTIME = ROOT / "scripts" / "novel_quality_runtime"
if str(RUNTIME) not in sys.path:
    sys.path.insert(0, str(RUNTIME))
from workflow_common import active_project_record, read_json, sha256_file


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _range_name(chapters: list[str]) -> str:
    return chapters[0] if len(chapters) == 1 else f"{chapters[0]}_{chapters[-1]}"


def run_exact_pending_promotion_preflight(root: Path) -> dict:
    root = root.resolve()
    _, _, active = active_project_record(root)
    project = root / active["project_path"]
    manifest_path = project / "工程元数据/AUTOMATION_MANIFEST.json"
    if not manifest_path.is_file():
        return {
            "result": "PASS",
            "mode": "NO_AUTOMATION_MANIFEST",
            "project_id": active.get("project_id"),
        }
    manifest = read_json(manifest_path)
    state_path = root / active["project_state_ref"]
    state = read_json(state_path)

    draft_root = project / str(manifest["draft_directory"])
    if not draft_root.is_dir() or not any(draft_root.glob("CH*.md")):
        return {
            "result": "PASS",
            "mode": "NO_PENDING_DRAFTS",
            "project_id": manifest["project_id"],
        }

    branch = str(manifest["production_branch"])
    status = validate_project(
        project_root=project,
        manifest=manifest,
        project_state=state,
        branch=branch,
        input_commit="CI_EXACT_PROMOTION_PREFLIGHT",
    )
    if status.get("status") == "IDLE":
        return {
            "result": "PASS",
            "mode": "NO_PENDING_PROMOTION",
            "project_id": manifest["project_id"],
        }
    if status.get("status") != "PASS":
        raise RuntimeError(
            "CI_EXACT_PROMOTION_BASE_VALIDATION_BLOCKED:"
            + ",".join(status.get("blocking_reasons") or [])
        )

    chapters = [str(row["chapter"]) for row in status["chapter_results"]]
    candidate_sha = {
        str(row["chapter"]): str((row.get("semantic_review") or {}).get("draft_sha256") or "")
        for row in status["chapter_results"]
    }
    range_name = _range_name(chapters)
    scan_ref = f"audits/AI_TEXTURE_SCAN_{range_name}.json"
    scan_path = project / scan_ref
    if not scan_path.is_file():
        raise RuntimeError(f"CI_EXACT_PROMOTION_AI_TEXTURE_SCAN_MISSING:{scan_ref}")
    scan = read_json(scan_path)
    if scan.get("result") != "PASS" or scan.get("chapter_sha256") != candidate_sha:
        raise RuntimeError("CI_EXACT_PROMOTION_AI_TEXTURE_SCAN_NOT_EXACT_PASS")

    # GitHub CI has no isolated Codex executor. This fixture starts strictly after
    # the quality gate and exists only to exercise the complete post-promotion
    # artifact/ledger/continuity/integrity pipeline on the exact pending chapters.
    # Production still requires the real isolated-review PASS before this path runs.
    quality_receipt = {
        "schema_version": "1.0",
        "quality_extension_version": "ci-post-quality-promotion-preflight-1.0",
        "status": "PASS",
        "range": range_name,
        "legacy_default": False,
        "project_requirements": {"enabled": False, "is_empty": True},
        "ai_texture_scan": {
            "ref": scan_ref,
            "sha256": sha256_file(scan_path),
            "result": "PASS",
            "warning_count": len(scan.get("warnings") or []),
        },
        "isolated_review": {
            "required": False,
            "reason": "CI_POST_QUALITY_PROMOTION_FIXTURE",
            "deferred": False,
            "evidence": None,
        },
        "blocking_reasons": [],
        "warnings": ["CI_FIXTURE_DOES_NOT_REPLACE_PRODUCTION_ISOLATED_REVIEW"],
        "chapter_sha256": candidate_sha,
    }

    with restore_project_always(project):
        receipt_ref = f"audits/CI_PROMOTION_PREFLIGHT_QUALITY_{range_name}.json"
        receipt_path = project / receipt_ref
        _write_json(receipt_path, quality_receipt)
        quality_payload = dict(quality_receipt)
        quality_payload["receipt_ref"] = receipt_ref
        quality_payload["receipt_sha256"] = hashlib.sha256(receipt_path.read_bytes()).hexdigest()
        bound_status = attach_quality_extension_to_status(status, quality_payload)

        result = preflight_successful_promotion(
            repo_root=root,
            project_root=project,
            manifest=manifest,
            project_state_path=state_path,
            status_payload=bound_status,
        )
        expected_after = int(bound_status["formal_until_after"])
        if result["formal_until"] != expected_after:
            raise RuntimeError(
                f"CI_EXACT_PROMOTION_FORMAL_UNTIL_MISMATCH:{result['formal_until']}:{expected_after}"
            )
        expected_next = f"CH{expected_after + 1:03d}"
        if result.get("next_chapter") != expected_next:
            raise RuntimeError(
                f"CI_EXACT_PROMOTION_NEXT_CHAPTER_MISMATCH:{result.get('next_chapter')}:{expected_next}"
            )

    return {
        "result": "PASS",
        "mode": "EXACT_PENDING_PROMOTION_SANDBOX",
        "project_id": manifest["project_id"],
        "range": range_name,
        "formal_until_after": expected_after,
        "next_chapter": expected_next,
        "chapter_sha256": candidate_sha,
        "post_promotion_validate_workflow": "PASS",
        "project_tree_restored": True,
    }


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    result = run_exact_pending_promotion_preflight(root)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
