from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.promotion_finalize import (
    PromotionFinalizeError,
    _state_after_chapter,
    _rebuild_index_and_continuity,
    _materialize_four_zero_canonical_artifacts,
    rollback_project_on_error,
)

RUNTIME = Path(__file__).resolve().parents[2] / "scripts" / "novel_quality_runtime"
if str(RUNTIME) not in sys.path:
    sys.path.insert(0, str(RUNTIME))
from validate_project_state import _next_chapter_within_scope


class PromotionFinalizeTests(unittest.TestCase):
    def _project(self, root: Path) -> Path:
        project = root / "novels" / "Book"
        (project / "L1_卷层").mkdir(parents=True)
        (project / "L2_故事阶段").mkdir(parents=True)
        (project / "L1_卷层/CURRENT_VOLUME.json").write_text(json.dumps({
            "current_volume": {
                "volume_id": "VOL01",
                "plan_ref": "L1_卷层/VOL01.md",
                "chapter_from": 1,
                "chapter_to": 40,
            },
            "next_volume": {
                "volume_id": "VOL02",
                "plan_ref": "L1_卷层/VOL02.md",
                "chapter_from": 41,
                "chapter_to": 75,
                "detail_level": "GROUP_LEVEL_LOCK",
            },
            "current_story_stage_refs": [
                "L2_故事阶段/VOL01_STAGE01.json",
                "L2_故事阶段/VOL01_STAGE02.json",
                "L2_故事阶段/VOL01_STAGE03.json",
            ],
        }), encoding="utf-8")
        (project / "L1_卷层/VOL01.md").write_text("VOL01", encoding="utf-8")
        (project / "L1_卷层/VOL02.md").write_text("VOL02 GROUP LOCK", encoding="utf-8")
        (project / "L2_故事阶段/VOL01_STAGE01.json").write_text(json.dumps({
            "stage_id": "VOL01_STAGE01", "volume_id": "VOL01", "chapter_range": {"from": 1, "to": 10}
        }), encoding="utf-8")
        (project / "L2_故事阶段/VOL01_STAGE02.json").write_text(json.dumps({
            "stage_id": "VOL01_STAGE02", "volume_id": "VOL01", "chapter_range": {"from": 11, "to": 25}
        }), encoding="utf-8")
        (project / "L2_故事阶段/VOL01_STAGE03.json").write_text(json.dumps({
            "stage_id": "VOL01_STAGE03", "volume_id": "VOL01", "chapter_range": {"from": 30, "to": 40}
        }), encoding="utf-8")
        return project

    def test_stage_rollover_after_ch010(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            state = {
                "phase": "P7_CHAPTER_PRODUCTION",
                "formal_until": 10,
                "draft_until": 3,
                "chapter_production_authorized": True,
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
            self.assertEqual(after["phase"], "P7_CHAPTER_PRODUCTION")
            self.assertTrue(after["chapter_production_authorized"])

    def test_four_one_boundary_refreshes_post_promotion_status(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            state = {
                "workflow_version": "4.1.0",
                "phase": "P7_CHAPTER_PRODUCTION",
                "formal_until": 0,
                "draft_until": 10,
                "chapter_production_authorized": True,
                "current_volume_id": "VOL01",
                "current_volume_ref": "L1_卷层/CURRENT_VOLUME.json",
                "current_story_stage_id": "VOL01_STAGE01",
                "current_story_stage_ref": "L2_故事阶段/VOL01_STAGE01.json",
                "status": "CH001_CH009_CANDIDATE_MACHINE_CHECKED_READY_FOR_CH010",
                "status_中文": "旧候选状态",
                "current_candidate_chapter": "CH009",
                "current_candidate_title": "旧标题",
                "current_candidate_ref": "草稿/CH009_旧标题.md",
                "codex_review_status": "NOT_DUE_UNTIL_CH010",
                "promotion_allowed": True,
            }
            after = _state_after_chapter(project, state, 10)
            self.assertEqual(
                after["status"],
                "FORMAL_PROMOTION_COMPLETED_THROUGH_CH010_READY_FOR_CH011",
            )
            self.assertEqual(
                after["status_中文"],
                "CH001–CH010 已完成十章强审并正式晋升，准备 CH011。",
            )
            self.assertEqual(
                after["codex_review_status"],
                "PASSED_CH001_CH010_NEXT_DUE_CH020",
            )
            self.assertFalse(after["promotion_allowed"])
            self.assertNotIn("current_candidate_chapter", after)
            self.assertNotIn("current_candidate_title", after)
            self.assertNotIn("current_candidate_ref", after)

    def test_terminal_volume_end_marks_book_complete_without_next_volume(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            pointer_path = project / "L1_卷层/CURRENT_VOLUME.json"
            pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
            pointer["current_volume"]["chapter_to"] = 10
            pointer["current_volume"]["terminal_volume"] = True
            pointer["next_volume"] = None
            pointer["future_volumes"] = []
            pointer_path.write_text(json.dumps(pointer, ensure_ascii=False), encoding="utf-8")
            state = {
                "phase": "P7_CHAPTER_PRODUCTION",
                "formal_until": 9,
                "draft_until": 10,
                "chapter_production_authorized": True,
                "current_volume_id": "VOL01",
                "current_volume_ref": "L1_卷层/CURRENT_VOLUME.json",
                "current_story_stage_id": "VOL01_STAGE01",
                "current_story_stage_ref": "L2_故事阶段/VOL01_STAGE01.json",
            }
            after = _state_after_chapter(project, state, 10)
            self.assertEqual(after["formal_until"], 10)
            self.assertEqual(after["next_chapter"], "CH011")
            self.assertEqual(after["phase"], "P7_CHAPTER_PRODUCTION")
            self.assertFalse(after["chapter_production_authorized"])
            self.assertTrue(after["book_complete"])
            self.assertEqual(after["terminal_volume_id"], "VOL01")
            self.assertEqual(after["terminal_chapter"], "CH010")
            self.assertEqual(after["next_action"], "BOOK_COMPLETE_NO_FURTHER_CHAPTERS")
            self.assertEqual(after["terminal_completion"], {
                "volume_id": "VOL01",
                "trigger_chapter": "CH010",
                "next_chapter": "CH011",
            })
            self.assertNotIn("rolling_detail_transition", after)

    def test_terminal_volume_rejects_next_volume_pointer(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            pointer_path = project / "L1_卷层/CURRENT_VOLUME.json"
            pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
            pointer["current_volume"]["chapter_to"] = 10
            pointer["current_volume"]["terminal_volume"] = True
            pointer_path.write_text(json.dumps(pointer, ensure_ascii=False), encoding="utf-8")
            state = {
                "phase": "P7_CHAPTER_PRODUCTION",
                "formal_until": 9,
                "draft_until": 10,
                "chapter_production_authorized": True,
                "current_volume_id": "VOL01",
                "current_volume_ref": "L1_卷层/CURRENT_VOLUME.json",
                "current_story_stage_id": "VOL01_STAGE01",
                "current_story_stage_ref": "L2_故事阶段/VOL01_STAGE01.json",
            }
            with self.assertRaisesRegex(PromotionFinalizeError, "PROMOTION_TERMINAL_VOLUME_HAS_NEXT_VOLUME"):
                _state_after_chapter(project, state, 10)

    def test_unresolved_stage_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            state = {
                "phase": "P7_CHAPTER_PRODUCTION",
                "formal_until": 25,
                "draft_until": 25,
                "current_volume_id": "VOL01",
                "current_volume_ref": "L1_卷层/CURRENT_VOLUME.json",
            }
            with self.assertRaises(PromotionFinalizeError):
                _state_after_chapter(project, state, 25)

    def test_volume_end_enters_rolling_detail_without_next_stage(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            state = {
                "phase": "P7_CHAPTER_PRODUCTION",
                "formal_until": 40,
                "draft_until": 40,
                "chapter_production_authorized": True,
                "current_volume_id": "VOL01",
                "current_volume_ref": "L1_卷层/CURRENT_VOLUME.json",
                "current_story_stage_id": "VOL01_STAGE03",
                "current_story_stage_ref": "L2_故事阶段/VOL01_STAGE03.json",
            }
            after = _state_after_chapter(project, state, 40)
            self.assertEqual(after["formal_until"], 40)
            self.assertEqual(after["next_chapter"], "CH041")
            self.assertEqual(after["phase"], "P8_ROLLING_DETAIL")
            self.assertFalse(after["chapter_production_authorized"])
            self.assertEqual(after["current_volume_id"], "VOL01")
            self.assertEqual(after["current_story_stage_id"], "VOL01_STAGE03")
            self.assertEqual(after["next_action"], "DETAIL_VOL02_FOR_CH041")
            self.assertEqual(after["rolling_detail_transition"], {
                "from_volume_id": "VOL01",
                "to_volume_id": "VOL02",
                "next_volume_plan_ref": "L1_卷层/VOL02.md",
                "trigger_chapter": "CH040",
                "next_chapter": "CH041",
            })

    def test_rolling_detail_horizon_does_not_require_next_volume(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            pointer_path = project / "L1_卷层/CURRENT_VOLUME.json"
            pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
            pointer["current_volume"]["chapter_to"] = 10
            pointer["current_volume"]["chapter_range_semantics"] = "ROLLING_DETAIL_HORIZON_NOT_VOLUME_LENGTH_QUOTA"
            pointer["next_volume"] = None
            pointer_path.write_text(json.dumps(pointer, ensure_ascii=False), encoding="utf-8")
            state = {
                "phase": "P7_CHAPTER_PRODUCTION",
                "formal_until": 9,
                "draft_until": 10,
                "chapter_production_authorized": True,
                "current_volume_id": "VOL01",
                "current_volume_ref": "L1_卷层/CURRENT_VOLUME.json",
                "current_story_stage_id": "VOL01_STAGE01",
                "current_story_stage_ref": "L2_故事阶段/VOL01_STAGE01.json",
            }
            after = _state_after_chapter(project, state, 10)
            self.assertEqual(after["formal_until"], 10)
            self.assertEqual(after["next_chapter"], "CH011")
            self.assertEqual(after["current_volume_id"], "VOL01")
            self.assertEqual(after["current_story_stage_id"], "VOL01_STAGE02")
            self.assertEqual(after["phase"], "P7_CHAPTER_PRODUCTION")
            self.assertTrue(after["chapter_production_authorized"])

    def test_volume_rollover_requires_contiguous_next_volume(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = self._project(Path(td))
            pointer_path = project / "L1_卷层/CURRENT_VOLUME.json"
            pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
            pointer["next_volume"]["chapter_from"] = 42
            pointer_path.write_text(json.dumps(pointer), encoding="utf-8")
            state = {
                "phase": "P7_CHAPTER_PRODUCTION",
                "formal_until": 40,
                "draft_until": 40,
                "current_volume_id": "VOL01",
                "current_volume_ref": "L1_卷层/CURRENT_VOLUME.json",
            }
            with self.assertRaises(PromotionFinalizeError):
                _state_after_chapter(project, state, 40)

    def test_rolling_detail_scope_allows_only_exact_closed_boundary(self) -> None:
        self.assertTrue(_next_chapter_within_scope(
            phase="P7_CHAPTER_PRODUCTION", formal_until=10, first=1, last=40,
        ))
        self.assertFalse(_next_chapter_within_scope(
            phase="P7_CHAPTER_PRODUCTION", formal_until=40, first=1, last=40,
        ))
        self.assertTrue(_next_chapter_within_scope(
            phase="P8_ROLLING_DETAIL", formal_until=40, first=1, last=40,
        ))
        self.assertFalse(_next_chapter_within_scope(
            phase="P8_ROLLING_DETAIL", formal_until=39, first=1, last=38,
        ))
        self.assertTrue(_next_chapter_within_scope(
            phase="P7_CHAPTER_PRODUCTION", formal_until=30, first=1, last=24,
            rolling_detail_horizon=True,
        ))
        self.assertFalse(_next_chapter_within_scope(
            phase="P7_CHAPTER_PRODUCTION", formal_until=30, first=1, last=24,
            rolling_detail_horizon=False,
        ))
        self.assertTrue(_next_chapter_within_scope(
            phase="P7_CHAPTER_PRODUCTION", formal_until=10, first=1, last=10,
            terminal_complete=True,
        ))
        self.assertFalse(_next_chapter_within_scope(
            phase="P7_CHAPTER_PRODUCTION", formal_until=10, first=1, last=10,
            terminal_complete=False,
        ))

    def test_four_zero_rebuild_needs_no_legacy_full_range_reviews(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = Path(td) / "novels" / "Book"
            for name in ("正文", "evidence", "章节合同", "章节授权", "章节事实账本", "提交事务", "工程元数据"):
                (project / name).mkdir(parents=True, exist_ok=True)
            for number in range(1, 11):
                chapter = f"CH{number:03d}"
                (project / "正文" / f"{chapter}_测试.md").write_text(f"第{number}章正文", encoding="utf-8")
                (project / "evidence" / chapter).mkdir(parents=True, exist_ok=True)
                (project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json").write_text("{}", encoding="utf-8")
                (project / "章节合同" / f"{chapter}_CONTRACT.json").write_text("{}", encoding="utf-8")
                (project / "章节授权" / f"{chapter}_PREWRITE_AUTHORIZATION.json").write_text("{}", encoding="utf-8")
                (project / "章节事实账本" / f"{chapter}.json").write_text("{}", encoding="utf-8")
                (project / "提交事务" / f"COMMIT_{chapter}_R1.json").write_text("{}", encoding="utf-8")
            state = {
                "project_id": "demo",
                "workflow_version": "4.0.0",
                "formal_until": 10,
                "current_volume_id": "VOL01",
                "current_story_stage_id": "VOL01_STAGE01",
            }
            _rebuild_index_and_continuity(project, state, four_zero_project=True)
            index = json.loads((project / "工程元数据/EVIDENCE_INDEX.json").read_text(encoding="utf-8"))
            continuity = json.loads((project / "工程元数据/CONTINUITY_STATE.json").read_text(encoding="utf-8"))
            self.assertIsNone(index["latest_source_review_ref"])
            self.assertEqual(index["latest_source_review_until"], 10)
            self.assertEqual(index["source_review_model"], "TEN_CHAPTER_CODEX_REVIEW")
            self.assertIsNone(continuity["last_full_range_review_ref"])
            self.assertEqual(continuity["last_full_range_review_until"], 10)
            self.assertEqual(continuity["content_review_model"], "LONG_TERM_MEMORY_PLUS_TEN_CHAPTER_CODEX_REVIEW")
            self.assertIsNone(continuity["continuity_inputs"]["content_review_sha256"])
            self.assertIsNone(continuity["continuity_inputs"]["source_review_sha256"])
            self.assertEqual(continuity["pending_fact_delta_refs"], [])

    def test_four_zero_promotion_materializes_canonical_contract_and_authorization(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project = Path(td) / "novels" / "Book"
            for name in ("章节任务", "写作授权", "章节合同", "章节授权", "evidence/CH001"):
                (project / name).mkdir(parents=True, exist_ok=True)
            contract = {
                "schema_version": "2.1",
                "workflow_version": "4.0.0",
                "project_id": "book",
                "chapter_id": "CH001",
                "contract_content_sha256": "a" * 64,
            }
            source_contract = project / "章节任务/CH001_TASK.json"
            source_contract.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
            (project / "章节合同/CH001_CONTRACT.json").write_text(
                json.dumps(contract, ensure_ascii=False), encoding="utf-8"
            )
            authorization = {
                "schema_version": "1.0",
                "workflow_version": "4.0.0",
                "project_id": "book",
                "chapter": "CH001",
                "immutable_contract_ref": "章节任务/CH001_TASK.json",
                "authorized_contract_sha256": "a" * 64,
                "write_authorized": True,
                "result": "AUTHORIZED",
            }
            (project / "写作授权/CH001_WRITE_AUTHORIZATION.json").write_text(
                json.dumps(authorization, ensure_ascii=False), encoding="utf-8"
            )
            bundle = {
                "schema_version": "3.1",
                "contract_ref": "章节任务/CH001_TASK.json",
                "authorization_ref": "写作授权/CH001_WRITE_AUTHORIZATION.json",
            }
            bundle_path = project / "evidence/CH001/CHAPTER_EVIDENCE_BUNDLE.json"
            bundle_path.write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")

            _materialize_four_zero_canonical_artifacts(
                project_root=project,
                row={
                    "chapter": "CH001",
                    "task_path": "章节任务/CH001_TASK.json",
                    "authorization_path": "写作授权/CH001_WRITE_AUTHORIZATION.json",
                },
            )

            canonical_auth = json.loads(
                (project / "章节授权/CH001_PREWRITE_AUTHORIZATION.json").read_text(encoding="utf-8")
            )
            self.assertEqual(canonical_auth["immutable_contract_ref"], "章节合同/CH001_CONTRACT.json")
            self.assertEqual(canonical_auth["authorized_contract_sha256"], "a" * 64)
            final_bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
            self.assertEqual(final_bundle["contract_ref"], "章节合同/CH001_CONTRACT.json")
            self.assertEqual(final_bundle["authorization_ref"], "章节授权/CH001_PREWRITE_AUTHORIZATION.json")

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
