from __future__ import annotations

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ChineseFirstPolicyTest(unittest.TestCase):
    def test_policy_files_exist_and_future_updates_inherit(self) -> None:
        human = ROOT / "workflow/current/中文优先规范.md"
        machine = ROOT / "workflow/current/中文优先规范.json"
        current_human = ROOT / "workflow/current/当前流程.md"
        entry_template = ROOT / "workflow/current/新项目中文阅读入口.template.md"
        status_template = ROOT / "workflow/current/新项目中文状态卡.template.json"
        for path in [human, machine, current_human, entry_template, status_template]:
            self.assertTrue(path.is_file(), path.as_posix())

        policy = json.loads(machine.read_text(encoding="utf-8"))
        self.assertTrue(policy["新项目中文优先"])
        self.assertTrue(policy["未来流程必须继承"])
        self.assertTrue(policy["用户可见英文必须有中文解释"])
        self.assertTrue(policy["用户状态汇报不得只输出英文代号"])
        self.assertFalse(policy["旧项目追溯改名"])
        self.assertFalse(policy["历史证据允许改名"])
        self.assertFalse(policy["未来更新约束"]["允许因开发方便改回英文默认入口"])
        self.assertTrue(policy["未来更新约束"]["取消或弱化规范需要用户明确批准"])

    def test_version_and_current_point_to_chinese_human_entry(self) -> None:
        version = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8"))
        current = json.loads((ROOT / "CURRENT.json").read_text(encoding="utf-8"))
        self.assertEqual(version["human_entry"], "workflow/current/当前流程.md")
        self.assertEqual(version["chinese_first_policy"], "workflow/current/中文优先规范.json")
        self.assertEqual(version["chinese_first_policy_human"], "workflow/current/中文优先规范.md")
        self.assertTrue(version["chinese_first_policy_future_inheritance_required"])
        self.assertEqual(current["system"]["human_entry"], "workflow/current/当前流程.md")

    def test_new_project_policy_has_chinese_reading_entry_and_status_card(self) -> None:
        policy = json.loads((ROOT / "workflow/current/中文优先规范.json").read_text(encoding="utf-8"))
        self.assertEqual(policy["新项目中文阅读入口"], "00_中文阅读入口.md")
        self.assertEqual(policy["新项目中文核心文件"]["项目状态"], "工程元数据/项目状态.json")
        self.assertEqual(policy["新项目中文核心文件"]["项目状态卡"], "状态卡/项目状态卡.json")
        self.assertIn("BLOCKED", policy["常用状态中文"])
        self.assertIn("P7_CHAPTER_PRODUCTION", policy["常用阶段中文"])


if __name__ == "__main__":
    unittest.main()
