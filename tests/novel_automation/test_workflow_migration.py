from __future__ import annotations

import json
import hashlib
import tempfile
import unittest
from pathlib import Path

from scripts.novel_quality_runtime.workflow_migration_check import assess_record


class WorkflowMigrationTests(unittest.TestCase):
    def _fixture(
        self,
        root: Path,
        *,
        project_version: str,
        current_layout: bool,
        integrity: bool,
        receipt: bool,
        receipt_result: str = "PASS",
        integrity_result: str = "PASS",
    ):
        project = root / "novels/demo"
        (project / "工程元数据").mkdir(parents=True)
        (project / "audits").mkdir(parents=True)
        state_ref = "novels/demo/工程元数据/PROJECT_STATE.json"
        layout_ref = "novels/demo/工程元数据/PROJECT_LAYOUT.json"
        state = {
            "project_id": "demo",
            "workflow_version": project_version,
            "formal_until": 3,
        }
        layout = {
            "layout_standard_id": "NOVEL_PROJECT_LAYOUT_CURRENT_20260804" if current_layout else "NOVEL_PROJECT_LAYOUT_CURRENT_20260731"
        }
        (root / state_ref).write_text(json.dumps(state), encoding="utf-8")
        (root / layout_ref).write_text(json.dumps(layout), encoding="utf-8")
        if integrity:
            integrity_payload = {
                "schema_version": "1.0",
                "validator": "scripts/novel_quality_runtime/validate_any_project_integrity.py",
                "project_id": "demo",
                "formal_until": 3,
                "blocked_chapters": [] if integrity_result == "PASS" else [{"chapter": "CH001"}],
                "result": integrity_result,
            }
            (project / "audits/EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY.json").write_text(json.dumps(integrity_payload), encoding="utf-8")
        index_path = project / "工程元数据/EVIDENCE_INDEX.json"
        index_path.write_text(json.dumps({"formal_until": 3, "chapters": [{"chapter": f"CH{i:03d}"} for i in range(1, 4)]}), encoding="utf-8")
        (project / "工程元数据/CONTINUITY_STATE.json").write_text(json.dumps({
            "formal_until": 3,
            "continuity_inputs": {"evidence_index_sha256": hashlib.sha256(index_path.read_bytes()).hexdigest()},
        }), encoding="utf-8")
        if receipt:
            migration = {
                "schema_version": "1.0",
                "project_id": "demo",
                "from_workflow_version": "3.1.0",
                "to_workflow_version": "3.1.1",
                "project_workflow_version_preserved": True,
                "layout_standard_id_after": "NOVEL_PROJECT_LAYOUT_CURRENT_20260804",
                "result": receipt_result,
            }
            (project / "audits/WORKFLOW_MIGRATION_3_1_0_TO_3_1_1.json").write_text(json.dumps(migration), encoding="utf-8")
        return {
            "project_id": "demo",
            "project_path": "novels/demo",
            "project_state_ref": state_ref,
            "project_layout_ref": layout_ref,
        }

    def _assess(self, root: Path, record: dict):
        return assess_record(
            root,
            record,
            current_version="3.1.1",
            compatible_versions={"3.1.0", "3.1.1"},
            policy={
                "migration_catalog": [
                    {"from": "3.1.0", "to": "3.1.1"}
                ]
            },
            layout_standard={
                "standard_id": "NOVEL_PROJECT_LAYOUT_CURRENT_20260804",
                "authority": {"integrity_receipt": "audits/EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY.json"},
            },
        )

    def _assess_312(self, root: Path, record: dict):
        return assess_record(
            root,
            record,
            current_version="3.1.2",
            compatible_versions={"3.1.0", "3.1.1", "3.1.2"},
            policy={
                "migration_catalog": [
                    {"from": "3.1.0", "to": "3.1.2"},
                    {"from": "3.1.1", "to": "3.1.2"},
                ]
            },
            layout_standard={
                "standard_id": "NOVEL_PROJECT_LAYOUT_CURRENT_20260804",
                "authority": {"integrity_receipt": "audits/EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY.json"},
            },
        )

    def test_compatible_old_project_requests_migration(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record = self._fixture(root, project_version="3.1.0", current_layout=False, integrity=False, receipt=False)
            result = self._assess(root, record)
            self.assertEqual(result["result"], "MIGRATION_REQUIRED")
            self.assertIn("REFRESH_PROJECT_LAYOUT_STANDARD_ID", result["required_actions"])
            self.assertIn("GENERATE_EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY", result["required_actions"])
            self.assertIn("WRITE_WORKFLOW_MIGRATION_RECEIPT", result["required_actions"])
            self.assertTrue(result["project_workflow_version_preserved"])

    def test_current_project_missing_current_requirement_blocks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record = self._fixture(root, project_version="3.1.1", current_layout=False, integrity=False, receipt=False)
            result = self._assess(root, record)
            self.assertEqual(result["result"], "BLOCKED")
            self.assertEqual(result["code"], "CURRENT_PROJECT_MISSING_CURRENT_REQUIREMENT")

    def test_completed_patch_migration_passes_without_rewriting_project_version(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record = self._fixture(root, project_version="3.1.0", current_layout=True, integrity=True, receipt=True)
            result = self._assess(root, record)
            self.assertEqual(result["result"], "PASS")
            self.assertIn(result["mode"], {"COMPATIBLE_PATCH_MIGRATED", "COMPATIBLE_PATCH_NO_PROJECT_MUTATION"})
            self.assertEqual(result["project_workflow_version"], "3.1.0")
            self.assertTrue(result["project_workflow_version_preserved"])

    def test_failed_noop_migration_receipt_does_not_create_obligation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record = self._fixture(
                root,
                project_version="3.1.0",
                current_layout=True,
                integrity=True,
                receipt=True,
                receipt_result="FAIL",
            )
            result = self._assess(root, record)
            self.assertEqual(result["result"], "PASS")
            self.assertEqual(result["mode"], "COMPATIBLE_PATCH_NO_PROJECT_MUTATION")

    def test_failed_receipt_cannot_hide_real_migration_obligation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record = self._fixture(
                root,
                project_version="3.1.0",
                current_layout=False,
                integrity=True,
                receipt=True,
                receipt_result="FAIL",
            )
            result = self._assess(root, record)
            self.assertEqual(result["result"], "MIGRATION_REQUIRED")
            self.assertTrue(result["required_actions"])

    def test_blocked_integrity_receipt_requires_regeneration(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record = self._fixture(
                root,
                project_version="3.1.0",
                current_layout=True,
                integrity=True,
                receipt=False,
                integrity_result="BLOCKED",
            )
            result = self._assess(root, record)
            self.assertEqual(result["result"], "MIGRATION_REQUIRED")
            self.assertIn("GENERATE_EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY", result["required_actions"])
            self.assertIn("WRITE_WORKFLOW_MIGRATION_RECEIPT", result["required_actions"])

    def test_stale_legacy_index_requires_rebuild(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record = self._fixture(root, project_version="3.1.0", current_layout=True, integrity=True, receipt=True)
            (root / "novels/demo/工程元数据/EVIDENCE_INDEX.json").unlink()
            result = self._assess(root, record)
            self.assertEqual(result["result"], "MIGRATION_REQUIRED")
            self.assertIn("REBUILD_LEGACY_EVIDENCE_INDEX", result["required_actions"])

    def test_310_project_has_direct_312_patch_path_without_prose_migration(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record = self._fixture(root, project_version="3.1.0", current_layout=True, integrity=True, receipt=False)
            result = self._assess_312(root, record)
            self.assertEqual(result["result"], "PASS")
            self.assertEqual(result["mode"], "COMPATIBLE_PATCH_NO_PROJECT_MUTATION")
            self.assertEqual(result["project_workflow_version"], "3.1.0")
            self.assertEqual(result["target_workflow_version"], "3.1.2")
            self.assertTrue(result["project_workflow_version_preserved"])

    def test_311_project_has_direct_312_patch_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record = self._fixture(root, project_version="3.1.1", current_layout=True, integrity=True, receipt=False)
            result = self._assess_312(root, record)
            self.assertEqual(result["result"], "PASS")
            self.assertEqual(result["mode"], "COMPATIBLE_PATCH_NO_PROJECT_MUTATION")
            self.assertEqual(result["project_workflow_version"], "3.1.1")
            self.assertEqual(result["target_workflow_version"], "3.1.2")
            self.assertTrue(result["project_workflow_version_preserved"])
