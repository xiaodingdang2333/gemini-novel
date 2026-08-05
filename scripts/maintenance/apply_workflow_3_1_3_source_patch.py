#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"PATCH_EXPECTED_EXACTLY_ONCE:{path.relative_to(ROOT)}:{count}:{old[:80]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def replace_between(path: Path, start: str, end: str, replacement: str) -> None:
    text = path.read_text(encoding="utf-8")
    start_index = text.find(start)
    end_index = text.find(end, start_index + len(start))
    if start_index < 0 or end_index < 0:
        raise SystemExit(f"PATCH_BLOCK_NOT_FOUND:{path.relative_to(ROOT)}")
    path.write_text(text[:start_index] + replacement + text[end_index:], encoding="utf-8")


def patch_chapter_pipeline() -> None:
    path = ROOT / "scripts/novel_quality_runtime/validate_chapter_pipeline.py"
    replace_once(
        path,
        '    ruleset_id = ruleset["ruleset_id"]\n    pipeline = read_json(root / "workflow/current/CHAPTER_PIPELINE.json")\n',
        '    ruleset_id = ruleset["ruleset_id"]\n    compatible_versions = set(version.get("compatible_project_workflow_versions") or [])\n    compatible_rulesets = set(version.get("compatible_project_ruleset_ids") or [])\n    pipeline = read_json(root / "workflow/current/CHAPTER_PIPELINE.json")\n',
    )
    replace_once(
        path,
        '    state = read_json(root / active["project_state_ref"])\n    project = root / active["project_path"]\n',
        '    state = read_json(root / active["project_state_ref"])\n    project_workflow_version = str(state.get("workflow_version") or active.get("workflow_version") or "")\n    project_ruleset_id = str(state.get("ruleset_id") or "")\n    if project_workflow_version not in compatible_versions:\n        fail("PROJECT_ARTIFACT_WORKFLOW_VERSION_INCOMPATIBLE", project_workflow_version)\n    if project_ruleset_id not in compatible_rulesets:\n        fail("PROJECT_ARTIFACT_RULESET_INCOMPATIBLE", project_ruleset_id)\n    project = root / active["project_path"]\n',
    )
    replace_once(
        path,
        '            if contract.get("workflow_version") != workflow_version or contract.get("effective_ruleset_id") != ruleset_id:\n                fail("CURRENT_TASK_WORKFLOW_OR_RULESET_MISMATCH", chapter)\n',
        '            if contract.get("workflow_version") != project_workflow_version or contract.get("effective_ruleset_id") != project_ruleset_id:\n                fail("CURRENT_TASK_WORKFLOW_OR_RULESET_MISMATCH", chapter)\n',
    )
    replace_once(
        path,
        '            if authorization.get("workflow_version") != workflow_version or authorization.get("effective_ruleset_id") != ruleset_id:\n                fail("CURRENT_AUTHORIZATION_WORKFLOW_OR_RULESET_MISMATCH", chapter)\n',
        '            if authorization.get("workflow_version") != project_workflow_version or authorization.get("effective_ruleset_id") != project_ruleset_id:\n                fail("CURRENT_AUTHORIZATION_WORKFLOW_OR_RULESET_MISMATCH", chapter)\n',
    )
    replace_once(
        path,
        '            if bundle.get("workflow_version") != workflow_version or bundle.get("ruleset_id") != ruleset_id or bundle.get("story_stage_ref") != stage_ref:\n                fail("CURRENT_EVIDENCE_WORKFLOW_RULESET_OR_STAGE_MISMATCH", chapter)\n',
        '            if bundle.get("workflow_version") != project_workflow_version or bundle.get("ruleset_id") not in compatible_rulesets or bundle.get("story_stage_ref") != stage_ref:\n                fail("CURRENT_EVIDENCE_WORKFLOW_RULESET_OR_STAGE_MISMATCH", chapter)\n',
    )
    replace_once(
        path,
        '            if transaction.get("workflow_version") != workflow_version or transaction.get("ruleset_id") != ruleset_id or transaction.get("chapter") != chapter:\n                fail("CURRENT_TRANSACTION_WORKFLOW_RULESET_OR_ID_MISMATCH", chapter)\n',
        '            if transaction.get("workflow_version") not in compatible_versions or transaction.get("ruleset_id") not in compatible_rulesets or transaction.get("chapter") != chapter:\n                fail("CURRENT_TRANSACTION_WORKFLOW_RULESET_OR_ID_MISMATCH", chapter)\n',
    )
    replace_once(
        path,
        '        "workflow_version": workflow_version,\n        "checked_chapters": checked,\n',
        '        "workflow_version": workflow_version,\n        "project_workflow_version": project_workflow_version,\n        "project_ruleset_id": project_ruleset_id,\n        "runtime_ruleset_id": ruleset_id,\n        "checked_chapters": checked,\n',
    )


