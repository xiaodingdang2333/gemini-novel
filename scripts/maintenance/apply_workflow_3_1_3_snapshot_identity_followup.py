#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"SNAPSHOT_IDENTITY_PATCH_EXPECTED_ONCE:{path.relative_to(ROOT)}:{count}:{old[:100]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> int:
    validator = ROOT / "scripts/novel_quality_runtime/validate_chapter_pipeline.py"
    replace_once(
        validator,
        '    *, project: Path, transaction_path: Path, transaction: dict, chapter: str,\n    ref: str, snapshot_path: Path, project_workflow_version: str, runtime_workflow_version: str,\n',
        '    *, project: Path, transaction_path: Path, transaction: dict, chapter: str, project_id: str,\n    ref: str, snapshot_path: Path, project_workflow_version: str, runtime_workflow_version: str,\n',
    )
    replace_once(
        validator,
        '        snapshot.get("project_id") == transaction.get("project_id", snapshot.get("project_id")),\n',
        '        snapshot.get("project_id") == project_id,\n',
    )
    replace_once(
        validator,
        '                            chapter=chapter,\n                            ref=ref,\n',
        '                            chapter=chapter,\n                            project_id=str(state.get("project_id") or ""),\n                            ref=ref,\n',
    )

    ruleset = ROOT / "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"
    replace_once(
        ruleset,
        '    "scripts/maintenance/apply_workflow_3_1_3_snapshot_compat_patch.py": "release_runtime",\n',
        '    "scripts/maintenance/apply_workflow_3_1_3_snapshot_compat_patch.py": "release_runtime",\n    "scripts/maintenance/apply_workflow_3_1_3_snapshot_identity_followup.py": "release_runtime",\n',
    )
    print("APPLY_WORKFLOW_3_1_3_SNAPSHOT_IDENTITY_FOLLOWUP:PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
