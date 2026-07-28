from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.migration import (
    build_project_migration_plan,
    merge_registry_projects,
    resolve_owner_selected_content,
    standard_status_for_drafts,
    write_migration_plan,
)
from scripts.novel_automation.project_identity import ProjectIdentityError


class MigrationTests(unittest.TestCase):
    def test_batch_branch_content_is_archived_after_safe_migration(self) -> None:
        plan = build_project_migration_plan(
            project_id="book-1",
            project_path="novels/Book",
            production_branch="novel/book",
            branch_files={
                "novel/book": {"草稿/CH001_A.md": b"one"},
                "novel/book-ch002-ch003": {"草稿/CH002_B.md": b"two"},
            },
        )
        self.assertEqual(plan.status, "READY")
        self.assertIn("ARCHIVE_BRANCH:novel/book-ch002-ch003", plan.actions)
        self.assertEqual(plan.sources[1].role, "ARCHIVED_NON_PRODUCTION")

    def test_conflicting_same_path_requires_owner(self) -> None:
        plan = build_project_migration_plan(
            project_id="book-1",
            project_path="novels/Book",
            production_branch="novel/book",
            branch_files={
                "novel/book": {"草稿/CH001_A.md": b"one"},
                "novel/book-ch001-ch001": {"草稿/CH001_A.md": b"changed"},
            },
        )
        self.assertEqual(plan.status, "NEEDS_OWNER")
        self.assertTrue(any(row.startswith("CONTENT_CONFLICT:") for row in plan.actions))
        self.assertFalse(any(row.startswith("ARCHIVE_BRANCH:") for row in plan.actions))

    def test_same_chapter_same_sha_allows_migration_and_archive(self) -> None:
        plan = build_project_migration_plan(
            project_id="book-1",
            project_path="novels/Book",
            production_branch="novel/book",
            branch_files={
                "novel/book": {"草稿/CH001_A.md": b"same"},
                "novel/book-ch001-ch001": {"草稿/CH001_A.md": b"same"},
            },
        )
        self.assertEqual(plan.status, "READY")
        self.assertIn("ARCHIVE_BRANCH:novel/book-ch001-ch001", plan.actions)

    def test_owner_selected_later_copy_edit_resolves_conflict(self) -> None:
        merged = resolve_owner_selected_content(
            branch_files={"base": {"正文/CH004.md": b"old"}, "batch": {"正文/CH004.md": b"later"}},
            owner_selected_sources={"正文/CH004.md": "batch"},
        )
        self.assertEqual(merged["正文/CH004.md"], b"later")

    def test_conflict_without_owner_selection_stays_blocked(self) -> None:
        with self.assertRaisesRegex(ValueError, "CONTENT_CONFLICT_OWNER_DECISION_REQUIRED"):
            resolve_owner_selected_content(
                branch_files={"base": {"正文/CH004.md": b"old"}, "batch": {"正文/CH004.md": b"later"}},
                owner_selected_sources={},
            )

    def test_registry_upgrade_preserves_legacy_rows(self) -> None:
        registry = {"schema_version": "2.0", "projects": [{"project_id": "legacy", "project_path": "novels/Legacy"}]}
        upgraded = merge_registry_projects(
            existing_registry=registry,
            manifests=[{
                "project_id": "book-1", "project_path": "novels/Book",
                "production_branch": "novel/book", "branch_role": "PRODUCTION", "enabled": True,
            }],
        )
        self.assertEqual(upgraded["schema_version"], "3.0")
        rows = {row["project_id"]: row for row in upgraded["projects"]}
        self.assertIn("legacy", rows)
        self.assertEqual(rows["book-1"]["production_branch"], "novel/book")

    def test_plan_can_be_serialized(self) -> None:
        plan = build_project_migration_plan(
            project_id="book-1", project_path="novels/Book", production_branch="novel/book",
            branch_files={"novel/book": {}},
        )
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "plan.json"
            write_migration_plan(path, plan)
            self.assertIn('"status": "READY"', path.read_text(encoding="utf-8"))

    def test_batch_style_cannot_be_selected_as_canonical(self) -> None:
        with self.assertRaises(ProjectIdentityError):
            build_project_migration_plan(
                project_id="book-1", project_path="novels/Book",
                production_branch="novel/book-ch001-ch005", branch_files={},
            )

    def test_standard_status_waiting_for_contiguous_drafts(self) -> None:
        self.assertEqual(standard_status_for_drafts(formal_until=5, draft_chapters=[6, 7, 8]), ("WAITING", ()))

    def test_standard_status_blocked_for_missing_contiguous_draft(self) -> None:
        self.assertEqual(
            standard_status_for_drafts(formal_until=5, draft_chapters=[6, 8]),
            ("BLOCKED", ("MISSING_CONTIGUOUS_CHAPTER",)),
        )


if __name__ == "__main__":
    unittest.main()
