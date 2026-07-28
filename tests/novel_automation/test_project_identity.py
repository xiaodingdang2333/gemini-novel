from __future__ import annotations

import unittest

from scripts.novel_automation.project_identity import (
    ProjectIdentity,
    ProjectIdentityError,
    identity_from_manifest,
    is_batch_style_branch,
    validate_three_way_binding,
    validate_unique_bindings,
)


class ProjectIdentityTests(unittest.TestCase):
    def test_batch_style_branches_are_detected(self) -> None:
        forbidden = [
            "novel/book-ch009-ch011",
            "novel/book-batch-2",
            "novel/book-volume-3",
            "novel/book-fix-chapter",
            "novel/book-rewrite-ending",
            "novel/book-finalize-001",
            "novel/book-review-pass",
            "novel/book-qa-2",
        ]
        for branch in forbidden:
            with self.subTest(branch=branch):
                self.assertTrue(is_batch_style_branch(branch))
        self.assertFalse(is_batch_style_branch("novel/goodnovel-credit-clients"))

    def test_batch_style_branch_cannot_be_production(self) -> None:
        with self.assertRaisesRegex(ProjectIdentityError, "BATCH_STYLE_PRODUCTION_BRANCH_FORBIDDEN"):
            identity_from_manifest(
                {
                    "project_id": "book-001",
                    "project_path": "novels/Book",
                    "production_branch": "novel/book-ch009-ch011",
                }
            )

    def test_non_production_batch_branch_is_allowed_but_not_scheduled(self) -> None:
        identity = identity_from_manifest(
            {
                "project_id": "book-001",
                "project_path": "novels/Book",
                "production_branch": "novel/book-ch009-ch011",
                "branch_role": "ARCHIVED_NON_PRODUCTION",
            }
        )
        self.assertEqual(identity.branch_role, "ARCHIVED_NON_PRODUCTION")

    def test_same_project_cannot_bind_two_production_branches(self) -> None:
        identities = [
            ProjectIdentity("book-001", "novels/Book", "novel/book"),
            ProjectIdentity("book-001", "novels/Book", "novel/book-v2"),
        ]
        with self.assertRaisesRegex(ProjectIdentityError, "MULTIPLE_PRODUCTION_BRANCHES_FOR_PROJECT"):
            validate_unique_bindings(identities)

    def test_same_path_cannot_bind_two_projects(self) -> None:
        identities = [
            ProjectIdentity("book-001", "novels/Book", "novel/book"),
            ProjectIdentity("book-002", "novels/Book", "novel/other"),
        ]
        with self.assertRaisesRegex(ProjectIdentityError, "MULTIPLE_PROJECTS_FOR_PATH"):
            validate_unique_bindings(identities)

    def test_same_branch_cannot_bind_two_projects(self) -> None:
        identities = [
            ProjectIdentity("book-001", "novels/Book", "novel/book"),
            ProjectIdentity("book-002", "novels/Other", "novel/book"),
        ]
        with self.assertRaisesRegex(ProjectIdentityError, "PRODUCTION_BRANCH_BOUND_TO_MULTIPLE_PROJECTS"):
            validate_unique_bindings(identities)

    def test_registry_manifest_state_and_current_branch_must_match(self) -> None:
        identity = ProjectIdentity("book-001", "novels/Book", "novel/book")
        validate_three_way_binding(
            registry_identity=identity,
            manifest_identity=identity,
            project_state={"branch": "novel/book"},
            current_branch="novel/book",
        )

        with self.assertRaisesRegex(ProjectIdentityError, "PRODUCTION_BRANCH_MISMATCH:current"):
            validate_three_way_binding(
                registry_identity=identity,
                manifest_identity=identity,
                project_state={"branch": "novel/book"},
                current_branch="novel/book-fix",
            )


if __name__ == "__main__":
    unittest.main()