def patch_dispatcher() -> None:
    path = ROOT / "scripts/novel_automation/novel_dispatcher.py"
    replace_once(
        path,
        'from .promotion import apply_successful_promotion\n',
        'from .promotion import apply_successful_promotion\nfrom .promotion_finalize import finalize_promoted_project, rollback_project_on_error\n',
    )
    replace_once(
        path,
        '        if status["status"] == "PASS":\n            apply_successful_promotion(project_root=project.root, manifest=project.manifest, project_state_path=state_path, status_payload=status)\n',
        '        if status["status"] == "PASS":\n            with rollback_project_on_error(project.root):\n                apply_successful_promotion(project_root=project.root, manifest=project.manifest, project_state_path=state_path, status_payload=status)\n                finalize_promoted_project(\n                    repo_root=repo_root,\n                    project_root=project.root,\n                    manifest=project.manifest,\n                    project_state_path=state_path,\n                    status_payload=status,\n                )\n',
    )


def patch_rebuild_ruleset() -> None:
    path = ROOT / "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"
    replace_once(path, 'TARGET_VERSION = "3.1.2"\nTARGET_RULESET_ID = "NOVEL_WORKFLOW_3_1_2_EFFECTIVE_RULESET_20260805"\n', 'TARGET_VERSION = "3.1.3"\nTARGET_RULESET_ID = "NOVEL_WORKFLOW_3_1_3_EFFECTIVE_RULESET_20260805"\n')
    replace_once(path, '    "scripts/maintenance/finalize_workflow_3_1_2.py": "release_runtime",\n', '    "scripts/maintenance/finalize_workflow_3_1_2.py": "release_runtime",\n    "scripts/maintenance/finalize_workflow_3_1_3.py": "release_runtime",\n    "scripts/maintenance/apply_workflow_3_1_3_source_patch.py": "release_runtime",\n')
    replace_once(path, '    "scripts/novel_automation/quality_extensions.py": "runtime",\n', '    "scripts/novel_automation/quality_extensions.py": "runtime",\n    "scripts/novel_automation/promotion_finalize.py": "runtime",\n')
    replace_once(path, '    "tests/novel_automation/test_workflow_migration.py": "test"\n', '    "tests/novel_automation/test_workflow_migration.py": "test",\n    "tests/novel_automation/test_promotion_finalize.py": "test"\n')
    replace_once(path, '    payload["schema_version"] = "5.8"\n', '    payload["schema_version"] = "5.9"\n')


def patch_preflight() -> None:
    path = ROOT / "scripts/novel_automation/server_preflight.py"
    replace_once(path, 'DISPATCHER_UNIT_CONTRACT = "3.1.2"\n', 'DISPATCHER_UNIT_CONTRACT = "3.1.3"\n')


