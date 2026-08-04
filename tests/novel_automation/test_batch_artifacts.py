from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.batch_artifacts import (
    build_batch_validation_result,
    build_web_review_queue,
    write_batch_artifacts,
)


class BatchArtifactsTests(unittest.TestCase):
    def _status(self):
        return {
            "project_id": "demo-project",
            "branch": "novel/demo",
            "source_commit": "abc123",
            "fingerprint": "fingerprint",
            "requested_range": "CH008-CH012",
            "promoted_range": "CH008-CH010",
            "formal_until_before": 7,
            "formal_until_after": 10,
            "status": "PASS",
            "batch_first_blocked_chapter": "CH011",
            "batch_blocking_reasons": ["LENGTH_TOO_SHORT"],
            "validation_results": [
                {"chapter": "CH008", "result": "PASS", "reasons": []},
                {"chapter": "CH009", "result": "PASS", "reasons": []},
                {"chapter": "CH010", "result": "PASS", "reasons": []},
                {"chapter": "CH011", "result": "BLOCKED", "reasons": ["LENGTH_TOO_SHORT"]},
                {"chapter": "CH012", "result": "PASS", "reasons": []},
            ],
            "checked_at": "2026-07-29T00:00:00+00:00",
        }

    def test_batch_result_retains_all_validated_chapters(self):
        payload = build_batch_validation_result(self._status())
        self.assertEqual(payload["requested_range"], "CH008-CH012")
        self.assertEqual(payload["promoted_range"], "CH008-CH010")
        self.assertEqual(payload["first_blocked_chapter"], "CH011")
        self.assertEqual(len(payload["chapter_results"]), 5)

    def test_queue_restarts_from_first_blocked_chapter(self):
        payload = build_web_review_queue(self._status(), batch_size=10)
        self.assertEqual(payload["status"], "BLOCKED_CHAPTER_REVIEW_REQUIRED")
        self.assertEqual(payload["review_range"], "CH011-CH020")
        self.assertEqual(payload["context_range"], "CH010-CH021")

    def test_queue_advances_after_complete_pass(self):
        status = self._status()
        status["batch_first_blocked_chapter"] = None
        status["batch_blocking_reasons"] = []
        status["formal_until_after"] = 12
        payload = build_web_review_queue(status, batch_size=10)
        self.assertEqual(payload["status"], "READY_FOR_WEB_REVIEW")
        self.assertEqual(payload["review_range"], "CH013-CH022")

    def test_isolated_targeted_revision_is_not_misclassified_as_evidence_rebind(self):
        status = self._status()
        status["batch_first_blocked_chapter"] = "CH008"
        status["batch_blocking_reasons"] = ["ISOLATED_REVIEW_TARGETED_REVISION_REQUIRED"]
        payload = build_web_review_queue(status, batch_size=10)
        self.assertEqual(payload["status"], "BLOCKED_CHAPTER_REVIEW_REQUIRED")

    def test_write_batch_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            paths = write_batch_artifacts(receipt_dir=root, status_payload=self._status())
            self.assertEqual({path.name for path in paths}, {
                "BATCH_VALIDATION_RESULT.json",
                "WEB_REVIEW_QUEUE.json",
            })
            self.assertTrue(all(path.is_file() for path in paths))

    def test_write_batch_result_binds_exact_draft_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            project_root = Path(temporary)
            receipt_dir = project_root / "audits"
            draft = project_root / "草稿" / "CH008_示例.md"
            draft.parent.mkdir(parents=True)
            raw = "# 第8章 示例\n\n第一行。\n第二行。\n".encode("utf-8")
            draft.write_bytes(raw)
            status = self._status()
            status["validation_results"][0]["draft_path"] = "草稿/CH008_示例.md"

            write_batch_artifacts(receipt_dir=receipt_dir, status_payload=status)

            payload = json.loads((receipt_dir / "BATCH_VALIDATION_RESULT.json").read_text(encoding="utf-8"))
            binding = payload["chapter_results"][0]["draft_binding"]
            self.assertEqual(binding["status"], "BOUND")
            self.assertEqual(binding["raw_sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(binding["byte_count"], len(raw))
            self.assertEqual(binding["line_count"], 4)

    def test_web_queue_exposes_exact_rebinding_dependencies(self):
        with tempfile.TemporaryDirectory() as temporary:
            project_root = Path(temporary)
            receipt_dir = project_root / "audits"
            draft_dir = project_root / "草稿"
            draft_dir.mkdir(parents=True)
            status = self._status()
            status["requested_range"] = "CH008-CH010"
            status["promoted_range"] = None
            status["formal_until_after"] = 7
            status["batch_first_blocked_chapter"] = "CH008"
            status["batch_blocking_reasons"] = ["PROJECT_REQUIREMENTS_COMPLIANCE_CHAPTER_SHA_MISMATCH"]
            status["validation_results"] = []
            expected_sha = {}
            for number in range(8, 11):
                chapter = f"CH{number:03d}"
                name = f"{chapter}_示例.md"
                raw = f"# {chapter}\n正文{number}\n".encode("utf-8")
                (draft_dir / name).write_bytes(raw)
                status["validation_results"].append({
                    "chapter": chapter,
                    "draft_path": f"草稿/{name}",
                    "result": "PASS",
                    "reasons": [],
                })
                expected_sha[chapter] = hashlib.sha256(raw).hexdigest()
            status["quality_extension_results"] = {
                "config": {"web_session_handoff_interval": 10},
                "project_requirements": {
                    "enabled": True,
                    "is_empty": False,
                    "requirements_sha256": "requirements-sha",
                },
            }
            expected_batch = hashlib.sha256(
                json.dumps(expected_sha, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest()

            write_batch_artifacts(receipt_dir=receipt_dir, status_payload=status)

            queue = json.loads((receipt_dir / "WEB_REVIEW_QUEUE.json").read_text(encoding="utf-8"))
            binding = queue["evidence_binding"]
            self.assertEqual(queue["status"], "EVIDENCE_REBIND_REQUIRED")
            self.assertTrue(binding["repair_required"])
            self.assertEqual(binding["chapter_sha256"], expected_sha)
            self.assertEqual(binding["candidate_batch_sha256"], expected_batch)
            self.assertEqual(
                binding["expected_project_requirements_compliance"]["chapter_sha256"],
                expected_sha,
            )
            self.assertEqual(
                binding["expected_web_session_handoffs"][0],
                {
                    "path": "检查点/WEB_SESSION_HANDOFF_CH010.json",
                    "through_chapter": "CH010",
                    "candidate_batch_sha256": expected_batch,
                    "requirements_sha256": "requirements-sha",
                    "required_status": "READY_FOR_NEW_WEB_SESSION",
                },
            )
            self.assertEqual(binding["repair_order"][-1], "isolated_review")


if __name__ == "__main__":
    unittest.main()
