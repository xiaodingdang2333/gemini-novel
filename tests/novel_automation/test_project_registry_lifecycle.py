from __future__ import annotations

import json
import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.project_identity import ProjectIdentityError
from scripts.novel_automation.project_registry_lifecycle import (
    lifecycle_receipt_ref, lifecycle_transaction_id, validate_refs, validate_registry_transition,
)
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
    def test_planning_admission_requires_authority_and_preserves_scope(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            authority = root / 'migration/OWNER_OPERATOR_DELEGATION.json'
            authority.parent.mkdir(); authority.write_text('{}')
            for before_status in ['PROVISIONAL_RESEARCH', 'ACTIVE_PLANNING']:
                old = provisional(); old['project_status'] = before_status
                new = dict(old); new['project_status'] = 'ACTIVE_PLANNING'
                kind = 'ADMIT_PLANNING' if before_status != 'ACTIVE_PLANNING' else 'REPAIR_PLANNING_ADMISSION'
                self._receipt(root, new, kind, before_status, 'ACTIVE_PLANNING')
                receipt_path = root / new['lifecycle_transition_receipt_ref']
                receipt = json.loads(receipt_path.read_text())
                receipt.update(actor='CODEX_OWNER_DELEGATE', explicit=True,
                               delegation_authority_sha256=hashlib.sha256(authority.read_bytes()).hexdigest())
                receipt_path.write_text(json.dumps(receipt))
                validate_registry_transition(base={'projects':[old]}, candidate={'projects':[new]},
                                             candidate_root=root, expected_base_main_sha='base')
                new['title'] = 'Unauthorized rename'
                with self.assertRaisesRegex(ProjectIdentityError, 'PLANNING_ADMISSION_SCOPE_INVALID'):
                    validate_registry_transition(base={'projects':[old]}, candidate={'projects':[new]}, candidate_root=root)
                new['title'] = old['title']
                receipt['explicit'] = False; receipt_path.write_text(json.dumps(receipt))
                with self.assertRaisesRegex(ProjectIdentityError, 'PLANNING_ADMISSION_AUTHORITY_INVALID'):
                    validate_registry_transition(base={'projects':[old]}, candidate={'projects':[new]}, candidate_root=root)

    def _receipt(self, root: Path, row: dict, transition: str, before: str, after: str) -> None:
        receipt = {"schema_version": "1.0", "transition_type": transition,
            "project_id": "book-1", "from_status": before, "to_status": after,
            "expected_main_sha": "base", "reason": "owner approved", "result": "COMMITTED",
            "production_branch": "novel/Book"}
        receipt["transaction_id"] = lifecycle_transaction_id(receipt)
        ref = lifecycle_receipt_ref(receipt); row["lifecycle_transition_receipt_ref"] = ref
        path = root / ref
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(receipt), encoding="utf-8")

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
            root = Path(td); self._git_init(root, provisional())
            self._commit_registry(root, active(), "activate main")
            main = self._git(root, "rev-parse", "HEAD")
            self._git(root, "update-ref", "refs/remotes/origin/main", main)
            self._git(root, "checkout", "novel/Book")
            self._git(root, "merge", "--no-ff", "--no-edit", main)
            validate_refs(root, "HEAD^1", "HEAD", "novel/Book")

    def test_novel_local_lifecycle_mutations_are_blocked(self) -> None:
        mutations = [
            {"project_status": "ACTIVE_PRODUCTION", "title_status": "CONFIRMED", "branch_role": "PRODUCTION", "production_branch": "novel/Book"},
            {"project_status": "PROVISIONAL_RESEARCH", "title_status": "PROVISIONAL_NOT_PUBLICATION_TITLE", "branch_role": "PROVISIONAL_NON_PRODUCTION", "production_branch": None},
            {"production_branch": "novel/Other"},
        ]
        for index, mutation in enumerate(mutations):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as td:
                root = Path(td); starting = active() if index else provisional(); self._git_init(root, starting)
                main = self._git(root, "rev-parse", "HEAD"); self._git(root, "update-ref", "refs/remotes/origin/main", main)
                self._git(root, "checkout", "novel/Book")
                changed = dict(starting); changed.update(mutation); self._commit_registry(root, changed, "local mutation")
                with self.assertRaisesRegex(ProjectIdentityError, "PROJECT_REGISTRY_MAIN_OWNERSHIP_VIOLATION"):
                    validate_refs(root, "HEAD^", "HEAD", "novel/Book")

    def test_main_sync_with_unrelated_workflow_change_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); self._git_init(root, provisional())
            self._commit_registry(root, active(), "activate main")
            (root / "workflow/OTHER.txt").write_text("main change\n")
            self._git(root, "add", "."); self._git(root, "commit", "-m", "other workflow")
            main = self._git(root, "rev-parse", "HEAD"); self._git(root, "update-ref", "refs/remotes/origin/main", main)
            self._git(root, "checkout", "novel/Book"); self._git(root, "merge", "--no-ff", "--no-edit", main)
            validate_refs(root, "HEAD^1", "HEAD", "novel/Book")

    def test_existing_receipt_is_immutable(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); row = active(); self._git_init(root, row)
            receipt = {"schema_version": "1.0", "transition_type": "ACTIVATE", "project_id": "book-1",
                "from_status": "PROVISIONAL_RESEARCH", "to_status": "ACTIVE_PRODUCTION",
                "expected_main_sha": "historical", "reason": "owner", "result": "COMMITTED",
                "production_branch": "novel/Book"}
            receipt["transaction_id"] = lifecycle_transaction_id(receipt); ref = lifecycle_receipt_ref(receipt)
            path = root / ref; path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(receipt))
            self._git(root, "add", "."); self._git(root, "commit", "-m", "historical receipt")
            path.write_text(json.dumps({**receipt, "reason": "rewritten"}))
            self._git(root, "add", "."); self._git(root, "commit", "-m", "rewrite receipt")
            with self.assertRaisesRegex(ProjectIdentityError, "IMMUTABLE_LIFECYCLE_RECEIPT_MUTATION"):
                validate_refs(root, "HEAD^", "HEAD", "main")

    def test_existing_receipt_cannot_be_deleted(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); row = active(); self._git_init(root, row)
            receipt = {"schema_version": "1.0", "transition_type": "ACTIVATE", "project_id": "book-1",
                "from_status": "PROVISIONAL_RESEARCH", "to_status": "ACTIVE_PRODUCTION",
                "expected_main_sha": "historical", "reason": "owner", "result": "COMMITTED",
                "production_branch": "novel/Book"}
            receipt["transaction_id"] = lifecycle_transaction_id(receipt); ref = lifecycle_receipt_ref(receipt)
            path = root / ref; path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(receipt))
            self._git(root, "add", "."); self._git(root, "commit", "-m", "historical receipt")
            path.unlink(); self._git(root, "add", "-u"); self._git(root, "commit", "-m", "delete receipt")
            with self.assertRaisesRegex(ProjectIdentityError, "IMMUTABLE_LIFECYCLE_RECEIPT_MUTATION"):
                validate_refs(root, "HEAD^", "HEAD", "main")

    def test_novel_cannot_precreate_blob_that_later_matches_main(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); self._git_init(root, provisional())
            base = self._git(root, "rev-parse", "HEAD")
            self._git(root, "checkout", "novel/Book")
            self._commit_registry(root, active(), "novel fabricates future state")
            novel = self._git(root, "rev-parse", "HEAD")
            self._git(root, "checkout", "main")
            self._commit_registry(root, active(), "main independently reaches same state")
            self._git(root, "update-ref", "refs/remotes/origin/main", self._git(root, "rev-parse", "HEAD"))
            self._git(root, "checkout", "novel/Book")
            with self.assertRaisesRegex(ProjectIdentityError, "PROJECT_REGISTRY_MAIN_OWNERSHIP_VIOLATION"):
                validate_refs(root, base, novel, "novel/Book")

    def _git(self, root: Path, *args: str) -> str:
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

    def _git_init(self, root: Path, row: dict) -> None:
        self._git(root, "init", "-b", "main"); self._git(root, "config", "user.email", "test@example.com"); self._git(root, "config", "user.name", "test")
        (root / "workflow").mkdir(); (root / "workflow/PROJECT_REGISTRY.json").write_text(json.dumps({"projects": [row]}))
        self._git(root, "add", "."); self._git(root, "commit", "-m", "base"); self._git(root, "branch", "novel/Book")

    def _commit_registry(self, root: Path, row: dict, message: str) -> None:
        (root / "workflow/PROJECT_REGISTRY.json").write_text(json.dumps({"projects": [row]}))
        self._git(root, "add", "."); self._git(root, "commit", "-m", message)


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

            archived = active(); archived.update({"project_status": "INACTIVE_ARCHIVED_IN_MAIN",
                "production_branch": None, "branch_role": "ARCHIVED_NON_PRODUCTION"})
            (root / "workflow/PROJECT_REGISTRY.json").write_text(json.dumps({"projects": [archived]}))
            self._git(root, "add", "."); self._git(root, "commit", "-m", "invalid archive")
            invalid_archive = self._git(root, "rev-parse", "HEAD"); self._git(root, "update-ref", "refs/remotes/origin/main", invalid_archive)
            with self.assertRaisesRegex(GitBackendError, "REGISTRY_PRODUCTION_IDENTITY_DRIFT"):
                backend.list_candidate_branches()

            self._git(root, "checkout", "-B", "valid-archive", fixed_main)
            receipt = {"schema_version": "1.0", "transition_type": "ARCHIVE", "project_id": "book-1",
                "from_status": "ACTIVE_PRODUCTION", "to_status": "INACTIVE_ARCHIVED_IN_MAIN",
                "expected_main_sha": fixed_main, "reason": "owner archive", "result": "COMMITTED",
                "production_branch": "novel/Book"}
            receipt["transaction_id"] = lifecycle_transaction_id(receipt)
            ref = lifecycle_receipt_ref(receipt); archived["lifecycle_transition_receipt_ref"] = ref
            receipt_path = root / ref; receipt_path.parent.mkdir(parents=True, exist_ok=True); receipt_path.write_text(json.dumps(receipt))
            (root / "workflow/PROJECT_REGISTRY.json").write_text(json.dumps({"projects": [archived]}))
            self._git(root, "add", "."); self._git(root, "commit", "-m", "valid archive")
            valid_archive = self._git(root, "rev-parse", "HEAD"); self._git(root, "update-ref", "refs/remotes/origin/main", valid_archive)
            self.assertEqual(backend.list_candidate_branches(), [])


