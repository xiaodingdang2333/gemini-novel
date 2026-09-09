from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = "scripts/novel_quality_runtime/validate_workflow_structure.py"
REBUILDER = "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"
PROJECT_A = "QIDIAN-FEMALE-IDENTITY-FORENSICS-20260812-R1"
PROJECT_B = "QIDIAN-FEMALE-UNCHOSEN-BEASTS-20260812-R1"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def blob_sha(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


class CurrentRouteRulesetBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temp = tempfile.TemporaryDirectory()
        cls.repo = Path(cls.temp.name) / "repo"
        shutil.copytree(
            ROOT,
            cls.repo,
            copy_function=shutil.copy2,
            ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"),
        )
        cls.current_bytes = (cls.repo / "CURRENT.json").read_bytes()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temp.cleanup()

    def setUp(self) -> None:
        (self.repo / "CURRENT.json").write_bytes(self.current_bytes)
        # These fixtures model the two web-owned books, regardless of which
        # executor owns the real workspace's currently selected book.
        current = load(self.repo / "CURRENT.json")
        current["current_task"].update(execution_origin="web_chatgpt", execution_owner="web_chatgpt")
        dump(self.repo / "CURRENT.json", current)

    def validate(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["python3", VALIDATOR, "."], cwd=self.repo, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )

    def mutate(self, dotted: str, value: object) -> None:
        current = load(self.repo / "CURRENT.json")
        target = current
        keys = dotted.split(".")
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
        dump(self.repo / "CURRENT.json", current)

    def route_b(self) -> None:
        current = load(self.repo / "CURRENT.json")
        registry = load(self.repo / "workflow/PROJECT_REGISTRY.json")
        row = next(row for row in registry["projects"] if row["project_id"] == PROJECT_B)
        current["system"].update({
            "active_project_id": PROJECT_B,
            "active_project_path": row["project_path"],
            "project_state_ref": row["project_state_ref"],
        })
        current["current_task"].update({
            "selected_title": row["title"],
            "project_id": PROJECT_B,
            "project_path": row["project_path"],
            "project_state_ref": row["project_state_ref"],
        })
        current["updated_at"] = "2026-08-31T00:00:00+08:00"
        dump(self.repo / "CURRENT.json", current)

    def route_a(self) -> None:
        current = load(self.repo / "CURRENT.json")
        registry = load(self.repo / "workflow/PROJECT_REGISTRY.json")
        row = next(row for row in registry["projects"] if row["project_id"] == PROJECT_A)
        current["system"].update({
            "active_project_id": PROJECT_A,
            "active_project_path": row["project_path"],
            "project_state_ref": row["project_state_ref"],
        })
        current["current_task"].update({
            "selected_title": row["title"],
            "project_id": PROJECT_A,
            "project_path": row["project_path"],
            "project_state_ref": row["project_state_ref"],
        })
        current["updated_at"] = "2026-08-31T00:00:00+08:00"
        dump(self.repo / "CURRENT.json", current)

    def assert_blocked(self, code: str) -> None:
        result = self.validate()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(code, result.stdout)

    def test_main_route_a_and_production_route_b_share_ruleset(self) -> None:
        self.route_a()
        self.assertEqual(self.validate().returncode, 0)
        self.route_b()
        result = self.validate()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("RULESET_BLOB_BINDING_STALE", result.stdout)

    def test_workflow_version_tamper_blocks(self) -> None:
        self.mutate("system.workflow_version", "3.1.3")
        self.assert_blocked("CURRENT_CANONICAL_FIELDS_MISMATCH")

    def test_entry_and_manifest_route_tampers_block(self) -> None:
        for field in ("workflow_path", "human_entry", "machine_entry", "effective_ruleset_manifest"):
            with self.subTest(field=field):
                self.setUp()
                self.mutate(f"system.{field}", "tampered")
                self.assert_blocked("CURRENT_CANONICAL_FIELDS_MISMATCH")

    def test_current_task_project_must_match_system(self) -> None:
        active_project = load(self.repo / "CURRENT.json")["system"]["active_project_id"]
        mismatched_project = PROJECT_B if active_project != PROJECT_B else PROJECT_A
        self.mutate("current_task.project_id", mismatched_project)
        self.assert_blocked("CURRENT_TASK_ACTIVE_PROJECT_MISMATCH")

    def test_active_path_and_state_ref_must_match_registry(self) -> None:
        for field in ("active_project_path", "project_state_ref"):
            with self.subTest(field=field):
                self.setUp()
                self.mutate(f"system.{field}", "novels/wrong")
                task_field = "project_path" if field == "active_project_path" else "project_state_ref"
                self.mutate(f"current_task.{task_field}", "novels/wrong")
                expected = "ACTIVE_PROJECT_PATH_MISMATCH" if field == "active_project_path" else "ACTIVE_PROJECT_STATE_REF_MISMATCH"
                self.assert_blocked(expected)

    def test_current_task_path_and_state_ref_must_match_system(self) -> None:
        for field in ("project_path", "project_state_ref"):
            with self.subTest(field=field):
                self.setUp()
                self.mutate(f"current_task.{field}", "novels/wrong")
                expected = "CURRENT_TASK_ACTIVE_PATH_MISMATCH" if field == "project_path" else "CURRENT_TASK_ACTIVE_STATE_REF_MISMATCH"
                self.assert_blocked(expected)

    def test_execution_and_security_policy_tampers_block(self) -> None:
        fields = (
            "execution_policy.cross_executor_takeover",
            "execution_policy.server_listener_scope",
            "quality_extension.isolated_review_boundaries",
            "project_requirements.non_degradable_baselines",
            "reliability_hardening.promotion_remote_atomicity",
            "incident_process_rule.canonical_workflow_mutation_before_user_approval",
        )
        for field in fields:
            with self.subTest(field=field):
                self.setUp()
                self.mutate(field, "tampered")
                self.assert_blocked("CURRENT_CANONICAL_FIELDS_MISMATCH")

    def test_rebuild_excludes_current_without_false_positive(self) -> None:
        result = subprocess.run(["python3", REBUILDER, "--root", "."], cwd=self.repo, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode, 0, result.stdout)
        ruleset = load(self.repo / "workflow/current/EFFECTIVE_RULESET.json")
        refs = {row["path"] for row in ruleset["required_rule_files"]}
        self.assertNotIn("CURRENT.json", refs)
        self.assertIn("workflow/current/CURRENT_CANONICAL_POLICY.json", refs)
        self.route_b()
        validated = self.validate()
        self.assertEqual(validated.returncode, 0, validated.stdout)

    def test_exact_latest_main_a_to_unchosen_beasts_b_structure_pass(self) -> None:
        self.route_a()
        self.assertEqual(load(self.repo / "CURRENT.json")["system"]["active_project_id"], PROJECT_A)
        self.route_b()
        result = self.validate()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn(PROJECT_B, result.stdout)

    def test_project_registry_remains_in_pr210_ruleset_closure(self) -> None:
        ruleset = load(self.repo / "workflow/current/EFFECTIVE_RULESET.json")
        row = next(row for row in ruleset["required_rule_files"] if row["path"] == "workflow/PROJECT_REGISTRY.json")
        self.assertEqual(row["git_blob_sha"], blob_sha(self.repo / row["path"]))


if __name__ == "__main__":
    unittest.main()
