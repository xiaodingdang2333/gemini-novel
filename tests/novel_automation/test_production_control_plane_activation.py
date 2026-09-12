from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.production_control_plane_activation import (
    validate_production_control_plane_activation,
)
from scripts.novel_automation.project_identity import ProjectIdentityError


class ProductionControlPlaneActivationTests(unittest.TestCase):
    def _git(self, root: Path, *args: str) -> str:
        return subprocess.run(
            ["git", "-C", str(root), *args],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        ).stdout.strip()

    def _write_json(self, path: Path, payload: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def _registry(self, root: Path) -> dict:
        return json.loads((root / "workflow/PROJECT_REGISTRY.json").read_text(encoding="utf-8"))

    def _init(self, root: Path, *, confirmed_at: str) -> tuple[Path, str, str]:
        self._git(root, "init", "-b", "main")
        self._git(root, "config", "user.name", "test")
        self._git(root, "config", "user.email", "test@example.com")
        project_path = "novels/Book"
        project = root / project_path
        self._write_json(
            root / "workflow/current/PRODUCTION_CONTROL_PLANE_ACTIVATION_POLICY.json",
            {
                "status": "CANONICAL_ACTIVE",
                "gate_effective_at": "2026-08-14T10:18:00+08:00",
            },
        )
        self._write_json(
            project / "工程元数据/PROJECT_BRIEF.json",
            {"project_id": "book-001", "confirmed_at": confirmed_at},
        )
        self._write_json(
            root / "workflow/PROJECT_REGISTRY.json",
            {
                "projects": [
                    {
                        "project_id": "book-001",
                        "project_path": project_path,
                        "title": "Book",
                        "title_status": "CONFIRMED",
                        "project_status": "PROVISIONAL_RESEARCH",
                        "production_branch": None,
                        "branch_role": "PROVISIONAL_NON_PRODUCTION",
                    }
                ]
            },
        )
        self._write_json(project / "00_PROJECT.json", {"project_id": "book-001"})
        for directory in ("草稿", "章节合同", "章节授权", "章节审查"):
            placeholder = project / directory / ".gitkeep"
            placeholder.parent.mkdir(parents=True, exist_ok=True)
            placeholder.write_text("", encoding="utf-8")
        self._git(root, "add", ".")
        self._git(root, "commit", "-m", "bootstrap provisional project with layout placeholders")
        bootstrap = self._git(root, "rev-parse", "HEAD")
        return project, project_path, bootstrap

    def _activation_commit(self, root: Path, project: Path) -> str:
        self._write_json(
            root / "workflow/PROJECT_REGISTRY.json",
            {
                "projects": [
                    {
                        "project_id": "book-001",
                        "project_path": "novels/Book",
                        "title": "Book",
                        "title_status": "CONFIRMED",
                        "project_status": "ACTIVE_PRODUCTION",
                        "production_branch": "novel/Book",
                        "branch_role": "PRODUCTION",
                    }
                ]
            },
        )
        self._write_json(project / "工程元数据/AUTOMATION_MANIFEST.json", {"project_status": "ACTIVE_PRODUCTION"})
        lifecycle = root / "workflow/project_lifecycle_receipts/book-001/ACTIVATE_0123456789abcdef01234567.json"
        self._write_json(lifecycle, {"transition_type": "ACTIVATE", "project_id": "book-001"})
        self._git(
            root,
            "add",
            "workflow/PROJECT_REGISTRY.json",
            "novels/Book/工程元数据/AUTOMATION_MANIFEST.json",
            "workflow/project_lifecycle_receipts/book-001/ACTIVATE_0123456789abcdef01234567.json",
        )
        self._git(root, "commit", "-m", "activate production control plane")
        activation = self._git(root, "rev-parse", "HEAD")
        self._git(root, "update-ref", "refs/remotes/origin/main", activation)
        return activation

    def _receipt(self, root: Path, project: Path, activation: str) -> None:
        self._write_json(
            project / "工程元数据/PRODUCTION_CONTROL_PLANE_ACTIVATION.json",
            {
                "schema_version": "1.0",
                "project_id": "book-001",
                "project_path": "novels/Book",
                "status": "PASS",
                "registry_ref": "workflow/PROJECT_REGISTRY.json",
                "production_branch": "novel/Book",
                "confirmed_title": "Book",
                "control_plane_only": True,
                "activation_main_commit": activation,
            },
        )
        self._git(root, "add", "novels/Book/工程元数据/PRODUCTION_CONTROL_PLANE_ACTIVATION.json")
        self._git(root, "commit", "-m", "record activation receipt")

    def test_existing_project_before_effective_time_is_grandfathered(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project, project_path, _ = self._init(root, confirmed_at="2026-08-13T16:39:00+08:00")
            result = validate_production_control_plane_activation(
                repo_root=root,
                project_root=project,
                registry=self._registry(root),
                project_id="book-001",
                project_path=project_path,
                production_branch="novel/Book",
            )
            self.assertEqual(result["result"], "GRANDFATHERED")

    def test_future_project_ignores_layout_gitkeep_before_activation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project, project_path, _ = self._init(root, confirmed_at="2026-08-14T10:18:01+08:00")
            activation = self._activation_commit(root, project)
            self._receipt(root, project, activation)
            result = validate_production_control_plane_activation(
                repo_root=root,
                project_root=project,
                registry=self._registry(root),
                project_id="book-001",
                project_path=project_path,
                production_branch="novel/Book",
            )
            self.assertEqual(result["result"], "PASS")
            self.assertEqual(result["activation_main_commit"], activation)
            self.assertEqual(result["first_production_artifact_commits"], {})

    def test_future_project_ignores_human_readable_layout_placeholders_before_activation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project, project_path, _ = self._init(root, confirmed_at="2026-08-14T10:18:01+08:00")
            for directory in ("草稿", "章节合同", "章节授权"):
                (project / directory / "说明.md").write_text("仅用于说明目录用途。\n", encoding="utf-8")
            self._git(root, "add", ".")
            self._git(root, "commit", "-m", "add human readable layout placeholders")
            activation = self._activation_commit(root, project)
            self._receipt(root, project, activation)
            result = validate_production_control_plane_activation(
                repo_root=root,
                project_root=project,
                registry=self._registry(root),
                project_id="book-001",
                project_path=project_path,
                production_branch="novel/Book",
            )
            self.assertEqual(result["result"], "PASS")
            self.assertEqual(result["first_production_artifact_commits"], {})

    def test_future_project_passes_when_activation_precedes_production_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project, project_path, _ = self._init(root, confirmed_at="2026-08-14T10:18:01+08:00")
            activation = self._activation_commit(root, project)
            self._receipt(root, project, activation)
            draft = project / "草稿/CH001_test.md"
            draft.parent.mkdir(parents=True, exist_ok=True)
            draft.write_text("# 第一章\n\n正文。\n", encoding="utf-8")
            self._git(root, "add", "novels/Book/草稿/CH001_test.md")
            self._git(root, "commit", "-m", "write first prose")
            result = validate_production_control_plane_activation(
                repo_root=root,
                project_root=project,
                registry=self._registry(root),
                project_id="book-001",
                project_path=project_path,
                production_branch="novel/Book",
            )
            self.assertEqual(result["result"], "PASS")
            self.assertEqual(result["activation_main_commit"], activation)
            self.assertIn("草稿", result["first_production_artifact_commits"])

    def test_future_project_cannot_backfill_activation_after_first_prose(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project, project_path, _ = self._init(root, confirmed_at="2026-08-14T10:18:01+08:00")
            draft = project / "草稿/CH001_test.md"
            draft.parent.mkdir(parents=True, exist_ok=True)
            draft.write_text("# 第一章\n\n正文先写了。\n", encoding="utf-8")
            self._git(root, "add", "novels/Book/草稿/CH001_test.md")
            self._git(root, "commit", "-m", "violate order by writing prose first")
            activation = self._activation_commit(root, project)
            self._receipt(root, project, activation)
            with self.assertRaisesRegex(ProjectIdentityError, "PRODUCTION_CONTROL_PLANE_ACTIVATION_AFTER_FIRST_ARTIFACT"):
                validate_production_control_plane_activation(
                    repo_root=root,
                    project_root=project,
                    registry=self._registry(root),
                    project_id="book-001",
                    project_path=project_path,
                    production_branch="novel/Book",
                )


if __name__ == "__main__":
    unittest.main()
