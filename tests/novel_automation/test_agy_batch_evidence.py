from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.agy_batch_evidence import validate_formal_batches
from scripts.novel_automation.quality_extension_common import _canonical_sha256, _load_chapters
from scripts.novel_automation.server_batch_intake import _body_non_whitespace_chars, _formalize, _bind_batch_audit
from tests.novel_automation.test_isolated_structural_audit import good_payload, calibration
from tests.novel_automation import test_server_batch_intake as intake_fixture


class AgyBatchEvidenceTests(unittest.TestCase):
    def setUp(self, stage_to: int = 20) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        fixture = intake_fixture.ServerBatchIntakeTests()
        _, self.project, base = fixture.make_repo(Path(self.tmp.name), approved=0)
        fixture.write_batch(self.project.parents[1], {
            "project_path": self.project.relative_to(self.project.parents[1]).as_posix(),
            "expected_chapters": [f"CH{i:03d}" for i in range(1, 6)],
            "base_main_commit": base, "base_approved_until": 0,
        })
        state_path = self.project / "工程元数据/PROJECT_STATE.json"
        state = json.loads(state_path.read_text())
        state.update(current_volume_ref="工程元数据/CURRENT_VOLUME.json", current_volume_id="V1",
                     current_story_stage_ref="工程元数据/STAGE.json")
        state_path.write_text(json.dumps(state))
        (self.project / "工程元数据/CURRENT_VOLUME.json").write_text(json.dumps({
            "current_volume": {"volume_id": "V1", "chapter_to": 40},
            "current_story_stage_refs": ["工程元数据/STAGE.json", "工程元数据/NEXT_STAGE.json"],
        }))
        (self.project / "工程元数据/STAGE.json").write_text(json.dumps({
            "stage_id": "V1S1", "chapter_range": {"from": 1, "to": stage_to},
        }))
        (self.project / "工程元数据/NEXT_STAGE.json").write_text(json.dumps({
            "stage_id": "V1S2", "chapter_range": {"from": stage_to + 1, "to": 40},
        }))
        package = json.loads((self.project / "工程元数据/AGY_BATCH_PACKAGE.json").read_text())
        chapters = _load_chapters([self.project / row["draft_ref"] for row in package["chapters"]])
        payload = good_payload()
        payload["range"] = "CH001_CH005"
        payload["chapter_sha256"] = {c.chapter: c.raw_sha256 for c in chapters}
        payload["structural_audit"]["chapter_ledger"] = payload["structural_audit"]["chapter_ledger"][:5]
        root = Path(__file__).resolve().parents[2]
        payload["review_policy_sha256"] = hashlib.sha256((root / "workflow/current/ISOLATED_AGY_REVIEW_POLICY.json").read_bytes()).hexdigest()
        payload["review_runtime_sha256"] = _canonical_sha256({
            ref: hashlib.sha256((root / ref).read_bytes()).hexdigest()
            for ref in ("scripts/novel_automation/isolated_review.py",
                        "scripts/novel_quality_runtime/isolated_agy_cli.py",
                        "scripts/novel_quality_runtime/agy_isolated_process.py")
        })
        self.review = self.project / "audits/ISOLATED_AGY_REVIEW_CH001_CH005.json"
        self.review.parent.mkdir()
        self.review.write_text(json.dumps(payload, ensure_ascii=False))
        _formalize(project_root=self.project, package=package, chapters=chapters,
                   isolated_evidence={"ref": self.review.relative_to(self.project).as_posix(),
                                      "sha256": hashlib.sha256(self.review.read_bytes()).hexdigest()}, base_commit=base)
        self.batch_audit = self.project / "audits/SERVER_BATCH_REVIEW_CH001_CH005.json"
        self.batch_audit.write_text(json.dumps({
            "result": "PASS", "machine_check": "PASS", "range": "CH001_CH005",
            "chapter_sha256": payload["chapter_sha256"],
            "isolated_review": {"ref": self.review.relative_to(self.project).as_posix(),
                                "sha256": hashlib.sha256(self.review.read_bytes()).hexdigest()},
            "pre_review_story_stage_ref": "工程元数据/STAGE.json",
            "pre_review_story_stage_sha256": hashlib.sha256((self.project / "工程元数据/STAGE.json").read_bytes()).hexdigest(),
            "cross_window_review": {"result": "NOT_DUE", "triggers": []},
        }))
        _bind_batch_audit(project_root=self.project, chapters=chapters, audit_path=self.batch_audit)
        rows = [{"chapter": c.chapter, "title": c.path.stem.split("_", 1)[1],
                 "summary": "这是用于检验入库证据绑定的测试说明，不代表真实小说质量。",
                 "actual_char_count": _body_non_whitespace_chars(self.project / "正文" / c.path.name)} for c in chapters]
        self.approval = self.project / "audits/HUMAN_BATCH_APPROVAL_CH001_CH005.json"
        self.approval.write_text(json.dumps({
            "result": "APPROVED", "batch_range": "CH001_CH005", "chapter_sha256": payload["chapter_sha256"],
            "user_confirmation": {"result": "APPROVED", "explicit": True,
                                  "review_package_displayed_before_confirmation": True, "confirmation_text": "fixture only"},
            "briefing": {"previous_story_summary": "这是原始前情摘要的测试文本，仅检验数据格式和状态机。",
                         "previous_story_summary_scope": "ALL_PRIOR_FORMAL_CHAPTERS",
                         "previous_story_summary_through_chapter": "NONE",
                         "current_five_chapters": rows,
                         "next_five_plan": "这是后五章规划的测试文本，仅检验数据格式和状态机。"},
        }, ensure_ascii=False))

    def test_invalid_rollover_leaves_five_drafts_and_memory_unchanged(self) -> None:
        fixture = intake_fixture.ServerBatchIntakeTests()
        fixture.write_batch(self.project.parents[1], {
            "project_path": self.project.relative_to(self.project.parents[1]).as_posix(),
            "expected_chapters": [f"CH{i:03d}" for i in range(6, 11)],
            "base_main_commit": "a" * 40, "base_approved_until": 5,
        })
        pointer = self.project / "工程元数据/CURRENT_VOLUME.json"
        pointer.write_text(json.dumps({
            "current_volume": {"volume_id": "V1", "chapter_to": 10},
            "next_volume": {"volume_id": "V2", "plan_ref": "next.md"},
        }))
        package = json.loads((self.project / "工程元数据/AGY_BATCH_PACKAGE.json").read_text())
        chapters = _load_chapters([self.project / r["draft_ref"] for r in package["chapters"]])
        before = {f.relative_to(self.project).as_posix(): f.read_bytes()
                  for f in self.project.rglob("*") if f.is_file()}
        from scripts.novel_automation.promotion_finalize import PromotionFinalizeError
        with self.assertRaisesRegex(PromotionFinalizeError, "NEXT_VOLUME_POINTER_INVALID"):
            _formalize(project_root=self.project, package=package, chapters=chapters,
                       isolated_evidence={}, base_commit="a" * 40)
        after = {f.relative_to(self.project).as_posix(): f.read_bytes()
                 for f in self.project.rglob("*") if f.is_file()}
        self.assertEqual(before, after)

    def validate(self) -> list[str]:
        with patch("scripts.novel_automation.agy_batch_evidence._calibration_receipt", return_value=([], calibration())):
            return validate_formal_batches(self.project, 5)

    def append_fixture_batch(self, last: int) -> None:
        first = last - 4
        state = json.loads((self.project / "工程元数据/PROJECT_STATE.json").read_text())
        base = "a" * 40
        fixture = intake_fixture.ServerBatchIntakeTests()
        fixture.write_batch(self.project.parents[1], {
            "project_path": self.project.relative_to(self.project.parents[1]).as_posix(),
            "expected_chapters": [f"CH{i:03d}" for i in range(first, last + 1)],
            "base_main_commit": base, "base_approved_until": first - 1,
        })
        package = json.loads((self.project / "工程元数据/AGY_BATCH_PACKAGE.json").read_text())
        chapters = _load_chapters([self.project / row["draft_ref"] for row in package["chapters"]])
        payload = good_payload()
        scope = f"CH{first:03d}_CH{last:03d}"
        payload.update(range=scope, chapter_sha256={c.chapter: c.raw_sha256 for c in chapters})
        ledger_template = payload["structural_audit"]["chapter_ledger"][0]
        payload["structural_audit"]["chapter_ledger"] = [
            {
                **ledger_template,
                "chapter": f"CH{i:03d}",
                "material_event": f"CH{i:03d}独特的外部事件推进与现场抉择",
                "story_state_change": f"CH{i:03d}人物处境与资源状态的明确改变",
                "reader_payoff": f"CH{i:03d}前期期待获得实质性兑现",
            }
            for i in range(first, last + 1)
        ]
        template = json.loads(self.review.read_text())
        for key in ("review_policy_sha256", "review_runtime_sha256"):
            payload[key] = template[key]
        review = self.project / f"audits/ISOLATED_AGY_REVIEW_{scope}.json"
        review.write_text(json.dumps(payload))
        evidence = {"ref": review.relative_to(self.project).as_posix(), "sha256": hashlib.sha256(review.read_bytes()).hexdigest()}
        _formalize(project_root=self.project, package=package, chapters=chapters,
                   isolated_evidence=evidence, base_commit=base)
        stage_ref = "工程元数据/STAGE.json"
        stage = json.loads((self.project / stage_ref).read_text())
        triggers = (["TWENTY_CHAPTER_BOUNDARY"] if last % 20 == 0 else [])
        if last >= 10 and stage["chapter_range"]["to"] == last:
            triggers.append("STORY_STAGE_END")
        cross = {"result": "NOT_DUE", "triggers": []}
        if triggers:
            cross_scope = f"CH{max(1, last - 19):03d}_CH{last:03d}"
            cross_payload = good_payload()
            cross_payload.update(range=cross_scope, review_reason=f"CROSS_WINDOW_{cross_scope}_EDITABLE_{scope}_{'_'.join(triggers)}")
            cross_payload["chapter_sha256"] = {f"CH{i:03d}": hashlib.sha256(next((self.project / "正文").glob(f"CH{i:03d}_*.md")).read_bytes()).hexdigest() for i in range(max(1, last - 19), last + 1)}
            cross_payload["structural_audit"]["chapter_ledger"] = [
                {
                    **ledger_template,
                    "chapter": f"CH{i:03d}",
                    "material_event": f"CH{i:03d}跨窗独特的外部事件推进与现场抉择",
                    "story_state_change": f"CH{i:03d}跨窗人物处境与资源状态的明确改变",
                    "reader_payoff": f"CH{i:03d}跨窗前期期待获得实质性兑现",
                }
                for i in range(max(1, last - 19), last + 1)
            ]
            for key in ("review_policy_sha256", "review_runtime_sha256"):
                cross_payload[key] = template[key]
            cross_path = self.project / f"audits/CROSS_WINDOW_{cross_scope}.json"
            cross_path.write_text(json.dumps(cross_payload))
            cross = {"result": "PASS", "triggers": triggers, "range": cross_scope, "reasons": [],
                     "evidence": {"result": "PASS", "ref": cross_path.relative_to(self.project).as_posix(),
                                  "sha256": hashlib.sha256(cross_path.read_bytes()).hexdigest()}}
        audit = self.project / f"audits/SERVER_BATCH_REVIEW_{scope}.json"
        audit.write_text(json.dumps({"result": "PASS", "machine_check": "PASS", "range": scope,
            "chapter_sha256": payload["chapter_sha256"], "isolated_review": evidence,
            "pre_review_story_stage_ref": stage_ref,
            "pre_review_story_stage_sha256": hashlib.sha256((self.project / stage_ref).read_bytes()).hexdigest(),
            "cross_window_review": cross}))
        _bind_batch_audit(project_root=self.project, chapters=chapters, audit_path=audit)
        approval = json.loads(self.approval.read_text())
        approval.update(batch_range=scope, chapter_sha256=payload["chapter_sha256"])
        approval["briefing"]["previous_story_summary_through_chapter"] = f"CH{first - 1:03d}"
        approval["briefing"]["current_five_chapters"] = [{"chapter": c.chapter, "title": c.path.stem.split("_", 1)[1],
            "summary": "fixture explanation only; no real human approval or literary claim",
            "actual_char_count": _body_non_whitespace_chars(self.project / "正文" / c.path.name)} for c in chapters]
        (self.project / f"audits/HUMAN_BATCH_APPROVAL_{scope}.json").write_text(json.dumps(approval))

    def validate_until(self, last: int) -> list[str]:
        with patch("scripts.novel_automation.agy_batch_evidence._calibration_receipt", return_value=([], calibration())):
            return validate_formal_batches(self.project, last)

    def test_twenty_chapter_due_review_validates_and_missing_receipt_blocks(self):
        for last in (10, 15, 20):
            self.append_fixture_batch(last)
        self.assertEqual(self.validate_until(20), [])
        (self.project / "audits/CROSS_WINDOW_CH001_CH020.json").unlink()
        self.assertTrue(self.validate_until(20))

    def test_ten_chapter_stage_end_due_review_validates(self):
        fixture = AgyBatchEvidenceTests()
        fixture.setUp(stage_to=10)
        self.addCleanup(fixture.doCleanups)
        fixture.append_fixture_batch(10)
        self.assertEqual(fixture.validate_until(10), [])
        (fixture.project / "audits/CROSS_WINDOW_CH001_CH010.json").unlink()
        self.assertTrue(fixture.validate_until(10))

    def test_stage_end_cannot_be_marked_not_due_even_with_rebound_audit(self):
        fixture = AgyBatchEvidenceTests()
        fixture.setUp(stage_to=10)
        self.addCleanup(fixture.doCleanups)
        fixture.append_fixture_batch(10)
        path = fixture.project / "audits/SERVER_BATCH_REVIEW_CH006_CH010.json"
        audit = json.loads(path.read_text())
        audit["cross_window_review"] = {"result": "NOT_DUE", "triggers": []}
        path.write_text(json.dumps(audit))
        chapters = _load_chapters([next((fixture.project / "正文").glob(f"CH{i:03d}_*.md")) for i in range(6, 11)])
        _bind_batch_audit(project_root=fixture.project, chapters=chapters, audit_path=path)
        self.assertTrue(any("CROSS_WINDOW_TRIGGER_MISMATCH" in reason for reason in fixture.validate_until(10)))

    def test_actual_four_two_formalizer_output_validates(self) -> None:
        self.assertEqual(self.validate(), [])

    def test_formal_byte_change_invalidates_evidence(self) -> None:
        path = next((self.project / "正文").glob("CH001_*.md"))
        path.write_text(path.read_text() + "正文已改变。")
        self.assertTrue(self.validate())

    def test_missing_human_approval_blocks(self) -> None:
        self.approval.unlink()
        self.assertTrue(self.validate())

    def test_review_receipt_change_invalidates_bound_hash(self) -> None:
        self.review.write_text(self.review.read_text() + "\n")
        self.assertTrue(self.validate())

    def test_partial_five_chapter_range_blocks(self) -> None:
        self.assertEqual(validate_formal_batches(self.project, 3), ["FORMAL_RANGE_NOT_FIVE_CHAPTER_BOUNDARY"])

    def test_missing_batch_audit_blocks(self) -> None:
        self.batch_audit.unlink()
        self.assertTrue(self.validate())

    def test_batch_audit_change_invalidates_chapter_binding(self) -> None:
        self.batch_audit.write_text(self.batch_audit.read_text() + "\n")
        self.assertTrue(self.validate())

    def test_changed_stage_cannot_silently_change_cross_window_schedule(self) -> None:
        stage = self.project / "工程元数据/STAGE.json"
        stage.write_text(json.dumps({"stage_id": "V1S1", "chapter_range": {"from": 1, "to": 10}}))
        self.assertTrue(self.validate())


if __name__ == "__main__":
    unittest.main()
