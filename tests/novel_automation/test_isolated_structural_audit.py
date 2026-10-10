from __future__ import annotations

import copy
import unittest
from datetime import datetime, timezone

from scripts.novel_automation.isolated_review import (
    FOUR_ZERO_REVIEW_DIMENSIONS,
    _validate_isolated_payload,
)


def metadata() -> dict:
    chapters = {f"CH{i:03d}": (hex(i)[2:] * 64)[:64] for i in range(1, 11)}
    return {
        "review_reason": "BOUNDARY_CH010",
        "range": "CH001_CH010",
        "batch_sha256": "a" * 64,
        "chapter_sha256": chapters,
        "requirements_sha256": "b" * 64,
        "review_policy_sha256": "1" * 64,
        "review_runtime_sha256": "2" * 64,
        "review_instruction_contract_sha256": "3" * 64,
        "review_context_sha256": "4" * 64,
        "review_contract_sha256": "5" * 64,
    }


def calibration() -> dict:
    return {"executor": "agy-cli-test:gemini-3.1-pro-high:effort-high"}


def good_row(chapter: str) -> dict:
    return {
        "chapter": chapter,
        "dominant_mode": "EVENT_CONFLICT",
        "structural_signature": "CONFLICT_CHOICE_CONSEQUENCE",
        "material_event": "外部人物闯入现场并迫使主角做选择。",
        "story_state_change": "主角失去原有资源，下一步目标发生改变。",
        "external_pressure": "对手主动改变了现场条件。",
        "irreversible_or_relationship_consequence": "伙伴关系因选择产生裂痕。",
        "reader_payoff": "前一章承诺的冲突得到结果，同时产生新压力。",
        "deletion_test": "MATERIAL_CHANGE",
        "production_metadata_leakage": False,
    }


def good_payload() -> dict:
    m = metadata()
    dimensions = {
        name: {"result": "PASS", "findings": [f"{name}: 已核对完整正文并有具体证据。"]}
        for name in FOUR_ZERO_REVIEW_DIMENSIONS
    }
    return {
        "schema_version": "1.0",
        "reviewer_type": "SERVER_AGY_CONTEXT_ISOLATED",
        "agy_execution": {
            "conversation_id": "fresh-review-test-session",
            "filesystem_boundary": "BWRAP_PRIVATE_ROOT_PACKET_READ_ONLY",
            "filesystem_boundary_probe": "BOUNDARY_VERIFIED",
        },
        "executor": calibration()["executor"],
        "context_isolation": True,
        "repository_access": False,
        **m,
        "review_instruction_sha256": "6" * 64,
        "review_mode": "FULL_REVIEW",
        "result": "PASS",
        "dimensions": dimensions,
        "structural_audit": {
            "chapter_ledger": [
                {
                    **good_row(ch),
                    "material_event": f"{ch}发生独特的外部事件，角色现场做出无法撤销的决定。",
                    "story_state_change": f"{ch}的社会地位与目标路径出现独立变化。",
                    "reader_payoff": f"{ch}的期待兑现方式具有具体差异。",
                } for ch in m["chapter_sha256"]
            ],
            "macro_repetition": {
                "result": "PASS",
                "repeated_pattern_chapters": [],
                "reason": "逐章事件、选择与不可逆后果不同，不是同一验证循环。",
            },
        },
        "findings": [],
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }


