from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.promotion import PromotionError, apply_successful_promotion
from scripts.novel_automation.quality_extensions import run_quality_extensions


class QualityPromotionTests(unittest.TestCase):
    def fixture(self, root: Path):
        draft = root / "草稿/CH036_Test.md"; draft.parent.mkdir(parents=True); draft.write_text("# 第36章\n\n候选章节有具体现场、选择和持续后果。" * 30, encoding="utf-8")
        review = root / "章节审查/CH036_GIT_REVIEW_RECEIPT.json"; review.parent.mkdir(parents=True); review.write_text('{"result":"PASS"}', encoding="utf-8")
        state = root / "工程元数据/PROJECT_STATE.json"; state.parent.mkdir(parents=True); state.write_text(json.dumps({"formal_until":35}), encoding="utf-8")
        task = root / "章节任务/CH036_TASK.json"; task.parent.mkdir(parents=True, exist_ok=True); task.write_text(json.dumps({"contract_content_sha256":"c"*64}), encoding="utf-8")
        authorization = root / "写作授权/CH036_WRITE_AUTHORIZATION.json"; authorization.parent.mkdir(parents=True, exist_ok=True); authorization.write_text(json.dumps({"result":"AUTHORIZED"}), encoding="utf-8")
        manifest = {"project_id":"legacy","workflow_version":"3.0.1","production_branch":"novel/test","formal_directory":"正文","draft_directory":"草稿","receipt_directory":"audits"}
        quality = run_quality_extensions(project_root=root, manifest=manifest, project_state={"formal_until":35}, candidate_paths=[draft]).payload
        draft_sha = hashlib.sha256(draft.read_bytes()).hexdigest(); review_sha = hashlib.sha256(review.read_bytes()).hexdigest()
        row = {
            "chapter":"CH036","draft_path":"草稿/CH036_Test.md","task_path":"章节任务/CH036_TASK.json","authorization_path":"写作授权/CH036_WRITE_AUTHORIZATION.json",
            "semantic_review":{"status":"PASS","review_mode":"GIT_REVIEW_RECEIPT","receipt_path":"章节审查/CH036_GIT_REVIEW_RECEIPT.json","receipt_sha256":review_sha,"draft_sha256":draft_sha},
            "length":{"result":"PASS","body_sha256":"a"*64},"result":"PASS","reasons":[]
        }
        status = {"status":"PASS","batch_first_blocked_chapter":None,"batch_blocking_reasons":[],"chapter_results":[row],"validation_results":[row],"fingerprint":"f"*64,"formal_until_before":35,"formal_until_after":36,"processed_range":"CH036","quality_extension_results":quality}
        return manifest, state, status

    def test_promotion_binds_quality_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); manifest, state, status = self.fixture(root)
            apply_successful_promotion(project_root=root, manifest=manifest, project_state_path=state, status_payload=status)
            evidence = json.loads((root / "evidence/CH036/CHAPTER_EVIDENCE_BUNDLE.json").read_text(encoding="utf-8"))
            self.assertEqual(evidence["quality_extension"]["range"], "CH036")
            self.assertEqual(json.loads(state.read_text())["last_quality_extension_range"], "CH036")

    def test_tampered_scan_blocks_atomic_promotion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); manifest, state, status = self.fixture(root)
            (root / "audits/AI_TEXTURE_SCAN_CH036.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(PromotionError, "QUALITY_EXTENSION_INVALID"):
                apply_successful_promotion(project_root=root, manifest=manifest, project_state_path=state, status_payload=status)
            self.assertFalse((root / "正文/CH036_Test.md").exists())


if __name__ == "__main__":
    unittest.main()
