from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation.agy_batch_evidence import validate_formal_batches
from scripts.novel_automation.quality_extension_common import _canonical_sha256, _load_chapters
from scripts.novel_automation.server_batch_intake import _body_non_whitespace_chars, _formalize
from tests.novel_automation.test_isolated_structural_audit import good_payload, calibration
from tests.novel_automation import test_server_batch_intake as intake_fixture


class AgyBatchEvidenceTests(unittest.TestCase):
    def setUp(self) -> None:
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
        state.update(current_volume_ref="工程元数据/CURRENT_VOLUME.json", current_volume_id="V1")
        state_path.write_text(json.dumps(state))
        (self.project / "工程元数据/CURRENT_VOLUME.json").write_text(json.dumps({
            "current_volume": {"volume_id": "V1", "chapter_to": 20},
            "current_story_stage_refs": ["工程元数据/STAGE.json"],
        }))
        (self.project / "工程元数据/STAGE.json").write_text(json.dumps({
            "stage_id": "V1S1", "chapter_range": {"from": 1, "to": 20},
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
        rows = [{"chapter": c.chapter, "title": c.path.stem.split("_", 1)[1],
                 "summary": "这是用于检验入库证据绑定的测试说明，不代表真实小说质量。",
                 "actual_char_count": _body_non_whitespace_chars(self.project / "正文" / c.path.name)} for c in chapters]
        self.approval = self.project / "audits/HUMAN_BATCH_APPROVAL_CH001_CH005.json"
        self.approval.write_text(json.dumps({
            "result": "APPROVED", "batch_range": "CH001_CH005", "chapter_sha256": payload["chapter_sha256"],
            "user_confirmation": {"result": "APPROVED", "explicit": True,
                                  "review_package_displayed_before_confirmation": True, "confirmation_text": "fixture only"},
            "briefing": {"previous_story_summary": "这是原始前情摘要的测试文本，仅检验数据格式和状态机。",
                         "current_five_chapters": rows,
                         "next_five_plan": "这是后五章规划的测试文本，仅检验数据格式和状态机。"},
        }, ensure_ascii=False))

    def validate(self) -> list[str]:
        with patch("scripts.novel_automation.agy_batch_evidence._calibration_receipt", return_value=([], calibration())):
            return validate_formal_batches(self.project, 5)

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


if __name__ == "__main__":
    unittest.main()