def patch_migration_rebuild() -> None:
    path = ROOT / "scripts/novel_quality_runtime/apply_workflow_migration.py"
    replace_once(
        path,
        '    from .workflow_common import compute_metrics\n',
        '    from .workflow_common import canonical_sha256, compute_metrics\n',
    )
    replace_once(
        path,
        '    from workflow_common import compute_metrics\n',
        '    from workflow_common import canonical_sha256, compute_metrics\n',
    )
    start = 'def _rebuild_legacy_evidence_index(project: Path, state: dict) -> list[str]:\n'
    end = 'def _build_receipt(*, state: dict, project_path: str, project_version: str, current_version: str,\n'
    replacement = '''def _rebuild_legacy_evidence_index(project: Path, state: dict) -> list[str]:
    """Rebuild stale index pointers without dropping continuity/source authority."""
    formal_until = int(state.get("formal_until") or 0)
    index_path = project / "工程元数据/EVIDENCE_INDEX.json"
    old_index = read_json(index_path) if index_path.is_file() else {}
    entries: list[dict] = []
    for number in range(1, formal_until + 1):
        chapter = f"CH{number:03d}"
        prose_matches = sorted((project / "正文").glob(f"{chapter}_*.md"))
        contract = project / "章节合同" / f"{chapter}_CONTRACT.json"
        authorization = project / "章节授权" / f"{chapter}_PREWRITE_AUTHORIZATION.json"
        bundle = project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
        if len(prose_matches) != 1 or not contract.is_file() or not authorization.is_file() or not bundle.is_file():
            raise RuntimeError(f"LEGACY_EVIDENCE_INDEX_INPUT_MISSING:{chapter}")
        prose = prose_matches[0]
        entries.append({
            "chapter": chapter,
            "formal_path": prose.relative_to(project).as_posix(),
            "formal_utf8_sha256": _sha256_file(prose),
            "contract_ref": contract.relative_to(project).as_posix(),
            "authorization_ref": authorization.relative_to(project).as_posix(),
            "bundle_ref": bundle.relative_to(project).as_posix(),
            "bundle_sha256": _sha256_file(bundle),
            "result": "PASS",
        })
    source_ref = old_index.get("latest_source_review_ref")
    payload = {
        "schema_version": "1.0",
        "index_model": "ONE_BUNDLE_PER_CHAPTER",
        "project_id": state["project_id"],
        "workflow_version": state.get("workflow_version"),
        "formal_until": formal_until,
        "chapters": entries,
        "status": "CURRENT",
    }
    if source_ref:
        payload["latest_source_review_ref"] = source_ref
    _write_json(index_path, payload)

    continuity_path = project / "工程元数据/CONTINUITY_STATE.json"
    continuity = read_json(continuity_path)
    continuity["formal_until"] = formal_until
    inputs = dict(continuity.get("continuity_inputs") or {})
    inputs["evidence_index_sha256"] = _sha256_file(index_path)
    blob_set = [
        {"chapter": row["chapter"], "formal_utf8_sha256": row["formal_utf8_sha256"], "bundle_sha256": row["bundle_sha256"]}
        for row in entries
    ]
    inputs["formal_blob_set_sha256"] = canonical_sha256(blob_set)
    content_ref = continuity.get("last_full_range_review_ref")
    if content_ref and (project / str(content_ref)).is_file():
        inputs["content_review_sha256"] = _sha256_file(project / str(content_ref))
    if source_ref and (project / str(source_ref)).is_file():
        inputs["source_review_sha256"] = _sha256_file(project / str(source_ref))
    latest = f"CH{formal_until:03d}"
    tx = project / "提交事务" / f"COMMIT_{latest}_R1.json"
    ledger = project / "章节事实账本" / f"{latest}.json"
    if tx.is_file():
        inputs["latest_transaction_sha256"] = _sha256_file(tx)
    if ledger.is_file():
        inputs["latest_ledger_sha256"] = _sha256_file(ledger)
    continuity["continuity_inputs"] = inputs
    continuity["ready_root"] = canonical_sha256(inputs)
    _write_json(continuity_path, continuity)
    return ["REBUILD_LEGACY_EVIDENCE_INDEX", "REFRESH_LEGACY_CONTINUITY_EVIDENCE_INDEX"]


'''
    replace_between(path, start, end, replacement)


