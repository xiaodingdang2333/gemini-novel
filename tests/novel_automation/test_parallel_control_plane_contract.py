from __future__ import annotations

import json
import os
import py_compile
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ParallelControlPlaneContractTests(unittest.TestCase):
    def test_native_bundle_blocks_legacy_supervisor_despite_inherited_source(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            state = Path(td) / "legacy-state"
            result = subprocess.run(
                [sys.executable, str(ROOT / "server-integration/runtime/novel-parallel-supervisor.py")],
                env={**os.environ, "NOVEL_SOURCE_REPO": str(Path(td) / "missing-old-source"),
                     "NOVEL_PARALLEL_STATE_ROOT": str(state)},
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["code"], "LEGACY_CODEX_SUPERVISOR_DISABLED_USE_NATIVE_AGY_BATCH")
            self.assertFalse(state.exists())

    def test_managed_runtime_exists_and_python_compiles(self) -> None:
        supervisor = ROOT / "server-integration/runtime/novel-parallel-supervisor.py"
        verifier = ROOT / "server-integration/runtime/verify_parallel_control_plane.py"
        self.assertTrue(supervisor.is_file())
        self.assertTrue(verifier.is_file())
        with tempfile.TemporaryDirectory() as td:
            py_compile.compile(str(supervisor), cfile=str(Path(td) / "supervisor.pyc"), doraise=True)
            py_compile.compile(str(verifier), cfile=str(Path(td) / "verifier.pyc"), doraise=True)

    def test_supervisor_runtime_paths_are_portable_and_overridable(self) -> None:
        text = (ROOT / "server-integration/runtime/novel-parallel-supervisor.py").read_text(encoding="utf-8")
        self.assertIn("NOVEL_SOURCE_REPO", text)
        self.assertIn("NOVEL_PARALLEL_STATE_ROOT", text)
        self.assertIn("Path.home()", text)
        self.assertNotIn("STATE_ROOT = Path('/home/admin/.local/state/novel-production-parallel')", text)

    def test_supervisor_parse_stdout_accepts_multiple_json_documents(self) -> None:
        import importlib.util
        path = ROOT / "server-integration/runtime/novel-parallel-supervisor.py"
        spec = importlib.util.spec_from_file_location("novel_parallel_supervisor_test", path)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        assert spec is not None and spec.loader is not None
        spec.loader.exec_module(module)
        stdout = (
            '{"result":"PASS","validator":"one"}\n'
            '{"result":"PASS","validator":"two"}\n'
            '{"mode":"FULL","results":[{"status":"PASS","blocking_reasons":[],"output_commit":"abc"}]}\n'
        )
        parsed = module.parse_stdout(stdout)
        self.assertEqual(parsed["status"], "PASS")
        self.assertEqual(parsed["output_commit"], "abc")
        self.assertEqual(parsed["blocking_reasons"], [])

    def test_supervisor_parse_stdout_accepts_noise_before_final_json(self) -> None:
        import importlib.util
        path = ROOT / "server-integration/runtime/novel-parallel-supervisor.py"
        spec = importlib.util.spec_from_file_location("novel_parallel_supervisor_noise_test", path)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        assert spec is not None and spec.loader is not None
        spec.loader.exec_module(module)
        stdout = (
            '{"result":"PASS","validator":"one"}\n'
            'validator diagnostics: non-json text\n'
            '{"result":"PASS","validator":"two"}\n'
            'more diagnostics between documents\n'
            '{"mode":"FULL","results":[{"status":"PASS","blocking_reasons":[],"output_commit":"final"}]}\n'
        )
        parsed = module.parse_stdout(stdout)
        self.assertEqual(parsed["status"], "PASS")
        self.assertEqual(parsed["output_commit"], "final")
        self.assertEqual(parsed["blocking_reasons"], [])

    def test_policy_marks_parallel_git_polling_as_historical_for_4_2(self) -> None:
        policy = json.loads((ROOT / "server-integration/PARALLEL_CONTROL_PLANE_POLICY.json").read_text(encoding="utf-8"))
        self.assertEqual(policy["workflow_version"], "4.2.0")
        self.assertEqual(policy["status"], "HISTORICAL_DEPRECATED_FOR_4_2_0")
        self.assertEqual(policy["scheduler"]["authoritative_timer"], "NONE_DISABLED")
        self.assertFalse(policy["active_for_new_production"])
        self.assertEqual(policy["replacement_runtime"], "scripts/novel_automation/server_batch_intake.py")

    def test_historical_installer_only_deactivates_old_timers(self) -> None:
        installer = (ROOT / "server-integration/install_parallel_control_plane.sh").read_text(encoding="utf-8")
        self.assertIn("disable --now novel-production-dispatcher.timer", installer)
        self.assertIn("disable --now novel-production-dispatcher-autowatch.timer", installer)
        self.assertIn("disable --now chatgpt-novel-main-sync.timer", installer)
        self.assertNotIn("enable --now novel-production-dispatcher-autowatch.timer", installer)
        self.assertIn("CURRENT_ENTRYPOINT=scripts/novel_automation/server_batch_intake.py", installer)

    def test_project_pause_control_filters_before_workspace_creation(self) -> None:
        import importlib.util
        from unittest.mock import patch
        path = ROOT / "server-integration/runtime/novel-parallel-supervisor.py"
        spec = importlib.util.spec_from_file_location("novel_parallel_supervisor_pause_test", path)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        assert spec is not None and spec.loader is not None
        spec.loader.exec_module(module)

        registry = {
            "projects": [
                {
                    "project_id": "BOOK-PAUSED",
                    "project_status": "ACTIVE_PRODUCTION",
                    "production_branch": "novel/暂停书",
                    "project_path": "novels/暂停书",
                },
                {
                    "project_id": "BOOK-RUNNING",
                    "project_status": "ACTIVE_PRODUCTION",
                    "production_branch": "novel/运行书",
                    "project_path": "novels/运行书",
                },
            ]
        }
        control = {
            "schema_version": "1.0",
            "policy_id": "PROJECT_AUTOMATION_PAUSE_V1",
            "paused_projects": [{
                "project_id": "BOOK-PAUSED",
                "production_branch": "novel/暂停书",
                "reason": "pause test",
                "paused_at": "2026-09-14T12:00:00+00:00",
            }],
        }

        def fake_git(*args, cwd=module.REPO):
            import subprocess
            if args[:2] == ("show", "origin/main:workflow/PROJECT_REGISTRY.json"):
                return subprocess.CompletedProcess(args, 0, json.dumps(registry, ensure_ascii=False), "")
            if args[:2] == ("show", "origin/main:workflow/PROJECT_AUTOMATION_CONTROL.json"):
                return subprocess.CompletedProcess(args, 0, json.dumps(control, ensure_ascii=False), "")
            raise AssertionError(args)

        with patch.object(module, "git", side_effect=fake_git):
            projects, paused = module.active_projects()
        self.assertEqual(projects, {"novel/运行书": "novels/运行书"})
        self.assertIn("BOOK-PAUSED", paused)
        self.assertNotIn("novel/暂停书", projects)

    def test_multi_project_resource_guards_are_pinned(self) -> None:
        service = (ROOT / "server-integration/systemd/novel-production-parallel-supervisor.service").read_text(encoding="utf-8")
        for required in (
            "Environment=NOVEL_MAX_PARALLEL_PROJECTS=2",
            "Environment=NOVEL_MAX_WORKTREES_PER_PROJECT=1",
            "Environment=NOVEL_MIN_FREE_GIB_FOR_WORKTREE=5",
            "Environment=NOVEL_MAX_RUNNER_MIB=1024",
        ):
            self.assertIn(required, service)
        policy = json.loads((ROOT / "server-integration/PARALLEL_CONTROL_PLANE_POLICY.json").read_text(encoding="utf-8"))
        self.assertEqual(policy["scheduler"]["promotion_concurrency"], 1)
        self.assertEqual(policy["scheduler"]["per_project_concurrency"], 1)
        self.assertEqual(policy["resource_guards"]["max_worktrees_per_project"], 1)
        self.assertEqual(policy["resource_guards"]["max_runner_mib_per_project"], 1024)

    def test_services_verify_runtime_before_execution(self) -> None:
        for name in ("novel-production-dispatcher-autowatch.service", "novel-production-parallel-supervisor.service"):
            text = (ROOT / "server-integration/systemd" / name).read_text(encoding="utf-8")
            self.assertIn("verify_parallel_control_plane.py", text)
        supervisor = (ROOT / "server-integration/systemd/novel-production-parallel-supervisor.service").read_text(encoding="utf-8")
        self.assertNotIn("[Install]", supervisor)

    def test_supervisor_reconciles_protocol_failure_only_from_exact_remote_pass(self) -> None:
        text = (ROOT / "server-integration/runtime/novel-parallel-supervisor.py").read_text(encoding="utf-8")
        for required in ("DISPATCHER_OUTPUT_INVALID_JSON", "reconcile_full_protocol_error", "expected_source_commit", "status.get('status') != 'PASS'", "remote_source != expected_source_commit", "after <= before", "fcntl.flock(promotion_fd.fileno(), fcntl.LOCK_EX)", "run_entry(branch, 'FULL')", "validation_result.get('output_commit')"):
            self.assertIn(required, text)

    def test_autowatch_ignores_automation_commits_and_runs_managed_verifier(self) -> None:
        text = (ROOT / "server-integration/runtime/novel-dispatcher-autowatch").read_text(encoding="utf-8")
        self.assertIn('case "$subject" in automation\\(*)', text)
        self.assertIn("verify_parallel_control_plane.py", text)
        self.assertIn('systemctl start "${SUPERVISOR}"', text)


if __name__ == "__main__":
    unittest.main()
