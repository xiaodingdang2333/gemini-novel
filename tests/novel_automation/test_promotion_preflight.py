from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.promotion_preflight import (
    PromotionPreflightError,
    preflight_promotion_closure_inputs,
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

    def test_four_zero_closure_preflight_catches_missing_next_volume_before_review(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "VERSION.json").write_text(json.dumps({
                "canonical_workflow_version": "4.0.0",
            }), encoding="utf-8")
            project = root / "novels/Book"
            for directory in (
                "工程元数据", "草稿", "正文", "章节合同", "章节授权",
                "L1_卷层", "L2_故事阶段",
            ):
                (project / directory).mkdir(parents=True, exist_ok=True)
            state_path = project / "工程元数据/PROJECT_STATE.json"
            state_path.write_text(json.dumps({
                "workflow_version": "4.0.0",
                "project_id": "book",
                "formal_until": 0,
                "current_volume_id": "VOL01",
                "current_volume_ref": "L1_卷层/CURRENT_VOLUME.json",
                "current_story_stage_id": "VOL01_STAGE01",
                "current_story_stage_ref": "L2_故事阶段/VOL01_STAGE01.json",
            }, ensure_ascii=False), encoding="utf-8")
            (project / "工程元数据/长期记忆.json").write_text("{}", encoding="utf-8")
            (project / "工程元数据/批次工作记忆.json").write_text("{}", encoding="utf-8")
            pointer_path = project / "L1_卷层/CURRENT_VOLUME.json"
            pointer = {
                "current_volume": {"volume_id": "VOL01", "chapter_to": 10},
                "current_story_stage_refs": ["L2_故事阶段/VOL01_STAGE01.json"],
            }
            pointer_path.write_text(json.dumps(pointer, ensure_ascii=False), encoding="utf-8")
            (project / "L2_故事阶段/VOL01_STAGE01.json").write_text(json.dumps({
                "stage_id": "VOL01_STAGE01", "volume_id": "VOL01",
                "chapter_range": {"from": 1, "to": 10},
            }, ensure_ascii=False), encoding="utf-8")

            rows = []
            for number in range(1, 11):
                chapter = f"CH{number:03d}"
                draft_ref = f"草稿/{chapter}_Test.md"
                task_ref = f"章节合同/{chapter}_CONTRACT.json"
                auth_ref = f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json"
                (project / draft_ref).write_text("正文", encoding="utf-8")
                (project / task_ref).write_text("{}", encoding="utf-8")
                (project / auth_ref).write_text("{}", encoding="utf-8")
                rows.append({
                    "chapter": chapter,
                    "draft_path": draft_ref,
                    "task_path": task_ref,
                    "authorization_path": auth_ref,
                })
            status = {
                "formal_until_before": 0,
                "formal_until_after": 10,
                "validation_results": rows,
            }
            manifest = {
                "workflow_version": "4.0.0",
                "project_id": "book",
                "formal_directory": "正文",
            }
            with self.assertRaisesRegex(PromotionPreflightError, "PROMOTION_NEXT_VOLUME_POINTER_MISSING"):
                preflight_promotion_closure_inputs(
                    repo_root=root, project_root=project, manifest=manifest,
                    project_state_path=state_path, status_payload=status,
                )

            pointer["current_volume"]["terminal_volume"] = True
            pointer["next_volume"] = None
            pointer["future_volumes"] = []
            pointer_path.write_text(json.dumps(pointer, ensure_ascii=False), encoding="utf-8")
            terminal_result = preflight_promotion_closure_inputs(
                repo_root=root, project_root=project, manifest=manifest,
                project_state_path=state_path, status_payload=status,
            )
            self.assertEqual(terminal_result["result"], "PASS")
            self.assertEqual(terminal_result["phase"], "P7_CHAPTER_PRODUCTION")
            self.assertEqual(terminal_result["next_action"], "BOOK_COMPLETE_NO_FURTHER_CHAPTERS")

            pointer["current_volume"].pop("terminal_volume")
            pointer["next_volume"] = {
                "volume_id": "VOL02",
                "plan_ref": "L1_卷层/VOL02.md",
                "chapter_from": 11,
            }
            pointer_path.write_text(json.dumps(pointer, ensure_ascii=False), encoding="utf-8")
            (project / "L1_卷层/VOL02.md").write_text("第二卷规划", encoding="utf-8")
            result = preflight_promotion_closure_inputs(
                repo_root=root, project_root=project, manifest=manifest,
                project_state_path=state_path, status_payload=status,
            )
            self.assertEqual(result["result"], "PASS")
            self.assertEqual(result["phase"], "P8_ROLLING_DETAIL")
            self.assertEqual(result["formal_until_after"], 10)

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
