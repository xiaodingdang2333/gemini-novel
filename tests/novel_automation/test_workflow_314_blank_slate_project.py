import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "scripts" / "novel_quality_runtime"
if str(RUNTIME) not in sys.path:
    sys.path.insert(0, str(RUNTIME))

from validate_project_phase_gate import (  # noqa: E402
    BLANK_SLATE_P1_GATE_EFFECTIVE_AT,
    is_undecided,
    validate_creative_core,
    validate_project_bootstrap,
)


class BlankSlateWorkflow314Tests(unittest.TestCase):
    def _write_json(self, path: Path, payload: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _creative_core(self, **overrides):
        payload = {
            "schema_version": "1.0",
            "project_id": "TEST",
            "selected_direction_id": "D1",
            "status": "HUMAN_CONFIRMED_LOCKED",
            "reader_promise": "持续提供明确且可验证的核心阅读承诺",
            "story_engine": "通过人物目标与资源约束持续生成新冲突",
            "unique_relationship_pressure": "核心关系同时承担合作与不可回避的利益压力",
            "irreversible_cost": "每次关键推进都必须留下无法完全撤销的现实代价",
            "distinct_win_condition": "主角依靠本书特有机制完成阶段与终局胜利",
            "replaceability_test": {
                "result": "PASS",
                "tested_replacements": ["职业", "年代", "地点"],
                "non_replaceable_reasons": ["核心机制与人物选择互相绑定", "终局条件依赖独特关系压力"],
            },
            "confirmed_at": "2026-08-16T12:40:00+08:00",
            "genre": "现代言情",
            "subgenre": "职场悬疑",
            "main_line": "女主追查身份与利益链并重建职业信用",
            "romance_level": "轻感情线，剧情为主",
        }
        payload.update(overrides)
        return payload

    def test_exact_undecided_literal_is_recognized(self):
        self.assertTrue(is_undecided("UNDECIDED"))
        self.assertTrue(is_undecided(" undecided "))
        self.assertFalse(is_undecided("现代言情"))

    def test_project_brief_schema_documents_blank_slate_and_hard_platform(self):
        schema = json.loads((ROOT / "workflow/current/PROJECT_BRIEF.schema.json").read_text(encoding="utf-8"))
        self.assertIn("workflow_version", schema["required"])
        self.assertIn("channel", schema["properties"])
        self.assertNotIn("channel", schema["required"])  # legacy compatibility; runtime gates new projects prospectively
        self.assertEqual(schema["properties"]["target_platform"]["not"]["const"], "UNDECIDED")
        for field in ["genre", "main_line", "romance_level"]:
            self.assertEqual(schema["properties"][field]["type"], "string")

    def test_new_project_creative_core_requires_concrete_direction_fields(self):
        with tempfile.TemporaryDirectory() as td:
            project = Path(td)
            self._write_json(project / "工程元数据/CREATIVE_CORE.json", self._creative_core(genre="UNDECIDED"))
            brief = {"confirmed_at": "2026-08-16T12:40:00+08:00"}
            with self.assertRaises(SystemExit):
                validate_creative_core(project, "TEST", brief)

    def test_new_project_creative_core_passes_with_concrete_direction_fields(self):
        with tempfile.TemporaryDirectory() as td:
            project = Path(td)
            self._write_json(project / "工程元数据/CREATIVE_CORE.json", self._creative_core())
            brief = {"confirmed_at": "2026-08-16T12:40:00+08:00"}
            validate_creative_core(project, "TEST", brief)

    def test_pre_gate_project_keeps_legacy_creative_core_compatibility(self):
        with tempfile.TemporaryDirectory() as td:
            project = Path(td)
            legacy = self._creative_core()
            for field in ["genre", "subgenre", "main_line", "romance_level"]:
                legacy.pop(field)
            self._write_json(project / "工程元数据/CREATIVE_CORE.json", legacy)
            brief = {"confirmed_at": "2026-08-15T12:00:00+08:00"}
            validate_creative_core(project, "TEST", brief)

    def test_bootstrap_binds_project_brief_sha_and_detects_later_rewrite(self):
        self.assertEqual(BLANK_SLATE_P1_GATE_EFFECTIVE_AT.isoformat(), "2026-08-16T12:36:00+08:00")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project = root / "novels" / "TEST"
            project.mkdir(parents=True)
            (project / "项目级要求").mkdir()

            brief = {
                "project_id": "TEST",
                "workflow_version": "3.1.4",
                "channel": "女频",
                "genre": "UNDECIDED",
                "target_platform": "番茄小说",
                "minimum_word_count": 800000,
                "main_line": "UNDECIDED",
                "romance_level": "UNDECIDED",
                "forbidden_elements": ["降智反派"],
                "success_definition": ["强代入感"],
                "human_confirmed": True,
                "confirmed_at": "2026-08-16T12:40:00+08:00",
            }
            brief_path = project / "工程元数据/PROJECT_BRIEF.json"
            self._write_json(brief_path, brief)
            brief_sha = hashlib.sha256(brief_path.read_bytes()).hexdigest()

            state = {"project_id": "TEST"}
            static = {"project_id": "TEST"}
            self._write_json(project / "工程元数据/PROJECT_STATE.json", state)
            self._write_json(project / "00_PROJECT.json", static)
            self._write_json(project / "状态卡/PROJECT_STATUS_CARD.json", {"project_id": "TEST"})
            receipt = {
                "schema_version": "1.0",
                "workflow_version": "3.1.4",
                "project_id": "TEST",
                "project_path": "novels/TEST",
                "status": "PASS",
                "registered": True,
                "registry_ref": "workflow/PROJECT_REGISTRY.json",
                "static_project_ref": "00_PROJECT.json",
                "project_state_ref": "工程元数据/PROJECT_STATE.json",
                "project_brief_ref": "工程元数据/PROJECT_BRIEF.json",
                "status_card_ref": "状态卡/PROJECT_STATUS_CARD.json",
                "project_requirements_dir": "项目级要求",
                "human_confirmation_at": brief["confirmed_at"],
                "materialized_at": "2026-08-16T12:41:00+08:00",
                "project_brief_sha256": brief_sha,
            }
            self._write_json(project / "工程元数据/PROJECT_BOOTSTRAP_RECEIPT.json", receipt)
            registry_record = {
                "project_path": "novels/TEST",
                "project_state_ref": "novels/TEST/工程元数据/PROJECT_STATE.json",
                "project_status": "PROVISIONAL_RESEARCH",
            }

            self.assertTrue(validate_project_bootstrap(
                root=root,
                project=project,
                registry_record=registry_record,
                project_id="TEST",
                project_version="3.1.4",
                brief=brief,
                state=state,
                static=static,
            ))

            brief["genre"] = "现代言情"
            self._write_json(brief_path, brief)
            with self.assertRaises(SystemExit):
                validate_project_bootstrap(
                    root=root,
                    project=project,
                    registry_record=registry_record,
                    project_id="TEST",
                    project_version="3.1.4",
                    brief=brief,
                    state=state,
                    static=static,
                )


if __name__ == "__main__":
    unittest.main()
