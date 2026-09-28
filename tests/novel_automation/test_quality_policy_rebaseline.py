from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.quality_policy_rebaseline import (
    _cross_window_ranges,
    _require_previous_human_rebaseline_approval,
    _stable_scan_write,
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

    def test_stable_scan_write_preserves_bytes_when_only_timestamp_changes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "scan.json"
            original = {
                "schema_version": "1.1",
                "result": "PASS",
                "range": "CH021_CH025",
                "generated_at": "2026-09-26T12:00:00+00:00",
                "hard_findings": [],
                "warnings": [],
            }
            write_json(path, original)
            before = path.read_bytes()
            refreshed = dict(original)
            refreshed["generated_at"] = "2026-09-26T12:05:00+00:00"
            returned = _stable_scan_write(path, refreshed)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(returned["generated_at"], original["generated_at"])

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
            formal = project / "正文"
            formal.mkdir(parents=True)
            chapter_sha = {}
            for number in range(1, 6):
                chapter = f"CH{number:03d}"
                path = formal / f"{chapter}_测试.md"
                path.write_text(f"# {chapter}\n\n这是一段已经展示给用户并通过审核的正文内容。\n", encoding="utf-8")
                chapter_sha[chapter] = sha(path)
            window = project / "工程元数据/QUALITY_POLICY_REBASELINE_WINDOW_CH001_CH005.json"
            write_json(window, {"schema_version": "1.0", "range": "CH001_CH005", "result": "PASS_AWAITING_HUMAN_APPROVAL"})
            write_json(
                project / "audits/HUMAN_REBASELINE_APPROVAL_CH001_CH005.json",
                {
                    "schema_version": "1.0",
                    "result": "APPROVED",
                    "batch_range": "CH001_CH005",
                    "explicit": True,
                    "chapter_sha256": chapter_sha,
                    "window_receipt_sha256": sha(window),
                    "briefing": {
                        "previous_story_summary": "这是本批开始以前的剧情概括，交代人物状态、主线位置以及尚未解决的矛盾。",
                        "current_five_chapters": [
                            {
                                "chapter": f"CH{number:03d}",
                                "title": f"第{number}章测试",
                                "summary": f"CH{number:03d}发生了具体事件并推动人物状态、冲突和后续因果继续变化。",
                                "actual_char_count": len("这是一段已经展示给用户并通过审核的正文内容。"),
                            }
                            for number in range(1, 6)
                        ],
                        "next_five_plan": "这是后五章的规划，承接当前结果继续推动主线，并明确下一阶段事件与节奏安排。",
                    },
                    "review_package_displayed_before_confirmation": True,
                    "confirmation_text": "用户明确确认已看过前情、逐章简介与实际字数、后五章规划并同意这五章晋级。",
                },
            )
            _require_previous_human_rebaseline_approval(project, 6)

    def test_human_approval_is_invalid_if_reviewed_text_changes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = Path(td) / "Book"
            formal = project / "正文"
            formal.mkdir(parents=True)
            chapter_sha = {}
            for number in range(1, 6):
                chapter = f"CH{number:03d}"
                path = formal / f"{chapter}_测试.md"
                path.write_text(f"# {chapter}\n\n原始审核正文。\n", encoding="utf-8")
                chapter_sha[chapter] = sha(path)
            window = project / "工程元数据/QUALITY_POLICY_REBASELINE_WINDOW_CH001_CH005.json"
            write_json(window, {"schema_version": "1.0", "range": "CH001_CH005"})
            write_json(
                project / "audits/HUMAN_REBASELINE_APPROVAL_CH001_CH005.json",
                {
                    "schema_version": "1.0", "result": "APPROVED",
                    "batch_range": "CH001_CH005", "explicit": True,
                    "chapter_sha256": chapter_sha, "window_receipt_sha256": sha(window),
                    "briefing": {
                        "previous_story_summary": "前情摘要用于验证人工确认前已经展示了足够完整的历史剧情背景信息。",
                        "current_five_summary": "当前五章摘要用于验证用户明确知道这一批正文具体发生了哪些剧情变化。",
                        "next_five_plan": "后五章规划用于验证用户在确认本批之前已经看到了下一阶段的剧情设计方向。",
                    },
                    "briefing_displayed_before_confirmation": True,
                    "full_text_displayed_before_confirmation": True,
                    "confirmation_text": "用户明确确认通过。",
                },
            )
            (formal / "CH003_测试.md").write_text("# CH003\n\n确认后被偷偷改过。\n", encoding="utf-8")
            with self.assertRaises(ValueError) as ctx:
                _require_previous_human_rebaseline_approval(project, 6)
            self.assertIn("QUALITY_POLICY_REBASELINE_HUMAN_APPROVAL_TEXT_CHANGED", str(ctx.exception))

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
