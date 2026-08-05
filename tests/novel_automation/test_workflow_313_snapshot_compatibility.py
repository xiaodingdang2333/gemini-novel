from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_quality_runtime.workflow_migration_check import historical_normalized_snapshot_bindings


class SnapshotCompatibilityTests(unittest.TestCase):
    def test_normalized_snapshot_binding_is_exact_and_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project = root / "novels/Book"
            (project / "提交事务").mkdir(parents=True)
            (project / "状态快照").mkdir(parents=True)
            tx = project / "提交事务/COMMIT_CH001_R1.json"
            snap = project / "状态快照/CH001_AFTER_MIGRATION.json"
            snap.write_text(json.dumps({
                "project_id": "book", "chapter": "CH001", "migration_normalized_after": True
            }), encoding="utf-8")
            tx.write_text(json.dumps({
                "chapter": "CH001",
                "state_after_ref": "状态快照/CH001_AFTER_MIGRATION.json",
                "state_after_sha256": "a" * 64,
                "migration_note": "Compatibility transaction generated from existing committed prose and PASS review evidence."
            }), encoding="utf-8")
            rows = historical_normalized_snapshot_bindings(root, "novels/Book", "book")
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["historical_state_after_sha256"], "a" * 64)
            self.assertEqual(rows[0]["transaction_sha256"], hashlib.sha256(tx.read_bytes()).hexdigest())
            self.assertEqual(rows[0]["normalized_state_after_sha256"], hashlib.sha256(snap.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
