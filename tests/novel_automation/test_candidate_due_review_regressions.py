from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_quality_runtime.review_evidence import (
    due_review_names,
    find_due_review,
)


class CandidateDueReviewRegressionTests(unittest.TestCase):
    def _write(self, path: Path, text: str) -> str:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def _write_volume_stages(self, project: Path) -> dict:
        ranges = ((41, 50), (51, 60), (61, 70), (71, 80))
        first_stage = None
        for index, (first, last) in enumerate(ranges, start=1):
            stage = {
                "stage_id": f"VOL02_STAGE{index:02d}",
                "volume_id": "VOL02",
                "chapter_range": {"from": first, "to": last},
            }
            path = project / "L2_故事阶段" / f"VOL02_STAGE{index:02d}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(stage, ensure_ascii=False), encoding="utf-8")
            if first_stage is None:
                first_stage = stage
        assert first_stage is not None
        return first_stage

    def test_ch045_small_review_can_bind_candidate_sha_before_formal_exists(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = Path(td) / "novels" / "Book"
            (project / "audits").mkdir(parents=True)
            stage = self._write_volume_stages(project)
            chapter_sha: dict[str, str] = {}
            for number in range(41, 45):
                chapter = f"CH{number:03d}"
                chapter_sha[chapter] = self._write(
                    project / "正文" / f"{chapter}_formal.md", f"# {chapter}\n正文{number}"
                )
            candidate = project / "草稿/CH045_candidate.md"
            candidate_sha = self._write(candidate, "# CH045\n候选正文")
            chapter_sha["CH045"] = candidate_sha
            review = {
                "schema_version": "1.0",
                "project_id": "fixture",
                "review_type": "FIVE_CHAPTER_SMALL_REVIEW",
                "chapter_range": "CH041-CH045",
                "chapter_sha256": chapter_sha,
                "progression": {"result": "PASS"},
                "repetition": {"result": "PASS"},
                "unresolved_information": {"result": "PASS"},
                "length_exception_impact": {"result": "PASS"},
                "next_group_adjustment": "进入下一组时增加人物冲突并减少流程重复。",
                "result": "PASS",
            }
            path = project / "audits/CH041_CH045_SMALL_REVIEW.json"
            path.write_text(json.dumps(review, ensure_ascii=False), encoding="utf-8")

            found, payload = find_due_review(
                project=project,
                project_id="fixture",
                number=45,
                stage=stage,
                review_name="SMALL_REVIEW",
                chapter_sha256_override={"CH045": candidate_sha},
            )
            self.assertEqual(found, path)
            self.assertEqual(payload["chapter_range"], "CH041-CH045")

    def test_due_schedule_matches_real_four_stage_volume_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = Path(td) / "novels" / "Book"
            stage = self._write_volume_stages(project)
            self.assertEqual(due_review_names(project, number=45, stage=stage), ("SMALL_REVIEW",))
            self.assertEqual(due_review_names(project, number=46, stage=stage), ())
            self.assertEqual(due_review_names(project, number=50, stage=stage), ("SMALL_REVIEW",))
            self.assertEqual(
                due_review_names(project, number=80, stage=stage),
                ("SMALL_REVIEW", "VOLUME_DEEP_REVIEW"),
            )


if __name__ == "__main__":
    unittest.main()
