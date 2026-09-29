from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.maintenance import codex_guarded_exec as guard


class CodexGuardedExecTests(unittest.TestCase):
    def _repo(self, root: Path) -> Path:
        repo = root / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.invalid"], check=True)
        (repo / "tracked.txt").write_text("one\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "tracked.txt"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
        return repo

    def _fake(self, root: Path, body: str) -> Path:
        path = root / "fake-codex"
        path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
        path.chmod(0o755)
        return path

    def test_checkpoint_preserves_dirty_and_untracked_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = self._repo(root)
            (repo / "tracked.txt").write_text("two\n", encoding="utf-8")
            (repo / "new.txt").write_text("new\n", encoding="utf-8")
            checkpoint = guard._checkpoint(repo, root / "state", label="demo", attempt=1)
            self.assertIn("tracked.txt", (checkpoint / "status.txt").read_text(encoding="utf-8"))
            self.assertIn("new.txt", (checkpoint / "status.txt").read_text(encoding="utf-8"))
            self.assertTrue((checkpoint / "tracked.patch").stat().st_size > 0)
            self.assertTrue((checkpoint / "untracked.tar.gz").stat().st_size > 0)

    def test_run_attempt_completes_when_fake_codex_exits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = self._repo(root)
            fake = self._fake(root, "echo '{\"type\":\"progress\"}'; sleep 0.1; exit 0")
            state_root = root / "state"
            checkpoint = guard._checkpoint(repo, state_root, label="pass", attempt=1)
            outcome, state = guard._run_attempt(
                codex_bin=fake,
                repo=repo,
                state_path=state_root / "status.json",
                state_root=state_root,
                label="pass",
                prompt="do nothing",
                attempt=1,
                checkpoint=checkpoint,
                inactivity_seconds=1,
                wall_seconds=4,
                heartbeat_seconds=1,
                poll_seconds=0.05,
                model=None,
            )
            self.assertEqual(outcome, "PASS")
            self.assertEqual(state["status"], "PASS")
            self.assertEqual(state["exit_code"], 0)

    def test_run_attempt_terminates_inactive_process_group(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = self._repo(root)
            fake = self._fake(root, "sleep 5")
            state_root = root / "state"
            checkpoint = guard._checkpoint(repo, state_root, label="stall", attempt=1)
            outcome, state = guard._run_attempt(
                codex_bin=fake,
                repo=repo,
                state_path=state_root / "status.json",
                state_root=state_root,
                label="stall",
                prompt="do nothing",
                attempt=1,
                checkpoint=checkpoint,
                inactivity_seconds=0.25,
                wall_seconds=3,
                heartbeat_seconds=1,
                poll_seconds=0.05,
                model=None,
            )
            self.assertEqual(outcome, "STALLED")
            self.assertEqual(state["status"], "STALLED")
            self.assertIn("NO_PROCESS_OR_OUTPUT_ACTIVITY", state["reason"])

    def test_canonical_policies_require_guarded_fresh_sessions(self) -> None:
        import json

        root = Path(__file__).resolve().parents[2]
        reliability = json.loads(
            (root / "workflow/current/RELIABILITY_HARDENING_POLICY.json").read_text(encoding="utf-8")
        )
        runtime = reliability["maintenance_codex_runtime"]
        self.assertEqual(runtime["session_mode"], "FRESH_CODEX_EXEC_NO_RESUME")
        self.assertEqual(runtime["inactivity_timeout_seconds"], 240)
        self.assertEqual(runtime["max_fresh_attempts_per_task"], 2)
        self.assertEqual(runtime["interactive_codex_resume_for_maintenance"], "FORBIDDEN")

        machine = json.loads(
            (root / "workflow/current/MACHINE_GATES.json").read_text(encoding="utf-8")
        )
        gate = machine["gates"]["MAINTENANCE_CODEX_SESSION_GUARD"]
        self.assertEqual(gate["entrypoint"], "scripts/maintenance/codex_guarded_exec.py")
        self.assertEqual(gate["second_stall_result"], "FAILED_STALLED")

    def test_retry_prompt_requires_reread_after_patch_mismatch(self) -> None:
        prompt = guard._guarded_prompt("change the workflow", retry=True)
        self.assertIn("re-read the exact current target region", prompt)
        self.assertIn("previous fresh attempt became inactive", prompt)
        self.assertIn("Do not resume or fork an older Codex session", prompt)


if __name__ == "__main__":
    unittest.main()
