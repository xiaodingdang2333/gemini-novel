from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.quality_policy_rebaseline import (
    _cross_window_ranges,
    _require_previous_human_rebaseline_approval,
    current_quality_policy_epoch,
    validate_quality_policy_rebaseline,
)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class QualityPolicyRebaselineTests(unittest.TestCase):
    def make_project(self, root: Path) -> tuple[Path, dict]:
        project = root / "novels/Book"
        (project / "正文").mkdir(parents=True)
        for number in (1, 2):
            (project / "正文" / f"CH{number:03d}_Test.md").write_text(
                f"# 第{number}章\n\n这一章有真实事件和状态变化。\n", encoding="utf-8"
            )
        engine = project / "工程元数据/FIRST_100K_STORY_ENGINE.json"
        write_json(engine, {"schema_version": "1.0", "status": "PASS"})
        state = {"workflow_version": "4.1.0", "formal_until": 2}

        scan = project / "audits/AI_TEXTURE_SCAN_CH001_CH002.json"
        review = project / "audits/ISOLATED_CODEX_REVIEW_CH001_CH002.json"
        write_json(scan, {"result": "PASS"})
        write_json(review, {"result": "PASS", "review_contract_sha256": "c" * 64})

        chapter_sha = {
            f"CH{number:03d}": sha(project / "正文" / f"CH{number:03d}_Test.md")
            for number in (1, 2)
        }
        receipt = {
            "schema_version": "1.0",
            "project_id": "book",
            "workflow_version": "4.1.0",
            "quality_policy_epoch": current_quality_policy_epoch(project),
            "baseline_through": 2,
            "formal_chapter_sha256": chapter_sha,
            "first_100k_story_engine_ref": "工程元数据/FIRST_100K_STORY_ENGINE.json",
            "first_100k_story_engine_sha256": sha(engine),
            "windows": [{
                "range": "CH001_CH002",
                "chapter_sha256": chapter_sha,
                "result": "PASS",
                "ai_texture_scan": {
                    "ref": "audits/AI_TEXTURE_SCAN_CH001_CH002.json",
                    "sha256": sha(scan),
                    "result": "PASS",
                },
                "isolated_review": {
                    "ref": "audits/ISOLATED_CODEX_REVIEW_CH001_CH002.json",
                    "sha256": sha(review),
                    "result": "PASS",
                    "review_contract_sha256": "c" * 64,
                },
            }],
            "result": "PASS",
            "completed_at": "2026-09-24T08:00:00+00:00",
        }
        write_json(project / "工程元数据/QUALITY_POLICY_REBASELINE.json", receipt)
        return project, state

    def test_cross_window_ranges_cover_twenty_chapter_boundaries_and_tail(self) -> None:
        self.assertEqual(_cross_window_ranges(5), [])
        self.assertEqual(_cross_window_ranges(15), [(1, 15)])
        self.assertEqual(_cross_window_ranges(30), [(1, 20), (11, 30)])
        self.assertEqual(_cross_window_ranges(40), [(1, 20), (21, 40)])

    def test_next_rebaseline_window_requires_human_approval(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = Path(td) / "Book"
            project.mkdir(parents=True)
            with self.assertRaises(ValueError) as ctx:
                _require_previous_human_rebaseline_approval(project, 6)
            self.assertIn("QUALITY_POLICY_REBASELINE_HUMAN_APPROVAL_REQUIRED", str(ctx.exception))

    def test_valid_human_approval_unlocks_next_window(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = Path(td) / "Book"
            project.mkdir(parents=True)
            write_json(
                project / "audits/HUMAN_REBASELINE_APPROVAL_CH001_CH005.json",
                {
                    "schema_version": "1.0",
                    "result": "APPROVED",
                    "batch_range": "CH001_CH005",
                    "explicit": True,
                    "approved_commit": "a" * 40,
                    "confirmation_text": "用户明确确认这五章人工检验通过。",
                },
            )
            _require_previous_human_rebaseline_approval(project, 6)

    def test_missing_receipt_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project = root / "novels/Book"
            project.mkdir(parents=True)
            reasons = validate_quality_policy_rebaseline(
                project_root=project,
                project_state={"workflow_version": "4.1.0", "formal_until": 10},
            )
            self.assertEqual(reasons, ["QUALITY_POLICY_REBASELINE_REQUIRED"])

    def test_exact_current_receipt_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, state = self.make_project(Path(td))
            self.assertEqual(
                validate_quality_policy_rebaseline(project_root=project, project_state=state),
                [],
            )

    def test_policy_epoch_change_invalidates_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, state = self.make_project(Path(td))
            path = project / "工程元数据/QUALITY_POLICY_REBASELINE.json"
            receipt = json.loads(path.read_text(encoding="utf-8"))
            receipt["quality_policy_epoch"] = "old-epoch"
            write_json(path, receipt)
            self.assertIn(
                "QUALITY_POLICY_REBASELINE_EPOCH_STALE",
                validate_quality_policy_rebaseline(project_root=project, project_state=state),
            )

    def test_formal_byte_change_invalidates_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, state = self.make_project(Path(td))
            (project / "正文/CH002_Test.md").write_text(
                "# 第二章\n\n正文后来被改过，旧 rebaseline 必须失效。\n", encoding="utf-8"
            )
            self.assertIn(
                "QUALITY_POLICY_REBASELINE_FORMAL_SHA_STALE",
                validate_quality_policy_rebaseline(project_root=project, project_state=state),
            )


if __name__ == "__main__":
    unittest.main()
