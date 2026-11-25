from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.novel_automation.chapter_title_gate import (
    analyze_directory_rhythm,
    run_chapter_title_gate,
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ChapterTitleGateTests(unittest.TestCase):
    def make_candidate(self, root: Path, number: int = 1, title: str = "错了一格") -> Path:
        draft = root / "草稿" / f"CH{number:03d}_{title}.md"
        draft.parent.mkdir(parents=True, exist_ok=True)
        text = f"# 第{number}章 {title}\n\n编号机突然多跳了一位，所有人不得不停下来重新核对。\n"
        draft.write_text(text, encoding="utf-8")
        return draft

    def make_receipt(
        self,
        root: Path,
        draft: Path,
        *,
        project_id: str = "demo",
        score_total: int = 90,
        recent_titles: list[dict[str, str]] | None = None,
    ) -> Path:
        chapter = draft.name[:5]
        final_title = draft.stem.split("_", 1)[1]
        text = draft.read_text(encoding="utf-8")
        candidates = [
            {"title": final_title, "type": "极短异常型", "anchor": "编号机突然多跳一位"},
            {"title": "编号错了", "type": "事件型", "anchor": "编号发生错误"},
            {"title": "为什么多了一格？", "type": "疑问型", "anchor": "编号机异常跳格"},
            {"title": "只差1格", "type": "数字结果型", "anchor": "编号只差一格"},
            {"title": "小夫停下了", "type": "人物动作型", "anchor": "小夫停止流程核对"},
            {"title": "一格，反而全停了", "type": "反差型", "anchor": "微小错误导致全停"},
            {"title": "第一次全员返工", "type": "阶段里程碑型", "anchor": "首次全员重新核对"},
            {"title": "“先别动！”", "type": "台词语气型", "anchor": "异常后立刻停手"},
        ]
        score = {
            "truth_match": 23,
            "click_interest": 18,
            "specificity": 14,
            "chapter_distinctiveness": 14,
            "concise_naturalness": 9,
            "spoiler_control": 8,
            "book_tone_fit": 4,
        }
        current = sum(score.values())
        score["truth_match"] += score_total - current
        score["total"] = score_total
        payload = {
            "schema_version": "1.0",
            "project_id": project_id,
            "chapter": chapter,
            "prose_sha256": sha256(draft),
            "working_title": "编号机异常",
            "final_title": final_title,
            "title_candidates": candidates,
            "selected_candidate_index": 0,
            "selected_title_type": "极短异常型",
            "title_anchor": "编号机突然多跳一位",
            "recent_titles": recent_titles or [],
            "hard_gates": {
                "truthful_to_chapter": True,
                "no_clickbait_fabrication": True,
                "no_severe_spoiler": True,
                "non_placeholder": True,
                "distinct_from_recent": True,
                "has_content_anchor": True,
                "platform_safe": True,
            },
            "score": score,
            "review_result": "PASS",
            "review_execution": {
                "full_text_read": True,
                "source_byte_count": len(draft.read_bytes()),
                "source_line_count": len(text.splitlines()),
                "review_session_id": "web-title-review-demo-0001",
            },
            "reviewed_at": datetime.now(timezone.utc).isoformat(),
        }
        path = root / "章节审查" / f"{chapter}_TITLE_REVIEW.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return path

    def test_missing_title_receipt_blocks_four_zero_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            draft = self.make_candidate(root)
            result = run_chapter_title_gate(
                project_root=root,
                project_id="demo",
                candidate_paths=[draft],
                formal_directory="正文",
                formal_until=0,
            )
            self.assertEqual(result["status"], "BLOCKED")
            self.assertIn("TITLE_REVIEW_MISSING:CH001", result["blocking_reasons"])

    def test_valid_hash_bound_title_receipt_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            draft = self.make_candidate(root)
            self.make_receipt(root, draft)
            result = run_chapter_title_gate(
                project_root=root,
                project_id="demo",
                candidate_paths=[draft],
                formal_directory="正文",
                formal_until=0,
            )
            self.assertEqual(result["status"], "PASS", result["blocking_reasons"])
            self.assertEqual(result["chapters"][0]["score_total"], 90)

    def test_prose_change_invalidates_title_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            draft = self.make_candidate(root)
            self.make_receipt(root, draft)
            draft.write_text(draft.read_text(encoding="utf-8") + "\n正文后来被修改。\n", encoding="utf-8")
            result = run_chapter_title_gate(
                project_root=root,
                project_id="demo",
                candidate_paths=[draft],
                formal_directory="正文",
                formal_until=0,
            )
            self.assertIn("TITLE_REVIEW_PROSE_SHA_MISMATCH:CH001", result["blocking_reasons"])

    def test_suneo_old_directory_warns_but_new_directory_clears_summary_marker_risk(self) -> None:
        old = [
            "这么好的东西为什么只能拿来玩",
            "道具不能卖那就卖结果",
            "六个人先吵成了一团",
            "大家先问的是会不会丢",
            "编号机跳了一格",
            "七个问题不是一张表",
            "现场不是白板",
            "先别解释",
            "今天先不收钱",
            "维护窗多了一行字",
        ]
        new = [
            "道具不该这么玩",
            "那就只卖结果",
            "第一次会议就吵翻了",
            "东西会丢吗？",
            "错了一格",
            "七个漏洞",
            "人一多就乱",
            "先找到相机再说",
            "今天不收钱",
            "未来留下了记录",
        ]
        old_result = analyze_directory_rhythm(old)
        new_result = analyze_directory_rhythm(new)
        self.assertIn("TITLE_DIRECTORY_SUMMARY_MARKER_CONCENTRATION", old_result["warnings"])
        self.assertNotIn("TITLE_DIRECTORY_SUMMARY_MARKER_CONCENTRATION", new_result["warnings"])
        self.assertGreaterEqual(new_result["type_count"], 3)

    def test_five_title_same_comma_skeleton_is_hard_blocked(self) -> None:
        titles = [
            "这笔债，我自己借",
            "第一次，打到三丈外",
            "气海到了，身体还没全到",
            "这一掌，来得正是时候",
            "气海还有力，招却短了",
        ]
        result = analyze_directory_rhythm(titles)
        self.assertTrue(any(code.startswith("TITLE_DIRECTORY_COMMA_TEMPLATE_CONCENTRATION") for code in result["blocking_reasons"]))

    def test_comma_template_with_question_or_exclamation_endings_is_hard_blocked(self) -> None:
        titles = [
            "新的机器人，反而不值钱",
            "会走重要，还是名字重要？",
            "九百円，修回原来的旧",
            "只让坏掉的地方变新",
            "四十件旧货，只接五件！",
        ]
        result = analyze_directory_rhythm(titles)
        self.assertTrue(any(
            code.startswith("TITLE_DIRECTORY_COMMA_TEMPLATE_CONCENTRATION")
            for code in result["blocking_reasons"]
        ))

    def test_gian_style_five_declarative_recap_titles_are_hard_blocked(self) -> None:
        titles = [
            "运动会终于开赛！",
            "三种声音一起响了",
            "那顶帽子换了个人戴",
            "折叠桌下绑着一袋加油卡",
            "闭幕箱里的旗杆都贴着R-2",
        ]
        result = analyze_directory_rhythm(titles)
        self.assertTrue(any(
            code.startswith("TITLE_DIRECTORY_DECLARATIVE_TEMPLATE_CONCENTRATION")
            for code in result["blocking_reasons"]
        ))
        self.assertIn("TITLE_DIRECTORY_CLOSED_SUMMARY_CONCENTRATION", result["warnings"])

    def test_frozen_declarative_prefix_does_not_block_new_hook_break(self) -> None:
        titles = [
            "三种声音一起响了",
            "那顶帽子换了个人戴",
            "折叠桌下绑着一袋加油卡",
            "闭幕箱里的旗杆都贴着R-2",
            "第七码柜等的是谁？",
        ]
        result = analyze_directory_rhythm(titles, protected_prefix_count=4)
        self.assertFalse(any(
            code.startswith("TITLE_DIRECTORY_DECLARATIVE_TEMPLATE_CONCENTRATION")
            for code in result["blocking_reasons"]
        ))

    def test_new_title_continuing_frozen_declarative_prefix_is_blocked(self) -> None:
        titles = [
            "三种声音一起响了",
            "那顶帽子换了个人戴",
            "折叠桌下绑着一袋加油卡",
            "闭幕箱里的旗杆都贴着R-2",
            "百货店终于接上R-2",
        ]
        result = analyze_directory_rhythm(titles, protected_prefix_count=4)
        self.assertTrue(any(
            code.startswith("TITLE_DIRECTORY_DECLARATIVE_TEMPLATE_CONCENTRATION")
            for code in result["blocking_reasons"]
        ))

    def test_hook_sources_can_vary_without_declarative_block(self) -> None:
        titles = [
            "谁在替R-2收货？",
            "柜门后那只红皮箱",
            "“这不是我们录的”",
            "明明在打折，队伍却往外走",
            "胖虎把麦克风递了回去",
        ]
        result = analyze_directory_rhythm(titles)
        self.assertFalse(any(
            code.startswith("TITLE_DIRECTORY_DECLARATIVE_TEMPLATE_CONCENTRATION")
            for code in result["blocking_reasons"]
        ))
        self.assertGreaterEqual(result["surface_family_count"], 4)

    def test_dialogue_and_embedded_numbers_do_not_collapse_into_numeric_structure(self) -> None:
        titles = [
            "折叠桌下绑着一袋加油卡",
            "闭幕箱里的旗杆都贴着R-2",
            "第七码柜等的是谁？",
            "“这句我只答应播三天”",
            "九折牌前没人伸手",
        ]
        result = analyze_directory_rhythm(titles, protected_prefix_count=2)
        self.assertFalse(any(
            code.startswith("TITLE_DIRECTORY_STRUCTURE_CONCENTRATION")
            for code in result["blocking_reasons"]
        ))

    def test_varied_five_title_structures_are_not_blocked(self) -> None:
        titles = [
            "今天圆满，今晚破阶",
            "一夜成海",
            "有力，送不出去",
            "黑磁谷里的第一战",
            "两个时辰以后",
        ]
        result = analyze_directory_rhythm(titles)
        self.assertEqual(result["blocking_reasons"], [])
        self.assertGreaterEqual(result["structure_type_count"], 3)

    def test_periodic_punctuation_cycle_and_who_question_repetition_are_hard_blocked(self) -> None:
        titles = [
            "白发小厮",
            "谁敢扣饷？",
            "“第一封信”",
            "火刑柱前！",
            "断骨女囚",
            "掌管冷库",
            "谁在撒谎？",
            "“挑断它”",
            "尸变！",
            "第二封信",
            "零号暗室",
            "谁在敲门？",
        ]
        result = analyze_directory_rhythm(titles)
        self.assertTrue(any(
            code.startswith("TITLE_DIRECTORY_PERIODIC_PUNCTUATION_CYCLE")
            for code in result["blocking_reasons"]
        ))
        self.assertTrue(any(
            code.startswith("TITLE_DIRECTORY_WHO_QUESTION_REPETITION")
            for code in result["blocking_reasons"]
        ))

    def test_uniform_seven_char_title_length_is_hard_blocked(self) -> None:
        titles = [
            "城隍庙里香灰白",
            "七月半水陆法会",
            "砸穿金身无正神",
            "活吞白骨老观主",
            "三百伏魔骑压境",
        ]
        result = analyze_directory_rhythm(titles)
        self.assertTrue(any(
            code.startswith("TITLE_DIRECTORY_WINDOW_LENGTH_CONCENTRATION")
            for code in result["blocking_reasons"]
        ))


if __name__ == "__main__":
    unittest.main()
