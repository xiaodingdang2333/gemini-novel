from __future__ import annotations

import unittest

from scripts.novel_automation.project_identity import (
    ProjectIdentity,
    ProjectIdentityError,
    expected_production_branch,
    identity_from_manifest,
    is_batch_style_branch,
    is_forbidden_production_branch,
    registry_identities,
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
        self.assertFalse(is_batch_style_branch("novel/我能听见企业死亡前的声音"))

    def test_expected_branch_uses_confirmed_book_title(self) -> None:
        self.assertEqual(
            expected_production_branch("我能听见企业死亡前的声音"),
            "novel/我能听见企业死亡前的声音",
        )

    def test_english_title_is_normalized_to_a_stable_safe_slug(self) -> None:
        title = "He Took the Credit. She Took the Clients."
        self.assertEqual(
            expected_production_branch(title),
            "novel/He-Took-the-Credit-She-Took-the-Clients",
        )
        self.assertEqual(
            expected_production_branch("  He   Took!!! the   Credit... She Took the Clients.  "),
            "novel/He-Took-the-Credit-She-Took-the-Clients",
        )
        self.assertEqual(expected_production_branch(title), expected_production_branch(title))

    def test_temporary_and_date_production_branches_are_rejected(self) -> None:
        for branch in (
            "agent/book", "feat/book", "novel/agent/book", "novel/feat/book",
            "novel/2026-07-29", "novel/book-ch009-ch011",
        ):
            with self.subTest(branch=branch):
                self.assertTrue(is_forbidden_production_branch(branch))
        with self.assertRaisesRegex(ProjectIdentityError, "FORBIDDEN_PRODUCTION_BRANCH_NAME"):
            expected_production_branch("2026-07-29")

    def test_batch_style_branch_cannot_be_production(self) -> None:
        with self.assertRaisesRegex(ProjectIdentityError, "FORBIDDEN_PRODUCTION_BRANCH_NAME"):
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

    def test_registry_skips_provisional_research_without_poisoning_production(self) -> None:
        identities = registry_identities(
            {
                "projects": [
                    {
                        "project_id": "research-001",
                        "project_path": "novels/Research",
                        "project_status": "PROVISIONAL_RESEARCH",
                        "production_branch": None,
                        "branch_role": "PROVISIONAL_NON_PRODUCTION",
                    },
                    {
                        "project_id": "book-001",
                        "project_path": "novels/Book",
                        "title": "Book",
                        "project_status": "ACTIVE_PRODUCTION",
                        "production_branch": "novel/Book",
                        "branch_role": "PRODUCTION",
                    },
                ]
            }
        )
        self.assertEqual([row.project_id for row in identities], ["book-001"])

    def test_registry_skips_active_planning_without_poisoning_production(self) -> None:
        identities = registry_identities(
            {
                "projects": [
                    {
                        "project_id": "planning-001",
                        "project_path": "novels/Planning",
                        "project_status": "ACTIVE_PLANNING",
                        "production_branch": None,
                        "branch_role": "NON_PRODUCTION",
                    },
                    {
                        "project_id": "book-001",
                        "project_path": "novels/Book",
                        "title": "Book",
                        "project_status": "ACTIVE_PRODUCTION",
                        "production_branch": "novel/Book",
                        "branch_role": "PRODUCTION",
                    },
                ]
            }
        )
        self.assertEqual([row.project_id for row in identities], ["book-001"])

    def test_non_production_registry_row_with_branch_fails_closed(self) -> None:
        with self.assertRaisesRegex(ProjectIdentityError, "NON_PRODUCTION_PROJECT_MUST_NOT_HAVE_PRODUCTION_BRANCH"):
            registry_identities(
                {
                    "projects": [
                        {
                            "project_id": "research-001",
                            "project_path": "novels/Research",
                            "project_status": "PROVISIONAL_RESEARCH",
                            "production_branch": "novel/Research",
                            "branch_role": "PROVISIONAL_NON_PRODUCTION",
                        }
                    ]
                }
            )

    def test_non_production_registry_row_with_invalid_role_fails_closed(self) -> None:
        with self.assertRaisesRegex(ProjectIdentityError, "INVALID_NON_PRODUCTION_BRANCH_ROLE"):
            registry_identities(
                {
                    "projects": [
                        {
                            "project_id": "research-001",
                            "project_path": "novels/Research",
                            "project_status": "PROVISIONAL_RESEARCH",
                            "production_branch": None,
                            "branch_role": "PRODUCTION",
                        }
                    ]
                }
            )

    def test_same_project_cannot_bind_two_production_branches(self) -> None:
        identities = [
            ProjectIdentity("book-001", "novels/Book", "novel/Book", title="Book"),
            ProjectIdentity("book-001", "novels/Book", "novel/Book-v2", title="Book"),
        ]
        with self.assertRaisesRegex(ProjectIdentityError, "MULTIPLE_PRODUCTION_BRANCHES_FOR_PROJECT"):
            validate_unique_bindings(identities)

    def test_same_path_cannot_bind_two_projects(self) -> None:
        identities = [
            ProjectIdentity("book-001", "novels/Book", "novel/Book", title="Book"),
            ProjectIdentity("book-002", "novels/Book", "novel/Other", title="Other"),
        ]
        with self.assertRaisesRegex(ProjectIdentityError, "MULTIPLE_PROJECTS_FOR_PATH"):
            validate_unique_bindings(identities)

    def test_same_branch_cannot_bind_two_projects(self) -> None:
        identities = [
            ProjectIdentity("book-001", "novels/Book", "novel/Book", title="Book"),
            ProjectIdentity("book-002", "novels/Other", "novel/Book", title="Book"),
        ]
        with self.assertRaisesRegex(ProjectIdentityError, "PRODUCTION_BRANCH_BOUND_TO_MULTIPLE_PROJECTS"):
            validate_unique_bindings(identities)

    def test_registry_manifest_state_and_current_branch_must_match(self) -> None:
        registry = ProjectIdentity("book-001", "novels/Book", "novel/Book", title="Book")
        manifest = ProjectIdentity("book-001", "novels/Book", "novel/Book")
        validate_three_way_binding(
            registry_identity=registry,
            manifest_identity=manifest,
            project_state={"branch": "novel/Book"},
            current_branch="novel/Book",
        )

        with self.assertRaisesRegex(ProjectIdentityError, "PRODUCTION_BRANCH_MISMATCH:current"):
            validate_three_way_binding(
                registry_identity=registry,
                manifest_identity=manifest,
                project_state={"branch": "novel/Book"},
                current_branch="novel/Book-fix",
            )

    def test_registry_branch_must_equal_confirmed_title_branch(self) -> None:
        registry = ProjectIdentity(
            "book-001",
            "novels/企业回声",
            "novel/urban-repair-empire-20260727-r1",
            title="我能听见企业死亡前的声音",
        )
        manifest = ProjectIdentity(
            "book-001",
            "novels/企业回声",
            "novel/urban-repair-empire-20260727-r1",
        )
        with self.assertRaisesRegex(ProjectIdentityError, "BOOK_TITLE_PRODUCTION_BRANCH_REQUIRED"):
            validate_three_way_binding(
                registry_identity=registry,
                manifest_identity=manifest,
                project_state={"branch": "novel/urban-repair-empire-20260727-r1"},
                current_branch="novel/urban-repair-empire-20260727-r1",
            )


if __name__ == "__main__":
    unittest.main()
