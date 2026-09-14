from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.project_automation_control import (
    CONTROL_PATH, pause, resume, status, validate_control,
)
from scripts.novel_automation.project_identity import ProjectIdentityError


def git(repo: Path, *args: str) -> str:
    cp = subprocess.run(
        ["git", "-C", str(repo), *args], text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
    )
    return cp.stdout.strip()


class ProjectAutomationControlTests(unittest.TestCase):
    def registry(self) -> dict:
        return {
            "projects": [{
                "project_id": "BOOK-1",
                "title": "测试小说",
                "project_status": "ACTIVE_PRODUCTION",
                "production_branch": "novel/测试小说",
                "project_path": "novels/测试小说",
            }]
        }

    def test_validate_control_requires_active_registered_project(self) -> None:
        control = {
            "schema_version": "1.0",
            "policy_id": "PROJECT_AUTOMATION_PAUSE_V1",
            "paused_projects": [{
                "project_id": "BOOK-1",
                "production_branch": "novel/测试小说",
                "reason": "临时暂停",
                "paused_at": "2026-09-14T12:00:00+00:00",
            }],
        }
        validate_control(control, self.registry())
        bad = json.loads(json.dumps(control))
        bad["paused_projects"][0]["project_id"] = "MISSING"
        with self.assertRaisesRegex(ProjectIdentityError, "PROJECT_NOT_REGISTERED"):
            validate_control(bad, self.registry())

    def make_repo(self, root: Path) -> tuple[Path, Path]:
        bare = root / "origin.git"
        subprocess.run(["git", "init", "--bare", "-q", str(bare)], check=True)
        repo = root / "repo"
        repo.mkdir()
        git(repo, "init", "-q")
        git(repo, "config", "user.name", "test")
        git(repo, "config", "user.email", "test@example.invalid")
        git(repo, "checkout", "-qb", "main")
        (repo / "workflow").mkdir()
        (repo / "workflow/PROJECT_REGISTRY.json").write_text(
            json.dumps(self.registry(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (repo / CONTROL_PATH).write_text(json.dumps({
            "schema_version": "1.0",
            "policy_id": "PROJECT_AUTOMATION_PAUSE_V1",
            "paused_projects": [],
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-qm", "init")
        git(repo, "remote", "add", "origin", str(bare))
        git(repo, "push", "-qu", "origin", "main")
        # The production branch exists, but pause/resume must never mutate its binding.
        git(repo, "checkout", "-qb", "novel/测试小说")
        git(repo, "push", "-qu", "origin", "novel/测试小说")
        git(repo, "checkout", "-q", "main")
        return repo, bare

    def test_pause_resume_roundtrip_preserves_registry_and_branch(self) -> None:
        with tempfile.TemporaryDirectory(prefix="automation-control-") as td:
            repo, _ = self.make_repo(Path(td))
            original_registry = json.loads((repo / "workflow/PROJECT_REGISTRY.json").read_text(encoding="utf-8"))
            main_sha = git(repo, "rev-parse", "origin/main")
            pause(
                root=repo, project_id="BOOK-1", reason="暂时不跑服务器审核",
                expected_main_sha=main_sha, push=True,
            )
            paused = status(root=repo, project_id="BOOK-1")
            self.assertEqual(paused["projects"][0]["automation_status"], "PAUSED")
            self.assertEqual(
                json.loads((repo / "workflow/PROJECT_REGISTRY.json").read_text(encoding="utf-8")),
                original_registry,
            )

            main_sha = git(repo, "rev-parse", "origin/main")
            resume(
                root=repo, project_id="BOOK-1", reason="恢复服务器审核",
                expected_main_sha=main_sha, push=True,
            )
            running = status(root=repo, project_id="BOOK-1")
            self.assertEqual(running["projects"][0]["automation_status"], "RUNNING")
            self.assertEqual(
                json.loads((repo / "workflow/PROJECT_REGISTRY.json").read_text(encoding="utf-8")),
                original_registry,
            )
            self.assertEqual(
                git(repo, "ls-remote", "--heads", "origin", "refs/heads/novel/测试小说").split()[1],
                "refs/heads/novel/测试小说",
            )


if __name__ == "__main__":
    unittest.main()