class IsolatedStructuralAuditTests(unittest.TestCase):
    def validate(self, payload: dict) -> list[str]:
        return _validate_isolated_payload(
            payload=payload,
            metadata=metadata(),
            calibration=calibration(),
            four_zero_project=True,
        )

    def test_auditable_pass_is_accepted(self) -> None:
        self.assertEqual(self.validate(good_payload()), [])

    def test_missing_independent_session_cannot_pass(self) -> None:
        payload = good_payload()
        del payload["agy_execution"]["conversation_id"]
        self.assertIn("ISOLATED_REVIEW_AGY_EXECUTION_EVIDENCE_MISSING", self.validate(payload))

    def test_unverified_filesystem_boundary_cannot_pass(self) -> None:
        payload = good_payload()
        payload["agy_execution"]["filesystem_boundary_probe"] = "ASSUMED"
        self.assertIn("ISOLATED_REVIEW_AGY_EXECUTION_EVIDENCE_MISSING", self.validate(payload))

    def test_empty_dimension_evidence_cannot_pass(self) -> None:
        payload = good_payload()
        payload["dimensions"]["ai_texture"]["findings"] = []
        reasons = self.validate(payload)
        self.assertIn("ISOLATED_REVIEW_DIMENSION_FINDINGS_INVALID:ai_texture", reasons)

    def test_training_report_signature_repetition_cannot_pass(self) -> None:
        payload = good_payload()
        for i in range(4):
            row = payload["structural_audit"]["chapter_ledger"][i]
            row["dominant_mode"] = "TRAINING_EXPERIMENT"
            row["structural_signature"] = "DISCOVER_TEST_DATA_EXPLAIN_SUMMARIZE"
        reasons = self.validate(payload)
        self.assertIn(
            "ISOLATED_REVIEW_REPEATED_STRUCTURAL_SIGNATURE:DISCOVER_TEST_DATA_EXPLAIN_SUMMARIZE",
            reasons,
        )
        self.assertIn(
            "ISOLATED_REVIEW_CONSECUTIVE_STRUCTURAL_SIGNATURE:DISCOVER_TEST_DATA_EXPLAIN_SUMMARIZE",
            reasons,
        )

    def test_product_process_dominance_cannot_pass(self) -> None:
        payload = good_payload()
        for i in range(6):
            row = payload["structural_audit"]["chapter_ledger"][i]
            row["dominant_mode"] = "PRODUCT_PROCESS"
            row["structural_signature"] = (
                "PLAN_STRESS_TEST_LOOPHOLE_RULE_RETEST" if i < 3 else "OTHER"
            )
        reasons = self.validate(payload)
        self.assertIn("ISOLATED_REVIEW_ANALYSIS_DOMINANT_TEN_CHAPTER_WINDOW", reasons)

    def test_investigation_dossier_repetition_cannot_pass(self) -> None:
        payload = good_payload()
        for i in (1, 3, 5):
            row = payload["structural_audit"]["chapter_ledger"][i]
            row["dominant_mode"] = "INVESTIGATION_EVIDENCE"
            row["structural_signature"] = "CLUE_VERIFY_LIMIT_CONCLUSION_ARCHIVE_NEXT"
        reasons = self.validate(payload)
        self.assertIn(
            "ISOLATED_REVIEW_REPEATED_STRUCTURAL_SIGNATURE:CLUE_VERIFY_LIMIT_CONCLUSION_ARCHIVE_NEXT",
            reasons,
        )

    def test_two_consecutive_knowledge_only_chapters_cannot_pass(self) -> None:
        payload = good_payload()
        payload["structural_audit"]["chapter_ledger"][4]["deletion_test"] = "KNOWLEDGE_ONLY"
        payload["structural_audit"]["chapter_ledger"][5]["deletion_test"] = "NO_MATERIAL_CHANGE"
        reasons = self.validate(payload)
        self.assertIn("ISOLATED_REVIEW_PASS_WITH_CONSECUTIVE_KNOWLEDGE_ONLY_CHAPTERS", reasons)

    def test_production_metadata_leak_cannot_pass(self) -> None:
        payload = good_payload()
        payload["structural_audit"]["chapter_ledger"][7]["production_metadata_leakage"] = True
        reasons = self.validate(payload)
        self.assertIn("ISOLATED_REVIEW_PASS_WITH_PRODUCTION_METADATA_LEAK", reasons)

    def test_cross_window_frozen_history_does_not_reopen_structural_blockers(self) -> None:
        current = metadata()
        current["review_reason"] = "CROSS_WINDOW_CH011_CH030_EDITABLE_CH026_CH030_STORY_STAGE_END"
        current["range"] = "CH011_CH030"
        current["chapter_sha256"] = {
            f"CH{i:03d}": (hex(i)[2:] * 64)[:64] for i in range(11, 31)
        }
        payload = good_payload()
        for key, value in current.items():
            payload[key] = value
        payload["structural_audit"]["chapter_ledger"] = [
            good_row(chapter) for chapter in current["chapter_sha256"]
        ]
        for chapter in ("CH011", "CH013", "CH015", "CH018"):
            row = next(
                row for row in payload["structural_audit"]["chapter_ledger"]
                if row["chapter"] == chapter
            )
            row["dominant_mode"] = "INVESTIGATION_EVIDENCE"
            row["structural_signature"] = "CLUE_VERIFY_LIMIT_CONCLUSION_ARCHIVE_NEXT"
        frozen = payload["structural_audit"]["chapter_ledger"][0]
        frozen["production_metadata_leakage"] = True
        reasons = _validate_isolated_payload(
            payload=payload,
            metadata=current,
            calibration=calibration(),
            four_zero_project=True,
        )
        self.assertNotIn(
            "ISOLATED_REVIEW_REPEATED_STRUCTURAL_SIGNATURE:CLUE_VERIFY_LIMIT_CONCLUSION_ARCHIVE_NEXT",
            reasons,
        )
        self.assertNotIn("ISOLATED_REVIEW_PASS_WITH_PRODUCTION_METADATA_LEAK", reasons)

    def test_cross_window_editable_scope_still_enforces_structural_blockers(self) -> None:
        current = metadata()
        current["review_reason"] = "CROSS_WINDOW_CH011_CH030_EDITABLE_CH026_CH030_STORY_STAGE_END"
        current["range"] = "CH011_CH030"
        current["chapter_sha256"] = {
            f"CH{i:03d}": (hex(i)[2:] * 64)[:64] for i in range(11, 31)
        }
        payload = good_payload()
        for key, value in current.items():
            payload[key] = value
        payload["structural_audit"]["chapter_ledger"] = [
            good_row(chapter) for chapter in current["chapter_sha256"]
        ]
        for chapter in ("CH026", "CH027", "CH028"):
            row = next(
                row for row in payload["structural_audit"]["chapter_ledger"]
                if row["chapter"] == chapter
            )
            row["dominant_mode"] = "INVESTIGATION_EVIDENCE"
            row["structural_signature"] = "CLUE_VERIFY_LIMIT_CONCLUSION_ARCHIVE_NEXT"
        reasons = _validate_isolated_payload(
            payload=payload,
            metadata=current,
            calibration=calibration(),
            four_zero_project=True,
        )
        self.assertIn(
            "ISOLATED_REVIEW_REPEATED_STRUCTURAL_SIGNATURE:CLUE_VERIFY_LIMIT_CONCLUSION_ARCHIVE_NEXT",
            reasons,
        )

    def test_policy_contract_change_invalidates_old_pass(self) -> None:
        payload = good_payload()
        current = metadata()
        current["review_policy_sha256"] = "f" * 64
        reasons = _validate_isolated_payload(
            payload=payload,
            metadata=current,
            calibration=calibration(),
            four_zero_project=True,
        )
        self.assertIn("ISOLATED_REVIEW_REVIEW_POLICY_SHA256_MISMATCH", reasons)


if __name__ == "__main__":
    unittest.main()
