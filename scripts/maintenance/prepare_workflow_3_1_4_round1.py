#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"ROUND1_EXPECTED_ONCE:{path.relative_to(ROOT)}:{count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> int:
    validator = ROOT / "scripts/novel_quality_runtime/validate_chapter_pipeline.py"
    replace_once(
        validator,
        '''    if bundle.get("workflow_version") != project_workflow_version or bundle.get("ruleset_id") not in compatible_rulesets or bundle.get("story_stage_ref") != str((project / f"章节合同/{chapter}_CONTRACT.json") and bundle.get("story_stage_ref")):\n        # Historical 3.0 bundles are immutable; exact stage relation is checked from contract separately.\n        if bundle.get("workflow_version") != project_workflow_version or bundle.get("ruleset_id") not in compatible_rulesets:\n            fail("LEGACY_EVIDENCE_WORKFLOW_OR_RULESET_MISMATCH", chapter)\n''',
        '''    # Historical 3.0 bundles are immutable. Workflow/ruleset compatibility is\n    # checked here; exact story-stage authority is rederived from the contract above.\n    if bundle.get("workflow_version") != project_workflow_version or bundle.get("ruleset_id") not in compatible_rulesets:\n        fail("LEGACY_EVIDENCE_WORKFLOW_OR_RULESET_MISMATCH", chapter)\n''',
    )

    review = ROOT / "scripts/novel_quality_runtime/review_evidence.py"
    replace_once(
        review,
        '''    else:\n        candidates = sorted(audits.glob(f"*{expected_type}*.json"))\n''',
        '''    elif review_name == "VOLUME_DEEP_REVIEW":\n        candidates = sorted(audits.glob("*DEEP_REVIEW*.json"))\n    else:\n        candidates = sorted(audits.glob("*GLOBAL_REVIEW*.json"))\n''',
    )

    Path(__file__).unlink()
    print("PREPARE_WORKFLOW_3_1_4_ROUND1:PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
