from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class WebReviewNonblockingPolicyTests(unittest.TestCase):
    def test_web_batch_policy_forbids_foreground_waiting(self) -> None:
        data = json.loads((ROOT / "workflow/current/WEB_SERVER_BATCH_POLICY.json").read_text())
        web = data["web"]
        self.assertEqual(web["foreground_sleep_or_delayed_status_poll"], "FORBIDDEN")
        self.assertEqual(web["continuous_read_process_output_polling"], "FORBIDDEN")
        self.assertEqual(web["max_review_status_reads_per_assistant_response"], 1)
        self.assertTrue(web["must_not_hold_web_reply_open_while_review_running"])
        self.assertEqual(web["after_background_review_start"], "RETURN_CONTROL_TO_USER_IMMEDIATELY")

    def test_machine_gate_matches_web_policy(self) -> None:
        data = json.loads((ROOT / "workflow/current/MACHINE_GATES.json").read_text())
        matches=[]
        def walk(x):
            if isinstance(x, dict):
                if x.get("background_job_module") == "scripts.novel_automation.isolated_review_job":
                    matches.append(x)
                for value in x.values(): walk(value)
            elif isinstance(x, list):
                for value in x: walk(value)
        walk(data)
        self.assertTrue(matches)
        gate=matches[0]
        self.assertTrue(gate["foreground_sleep_polling_forbidden"])
        self.assertTrue(gate["delayed_status_command_forbidden"])
        self.assertEqual(gate["max_status_reads_per_assistant_response"], 1)
        self.assertTrue(gate["after_background_start_must_return_control"])


if __name__ == "__main__":
    unittest.main()
