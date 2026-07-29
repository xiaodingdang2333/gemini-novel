from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.discovery import discover_projects
from scripts.novel_automation.project_identity import (
    ProjectIdentityError,
    expected_production_branch,
    identity_from_manifest,
    validate_three_way_binding,
)
from scripts.novel_automation.server_git_backend import SubprocessGitBackend


def inactive_manifest(project_id: str = "book-1") -> dict:
    return {
        "schema_version": "1.0", "project_id": project_id, "project_path": "novels/Book",
        "production_branch": None, "branch_role": "ARCHIVED_NON_PRODUCTION",
        "project_status": "INACTIVE_ARCHIVED_IN_MAIN", "workflow_version": "3.0.1",
        "language": "en", "platform": "test", "enabled": False,
        "validation_profile": "english-commercial-fiction", "formal_until_source": "工程元数据/PROJECT_STATE.json",
        "draft_directory": "草稿", "formal_directory": "正文", "receipt_directory": "audits",
        "chapter_naming_pattern": "CH{number:03d}_*.md",
    }


class MainOnlyBranchLifecycleTests(unittest.TestCase):
    def test_inactive_project_may_have_no_production_branch(self) -> None:
        identity = identity_from_manifest(inactive_manifest())
        self.assertIsNone(identity.production_branch)
        self.assertEqual(identity.project_status, "INACTIVE_ARCHIVED_IN_MAIN")

    def test_inactive_project_is_not_discovered_or_needs_owner(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "novels" / "Book" / "工程元数据"
            project.mkdir(parents=True)
            (project / "AUTOMATION_MANIFEST.json").write_text(json.dumps(inactive_manifest()), encoding="utf-8")
            (project / "PROJECT_STATE.json").write_text(json.dumps({"branch": None}), encoding="utf-8")
            self.assertEqual(discover_projects(root), [])
            identity = identity_from_manifest(inactive_manifest())
            validate_three_way_binding(
                registry_identity=identity, manifest_identity=identity,
                project_state={"branch": None}, current_branch="main",
            )

    def test_confirmed_title_is_required_to_form_a_recovery_branch(self) -> None:
        with self.assertRaisesRegex(ProjectIdentityError, "CONFIRMED_BOOK_TITLE_MISSING"):
            expected_production_branch("")
        self.assertEqual(expected_production_branch("我能听见企业死亡前的声音"), "novel/我能听见企业死亡前的声音")

    def test_registry_drives_candidates_and_never_scans_deleted_novel_branches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "workflow").mkdir()
            (root / "workflow" / "PROJECT_REGISTRY.json").write_text(
                json.dumps({"projects": [inactive_manifest()]}), encoding="utf-8"
            )
            backend = SubprocessGitBackend(source_repo=root, runner_root=root / "state")
            self.assertEqual(backend.list_candidate_branches(), [])


if __name__ == "__main__":
    unittest.main()
