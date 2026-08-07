from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_quality_runtime.workflow_migration_check import assess_record


class Workflow313CompatibilityTests(unittest.TestCase):
    def _fixture(self, root: Path, *, receipt: bool) -> dict:
        project = root / "novels/demo"
        (project / "工程元数据").mkdir(parents=True)
        (project / "audits").mkdir(parents=True)
        state_ref = "novels/demo/工程元数据/PROJECT_STATE.json"
        layout_ref = "novels/demo/工程元数据/PROJECT_LAYOUT.json"
        (root / state_ref).write_text(json.dumps({
            "project_id": "demo",
            "workflow_version": "3.1.0",
            "formal_until": 3,
        }), encoding="utf-8")
        (root / layout_ref).write_text(json.dumps({
            "layout_standard_id": "NOVEL_PROJECT_LAYOUT_CURRENT_20260804"
        }), encoding="utf-8")
        (project / "audits/EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY.json").write_text(json.dumps({
            "schema_version": "1.0",
            "validator": "scripts/novel_quality_runtime/validate_any_project_integrity.py",
            "project_id": "demo",
            "formal_until": 3,
            "blocked_chapters": [],
            "result": "PASS",
        }), encoding="utf-8")
        index_path = project / "工程元数据/EVIDENCE_INDEX.json"
        index_path.write_text(json.dumps({
            "formal_until": 3,
            "chapters": [{"chapter": f"CH{i:03d}"} for i in range(1, 4)],
        }), encoding="utf-8")
        (project / "工程元数据/CONTINUITY_STATE.json").write_text(json.dumps({
            "formal_until": 3,
            "continuity_inputs": {
                "evidence_index_sha256": hashlib.sha256(index_path.read_bytes()).hexdigest()
            },
        }), encoding="utf-8")
        if receipt:
            (project / "audits/WORKFLOW_MIGRATION_3_1_0_TO_3_1_3.json").write_text(json.dumps({
                "schema_version": "1.0",
                "project_id": "demo",
                "from_workflow_version": "3.1.0",
                "to_workflow_version": "3.1.3",
                "project_workflow_version_preserved": True,
                "layout_standard_id_after": "NOVEL_PROJECT_LAYOUT_CURRENT_20260804",
                "result": "PASS",
            }), encoding="utf-8")
        return {
            "project_id": "demo",
            "project_path": "novels/demo",
            "project_state_ref": state_ref,
            "project_layout_ref": layout_ref,
        }

    def _assess(self, root: Path, record: dict) -> dict:
        return assess_record(
            root,
            record,
            current_version="3.1.3",
            compatible_versions={"3.0.1", "3.1.0", "3.1.1", "3.1.2", "3.1.3"},
            policy={"migration_catalog": [
                {"from": "3.1.0", "to": "3.1.3"},
                {"from": "3.1.1", "to": "3.1.3"},
                {"from": "3.1.2", "to": "3.1.3"},
            ]},
            layout_standard={
                "standard_id": "NOVEL_PROJECT_LAYOUT_CURRENT_20260804",
                "authority": {"integrity_receipt": "audits/EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY.json"},
            },
        )

    def test_310_project_needs_only_313_receipt_when_derived_state_is_current(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            result = self._assess(root, self._fixture(root, receipt=False))
            self.assertEqual(result["result"], "PASS")
            self.assertEqual(result["mode"], "COMPATIBLE_PATCH_NO_PROJECT_MUTATION")
            self.assertEqual(result["project_workflow_version"], "3.1.0")
            self.assertEqual(result["target_workflow_version"], "3.1.3")
            self.assertTrue(result["project_workflow_version_preserved"])

    def test_310_project_passes_313_without_rewriting_project_version(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            result = self._assess(root, self._fixture(root, receipt=True))
            self.assertEqual(result["result"], "PASS")
            self.assertIn(result["mode"], {"COMPATIBLE_PATCH_MIGRATED", "COMPATIBLE_PATCH_NO_PROJECT_MUTATION"})
            self.assertEqual(result["project_workflow_version"], "3.1.0")
            self.assertTrue(result["project_workflow_version_preserved"])


if __name__ == "__main__":
    unittest.main()
