from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.server_preflight import DISPATCHER_UNIT_CONTRACT, validate_server_preflight


class ServerPreflightTests(unittest.TestCase):
    def _fixture(self, root: Path) -> dict[str, str]:
        repo = root / "repo"
        repo.mkdir()
        subprocess.check_call(["git", "init", "-q"], cwd=repo)
        subprocess.check_call(["git", "config", "user.email", "fixture@example.test"], cwd=repo)
        subprocess.check_call(["git", "config", "user.name", "Fixture"], cwd=repo)
        (repo / "README.md").write_text("fixture\n", encoding="utf-8")
        (repo / "workflow").mkdir()
        (repo / "workflow/PROJECT_REGISTRY.json").write_text(
            json.dumps({"projects": []}) + "\n", encoding="utf-8"
        )
        subprocess.check_call(["git", "add", "README.md", "workflow/PROJECT_REGISTRY.json"], cwd=repo)
        subprocess.check_call(["git", "commit", "-qm", "base"], cwd=repo)
        subprocess.check_call(["git", "branch", "-M", "main"], cwd=repo)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
        subprocess.check_call(["git", "update-ref", "refs/remotes/origin/main", head], cwd=repo)

        codex = root / "codex"
        codex.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        codex.chmod(0o755)
        review = root / "review.py"
        review.write_text("print('{}')\n", encoding="utf-8")
        calibration = root / "calibration.json"
        calibration.write_text(json.dumps({"result": "PASS"}), encoding="utf-8")
        return {
            "NOVEL_DISPATCHER_UNIT_CONTRACT": DISPATCHER_UNIT_CONTRACT,
            "NOVEL_SOURCE_REPO": str(repo),
            "NOVEL_ISOLATED_REVIEW_COMMAND": f"/usr/bin/python3 {review}",
            "NOVEL_CODEX_BIN": str(codex),
            "NOVEL_ISOLATED_REVIEW_CALIBRATION_RECEIPT": str(calibration),
            "NOVEL_ISOLATED_REVIEW_BREAKER_STATE": str(root / "isolated-review-breaker.json"),
            "NOVEL_ISOLATED_REVIEW_TIMEOUT_SECONDS": "900",
        }

    def test_clean_current_runtime_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = self._fixture(Path(tmp))
            self.assertEqual(validate_server_preflight(env), [])

    def test_stale_unit_contract_fails_explicitly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = self._fixture(Path(tmp))
            env["NOVEL_DISPATCHER_UNIT_CONTRACT"] = "3.1.0"
            self.assertIn(
                "SERVER_RUNTIME_OUTDATED:DISPATCHER_UNIT_CONTRACT",
                validate_server_preflight(env),
            )

    def test_missing_isolated_review_configuration_does_not_block_ordinary_preflight(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = self._fixture(Path(tmp))
            for key in (
                "NOVEL_ISOLATED_REVIEW_COMMAND",
                "NOVEL_CODEX_BIN",
                "NOVEL_ISOLATED_REVIEW_CALIBRATION_RECEIPT",
                "NOVEL_ISOLATED_REVIEW_BREAKER_STATE",
                "NOVEL_ISOLATED_REVIEW_TIMEOUT_SECONDS",
            ):
                env.pop(key, None)
            self.assertEqual(validate_server_preflight(env), [])

    def test_dirty_source_repo_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = self._fixture(Path(tmp))
            (Path(env["NOVEL_SOURCE_REPO"]) / "README.md").write_text("dirty\n", encoding="utf-8")
            self.assertIn("SERVER_SOURCE_REPO_DIRTY", validate_server_preflight(env))

    def test_registry_preflight_preserves_specific_drift_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = self._fixture(Path(tmp)); repo = Path(env["NOVEL_SOURCE_REPO"])
            registry = {"projects": [{"project_id": "book-1", "project_path": "novels/Book",
                "title": "Temp", "title_status": "PROVISIONAL_NOT_PUBLICATION_TITLE",
                "project_status": "PROVISIONAL_RESEARCH", "production_branch": None,
                "branch_role": "PROVISIONAL_NON_PRODUCTION"}]}
            (repo / "workflow/PROJECT_REGISTRY.json").write_text(json.dumps(registry))
            subprocess.check_call(["git", "add", "."], cwd=repo); subprocess.check_call(["git", "commit", "-qm", "registry"], cwd=repo)
            main = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            subprocess.check_call(["git", "update-ref", "refs/remotes/origin/main", main], cwd=repo)
            subprocess.check_call(["git", "checkout", "-qb", "novel/Book"], cwd=repo)
            meta = repo / "novels/Book/工程元数据"; meta.mkdir(parents=True)
            identity = {"project_id": "book-1", "project_path": "novels/Book", "project_status": "ACTIVE_PRODUCTION",
                "branch_role": "PRODUCTION", "production_branch": "novel/Book"}
            (meta / "AUTOMATION_MANIFEST.json").write_text(json.dumps(identity))
            (meta / "PROJECT_STATE.json").write_text(json.dumps({**identity, "branch": "novel/Book"}))
            subprocess.check_call(["git", "add", "."], cwd=repo); subprocess.check_call(["git", "commit", "-qm", "production"], cwd=repo)
            branch = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
            subprocess.check_call(["git", "update-ref", "refs/remotes/origin/novel/Book", branch], cwd=repo)
            subprocess.check_call(["git", "checkout", "-q", "main"], cwd=repo)
            reasons = validate_server_preflight(env)
            self.assertTrue(any("REGISTRY_CONTROL_PLANE_PREFLIGHT_FAILED:REGISTRY_PRODUCTION_IDENTITY_DRIFT:book-1:novel/Book" in reason for reason in reasons), reasons)


if __name__ == "__main__":
    unittest.main()