def fix_finalizer_python_literals() -> None:
    path = ROOT / "scripts/maintenance/finalize_workflow_3_1_3.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace('"remote_commit_only_after_full_finalize": true', '"remote_commit_only_after_full_finalize": True')
    text = text.replace('"project_tree_rollback_on_failure": true', '"project_tree_rollback_on_failure": True')
    text = text.replace('"state_stage_evidence_transaction_integrity_postcheck_required": true', '"state_stage_evidence_transaction_integrity_postcheck_required": True')
    path.write_text(text, encoding="utf-8")


def write_tests() -> None:
    path = ROOT / "tests/novel_automation/test_promotion_finalize.py"
    path.write_text(r'''from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.promotion_finalize import (
    PromotionFinalizeError,
    _state_after_chapter,
    rollback_project_on_error,
)


class PromotionFinalizeTests(unittest.TestCase):
    def _project(self, root: Path) -> Path:
        project = root / "novels" / "Book"
        (project / "L1_卷层").mkdir(parents=True)
        (project / "L2_故事阶段").mkdir(parents=True)
        (project / "L1_卷层/CURRENT_VOLUME.json").write_text(json.dumps({
            "current_volume": {"volume_id": "VOL01", "chapter_from": 1, "chapter_to": 40},
            "current_story_stage_refs": [
                "L2_故事阶段/VOL01_STAGE01.json",
                "L2_故事阶段/VOL01_STAGE02.json",
            ],
        }), encoding="utf-8")
        (project / "L2_故事阶段/VOL01_STAGE01.json").write_text(json.dumps({
            "stage_id": "VOL01_STAGE01", "volume_id": "VOL01", "chapter_range": {"from": 1, "to": 10}
        }), encoding="utf-8")
        (project / "L2_故事阶段/VOL01_STAGE02.json").write_text(json.dumps({
            "stage_id": "VOL01_STAGE02", "volume_id": "VOL01", "chapter_range": {"from": 11, "to": 25}
        }), encoding="utf-8")
        return project

    def test_stage_rollover_after_ch010(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            state = {
                "formal_until": 10,
                "draft_until": 3,
                "current_volume_id": "VOL01",
                "current_volume_ref": "L1_卷层/CURRENT_VOLUME.json",
                "current_story_stage_id": "VOL01_STAGE01",
                "current_story_stage_ref": "L2_故事阶段/VOL01_STAGE01.json",
            }
            after = _state_after_chapter(project, state, 10)
            self.assertEqual(after["formal_until"], 10)
            self.assertEqual(after["draft_until"], 10)
            self.assertEqual(after["last_formal_chapter"], "CH010")
            self.assertEqual(after["next_chapter"], "CH011")
            self.assertEqual(after["current_story_stage_id"], "VOL01_STAGE02")

    def test_unresolved_stage_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            state = {
                "formal_until": 25,
                "draft_until": 25,
                "current_volume_id": "VOL01",
                "current_volume_ref": "L1_卷层/CURRENT_VOLUME.json",
            }
            with self.assertRaises(PromotionFinalizeError):
                _state_after_chapter(project, state, 25)

    def test_project_tree_rolls_back_on_finalize_failure(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            marker = project / "marker.txt"
            marker.write_text("before", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                with rollback_project_on_error(project):
                    marker.write_text("after", encoding="utf-8")
                    (project / "new.txt").write_text("new", encoding="utf-8")
                    raise RuntimeError("boom")
            self.assertEqual(marker.read_text(encoding="utf-8"), "before")
            self.assertFalse((project / "new.txt").exists())


if __name__ == "__main__":
    unittest.main()
''', encoding="utf-8")


def main() -> int:
    patch_chapter_pipeline()
    patch_dispatcher()
    patch_rebuild_ruleset()
    patch_preflight()
    patch_migration_rebuild()
    fix_finalizer_python_literals()
    write_tests()
    print("APPLY_WORKFLOW_3_1_3_SOURCE_PATCH:PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
