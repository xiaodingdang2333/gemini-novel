from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.promotion_preflight import (
    PromotionPreflightError,
    preflight_successful_promotion,
)


class PromotionPreflightTests(unittest.TestCase):
    def _fixture(self, root: Path) -> tuple[Path, Path, dict]:
        project = root / "novels" / "Book"
        (project / "工程元数据").mkdir(parents=True)
        (project / "草稿").mkdir(parents=True)
        (project / "正文").mkdir(parents=True)
        state_path = project / "工程元数据/PROJECT_STATE.json"
        state_path.write_text(json.dumps({"formal_until": 0, "next_chapter": "CH001"}), encoding="utf-8")
        (project / "marker.txt").write_text("before", encoding="utf-8")
        manifest = {"formal_directory": "正文"}
        return project, state_path, manifest

    def test_success_runs_real_order_and_restores_exact_tree(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project, state_path, manifest = self._fixture(root)
            calls: list[str] = []

            def apply(**kwargs):
                calls.append("apply")
                (project / "marker.txt").write_text("promoted", encoding="utf-8")
                (project / "正文/CH001_test.md").write_text("正文", encoding="utf-8")
                state_path.write_text(json.dumps({
                    "formal_until": 1,
                    "last_formal_chapter": "CH001",
                    "next_chapter": "CH002",
                }), encoding="utf-8")

            def finalize(**kwargs):
                calls.append("finalize")
                self.assertEqual((project / "marker.txt").read_text(encoding="utf-8"), "promoted")

            with patch("scripts.novel_automation.promotion_preflight.apply_successful_promotion", apply), patch(
                "scripts.novel_automation.promotion_preflight.finalize_promoted_project", finalize
            ):
                result = preflight_successful_promotion(
                    repo_root=root,
                    project_root=project,
                    manifest=manifest,
                    project_state_path=state_path,
                    status_payload={"chapter_results": [{"chapter": "CH001"}]},
                )

            self.assertEqual(calls, ["apply", "finalize"])
            self.assertEqual(result["result"], "PASS")
            self.assertEqual(result["formal_until"], 1)
            self.assertEqual(result["next_chapter"], "CH002")
            self.assertTrue(result["project_tree_restored"])
            self.assertEqual((project / "marker.txt").read_text(encoding="utf-8"), "before")
            self.assertFalse((project / "正文/CH001_test.md").exists())
            self.assertEqual(json.loads(state_path.read_text(encoding="utf-8"))["formal_until"], 0)

    def test_failure_restores_before_propagating_preflight_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project, state_path, manifest = self._fixture(root)

            def apply(**kwargs):
                (project / "marker.txt").write_text("promoted", encoding="utf-8")

            def finalize(**kwargs):
                (project / "new-artifact.json").write_text("{}", encoding="utf-8")
                raise RuntimeError("post validation blocker")

            with patch("scripts.novel_automation.promotion_preflight.apply_successful_promotion", apply), patch(
                "scripts.novel_automation.promotion_preflight.finalize_promoted_project", finalize
            ):
                with self.assertRaisesRegex(PromotionPreflightError, "post validation blocker"):
                    preflight_successful_promotion(
                        repo_root=root,
                        project_root=project,
                        manifest=manifest,
                        project_state_path=state_path,
                        status_payload={"chapter_results": []},
                    )

            self.assertEqual((project / "marker.txt").read_text(encoding="utf-8"), "before")
            self.assertFalse((project / "new-artifact.json").exists())


if __name__ == "__main__":
    unittest.main()
