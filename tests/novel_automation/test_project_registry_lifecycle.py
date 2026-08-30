from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.project_identity import ProjectIdentityError
from scripts.novel_automation.project_registry_lifecycle import validate_registry_transition
from scripts.novel_automation.server_git_backend import SubprocessGitBackend
from scripts.novel_automation.git_backend import GitBackendError


def provisional() -> dict:
    return {"project_id": "book-1", "project_path": "novels/Book", "title": "Temp",
            "title_status": "PROVISIONAL_NOT_PUBLICATION_TITLE", "project_status": "PROVISIONAL_RESEARCH",
            "production_branch": None, "branch_role": "PROVISIONAL_NON_PRODUCTION"}


def active() -> dict:
    return {"project_id": "book-1", "project_path": "novels/Book", "title": "Book",
            "title_status": "CONFIRMED", "project_status": "ACTIVE_PRODUCTION",
            "production_branch": "novel/Book", "branch_role": "PRODUCTION",
            "publication_profile_ref": "novels/Book/工程元数据/PUBLICATION_PACKAGE.json",
            "master_plan_lock_ref": "novels/Book/工程元数据/MASTER_PLAN_LOCK.json",
            "manifest_ref": "novels/Book/工程元数据/AUTOMATION_MANIFEST.json"}


class RegistryLifecycleTests(unittest.TestCase):
    def _receipt(self, root: Path, row: dict, transition: str, before: str, after: str) -> None:
        ref = "workflow/project_lifecycle_receipts/book-1.json"
        row["lifecycle_transition_receipt_ref"] = ref
        path = root / ref
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"schema_version": "1.0", "transition_type": transition,
            "project_id": "book-1", "from_status": before, "to_status": after,
            "expected_main_sha": "base", "reason": "owner approved", "result": "COMMITTED"}), encoding="utf-8")

    def test_provisional_to_active_transaction_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root, new = Path(td), active()
            self._receipt(root, new, "ACTIVATE", "PROVISIONAL_RESEARCH", "ACTIVE_PRODUCTION")
            rows = validate_registry_transition(base={"projects": [provisional()]}, candidate={"projects": [new]},
                                                candidate_root=root, expected_base_main_sha="base")
            self.assertEqual(rows[0].transition_type, "ACTIVATE")

    def test_accident_shape_active_overwritten_by_old_main_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaisesRegex(ProjectIdentityError, "ACTIVE_PROJECT_REQUIRED_REF_REMOVED|ACTIVE_PROJECT_ROLLBACK_FORBIDDEN"):
                validate_registry_transition(base={"projects": [active()]}, candidate={"projects": [provisional()]},
                                             candidate_root=Path(td))

    def test_active_branch_to_null_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            new = active(); new["production_branch"] = None; new["project_status"] = "PROVISIONAL_RESEARCH"
            new["branch_role"] = "PROVISIONAL_NON_PRODUCTION"
            with self.assertRaises(ProjectIdentityError):
                validate_registry_transition(base={"projects": [active()]}, candidate={"projects": [new]}, candidate_root=Path(td))

    def test_confirmed_title_cannot_become_provisional(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            new = active(); new["title_status"] = "PROVISIONAL_NOT_PUBLICATION_TITLE"
            with self.assertRaisesRegex(ProjectIdentityError, "ACTIVE_PROJECT_FIELD_INVALID"):
                validate_registry_transition(base={"projects": [active()]}, candidate={"projects": [new]}, candidate_root=Path(td))

    def test_legal_archive_transaction_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root, new = Path(td), active()
            new.update({"project_status": "INACTIVE_ARCHIVED_IN_MAIN", "production_branch": None,
                        "branch_role": "ARCHIVED_NON_PRODUCTION"})
            self._receipt(root, new, "ARCHIVE", "ACTIVE_PRODUCTION", "INACTIVE_ARCHIVED_IN_MAIN")
            validate_registry_transition(base={"projects": [active()]}, candidate={"projects": [new]},
                                         candidate_root=root, expected_base_main_sha="base")

    def test_syncing_main_active_over_old_branch_registry_is_pass(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            # The authoritative direction is old branch -> main. Candidate equals main ACTIVE.
            validate_registry_transition(base={"projects": [active()]}, candidate={"projects": [active()]},
                                         candidate_root=Path(td))


class RegistryDriftTests(unittest.TestCase):
    def _git(self, root: Path, *args: str) -> str:
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

    def test_dispatcher_reports_hidden_production_identity(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); self._git(root, "init", "-b", "main")
            self._git(root, "config", "user.email", "test@example.com"); self._git(root, "config", "user.name", "test")
            (root / "workflow").mkdir(); (root / "workflow/PROJECT_REGISTRY.json").write_text(json.dumps({"projects": [provisional()]}))
            self._git(root, "add", "."); self._git(root, "commit", "-m", "provisional")
            main = self._git(root, "rev-parse", "HEAD"); self._git(root, "update-ref", "refs/remotes/origin/main", main)
            self._git(root, "checkout", "-b", "novel/Book")
            meta = root / "novels/Book/工程元数据"; meta.mkdir(parents=True)
            (meta / "AUTOMATION_MANIFEST.json").write_text(json.dumps({**active(), "project_path": "novels/Book"}))
            (meta / "PROJECT_STATE.json").write_text(json.dumps({"project_id": "book-1", "production_branch": "novel/Book", "branch": "novel/Book"}))
            self._git(root, "add", "."); self._git(root, "commit", "-m", "production")
            branch = self._git(root, "rev-parse", "HEAD"); self._git(root, "update-ref", "refs/remotes/origin/novel/Book", branch)
            backend = SubprocessGitBackend(source_repo=root, runner_root=root / "runner")
            with self.assertRaisesRegex(GitBackendError, "REGISTRY_PRODUCTION_IDENTITY_DRIFT:book-1:novel/Book"):
                backend.list_candidate_branches()
            self._git(root, "checkout", "main")
            fixed = active()
            (root / "workflow/PROJECT_REGISTRY.json").write_text(json.dumps({"projects": [fixed]}))
            self._git(root, "add", "."); self._git(root, "commit", "-m", "register production")
            fixed_main = self._git(root, "rev-parse", "HEAD")
            self._git(root, "update-ref", "refs/remotes/origin/main", fixed_main)
            self.assertEqual(backend.list_candidate_branches(), ["novel/Book"])


if __name__ == "__main__":
    unittest.main()
