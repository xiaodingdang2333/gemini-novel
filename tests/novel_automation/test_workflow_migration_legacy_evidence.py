from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_quality_runtime.apply_workflow_migration import (
    _backfill_legacy_evidence_metrics,
    _rebuild_legacy_evidence_index,
)
from scripts.novel_quality_runtime.workflow_common import compute_metrics


class LegacyEvidenceMigrationTests(unittest.TestCase):
    def test_backfill_adds_exact_metrics_and_preserves_legacy_fields(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / "novels/demo"
            prose = project / "正文/CH001_标题.md"
            bundle_path = project / "evidence/CH001/CHAPTER_EVIDENCE_BUNDLE.json"
            prose.parent.mkdir(parents=True)
            bundle_path.parent.mkdir(parents=True)
            prose.write_text("# CH001 标题\n\n正文第一段。\n\n“对白。”\n", encoding="utf-8")
            legacy = {"schema_version": "3.0", "length": {"measured": 10, "minimum": 1, "maximum": 100}}
            bundle_path.write_text(json.dumps(legacy, ensure_ascii=False), encoding="utf-8")

            changed = _backfill_legacy_evidence_metrics(project)
            migrated = json.loads(bundle_path.read_text(encoding="utf-8"))

            self.assertEqual(changed, ["BACKFILL_LEGACY_EVIDENCE_METRICS_CH001"])
            self.assertEqual(migrated["length"], legacy["length"])
            self.assertEqual(migrated["numeric"]["metrics"], compute_metrics(prose))
            self.assertEqual(migrated["numeric"]["length_contract"], {"min": 1, "max": 100})

    def test_rebuild_index_binds_formal_and_bundle_hashes(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / "novels/demo"
            prose = project / "正文/CH001_标题.md"
            contract = project / "章节合同/CH001_CONTRACT.json"
            authorization = project / "章节授权/CH001_PREWRITE_AUTHORIZATION.json"
            bundle = project / "evidence/CH001/CHAPTER_EVIDENCE_BUNDLE.json"
            continuity = project / "工程元数据/CONTINUITY_STATE.json"
            for path in (prose, contract, authorization, bundle, continuity):
                path.parent.mkdir(parents=True, exist_ok=True)
            prose.write_text("# CH001 标题\n\n正文。\n", encoding="utf-8")
            contract.write_text("{}", encoding="utf-8")
            authorization.write_text("{}", encoding="utf-8")
            bundle.write_text("{}", encoding="utf-8")
            continuity.write_text(json.dumps({"continuity_inputs": {}}), encoding="utf-8")
            state = {"project_id": "demo", "workflow_version": "3.1.0", "formal_until": 1}

            changed = _rebuild_legacy_evidence_index(project, state)
            index = json.loads((project / "工程元数据/EVIDENCE_INDEX.json").read_text(encoding="utf-8"))
            updated_continuity = json.loads(continuity.read_text(encoding="utf-8"))

            self.assertEqual(changed, ["REBUILD_LEGACY_EVIDENCE_INDEX", "REFRESH_LEGACY_CONTINUITY_EVIDENCE_INDEX"])
            self.assertEqual(index["formal_until"], 1)
            self.assertEqual(index["chapters"][0]["formal_utf8_sha256"], __import__("hashlib").sha256(prose.read_bytes()).hexdigest())
            self.assertEqual(updated_continuity["formal_until"], 1)
            self.assertTrue(updated_continuity["continuity_inputs"]["evidence_index_sha256"])


if __name__ == "__main__":
    unittest.main()
