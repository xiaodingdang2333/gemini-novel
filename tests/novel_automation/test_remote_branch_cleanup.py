from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.maintenance.cleanup_remote_branches import registered_production_branches


class RemoteBranchCleanupTests(unittest.TestCase):
    def test_registered_active_production_branches_are_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "PROJECT_REGISTRY.json"
            path.write_text(json.dumps({
                "projects": [
                    {"project_id": "a", "project_status": "ACTIVE_PRODUCTION", "production_branch": "novel/a"},
                    {"project_id": "b", "project_status": "INACTIVE_ARCHIVED_IN_MAIN", "production_branch": None},
                    {"project_id": "c", "project_status": "ACTIVE_PRODUCTION", "production_branch": "novel/c"},
                ]
            }), encoding="utf-8")
            self.assertEqual(registered_production_branches(path), {"novel/a", "novel/c"})

    def test_missing_registry_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(RuntimeError, "Project registry missing"):
                registered_production_branches(Path(tmp) / "missing.json")


if __name__ == "__main__":
    unittest.main()
