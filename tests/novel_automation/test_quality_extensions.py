from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.quality_extensions import (
    ChapterInput, collect_project_requirements, isolated_review_due,
    run_quality_extensions, scan_ai_texture, validate_quality_extension_evidence,
)


def write_chapter(root: Path, directory: str, number: int, body: str) -> Path:
    path = root / directory / f"CH{number:03d}_Test.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# 第{number}章\n\n{body}\n", encoding="utf-8")
    return path


def chapter(path: Path) -> ChapterInput:
    raw = path.read_bytes()
    return ChapterInput(path.name[:5], int(path.name[2:5]), path, hashlib.sha256(raw).hexdigest(), raw.decode("utf-8"))


class TextureTests(unittest.TestCase):
    def test_prompt_leak_and_long_reuse_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repeated = "具体现场里的动作、阻力和选择持续产生后果。" * 12
            first = write_chapter(root, "草稿", 1, repeated)
            second = write_chapter(root, "草稿", 2, repeated + '\n\n"reviewer_type": "WEB_CHATGPT_CHAPTER_REVIEW"')
            report = scan_ai_texture(project_root=root, candidate_chapters=[chapter(first), chapter(second)])
            codes = {row["code"] for row in report["hard_findings"]}
            self.assertEqual(report["result"], "BLOCKED")
            self.assertIn("EXACT_PARAGRAPH_REUSE", codes)
            self.assertIn("PROMPT_LEAK_WEB_REVIEWER", codes)

    def test_fiction_body_internal_chapter_id_and_review_boundary_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_chapter(
                root, "草稿", 30,
                "他们翻到旧登记表。和CH021那张认领单很像。\n\n二十一到三十，十章了。到十章边界，先把这一整段重新审一遍。审完再去器材仓库。",
            )
            report = scan_ai_texture(project_root=root, candidate_chapters=[chapter(path)])
            codes = {row["code"] for row in report["hard_findings"]}
            self.assertEqual(report["result"], "BLOCKED")
            self.assertIn("PRODUCTION_LEAK_CHAPTER_ID", codes)
            self.assertIn("PRODUCTION_LEAK_TEN_CHAPTER_BOUNDARY", codes)

    def test_heading_chapter_number_does_not_trigger_body_purity_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "草稿/CH030_Test.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# CH030 第三十章 取件单\n\n他们翻到旧登记表，决定明天去器材仓库。\n", encoding="utf-8")
            report = scan_ai_texture(project_root=root, candidate_chapters=[chapter(path)])
            codes = {row["code"] for row in report["hard_findings"]}
            self.assertNotIn("PRODUCTION_LEAK_CHAPTER_ID", codes)

    def test_foreshadow_id_batch_modulo_and_volume_finale_leaks_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_chapter(
                root, "草稿", 25,
                "“伏笔FB-004已经闭环。”他在心里默念。\n\n全书 Batch 05 至此迎来了第一卷大圆满收官！模60大节点达成！",
            )
            report = scan_ai_texture(project_root=root, candidate_chapters=[chapter(path)])
            codes = {row["code"] for row in report["hard_findings"]}
            self.assertEqual(report["result"], "BLOCKED")
            self.assertIn("PRODUCTION_LEAK_FORESHADOW_ID", codes)
            self.assertIn("PRODUCTION_LEAK_BATCH_OR_MODULO", codes)
            self.assertIn("PRODUCTION_LEAK_VOLUME_OR_BOOK_META", codes)

    def test_warning_only_does_not_block_unless_escalated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_chapter(root, "草稿", 1, "这意味着他之所以这样做，就是因为害怕失去眼前的一切。")
            soft = scan_ai_texture(project_root=root, candidate_chapters=[chapter(path)])
            hard = scan_ai_texture(project_root=root, candidate_chapters=[chapter(path)], hard_warning_codes=["OVEREXPLAINED_EMOTION"])
            self.assertEqual(soft["result"], "PASS")
            self.assertEqual(hard["result"], "BLOCKED")

    def test_eight_consecutive_short_dialogue_paragraphs_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = "\n\n".join([f"“第{i}句。”" for i in range(8)])
            path = write_chapter(root, "草稿", 1, body)
            report = scan_ai_texture(project_root=root, candidate_chapters=[chapter(path)])
            codes = {row["code"] for row in report["hard_findings"]}
            self.assertIn("DIALOGUE_FRAGMENTATION", codes)
            self.assertEqual(report["prose_structure_metrics"]["CH001"]["max_dialogue_only_short_run"], 8)

    def test_short_qa_chain_blocks_before_eight_turns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = "\n\n".join([
                "“你去吗？”", "“不去。”", "“为什么？”", "“不想去。”", "“真的不去？”", "“真的。”",
            ])
            path = write_chapter(root, "草稿", 1, body)
            report = scan_ai_texture(project_root=root, candidate_chapters=[chapter(path)])
            codes = {row["code"] for row in report["hard_findings"]}
            self.assertIn("SHORT_QA_CHAIN", codes)

    def test_action_breaks_dialogue_chain(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = "\n\n".join([
                "“你去吗？”", "他把门卡压在桌角，没有马上回答。", "“不去。”",
                "她把已经签好的表格收回抽屉。", "“为什么？”", "“今天还有别的事。”",
                "他起身去关窗，谈话到这里已经改变了两个人的下一步安排。",
            ])
            path = write_chapter(root, "草稿", 1, body)
            report = scan_ai_texture(project_root=root, candidate_chapters=[chapter(path)])
            codes = {row["code"] for row in report["hard_findings"]}
            self.assertNotIn("DIALOGUE_FRAGMENTATION", codes)
            self.assertNotIn("SHORT_QA_CHAIN", codes)

    def test_high_dialogue_ratio_is_warning_not_standalone_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = "\n\n".join([
                "“第一句对白比较长，用来确认当前场景中的真实选择和后果，不是短问短答。”",
                "场景中的动作承担了空间和结果。",
                "“第二句对白同样较长，而且与上一句之间有叙事载体隔开，不形成纯对白链。”",
                "人物把文件交到对方手里，关系状态发生变化。",
                "“第三句对白继续推进决定，但不会因为对白比例本身被机器直接判死。”",
            ])
            path = write_chapter(root, "草稿", 1, body)
            report = scan_ai_texture(project_root=root, candidate_chapters=[chapter(path)])
            self.assertEqual(report["result"], "PASS")
            warning_codes = {row["code"] for row in report["warnings"]}
            self.assertIn("DIALOGUE_DENSITY_HIGH", warning_codes)


class RequirementTests(unittest.TestCase):
    def test_legacy_is_not_applicable_and_empty_new_directory_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(collect_project_requirements(project_root=root, manifest={})["status"], "NOT_APPLICABLE")
            (root / "项目级要求").mkdir()
            result = collect_project_requirements(project_root=root, manifest={"project_requirements": {"enabled": True}})
            self.assertEqual(result["status"], "PASS")
            self.assertTrue(result["is_empty"])

    def test_non_degradable_override_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); directory = root / "项目级要求"; directory.mkdir()
            (directory / "bad.md").write_text("ALLOW_FORCE_PUSH", encoding="utf-8")
            result = collect_project_requirements(project_root=root, manifest={"project_requirements": {"enabled": True}})
            self.assertIn("NON_DEGRADABLE_OVERRIDE_FORBIDDEN:ALLOW_FORCE_PUSH", result["blocking_reasons"])


