from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.promotion_finalize import (
    PromotionFinalizeError,
    _state_after_chapter,
    rollback_project_on_error,
)


class PromotionFinalizeTests(unittest.TestCase):
    def _project(self, root: Path) -> Path:
        project = root / "novels" / "Book"
        (project / "L1_卷层").mkdir(parents=True)
        (project / "L2_故事阶段").mkdir(parents=True)
        (project / "L1_卷层/CURRENT_VOLUME.json").write_text(json.dumps({
            "current_volume": {"volume_id": "VOL01", "chapter_from": 1, "chapter_to": 40},
            "current_story_stage_refs": [
                "L2_故事阶段/VOL01_STAGE01.json",
                "L2_故事阶段/VOL01_STAGE02.json",
            ],
        }), encoding="utf-8")
        (project / "L2_故事阶段/VOL01_STAGE01.json").write_text(json.dumps({
            "stage_id": "VOL01_STAGE01", "volume_id": "VOL01", "chapter_range": {"from": 1, "to": 10}
        }), encoding="utf-8")
        (project / "L2_故事阶段/VOL01_STAGE02.json").write_text(json.dumps({
            "stage_id": "VOL01_STAGE02", "volume_id": "VOL01", "chapter_range": {"from": 11, "to": 25}
        }), encoding="utf-8")
        return project

    def test_stage_rollover_after_ch010(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            state = {
                "formal_until": 10,
                "draft_until": 3,
                "current_volume_id": "VOL01",
                "current_volume_ref": "L1_卷层/CURRENT_VOLUME.json",
                "current_story_stage_id": "VOL01_STAGE01",
                "current_story_stage_ref": "L2_故事阶段/VOL01_STAGE01.json",
            }
            after = _state_after_chapter(project, state, 10)
            self.assertEqual(after["formal_until"], 10)
            self.assertEqual(after["draft_until"], 10)
            self.assertEqual(after["last_formal_chapter"], "CH010")
            self.assertEqual(after["next_chapter"], "CH011")
            self.assertEqual(after["current_story_stage_id"], "VOL01_STAGE02")

    def test_unresolved_stage_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            state = {
                "formal_until": 25,
                "draft_until": 25,
                "current_volume_id": "VOL01",
                "current_volume_ref": "L1_卷层/CURRENT_VOLUME.json",
            }
            with self.assertRaises(PromotionFinalizeError):
                _state_after_chapter(project, state, 25)

    def test_project_tree_rolls_back_on_finalize_failure(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            marker = project / "marker.txt"
            marker.write_text("before", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                with rollback_project_on_error(project):
                    marker.write_text("after", encoding="utf-8")
                    (project / "new.txt").write_text("new", encoding="utf-8")
                    raise RuntimeError("boom")
            self.assertEqual(marker.read_text(encoding="utf-8"), "before")
            self.assertFalse((project / "new.txt").exists())


if __name__ == "__main__":
    unittest.main()
