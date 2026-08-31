from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.dry_run import dry_run_checked_out_repository
from scripts.novel_automation.novel_dispatcher import dispatch_checked_out_repository


class DryRunTests(unittest.TestCase):
    def _write_activation_policy(self, root: Path) -> None:
        policy = {
            "status": "CANONICAL_ACTIVE",
            "gate_effective_at": "2026-08-14T10:18:00+08:00",
        }
        path = root / "workflow/current/PRODUCTION_CONTROL_PLANE_ACTIVATION_POLICY.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(policy), encoding="utf-8")

    def test_dry_run_returns_mode_and_does_not_create_receipts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "novels" / "Book"; (project / "工程元数据").mkdir(parents=True)
            (project / "草稿").mkdir(); (project / "章节任务").mkdir(); (project / "写作授权").mkdir(); (project / "章节合同").mkdir(); (project / "audits").mkdir()
            manifest = {
                "project_id": "book-1", "project_path": "novels/Book", "production_branch": "novel/book",
                "branch_role": "PRODUCTION", "workflow_version": "3.0.1", "validation_profile": "english-commercial-fiction",
                "language": "en", "enabled": True, "draft_directory": "草稿", "formal_directory": "正文", "receipt_directory": "audits",
            }
            (project / "工程元数据" / "AUTOMATION_MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
            (project / "工程元数据" / "PROJECT_STATE.json").write_text(json.dumps({"project_id": "book-1", "formal_until": 0, "branch": "novel/book"}), encoding="utf-8")
            (root / "workflow").mkdir(); (root / "workflow" / "PROJECT_REGISTRY.json").write_text(json.dumps({"projects": [manifest]}), encoding="utf-8")
            self._write_activation_policy(root)
            before = sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))
            result = dry_run_checked_out_repository(repo_root=root, branch="novel/book", input_commit="abc")
            after = sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))
            self.assertEqual(before, after)
            self.assertEqual(result[0]["mode"], "DRY_RUN")
            self.assertTrue(result[0]["would_write_receipt"])
            self.assertFalse((project / "audits" / "AUTOMATION_STATUS.json").exists())

    def test_idle_dispatch_does_not_write_or_create_commit_material(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "novels" / "Book"
            (project / "工程元数据").mkdir(parents=True)
            for name in ("草稿", "正文", "章节任务", "写作授权", "章节合同", "audits"):
                (project / name).mkdir()
            manifest = {
                "project_id": "book-1", "project_path": "novels/Book", "production_branch": "novel/book",
                "branch_role": "PRODUCTION", "workflow_version": "3.0.1", "validation_profile": "english-commercial-fiction",
                "language": "en", "enabled": True, "draft_directory": "草稿", "formal_directory": "正文", "receipt_directory": "audits",
            }
            (project / "工程元数据" / "AUTOMATION_MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
            (project / "工程元数据" / "PROJECT_STATE.json").write_text(json.dumps({"project_id": "book-1", "formal_until": 0, "branch": "novel/book"}), encoding="utf-8")
            (root / "workflow").mkdir()
            (root / "workflow" / "PROJECT_REGISTRY.json").write_text(json.dumps({"projects": [manifest]}), encoding="utf-8")
            self._write_activation_policy(root)
            before = sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))
            rows = dispatch_checked_out_repository(repo_root=root, branch="novel/book", input_commit="source-1")
            after = sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))
            self.assertEqual(rows[0]["status"], "IDLE")
            self.assertEqual(rows[0]["detail"], "NO_MATERIAL_CHANGE")
            self.assertEqual(before, after)
            self.assertFalse((project / "audits" / "AUTOMATION_STATUS.json").exists())
