from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from scripts.novel_quality_runtime.workflow_common import project_workflow_version
from scripts.novel_quality_runtime.apply_four_zero_project_migration import (
    FourZeroMigrationError,
    apply_four_zero_migration,
    build_four_zero_migration_payloads,
)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class ExplicitFourZeroMigrationTests(unittest.TestCase):
    def _fixture(self, root: Path) -> tuple[Path, str]:
        project_path = "novels/demo"
        project = root / project_path
        for directory in ("工程元数据", "草稿", "正文", "章节审查", "audits"):
            (project / directory).mkdir(parents=True, exist_ok=True)

        write_json(root / "VERSION.json", {
            "canonical_workflow_version": "4.0.0",
            "effective_ruleset_id": "NOVEL_WORKFLOW_4_0_0_TEST_RULESET",
        })
        write_json(project / "工程元数据/PROJECT_STATE.json", {
            "schema_version": "1.0",
            "state_model": "SINGLE_DYNAMIC_SOURCE",
            "project_id": "demo",
            "workflow_version": "3.1.4",
            "ruleset_id": "NOVEL_WORKFLOW_3_1_4_TEST",
            "formal_until": 0,
        })
        write_json(project / "工程元数据/AUTOMATION_MANIFEST.json", {
            "schema_version": "1.0",
            "project_id": "demo",
            "project_path": project_path,
            "workflow_version": "3.1.4",
            "draft_directory": "草稿",
            "formal_directory": "正文",
            "language": "zh-CN",
            "validation_profile": "chinese-commercial-fiction",
            "semantic_review_executor": "SERVER_CODEX",
            "artifact_layout": {
                "review_receipt": {
                    "directories": ["章节审查"],
                    "patterns": ["{chapter}_GIT_REVIEW_RECEIPT.json"],
                }
            },
        })

        for number in range(1, 4):
            chapter = f"CH{number:03d}"
            draft = project / "草稿" / f"{chapter}_测试.md"
            draft.write_text(
                f"# 第{number}章\n\n这一章已经完成，并产生可验证的历史事实变化。\n",
                encoding="utf-8",
            )
            draft_sha = hashlib.sha256(draft.read_bytes()).hexdigest()
            now = datetime(2026, 9, 1, 12, number, tzinfo=timezone.utc)
            started = now - timedelta(minutes=2)
            dimensions = {}
            for index, name in enumerate((
                "native_language_quality",
                "continuity",
                "character_consistency",
                "pacing_and_paid_hook",
                "creative_craft",
                "source_contamination",
                "originality_risk",
                "chinese_readability",
                "platform_readability",
            )):
                dimensions[name] = {
                    "result": "PASS",
                    "findings": [f"维度{name}已完整检查，第{number}章证据编号{index}明确且不重复。"],
                }
            draft_bytes = draft.read_bytes()
            write_json(project / "章节审查" / f"{chapter}_GIT_REVIEW_RECEIPT.json", {
                "schema_version": "2.1",
                "project_id": "demo",
                "chapter": chapter,
                "draft_sha256": draft_sha,
                "draft_byte_count": len(draft_bytes),
                "reviewer_type": "SERVER_CODEX_CHAPTER_REVIEW",
                "review_result": "PASS",
                "reviewed_at": now.isoformat(),
                "review_execution": {
                    "full_text_read": True,
                    "started_at": started.isoformat(),
                    "completed_at": now.isoformat(),
                    "source_byte_count": len(draft_bytes),
                    "source_line_count": len(draft_bytes.decode("utf-8").splitlines()),
                    "review_session_id": f"migration-history-review-{number:04d}",
                },
                "dimensions": dimensions,
                "fact_delta": {
                    "facts_added": [f"第{number}章已经建立历史事实"],
                    "debts_opened": [],
                    "debts_resolved": [],
                    "character_state_changes": [],
                    "relationship_state_changes": [],
                },
                "findings": [f"第{number}章历史审核已经逐项核对正文、连续性与原创风险。"],
                "owner_approval": {"status": "NOT_REQUIRED"},
            })
        return project, project_path

    def test_explicit_migration_preserves_first_three_and_initializes_four_zero_memory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project, project_path = self._fixture(root)
            manifest_path = project / "工程元数据/AUTOMATION_MANIFEST.json"
            manifest_before = manifest_path.read_bytes()
            prose_before = {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted((project / "草稿").glob("CH*.md"))
            }

            receipt = apply_four_zero_migration(
                repo_root=root,
                project_path=project_path,
                confirmed=True,
            )

            self.assertEqual(receipt["result"], "PASS")
            self.assertEqual(receipt["from_workflow_version"], "3.1.4")
            self.assertEqual(receipt["to_workflow_version"], "4.0.0")
            self.assertEqual(receipt["from_workflow"], "3.1.4")
            self.assertEqual(receipt["to_workflow"], "4.0.0")
            self.assertFalse(receipt["story_change"])
            self.assertEqual(receipt["migration_boundary"]["last_historical_chapter"], "CH003")
            self.assertEqual(receipt["server_intelligent_review_calls"], 0)
            self.assertTrue(receipt["historical_review_reused"])
            self.assertFalse(receipt["historical_prose_mutation"])
            self.assertEqual(manifest_path.read_bytes(), manifest_before)

            state = json.loads((project / "工程元数据/PROJECT_STATE.json").read_text(encoding="utf-8"))
            self.assertEqual(state["workflow_version"], "3.1.4")
            self.assertEqual(state["workflow_migration_version"], "4.0.0")
            self.assertEqual(project_workflow_version(state=state), "4.0.0")
            self.assertEqual(state["draft_until"], 3)
            self.assertEqual(state["migration_boundary"]["last_historical_chapter"], "CH003")
            self.assertEqual(state["migration_boundary"]["first_current_workflow_chapter"], "CH004")
            self.assertTrue(state["migration_boundary"]["historical_body_mutation_forbidden"])

            long_term = json.loads((project / "工程元数据/长期记忆.json").read_text(encoding="utf-8"))
            self.assertEqual(long_term["formal_until"], 0)
            self.assertEqual(long_term["history_index"], [])

            working = json.loads((project / "工程元数据/批次工作记忆.json").read_text(encoding="utf-8"))
            self.assertEqual([row["chapter"] for row in working["chapters"]], ["CH001", "CH002", "CH003"])
            for row in working["chapters"]:
                self.assertEqual(row["review_origin"], "HISTORICAL_PRESERVED")
                self.assertEqual(row["review_result"], "PASS")
                self.assertEqual(len(row["fact_delta"]), 13)
                self.assertEqual(row["fact_delta"]["knowledge_changes"], [])
                self.assertEqual(row["fact_delta"]["causal_links_added"], [])

            prose_after = {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted((project / "草稿").glob("CH*.md"))
            }
            self.assertEqual(prose_after, prose_before)

    def test_current_410_runtime_migrates_to_410_without_rewriting_history(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project, project_path = self._fixture(root)
            write_json(root / "VERSION.json", {
                "canonical_workflow_version": "4.1.0",
                "effective_ruleset_id": "NOVEL_WORKFLOW_4_1_0_TEST_RULESET",
            })
            prose_before = {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted((project / "草稿").glob("CH*.md"))
            }
            receipt = apply_four_zero_migration(
                repo_root=root, project_path=project_path, confirmed=True
            )
            self.assertEqual(receipt["to_workflow_version"], "4.1.0")
            state = json.loads((project / "工程元数据/PROJECT_STATE.json").read_text(encoding="utf-8"))
            self.assertEqual(state["workflow_version"], "3.1.4")
            self.assertEqual(state["workflow_migration_version"], "4.1.0")
            self.assertEqual(state["ruleset_id"], "NOVEL_WORKFLOW_4_1_0_TEST_RULESET")
            self.assertEqual(state["migration_boundary"]["last_historical_chapter"], "CH003")
            prose_after = {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted((project / "草稿").glob("CH*.md"))
            }
            self.assertEqual(prose_after, prose_before)
            self.assertTrue((project / "audits/WORKFLOW_MIGRATION_3_1_4_TO_4_1_0_EXPLICIT.json").is_file())

    def test_confirmation_is_mandatory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, project_path = self._fixture(root)
            with self.assertRaisesRegex(
                FourZeroMigrationError,
                "EXPLICIT_FOUR_ZERO_MIGRATION_CONFIRMATION_REQUIRED",
            ):
                build_four_zero_migration_payloads(
                    repo_root=root,
                    project_path=project_path,
                    confirmed=False,
                )

    def test_non_ten_formal_boundary_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project, project_path = self._fixture(root)
            state_path = project / "工程元数据/PROJECT_STATE.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["formal_until"] = 3
            write_json(state_path, state)
            with self.assertRaisesRegex(
                FourZeroMigrationError,
                "FOUR_ZERO_MIGRATION_REQUIRES_FORMAL_TEN_BOUNDARY:3",
            ):
                build_four_zero_migration_payloads(
                    repo_root=root,
                    project_path=project_path,
                    confirmed=True,
                )


if __name__ == "__main__":
    unittest.main()
