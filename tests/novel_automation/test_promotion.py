from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.promotion import PromotionError, apply_successful_promotion


class PromotionTests(unittest.TestCase):
    def _fixture(self, root: Path) -> tuple[Path, dict, Path, dict]:
        project = root / "novels" / "Book"
        (project / "草稿").mkdir(parents=True)
        (project / "正文").mkdir()
        (project / "工程元数据").mkdir()
        draft = project / "草稿" / "CH006_Test.md"
        draft.write_text("# CH006 Test\nBody text.\n", encoding="utf-8")
        state_path = project / "工程元数据" / "PROJECT_STATE.json"
        state_path.write_text(json.dumps({"formal_until": 5, "branch": "novel/book"}), encoding="utf-8")
        manifest = {
            "project_id": "book-1", "project_path": "novels/Book",
            "production_branch": "novel/book", "workflow_version": "3.0.1",
            "formal_directory": "正文",
        }
        status = {
            "status": "PASS", "formal_until_before": 5, "formal_until_after": 6,
            "fingerprint": "abc", "processed_range": "CH006-CH006",
            "chapter_results": [{
                "chapter": "CH006", "result": "PASS", "draft_path": "草稿/CH006_Test.md",
                "task_path": "tasks/CH006_TASK.json",
                "authorization_path": "authorizations/CH006_WRITE_AUTHORIZATION.json",
                "length": {"result": "PASS"},
                "semantic_review": {"status": "PASS"},
            }],
        }
        return project, manifest, state_path, status

    def test_pass_promotes_formal_evidence_and_state(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            changed = apply_successful_promotion(
                project_root=project, manifest=manifest,
                project_state_path=state_path, status_payload=status,
            )
            self.assertTrue((project / "正文" / "CH006_Test.md").is_file())
            evidence = json.loads((project / "evidence" / "CH006" / "CHAPTER_EVIDENCE_BUNDLE.json").read_text(encoding="utf-8"))
            self.assertEqual(evidence["final_decision"]["result"], "PASS")
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(state["formal_until"], 6)
            self.assertIn("正文/CH006_Test.md", changed)

    def test_blocked_status_cannot_promote(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            status["status"] = "BLOCKED"
            with self.assertRaises(PromotionError):
                apply_successful_promotion(
                    project_root=project, manifest=manifest,
                    project_state_path=state_path, status_payload=status,
                )
            self.assertFalse((project / "正文" / "CH006_Test.md").exists())

    def test_blocked_chapter_result_cannot_promote_even_with_pass_status(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            status["chapter_results"][0]["result"] = "BLOCKED"
            with self.assertRaises(PromotionError):
                apply_successful_promotion(
                    project_root=project, manifest=manifest,
                    project_state_path=state_path, status_payload=status,
                )
            self.assertFalse((project / "正文" / "CH006_Test.md").exists())

    def test_state_change_during_validation_blocks_promotion(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            state_path.write_text(json.dumps({"formal_until": 6, "branch": "novel/book"}), encoding="utf-8")
            with self.assertRaises(PromotionError):
                apply_successful_promotion(
                    project_root=project, manifest=manifest,
                    project_state_path=state_path, status_payload=status,
                )

    def test_non_contiguous_result_cannot_promote(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, manifest, state_path, status = self._fixture(Path(td))
            status["chapter_results"][0]["chapter"] = "CH007"
            with self.assertRaises(PromotionError):
                apply_successful_promotion(
                    project_root=project, manifest=manifest,
                    project_state_path=state_path, status_payload=status,
                )


if __name__ == "__main__":
    unittest.main()
