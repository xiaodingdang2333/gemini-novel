import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.project_state_publication_migration import (
    PublicationStateMigrationError, migrate,
)


class ProjectStatePublicationMigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        subprocess.run(["git", "init", "-b", "novel/Book"], cwd=self.root, check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.root, check=True)
        project = self.root / "novels/Book"
        (project / "工程元数据").mkdir(parents=True)
        self.state_path = project / "工程元数据/PROJECT_STATE.json"
        self.state_path.write_text(json.dumps({"project_id": "book", "phase": "P7_CHAPTER_PRODUCTION"}) + "\n")
        registry = {"projects": [{"project_id": "book", "project_status": "ACTIVE_PRODUCTION", "project_path": "novels/Book", "production_branch": "novel/Book", "project_state_ref": "novels/Book/工程元数据/PROJECT_STATE.json"}]}
        (self.root / "workflow").mkdir()
        (self.root / "workflow/PROJECT_REGISTRY.json").write_text(json.dumps(registry))
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-m", "base"], cwd=self.root, check=True, stdout=subprocess.DEVNULL)
        self.head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.root, text=True).strip()
        subprocess.run(["git", "update-ref", "refs/remotes/origin/novel/Book", self.head], cwd=self.root, check=True)
        self.before = hashlib.sha256(self.state_path.read_bytes()).hexdigest()

    def tearDown(self):
        self.temp.cleanup()

    def run_migration(self, **overrides):
        args = dict(root=self.root, project_id="book", expected_branch_sha=self.head,
                    expected_state_sha256=self.before, reason="Legacy P1 materialization omitted canonical safe defaults",
                    receipt_id="TEST_R1")
        args.update(overrides)
        return migrate(**args)

    def test_explicit_single_project_migration_writes_bound_immutable_receipt(self):
        result = self.run_migration()
        state = json.loads(self.state_path.read_text())
        receipt = json.loads((self.root / result["receipt_ref"]).read_text())
        self.assertEqual(state["publication_upload_status"], "MANUAL_UPLOAD_ONLY")
        self.assertIs(state["auto_upload_to_drafts"], False)
        self.assertEqual(receipt["state_before_sha256"], self.before)
        self.assertEqual(receipt["state_after_sha256"], hashlib.sha256(self.state_path.read_bytes()).hexdigest())
        self.assertEqual(len(receipt["state_after_projection_sha256"]), 64)
        self.assertEqual(receipt["expected_branch_sha"], self.head)
        self.assertFalse(receipt["story_or_review_artifacts_modified"])

        state["formal_until"] = 10
        self.state_path.write_text(json.dumps(state) + "\n")
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-m", "advance"], cwd=self.root, check=True, stdout=subprocess.DEVNULL)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.root, text=True).strip()
        subprocess.run(["git", "update-ref", "refs/remotes/origin/novel/Book", head], cwd=self.root, check=True)
        current_sha = hashlib.sha256(self.state_path.read_bytes()).hexdigest()
        result = self.run_migration(expected_branch_sha=head, expected_state_sha256=current_sha)
        self.assertEqual(result["mode"], "ALREADY_APPLIED")

    def test_rejects_branch_and_state_races(self):
        with self.assertRaisesRegex(PublicationStateMigrationError, "BRANCH_ADVANCED"):
            self.run_migration(expected_branch_sha="0" * 40)
        with self.assertRaisesRegex(PublicationStateMigrationError, "PROJECT_STATE_CHANGED"):
            self.run_migration(expected_state_sha256="0" * 64)

    def test_rejects_partial_existing_business_choice(self):
        state = json.loads(self.state_path.read_text())
        state["auto_upload_to_drafts"] = False
        self.state_path.write_text(json.dumps(state) + "\n")
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-m", "partial"], cwd=self.root, check=True, stdout=subprocess.DEVNULL)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=self.root, text=True).strip()
        subprocess.run(["git", "update-ref", "refs/remotes/origin/novel/Book", head], cwd=self.root, check=True)
        before = hashlib.sha256(self.state_path.read_bytes()).hexdigest()
        with self.assertRaisesRegex(PublicationStateMigrationError, "NOT_BOTH_MISSING"):
            self.run_migration(expected_branch_sha=head, expected_state_sha256=before)

    def test_write_failure_restores_state_and_does_not_leave_receipt(self):
        from scripts.novel_automation import project_state_publication_migration as module
        real_replace = module._replace
        calls = 0
        def fail_receipt(path, data):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("simulated")
            return real_replace(path, data)
        with patch.object(module, "_replace", side_effect=fail_receipt):
            with self.assertRaises(OSError):
                self.run_migration()
        self.assertEqual(hashlib.sha256(self.state_path.read_bytes()).hexdigest(), self.before)
        self.assertFalse((self.root / "novels/Book/audits/PROJECT_STATE_PUBLICATION_DEFAULT_MIGRATION_TEST_R1.json").exists())

    def test_retry_recovers_from_receipt_written_before_state(self):
        from scripts.novel_automation import project_state_publication_migration as module
        real_replace = module._replace
        calls = 0
        def interrupt_after_receipt(path, data):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise KeyboardInterrupt("simulated hard interruption")
            return real_replace(path, data)
        with patch.object(module, "_replace", side_effect=interrupt_after_receipt):
            with self.assertRaises(KeyboardInterrupt):
                self.run_migration()
        self.assertEqual(hashlib.sha256(self.state_path.read_bytes()).hexdigest(), self.before)
        result = self.run_migration()
        self.assertEqual(result["mode"], "RECOVERED")
        state = json.loads(self.state_path.read_text())
        self.assertEqual(state["publication_upload_status"], "MANUAL_UPLOAD_ONLY")
        self.assertIs(state["auto_upload_to_drafts"], False)


if __name__ == "__main__":
    unittest.main()
