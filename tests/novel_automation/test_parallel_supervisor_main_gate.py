import importlib.util
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


def git(repo: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


class ParallelSupervisorMainGateTests(unittest.TestCase):
    def _load_module(self, state_root: Path):
        old = os.environ.get("NOVEL_PARALLEL_STATE_ROOT")
        os.environ["NOVEL_PARALLEL_STATE_ROOT"] = str(state_root)
        try:
            path = Path(__file__).resolve().parents[2] / "server-integration/runtime/novel-parallel-supervisor.py"
            spec = importlib.util.spec_from_file_location("novel_parallel_supervisor_gate_test", path)
            module = importlib.util.module_from_spec(spec)
            assert spec and spec.loader
            spec.loader.exec_module(module)
            return module
        finally:
            if old is None:
                os.environ.pop("NOVEL_PARALLEL_STATE_ROOT", None)
            else:
                os.environ["NOVEL_PARALLEL_STATE_ROOT"] = old

    def test_gate_rejects_pass_until_promoted_commit_is_on_main(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            remote = root / "remote.git"
            source = root / "source"
            subprocess.check_call(["git", "init", "--bare", "-q", str(remote)])
            subprocess.check_call(["git", "clone", "-q", str(remote), str(source)])
            git(source, "config", "user.email", "fixture@example.test")
            git(source, "config", "user.name", "Fixture")
            (source / "base.txt").write_text("base\n", encoding="utf-8")
            git(source, "add", "base.txt")
            git(source, "commit", "-qm", "base")
            git(source, "branch", "-M", "main")
            git(source, "push", "-u", "origin", "main")
            git(source, "checkout", "-qb", "novel/book")
            (source / "chapter.txt").write_text("chapter\n", encoding="utf-8")
            git(source, "add", "chapter.txt")
            git(source, "commit", "-qm", "promotion")
            promoted = git(source, "rev-parse", "HEAD")
            git(source, "push", "-u", "origin", "novel/book")

            module = self._load_module(root / "state")
            with patch.object(module, "promotion_clone", return_value=source):
                ok, detail = module.verify_promoted_commit_on_main(
                    "novel/book", {"status": "PASS", "output_commit": promoted}
                )
                self.assertFalse(ok)
                self.assertIn("PROMOTED_COMMIT_NOT_ON_MAIN", detail)

                git(source, "push", "origin", "HEAD:main")
                ok, detail = module.verify_promoted_commit_on_main(
                    "novel/book", {"status": "PASS", "output_commit": promoted}
                )
                self.assertTrue(ok)
                self.assertTrue(detail.startswith("PASS:"))


if __name__ == "__main__":
    unittest.main()
