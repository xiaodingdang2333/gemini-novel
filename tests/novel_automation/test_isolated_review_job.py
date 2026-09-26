from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.novel_automation import isolated_review_job as job


class IsolatedReviewJobTests(unittest.TestCase):
    def test_state_root_follows_breaker_parent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            breaker = Path(td) / "state" / "isolated-review-breaker.json"
            with patch.dict(
                os.environ,
                {
                    "NOVEL_ISOLATED_REVIEW_BREAKER_STATE": str(breaker),
                    "NOVEL_REVIEW_JOB_STATE_DIR": "",
                },
            ):
                self.assertEqual(job._state_root(), breaker.parent / "review-jobs")

    def test_read_status_marks_dead_worker_failed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "project"
            root.mkdir()
            state = Path(td) / "jobs"
            with patch.dict(os.environ, {"NOVEL_REVIEW_JOB_STATE_DIR": str(state)}):
                status_path, _, _ = job._job_paths(root, 1, 5)
                payload = job._base_status(
                    project_root=root,
                    start=1,
                    end=5,
                    review_reason="TEST",
                    pid=99999999,
                )
                payload["status"] = "RUNNING"
                job._atomic_json(status_path, payload)
                result = job.read_status(project_root=root, start=1, end=5)
                self.assertEqual(result["status"], "FAILED")
                self.assertEqual(result["reasons"], ["REVIEW_JOB_WORKER_NOT_RUNNING"])

    def test_launch_deduplicates_live_worker(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "project"
            root.mkdir()
            state = Path(td) / "jobs"
            with patch.dict(os.environ, {"NOVEL_REVIEW_JOB_STATE_DIR": str(state)}):
                status_path, _, _ = job._job_paths(root, 1, 5)
                payload = job._base_status(
                    project_root=root,
                    start=1,
                    end=5,
                    review_reason="ACTIVE",
                    pid=12345,
                )
                payload["status"] = "RUNNING"
                job._atomic_json(status_path, payload)
                with patch.object(job, "_pid_alive", return_value=True):
                    result = job.launch_job(
                        project_root=root,
                        start=1,
                        end=5,
                        review_reason="NEW",
                    )
                self.assertEqual(result["launch"], "ALREADY_RUNNING")
                self.assertEqual(result["review_reason"], "ACTIVE")

    def test_worker_records_pass(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "project"
            root.mkdir()
            state = Path(td) / "jobs"
            with patch.dict(os.environ, {"NOVEL_REVIEW_JOB_STATE_DIR": str(state)}):
                with patch.object(
                    job,
                    "_load_review_inputs",
                    return_value=(
                        {"workflow_version": "3.1.4"},
                        {"workflow_migration_version": "4.2.0"},
                        "正文",
                        {},
                        [],
                    ),
                ), patch.object(
                    job,
                    "run_resilient_isolated_review",
                    return_value=([], {"result": "PASS"}),
                ) as review_mock:
                    result = job.run_worker(
                        project_root=root,
                        start=1,
                        end=5,
                        review_reason="TEST",
                    )
                self.assertEqual(result["status"], "PASS")
                self.assertTrue(review_mock.call_args.kwargs["four_zero_project"])
                status_path, _, _ = job._job_paths(root, 1, 5)
                persisted = json.loads(status_path.read_text(encoding="utf-8"))
                self.assertEqual(persisted["phase"], "COMPLETE")
                self.assertEqual(persisted["evidence"], {"result": "PASS"})


if __name__ == "__main__":
    unittest.main()