class ScheduleTests(unittest.TestCase):
    def test_four_two_cannot_degrade_review_interval_to_ten(self) -> None:
        from scripts.novel_automation.quality_extensions import _quality_config
        config = _quality_config({"workflow_version": "4.2.0", "quality_extension": {
            "enabled": False, "stable_interval": 10, "initial_boundaries": [10],
        }}, {"workflow_version": "4.2.0"})
        self.assertTrue(config["enabled"])
        self.assertEqual(config["stable_interval"], 5)
        self.assertEqual(config["initial_boundaries"], [5])

    @staticmethod
    def item(number: int) -> ChapterInput:
        return ChapterInput(f"CH{number:03d}", number, Path(f"CH{number:03d}_x.md"), "a" * 64, "正文")

    def test_opening_exact_three_and_legacy_future_boundary(self) -> None:
        due, reason, blockers = isolated_review_due(formal_until=0, candidate_chapters=[self.item(1), self.item(2), self.item(3)], config={"enabled": True, "opening_review_required": True, "initial_boundaries": [10,20,30], "stable_interval": 20})
        self.assertTrue(due); self.assertEqual(reason, "OPENING_CH001_CH003"); self.assertFalse(blockers)
        due, reason, blockers = isolated_review_due(formal_until=49, candidate_chapters=[self.item(50)], config={"enabled": True, "opening_review_required": False, "initial_boundaries": [10,20,30], "stable_interval": 20})
        self.assertTrue(due); self.assertEqual(reason, "STABLE_BOUNDARY_CH050"); self.assertFalse(blockers)


