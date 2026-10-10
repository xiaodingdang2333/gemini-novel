from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.isolated_review import _build_review_packet
from scripts.novel_automation.isolated_review_resilience import (
    _acquire_global_review_lock,
    _acquire_review_lock,
    _metadata,
    _release_review_lock,
    _reviewer_runtime_fingerprint,
    _warning_only_normalized_evidence,
    run_resilient_isolated_review,
)
from scripts.novel_automation.quality_extension_common import ChapterInput
from scripts.novel_automation.quality_extensions import validate_quality_extension_evidence


def make_chapter(root: Path, number: int, body: str = "测试正文") -> ChapterInput:
    path = root / f"CH{number:03d}_Test.md"
    path.write_text(f"# CH{number:03d}\n\n{body}\n", encoding="utf-8")
    raw = path.read_bytes()
    return ChapterInput(
        f"CH{number:03d}",
        number,
        path,
        hashlib.sha256(raw).hexdigest(),
        raw.decode("utf-8"),
    )


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class IsolatedReviewSingleInstanceLockTests(unittest.TestCase):
    def test_same_project_and_range_cannot_run_twice(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            chapters=[make_chapter(root, n) for n in range(1,6)]
            lock_dir=root/"locks"
            with patch.dict(os.environ, {"NOVEL_ISOLATED_REVIEW_LOCK_DIR": str(lock_dir)}, clear=False):
                first=_acquire_review_lock(chapters=chapters,requirements={"project_id":"BOOK-A"})
                self.assertIsNotNone(first)
                try:
                    second=_acquire_review_lock(chapters=chapters,requirements={"project_id":"BOOK-A"})
                    self.assertIsNone(second)
                finally:
                    _release_review_lock(first)
                third=_acquire_review_lock(chapters=chapters,requirements={"project_id":"BOOK-A"})
                self.assertIsNotNone(third)
                _release_review_lock(third)

    def test_same_range_different_projects_do_not_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            chapters=[make_chapter(root, n) for n in range(1,6)]
            lock_dir=root/"locks"
            with patch.dict(os.environ, {"NOVEL_ISOLATED_REVIEW_LOCK_DIR": str(lock_dir)}, clear=False):
                first=_acquire_review_lock(chapters=chapters,requirements={"project_id":"BOOK-A"})
                second=_acquire_review_lock(chapters=chapters,requirements={"project_id":"BOOK-B"})
                self.assertIsNotNone(first)
                self.assertIsNotNone(second)
                _release_review_lock(second)
                _release_review_lock(first)

    def test_global_lock_is_exclusive_per_novel_not_across_novels(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            chapters=[make_chapter(root, n) for n in range(1,6)]
            global_lock=root/"global.lock"
            with patch.dict(os.environ, {"NOVEL_ISOLATED_REVIEW_GLOBAL_LOCK_PATH": str(global_lock)}, clear=False):
                first=_acquire_global_review_lock(chapters=chapters,requirements={"project_id":"BOOK-A"})
                self.assertIsNotNone(first)
                try:
                    same_book=_acquire_global_review_lock(chapters=chapters,requirements={"project_id":"BOOK-A"})
                    self.assertIsNone(same_book)
                    second=_acquire_global_review_lock(chapters=chapters,requirements={"project_id":"BOOK-B"})
                    self.assertIsNotNone(second)
                    _release_review_lock(second)
                finally:
                    _release_review_lock(first)
                third=_acquire_global_review_lock(chapters=chapters,requirements={"project_id":"BOOK-B"})
                self.assertIsNotNone(third)
                _release_review_lock(third)

    def test_resilient_review_returns_global_busy_without_invoking_model(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            chapters=[make_chapter(root, n) for n in range(1,6)]
            global_lock=root/"global.lock"
            env={
                "NOVEL_ISOLATED_REVIEW_GLOBAL_LOCK_PATH": str(global_lock),
                "NOVEL_ISOLATED_REVIEW_LOCK_DIR": str(root/"locks"),
            }
            with patch.dict(os.environ, env, clear=False):
                first=_acquire_global_review_lock(chapters=chapters,requirements={"project_id":"BOOK-A"})
                self.assertIsNotNone(first)
                try:
                    with patch("scripts.novel_automation.isolated_review_resilience.run_isolated_review") as mocked:
                        reasons,evidence=run_resilient_isolated_review(
                            project_root=root,
                            chapters=chapters,
                            requirements={"project_id":"BOOK-A"},
                            receipt_directory="audits",
                            review_reason="TEST",
                            four_zero_project=True,
                        )
                    self.assertEqual(reasons,["REVIEW_GLOBAL_BUSY"])
                    self.assertIsNone(evidence)
                    mocked.assert_not_called()
                finally:
                    _release_review_lock(first)


class FourZeroHistoricalContextTests(unittest.TestCase):
    def test_four_zero_packet_binds_long_range_context_and_only_targeted_old_prose(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            formal = root / "正文"
            formal.mkdir()
            ordinary_fact = formal / "CH001_普通事实.md"
            unindexed = formal / "CH002_无关旧章.md"
            targeted = formal / "CH003_伏笔旧章.md"
            ordinary_fact.write_text("# 第一章\n\n普通事实来源。\n", encoding="utf-8")
            unindexed.write_text("# 第二章\n\n不应进入资料包。\n", encoding="utf-8")
            targeted.write_text("# 第三章\n\n未回收伏笔来源。\n", encoding="utf-8")

            metadata_dir = root / "工程元数据"
            metadata_dir.mkdir()
            write_json(metadata_dir / "长期记忆.json", {
                "schema_version": "1.0",
                "project_id": "book",
                "formal_until": 10,
                "facts": ["第一章的重要事实"],
                "character_states": [],
                "relationships": [],
                "knowledge_boundaries": [],
                "open_tasks": [],
                "open_debts": [],
                "foreshadowing": ["第三章尚未回收的伏笔"],
                "promises": [],
                "causal_chains": [],
                "history_index": [
                    {
                        "section": "facts",
                        "memory_item": "第一章的重要事实",
                        "chapter_refs": ["CH001"],
                    },
                    {
                        "section": "foreshadowing",
                        "memory_item": "第三章尚未回收的伏笔",
                        "chapter_refs": ["CH003"],
                    },
                ],
            })
            write_json(metadata_dir / "批次工作记忆.json", {
                "schema_version": "1.0",
                "project_id": "book",
                "base_formal_until": 10,
                "chapters": [],
            })
            write_json(metadata_dir / "PROJECT_STATE.json", {
                "project_id": "book",
                "formal_until": 10,
                "current_volume_ref": "L1_卷层/卷一.md",
                "current_story_stage_ref": "L2_故事阶段/阶段二.json",
            })
            (root / "全书总纲.md").write_text("# 全书总纲\n", encoding="utf-8")
            (root / "L1_卷层").mkdir()
            (root / "L1_卷层/卷一.md").write_text("# 当前卷\n", encoding="utf-8")
            (root / "L2_故事阶段").mkdir()
            write_json(root / "L2_故事阶段/阶段二.json", {"chapter_range": {"from": 11, "to": 20}})
            write_json(root / "audits/ISOLATED_CODEX_REVIEW_CH001_CH010.json", {
                "result": "PASS",
                "range": "CH001_CH010",
                "conclusion": "上一轮十章审核通过",
            })

            chapters = [make_chapter(root, number, f"第{number}章候选正文") for number in range(11, 21)]
            packet = root / "packet"
            packet.mkdir()
            packet_metadata = _build_review_packet(
                project_root=root,
                chapters=chapters,
                requirements={"is_empty": True, "source_files": [], "requirements_sha256": "b" * 64},
                review_reason="BOUNDARY_CH020",
                receipt_directory="audits",
                temp_root=packet,
                four_zero_project=True,
                formal_directory="正文",
            )
            refs = {row["source_ref"] for row in packet_metadata["context_files"]}
            self.assertEqual(packet_metadata["historical_prose_refs"], ["正文/CH003_伏笔旧章.md"])
            self.assertIn("正文/CH003_伏笔旧章.md", refs)
            self.assertNotIn("正文/CH001_普通事实.md", refs)
            self.assertNotIn("正文/CH002_无关旧章.md", refs)
            self.assertIn("工程元数据/长期记忆.json", refs)
            self.assertIn("工程元数据/批次工作记忆.json", refs)
            self.assertIn("全书总纲.md", refs)
            self.assertIn("L1_卷层/卷一.md", refs)
            self.assertIn("L2_故事阶段/阶段二.json", refs)
            self.assertNotIn("audits/ISOLATED_CODEX_REVIEW_CH001_CH010.json", refs)

            legacy_packet = root / "legacy-packet"
            legacy_packet.mkdir()
            legacy_metadata = _build_review_packet(
                project_root=root,
                chapters=chapters,
                requirements={"is_empty": True, "source_files": [], "requirements_sha256": "b" * 64},
                review_reason="BOUNDARY_CH020",
                receipt_directory="audits",
                temp_root=legacy_packet,
                four_zero_project=False,
                formal_directory="正文",
            )
            self.assertEqual(legacy_metadata["historical_prose_refs"], [])
            legacy_refs = {row["source_ref"] for row in legacy_metadata["context_files"]}
            self.assertNotIn("正文/CH003_伏笔旧章.md", legacy_refs)


    def test_pending_rewrite_excludes_future_legacy_memory_and_prose(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            formal = root / "正文"; formal.mkdir()
            (formal / "CH003_已确认伏笔.md").write_text("# 第三章\n\n旧伏笔。\n", encoding="utf-8")
            (formal / "CH021_待重写旧稿.md").write_text("# 第二十一章\n\n位置板旧线。\n", encoding="utf-8")
            metadata = root / "工程元数据"; metadata.mkdir()
            write_json(metadata / "长期记忆.json", {
                "schema_version": "1.0", "project_id": "book", "formal_until": 40,
                "facts": ["前三章事实", "位置板旧事实"],
                "character_states": [], "relationships": [], "knowledge_boundaries": [],
                "open_tasks": [], "open_debts": [],
                "foreshadowing": ["第三章伏笔", "第二十一章旧伏笔"],
                "promises": [], "causal_chains": [],
                "history_index": [
                    {"section": "facts", "memory_item": "前三章事实", "chapter_refs": ["CH003"]},
                    {"section": "facts", "memory_item": "位置板旧事实", "chapter_refs": ["CH021"]},
                    {"section": "foreshadowing", "memory_item": "第三章伏笔", "chapter_refs": ["CH003"]},
                    {"section": "foreshadowing", "memory_item": "第二十一章旧伏笔", "chapter_refs": ["CH021"]},
                ],
            })
            write_json(metadata / "批次工作记忆.json", {
                "schema_version": "1.0", "project_id": "book", "base_formal_until": 40, "chapters": [],
            })
            write_json(metadata / "PROJECT_STATE.json", {
                "project_id": "book", "formal_until": 40, "legacy_rewrite_pending_from": 16,
                "current_story_stage_id": "VOL01_STAGE05",
                "current_story_stage_ref": "L2_故事阶段/VOL01_STAGE05.json",
            })
            (root / "L2_故事阶段").mkdir()
            write_json(root / "L2_故事阶段/VOL01_STAGE05.json", {"chapter_range": {"from": 41, "to": 48}})
            chapters = [make_chapter(root, n, f"第{n}章候选正文") for n in range(16, 21)]
            packet = root / "packet"; packet.mkdir()
            metadata_out = _build_review_packet(
                project_root=root, chapters=chapters,
                requirements={"is_empty": True, "source_files": [], "requirements_sha256": "b" * 64},
                review_reason="QUALITY_POLICY_REBASELINE:test:CH016_CH020",
                receipt_directory="audits", temp_root=packet,
                four_zero_project=True, formal_directory="正文",
            )
            refs = {row["source_ref"] for row in metadata_out["context_files"]}
            self.assertIn("正文/CH003_已确认伏笔.md", refs)
            self.assertNotIn("正文/CH021_待重写旧稿.md", refs)
            self.assertNotIn("L2_故事阶段/VOL01_STAGE05.json", refs)
            memory_row = next(row for row in metadata_out["context_files"] if row["source_ref"] == "工程元数据/长期记忆.json")
            memory_payload = json.loads((packet / memory_row["packet_file"]).read_text(encoding="utf-8"))
            self.assertEqual(memory_payload["facts"], ["前三章事实"])
            self.assertEqual(memory_payload["foreshadowing"], ["第三章伏笔"])
            self.assertTrue(memory_payload["review_context_rewrite_filter"]["future_legacy_memory_excluded"])
            self.assertEqual(
                memory_row["sha256"],
                hashlib.sha256((packet / memory_row["packet_file"]).read_bytes()).hexdigest(),
            )


class CircuitBreakerTests(unittest.TestCase):
    def test_runtime_fingerprint_changes_when_reviewer_script_bytes_change(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "reviewer.py"
            script.write_text("print('v1')\n", encoding="utf-8")
            command = f"/usr/bin/python3 {script}"
            with patch.dict("os.environ", {"NOVEL_ISOLATED_REVIEW_COMMAND": command}, clear=False):
                first = _reviewer_runtime_fingerprint()
                script.write_text("print('v2')\n", encoding="utf-8")
                second = _reviewer_runtime_fingerprint()
            self.assertNotEqual(first, second)

    def test_nonzero_executor_opens_breaker_and_next_run_does_not_call_executor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            breaker = root / "breaker.json"
            chapter = make_chapter(root, 10)
            requirements = {"requirements_sha256": "a" * 64}
            env = {
                "NOVEL_ISOLATED_REVIEW_COMMAND": "fake-reviewer",
                "NOVEL_ISOLATED_REVIEW_BREAKER_STATE": str(breaker),
            }
            with patch.dict("os.environ", env, clear=False), patch(
                "scripts.novel_automation.isolated_review_resilience.run_isolated_review",
                return_value=(["ISOLATED_REVIEW_EXECUTOR_EXIT:2"], None),
            ) as reviewer:
                first_reasons, _ = run_resilient_isolated_review(
                    project_root=root,
                    chapters=[chapter],
                    requirements=requirements,
                    receipt_directory="audits",
                    review_reason="BOUNDARY_CH010",
                )
                second_reasons, _ = run_resilient_isolated_review(
                    project_root=root,
                    chapters=[chapter],
                    requirements=requirements,
                    receipt_directory="audits",
                    review_reason="BOUNDARY_CH010",
                )
            self.assertEqual(reviewer.call_count, 1)
            self.assertIn("ISOLATED_REVIEW_CIRCUIT_OPENED", first_reasons)
            self.assertTrue(any(reason.startswith("ISOLATED_REVIEW_CIRCUIT_OPEN:") for reason in second_reasons))
            self.assertIn("ISOLATED_REVIEW_MAINTENANCE_REQUIRED", second_reasons)


class StaticDependencyCircuitBreakerTests(unittest.TestCase):
    def test_missing_review_command_opens_maintenance_breaker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            breaker = root / "breaker.json"
            chapter = make_chapter(root, 10)
            requirements = {"requirements_sha256": "a" * 64}
            env = {
                "NOVEL_ISOLATED_REVIEW_COMMAND": "",
                "NOVEL_ISOLATED_REVIEW_BREAKER_STATE": str(breaker),
            }
            with patch.dict("os.environ", env, clear=False):
                first_reasons, _ = run_resilient_isolated_review(
                    project_root=root,
                    chapters=[chapter],
                    requirements=requirements,
                    receipt_directory="audits",
                    review_reason="BOUNDARY_CH010",
                    four_zero_project=True,
                )
                second_reasons, _ = run_resilient_isolated_review(
                    project_root=root,
                    chapters=[chapter],
                    requirements=requirements,
                    receipt_directory="audits",
                    review_reason="BOUNDARY_CH010",
                    four_zero_project=True,
                )
            self.assertIn("ISOLATED_REVIEW_COMMAND_NOT_CONFIGURED", first_reasons)
            self.assertIn("ISOLATED_REVIEW_CIRCUIT_OPENED", first_reasons)
            self.assertIn("ISOLATED_REVIEW_MAINTENANCE_REQUIRED", first_reasons)
            self.assertTrue(any(reason.startswith("ISOLATED_REVIEW_CIRCUIT_OPEN:") for reason in second_reasons))
            self.assertIn("ISOLATED_REVIEW_MAINTENANCE_REQUIRED", second_reasons)


class WebFallbackTests(unittest.TestCase):
    def _artifacts(self, root: Path, chapter: ChapterInput, *, four_zero_project: bool = False) -> tuple[Path, Path]:
        requirements = {"requirements_sha256": "b" * 64}
        metadata = _metadata(chapters=[chapter], requirements=requirements, review_reason="BOUNDARY_CH010")
        auth_path = root / "audits/WEB_ISOLATED_REVIEW_AUTHORIZATION_CH010.json"
        receipt_path = root / "audits/ISOLATED_WEB_REVIEW_CH010.json"
        now = datetime.now(timezone.utc).isoformat()
        authorization = {
            "schema_version": "1.0",
            "authorization_type": "OWNER_APPROVED_WEB_REVIEW_FALLBACK",
            "approved": True,
            "approval_source": "USER_CHAT_CONFIRMATION",
            "approved_at": now,
            "fallback_reason": "CODEX_QUOTA_EXHAUSTED",
            "dependency_failure_code": "ISOLATED_REVIEW_EXECUTOR_EXIT:2",
            **metadata,
        }
        write_json(auth_path, authorization)
        dimension_names = [
            "promise_delivery",
            "causality_progression",
            "character_agency",
            "subtext_and_reality",
            "ai_texture",
            "non_replaceability",
        ]
        if four_zero_project:
            dimension_names.extend([
                "long_range_continuity",
                "foreshadowing_and_open_tasks",
                "character_relationship_and_knowledge_consistency",
                "pacing_and_repetition",
                "originality_and_source_contamination",
                "fandom_character_fidelity",
                "chapter_title_quality",
            ])
        dimensions = {
            name: {"result": "PASS", "findings": [f"{name} checked"]}
            for name in dimension_names
        }
        receipt = {
            "schema_version": "1.0",
            "reviewer_type": "WEB_CHATGPT_APPROVED_FALLBACK",
            "executor": "WEB_CHATGPT",
            "context_isolation": False,
            "repository_access": True,
            **metadata,
            "fallback_reason": "CODEX_QUOTA_EXHAUSTED",
            "owner_authorization_ref": "audits/WEB_ISOLATED_REVIEW_AUTHORIZATION_CH010.json",
            "owner_authorization_sha256": sha256(auth_path),
            "limitations": ["NOT_CONTEXT_ISOLATED"],
            "result": "PASS",
            "dimensions": dimensions,
            "findings": [],
            "completed_at": now,
        }
        write_json(receipt_path, receipt)
        return auth_path, receipt_path

    def test_owner_approved_truthful_web_fallback_passes_without_codex_call(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            chapter = make_chapter(root, 10)
            requirements = {"requirements_sha256": "b" * 64}
            self._artifacts(root, chapter)
            with patch("scripts.novel_automation.isolated_review_resilience.run_isolated_review") as reviewer:
                reasons, evidence = run_resilient_isolated_review(
                    project_root=root,
                    chapters=[chapter],
                    requirements=requirements,
                    receipt_directory="audits",
                    review_reason="BOUNDARY_CH010",
                )
            reviewer.assert_not_called()
            self.assertEqual(reasons, [])
            self.assertIsNotNone(evidence)
            self.assertTrue(evidence["fallback"])
            self.assertEqual(evidence["reviewer_type"], "WEB_CHATGPT_APPROVED_FALLBACK")
            self.assertEqual(evidence["owner_authorization_sha256"], sha256(root / "audits/WEB_ISOLATED_REVIEW_AUTHORIZATION_CH010.json"))

    def test_four_zero_web_fallback_cannot_replace_server_review(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            chapter = make_chapter(root, 10)
            requirements = {"requirements_sha256": "b" * 64}
            self._artifacts(root, chapter, four_zero_project=True)
            with (
                patch(
                    "scripts.novel_automation.isolated_review_resilience.run_isolated_review",
                    return_value=(["ISOLATED_REVIEW_COMMAND_NOT_CONFIGURED"], None),
                ) as reviewer,
                patch(
                    "scripts.novel_automation.isolated_review_resilience._breaker_path",
                    return_value=root / "breaker.json",
                ),
            ):
                reasons, evidence = run_resilient_isolated_review(
                    project_root=root,
                    chapters=[chapter],
                    requirements=requirements,
                    receipt_directory="audits",
                    review_reason="BOUNDARY_CH010",
                    four_zero_project=True,
                )
            reviewer.assert_called_once()
            self.assertIsNone(evidence)
            self.assertIn("ISOLATED_REVIEW_COMMAND_NOT_CONFIGURED", reasons)
            self.assertIn("ISOLATED_REVIEW_MAINTENANCE_REQUIRED", reasons)

    def test_web_fallback_cannot_claim_context_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            chapter = make_chapter(root, 10)
            requirements = {"requirements_sha256": "b" * 64}
            _, receipt_path = self._artifacts(root, chapter)
            receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
            receipt["context_isolation"] = True
            write_json(receipt_path, receipt)
            reasons, evidence = run_resilient_isolated_review(
                project_root=root,
                chapters=[chapter],
                requirements=requirements,
                receipt_directory="audits",
                review_reason="BOUNDARY_CH010",
            )
            self.assertIsNone(evidence)
            self.assertIn("WEB_ISOLATED_REVIEW_LIMITATION_ATTESTATION_INVALID", reasons)

    def test_web_fallback_receipt_blocks_after_authorization_content_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            chapter = make_chapter(root, 10)
            requirements = {"requirements_sha256": "b" * 64}
            auth_path, _ = self._artifacts(root, chapter)
            authorization = json.loads(auth_path.read_text(encoding="utf-8"))
            authorization["approval_source"] = "ALTERED_SOURCE"
            write_json(auth_path, authorization)
            reasons, evidence = run_resilient_isolated_review(
                project_root=root,
                chapters=[chapter],
                requirements=requirements,
                receipt_directory="audits",
                review_reason="BOUNDARY_CH010",
            )
            self.assertIsNone(evidence)
            self.assertIn("WEB_ISOLATED_REVIEW_AUTHORIZATION_SHA_MISMATCH", reasons)

    def test_generic_evidence_validation_rechecks_fallback_authorization_hash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            chapter = make_chapter(root, 10)
            requirements = {"requirements_sha256": "b" * 64}
            auth_path, _ = self._artifacts(root, chapter)
            reasons, evidence = run_resilient_isolated_review(
                project_root=root,
                chapters=[chapter],
                requirements=requirements,
                receipt_directory="audits",
                review_reason="BOUNDARY_CH010",
            )
            self.assertEqual(reasons, [])
            self.assertIsNotNone(evidence)

            scan_path = root / "audits/AI_TEXTURE_SCAN_CH010.json"
            write_json(scan_path, {"result": "PASS"})
            payload = {
                "status": "PASS",
                "range": "CH010",
                "chapter_sha256": {"CH010": chapter.raw_sha256},
                "ai_texture_scan": {"ref": "audits/AI_TEXTURE_SCAN_CH010.json", "sha256": sha256(scan_path)},
                "isolated_review": {"required": True, "evidence": evidence},
                "project_requirements": {"enabled": False},
            }
            self.assertEqual(validate_quality_extension_evidence(
                project_root=root,
                candidate_paths=[chapter.path],
                payload=payload,
            ), [])

            authorization = json.loads(auth_path.read_text(encoding="utf-8"))
            authorization["approval_source"] = "ALTERED_AFTER_BINDING"
            write_json(auth_path, authorization)
            self.assertIn(
                "WEB_ISOLATED_REVIEW_AUTHORIZATION_SHA_MISMATCH",
                validate_quality_extension_evidence(
                    project_root=root,
                    candidate_paths=[chapter.path],
                    payload=payload,
                ),
            )


class WarningOnlyNormalizationTests(unittest.TestCase):
    def _source_review(self, severity: str) -> dict:
        dimensions = {
            "promise_delivery": {"result": "PASS", "findings": ["ok"]},
            "causality_progression": {"result": "PASS", "findings": ["ok"]},
            "character_agency": {"result": "PASS", "findings": ["ok"]},
            "subtext_and_reality": {"result": "PASS", "findings": ["ok"]},
            "ai_texture": {"result": "PASS", "findings": ["ok"]},
            "non_replaceability": {"result": "WARNING", "findings": ["minor"]},
        }
        return {
            "result": "TARGETED_REVISION_REQUIRED",
            "range": "CH001_CH005",
            "reviewer_type": "SERVER_CODEX_CONTEXT_ISOLATED",
            "executor": "test",
            "review_reason": "BOUNDARY_CH005",
            "batch_sha256": "a" * 64,
            "chapter_sha256": {"CH001": "b" * 64},
            "requirements_sha256": "c" * 64,
            "review_policy_sha256": "d" * 64,
            "review_runtime_sha256": "e" * 64,
            "review_instruction_contract_sha256": "f" * 64,
            "review_context_sha256": "1" * 64,
            "review_contract_sha256": "2" * 64,
            "review_instruction_sha256": "3" * 64,
            "review_mode": "TARGETED_RECHECK",
            "dimensions": dimensions,
            "structural_audit": {
                "macro_repetition": {
                    "result": "PASS",
                    "repeated_pattern_chapters": [],
                    "reason": "no macro repetition",
                }
            },
            "findings": [{
                "severity": severity,
                "chapter": "CH001",
                "location": "x",
                "evidence": "x",
                "reason": "x",
                "minimal_revision": "x",
                "preserve": "x",
            }],
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }

    def test_warning_only_review_is_normalized_to_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "audits/ISOLATED_CODEX_REVIEW_CH001_CH005.json"
            write_json(source, self._source_review("WARNING"))
            evidence = {"ref": "audits/ISOLATED_CODEX_REVIEW_CH001_CH005.json"}
            normalized = _warning_only_normalized_evidence(
                project_root=root,
                receipt_directory="audits",
                reasons=["ISOLATED_REVIEW_MANUAL_ADJUDICATION_REQUIRED"],
                evidence=evidence,
            )
            self.assertIsNotNone(normalized)
            self.assertEqual(normalized["result"], "PASS")
            self.assertTrue(normalized["warning_only_normalization"])

    def test_high_finding_is_not_normalized(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "audits/ISOLATED_CODEX_REVIEW_CH001_CH005.json"
            write_json(source, self._source_review("HIGH"))
            evidence = {"ref": "audits/ISOLATED_CODEX_REVIEW_CH001_CH005.json"}
            normalized = _warning_only_normalized_evidence(
                project_root=root,
                receipt_directory="audits",
                reasons=["ISOLATED_REVIEW_TARGETED_REVISION_REQUIRED"],
                evidence=evidence,
            )
            self.assertIsNone(normalized)


if __name__ == "__main__":
    unittest.main()

class CurrentVolumePointerContextTests(unittest.TestCase):
    def test_full_locked_volume_is_read_with_pointer_reader_card_and_opening(self):
        from scripts.novel_automation.isolated_review import _find_optional_context
        with tempfile.TemporaryDirectory() as td:
            project = Path(td)
            contents = {
                '工程元数据/PROJECT_STATE.json': json.dumps({'current_volume_ref': 'L1_卷层/CURRENT_VOLUME.json', 'current_story_stage_ref': 'L2_故事阶段/V01_STAGE01.json', 'current_story_stage_id': 'V01_STAGE01'}),
                'L1_卷层/CURRENT_VOLUME.json': json.dumps({'current_volume': {'plan_ref': 'L1_卷层/V01_当前卷.md'}}),
                'L1_卷层/V01_当前卷.md': 'locked chapter-level plan',
                'L2_故事阶段/V01_STAGE01.json': '{}',
                'L2_读者体验/V01_STAGE01.json': 'locked reader card',
                '工程元数据/开局设计/LONGFORM_OPENING_DESIGN.json': 'locked opening design',
            }
            for ref, text in contents.items():
                path=project/ref;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
            paths=_find_optional_context(project,chapters=[],receipt_directory='audits',four_zero_project=True)
            for ref in contents:self.assertIn(project/ref,paths)
            self.assertEqual((project/'L1_卷层/V01_当前卷.md').read_text(),'locked chapter-level plan')

    def test_invalid_pointer_does_not_silently_review_without_volume_plan(self):
        from scripts.novel_automation.isolated_review import _find_optional_context
        with tempfile.TemporaryDirectory() as td:
            project=Path(td);(project/'工程元数据').mkdir();(project/'L1_卷层').mkdir()
            (project/'工程元数据/PROJECT_STATE.json').write_text(json.dumps({'current_volume_ref':'L1_卷层/CURRENT_VOLUME.json'}))
            pointer=project/'L1_卷层/CURRENT_VOLUME.json'
            for ref in ['../../outside.md','L1_卷层/missing.md']:
                pointer.write_text(json.dumps({'current_volume':{'plan_ref':ref}}))
                with self.assertRaisesRegex(ValueError,'CURRENT_VOLUME_PLAN_REF_INVALID'):
                    _find_optional_context(project,chapters=[],receipt_directory='audits',four_zero_project=True)