class ProvisionalMetadataRepairTests(unittest.TestCase):
    def fixture(self, root):
        old = provisional(); old.pop("branch_role")
        base = {"projects": [old]}
        ref = "workflow/project_lifecycle_receipts/repair.json"
        new = {**old, "branch_role": "PROVISIONAL_NON_PRODUCTION",
               "registry_metadata_repair_receipt_ref": ref}
        authority = {"status": "OWNER_EXPLICITLY_AUTHORIZED", "quality_gates_still_mandatory": True}
        auth_path = root / "migration/OWNER_OPERATOR_DELEGATION.json"
        auth_path.parent.mkdir(parents=True); auth_path.write_text(json.dumps(authority))
        receipt = {"schema_version": "1.0", "transition_type": "PROVISIONAL_METADATA_REPAIR",
                   "project_id": "book-1", "expected_main_sha": "base",
                   "base_registry_canonical_sha256": hashlib.sha256(json.dumps(base, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
                   "from_status": "PROVISIONAL_RESEARCH", "to_status": "PROVISIONAL_RESEARCH",
                   "field": "branch_role", "old_value": None, "new_value": "PROVISIONAL_NON_PRODUCTION",
                   "actor": "CODEX_OWNER_DELEGATE", "explicit": True, "result": "COMMITTED",
                   "delegation_authority_sha256": hashlib.sha256(auth_path.read_bytes()).hexdigest(),
                   "reason": "Correct missing non-production metadata only"}
        path = root / ref; path.parent.mkdir(parents=True); path.write_text(json.dumps(receipt))
        return base, {"projects": [new]}, path, receipt

    def test_exact_authorized_repair_preserves_original_base(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); base, candidate, _, _ = self.fixture(root)
            result = validate_registry_transition(base=base, candidate=candidate, candidate_root=root, expected_base_main_sha="base")
            self.assertEqual(result[0].transition_type, "PROVISIONAL_METADATA_REPAIR")
            self.assertNotIn("branch_role", base["projects"][0])

    def test_repair_cannot_change_project_identity(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); base, candidate, _, _ = self.fixture(root)
            candidate["projects"][0]["project_path"] = "novels/Other"
            with self.assertRaisesRegex(ProjectIdentityError, "REPAIR_SCOPE_INVALID"):
                validate_registry_transition(base=base, candidate=candidate, candidate_root=root, expected_base_main_sha="base")

    def test_missing_or_stale_receipt_cannot_repair(self):
        for mutation in ("missing", "base", "authority", "approval"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as td:
                root = Path(td); base, candidate, path, receipt = self.fixture(root)
                if mutation == "missing": path.unlink()
                else:
                    key = {"base": "base_registry_canonical_sha256", "authority": "delegation_authority_sha256", "approval": "explicit"}[mutation]
                    receipt[key] = False if mutation == "approval" else "stale"
                    path.write_text(json.dumps(receipt))
                with self.assertRaises(ProjectIdentityError):
                    validate_registry_transition(base=base, candidate=candidate, candidate_root=root, expected_base_main_sha="base")

    def test_other_invalid_base_is_not_normalized(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); base, candidate, _, _ = self.fixture(root)
            base["projects"][0]["production_branch"] = "novel/Book"
            with self.assertRaisesRegex(ProjectIdentityError, "NON_PRODUCTION_PROJECT_MUST_NOT_HAVE"):
                validate_registry_transition(base=base, candidate=candidate, candidate_root=root, expected_base_main_sha="base")


if __name__ == "__main__":
    unittest.main()