class EndToEndTests(unittest.TestCase):
    def test_legacy_non_due_batch_needs_no_codex_and_binds_scan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_chapter(root, "草稿", 36, "现场中的对象、选择和后果彼此不同。" * 30)
            manifest = {"project_id":"legacy","formal_directory":"正文","draft_directory":"草稿","receipt_directory":"audits"}
            with patch.dict("os.environ", {"NOVEL_ISOLATED_REVIEW_COMMAND": ""}, clear=False):
                result = run_quality_extensions(project_root=root, manifest=manifest, project_state={"formal_until":35}, candidate_paths=[path])
            self.assertEqual(result.status, "PASS", result.blocking_reasons)
            self.assertEqual(validate_quality_extension_evidence(project_root=root, candidate_paths=[path], payload=result.payload), [])

    def test_quality_extension_receipt_invalidates_after_candidate_prose_change(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_chapter(root, "草稿", 36, "现场中的对象、选择和后果彼此不同。" * 30)
            manifest = {"project_id":"legacy","formal_directory":"正文","draft_directory":"草稿","receipt_directory":"audits"}
            result = run_quality_extensions(
                project_root=root,
                manifest=manifest,
                project_state={"formal_until":35},
                candidate_paths=[path],
            )
            self.assertEqual(result.status, "PASS", result.blocking_reasons)
            self.assertEqual(
                validate_quality_extension_evidence(project_root=root, candidate_paths=[path], payload=result.payload),
                [],
            )
            path.write_text("# 第36章\n\n正文已经发生变化，原质量扩展回执必须失效。\n", encoding="utf-8")
            reasons = validate_quality_extension_evidence(
                project_root=root,
                candidate_paths=[path],
                payload=result.payload,
            )
            self.assertIn("QUALITY_EXTENSION_CHAPTER_SHA_MISMATCH", reasons)

    def test_new_opening_fails_closed_without_calibrated_reviewer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); (root / "项目级要求").mkdir(); metadata = root / "工程元数据"; metadata.mkdir()
            (metadata / "CREATIVE_CORE.json").write_text(json.dumps({
                "schema_version":"1.0","project_id":"book","status":"HUMAN_CONFIRMED_LOCKED",
                "reader_promise":"持续提供具体变化","story_engine":"选择产生下一次问题",
                "unique_relationship_pressure":"需要合作但不能完全信任","irreversible_cost":"推进会损失资源",
                "distinct_win_condition":"依靠本书机制获胜","replaceability_test":{"result":"PASS"}
            }, ensure_ascii=False), encoding="utf-8")
            paths = [write_chapter(root, "草稿", n, f"第{n}章拥有不同现场、选择和长期后果。" * 25) for n in (1,2,3)]
            manifest = {"project_id":"book","formal_directory":"正文","draft_directory":"草稿","receipt_directory":"audits","quality_extension":{"enabled":True,"opening_review_required":True,"initial_boundaries":[10,20,30],"stable_interval":20},"project_requirements":{"enabled":True}}
            with patch.dict(
                "os.environ",
                {
                    "NOVEL_ISOLATED_REVIEW_COMMAND": "",
                    "NOVEL_ISOLATED_REVIEW_BREAKER_STATE": str(root / "breaker.json"),
                },
                clear=False,
            ):
                result = run_quality_extensions(project_root=root, manifest=manifest, project_state={"formal_until":0}, candidate_paths=paths)
            self.assertEqual(result.status, "BLOCKED")
            self.assertIn("ISOLATED_REVIEW_COMMAND_NOT_CONFIGURED", result.blocking_reasons)
            self.assertIn("ISOLATED_REVIEW_MAINTENANCE_REQUIRED", result.blocking_reasons)


if __name__ == "__main__":
    unittest.main()
