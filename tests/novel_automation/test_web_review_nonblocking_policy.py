from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class WebReviewAutoPollingPolicyTests(unittest.TestCase):
    def test_web_batch_policy_requires_two_minute_status_polling(self) -> None:
        data = json.loads((ROOT / "workflow/current/WEB_SERVER_BATCH_POLICY.json").read_text())
        web = data["web"]
        self.assertEqual(web["remote_review_wait_mode"], "AUTO_STATUS_POLL_EVERY_120_SECONDS_UNTIL_TERMINAL")
        self.assertEqual(web["status_poll_interval_seconds"], 120)
        self.assertTrue(web["status_polling_required_while_running"])
        self.assertEqual(web["continuous_read_process_output_polling"], "FORBIDDEN")
        self.assertEqual(web["max_review_status_reads_per_assistant_response"], "UNTIL_TERMINAL")
        self.assertEqual(web["after_background_review_start"], "KEEP_WEB_CHAIN_ALIVE_AND_POLL_STATUS")
        self.assertEqual(web["duplicate_review_start_while_running"], "FORBIDDEN")
        self.assertEqual(
            web["on_review_pass"],
            "STOP_ONLY_AT_PASS_AWAITING_HUMAN_APPROVAL_AND_SHOW_HUMAN_REVIEW_PACKAGE",
        )

    def test_machine_gate_matches_web_policy(self) -> None:
        data = json.loads((ROOT / "workflow/current/MACHINE_GATES.json").read_text())
        matches=[]
        def walk(x):
            if isinstance(x, dict):
                if x.get("background_job_module") == "scripts.novel_automation.isolated_review_job":
                    matches.append(x)
                for value in x.values():
                    walk(value)
            elif isinstance(x, list):
                for value in x:
                    walk(value)
        walk(data)
        self.assertTrue(matches)
        gate=matches[0]
        self.assertTrue(gate["remote_review_process_must_be_background"])
        self.assertTrue(gate["continuous_read_process_output_polling_forbidden"])
        self.assertTrue(gate["remote_shell_sleep_polling_forbidden"])
        self.assertEqual(gate["web_status_poll_interval_seconds"], 120)
        self.assertTrue(gate["web_status_polling_required_until_terminal"])
        self.assertEqual(gate["max_status_reads_per_assistant_response"], "UNTIL_TERMINAL")
        self.assertTrue(gate["after_background_start_must_keep_polling"])
        self.assertTrue(gate["duplicate_background_start_forbidden"])
        self.assertEqual(gate["only_normal_stop_status"], "PASS_AWAITING_HUMAN_APPROVAL")


if __name__ == "__main__":
    unittest.main()
