import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.novel_automation.agy_author_transport import verify_current_turn, run_stream_turn


class CurrentTurnProofTests(unittest.TestCase):
    def fixture(self):
        error = "Individual quota reached. Resets in 2h50m55s."
        old = {"index": 42, "type": 17, "status": 3, "has_error_details": False,
               "payload_sha256": "old", "quota_error": error.encode()}
        before = {"last_index": 42, "rows": [old]}
        after = {"last_index": 44, "rows": [old, *[
            {"index": i, "type": t, "status": 3, "has_error_details": False,
             "payload_sha256": str(i), "quota_error": b""} for i, t in [(43, 14), (44, 15)]]]}
        events = [{"event": "init", "conversation_id": "same", "init": {
            "agent": "novel-author", "model": "gemini-3.1-pro-high"}}, *[
            {"event": "step_update", "step_update": {"conversation_id": "same", "step_index": i,
             "step_type": t, "state": "DONE", "text_delta": '{"chapter":"CH006"}' if i == 44 else ""}}
            for i, t in [(43, "user_input"), (44, "agent_response")]],
            {"event": "result", "result": {"conversation_id": "same", "status": "ERROR", "error": error,
             "response": '{"chapter":"CH006"}'}}]
        return events, before, after

    def raw(self, events):
        return "\n".join(json.dumps(e) for e in events)

    def test_current_done_proven_without_changing_error(self):
        events, before, after = self.fixture()
        proof = verify_current_turn(self.raw(events), before, after, "same")
        self.assertEqual(proof["native_current_turn_state"], "DONE")
        self.assertEqual(events[-1]["result"]["status"], "ERROR")

    def test_fresh_error_step_blocks(self):
        events, before, after = self.fixture()
        after["rows"][-1]["type"] = 17
        with self.assertRaises(ValueError):
            verify_current_turn(self.raw(events), before, after, "same")

    def test_incomplete_native_state_blocks(self):
        events, before, after = self.fixture()
        after["rows"][-1]["status"] = 1
        with self.assertRaises(ValueError):
            verify_current_turn(self.raw(events), before, after, "same")

    def test_history_mutation_blocks(self):
        events, before, after = self.fixture()
        after = copy.deepcopy(after)
        after["rows"][0]["payload_sha256"] = "changed"
        with self.assertRaises(ValueError):
            verify_current_turn(self.raw(events), before, after, "same")

    def test_new_error_message_not_ignored(self):
        events, before, after = self.fixture()
        events[-1]["result"]["error"] = "Individual quota reached. Resets in 5h."
        with self.assertRaises(ValueError):
            verify_current_turn(self.raw(events), before, after, "same")

    def test_tools_identity_replay_and_response_mismatch_block(self):
        for change in ["tool", "identity", "replay", "response", "active"]:
            events, before, after = self.fixture()
            if change == "tool": events[2]["step_update"]["tool_info"] = {"name": "run"}
            if change == "identity": events[0]["init"]["agent"] = "reviewer"
            if change == "replay": events[1]["step_update"]["step_index"] = 42
            if change == "response": events[-1]["result"]["response"] = "different"
            if change == "active": events[2]["step_update"]["state"] = "ACTIVE"
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify_current_turn(self.raw(events), before, after, "same")

    def test_missing_result_and_duplicate_result_block(self):
        for duplicate in [False, True]:
            events, before, after = self.fixture()
            events = events + [events[-1]] if duplicate else events[:-1]
            with self.assertRaises(ValueError):
                verify_current_turn(self.raw(events), before, after, "same")

    def fail_after_init(self, kwargs):
        kwargs["on_init"]()
        raise ValueError("AGY_STREAM_EMPTY_OR_FAILED_RESULT")

    def test_transport_keeps_native_error_and_writes_proof(self):
        events, before, after = self.fixture()
        with tempfile.TemporaryDirectory() as folder:
            raw_path = Path(folder) / "raw.ndjson"
            raw_path.write_text(self.raw(events))
            with patch("scripts.novel_automation.agy_author_transport.trajectory_snapshot", side_effect=[before, after]), \
                 patch("scripts.novel_automation.agy_author_transport.strict_turn", side_effect=lambda *a, **k: self.fail_after_init(k)):
                result, raw = run_stream_turn(["agy", "--conversation", "same"], "prompt", raw_path=raw_path)
            self.assertEqual(result["status"], "ERROR")
            self.assertEqual(result["native_current_turn_state"], "DONE")
            self.assertTrue(Path(result["current_turn_proof_ref"]).is_file())
            self.assertEqual(raw, raw_path.read_text())

    def test_protocol_failure_cannot_use_fallback(self):
        events, before, after = self.fixture()
        with patch("scripts.novel_automation.agy_author_transport.trajectory_snapshot", return_value=before), \
             patch("scripts.novel_automation.agy_author_transport.strict_turn", side_effect=ValueError("AGY_STREAM_PROTOCOL_ERROR")):
            with self.assertRaisesRegex(ValueError, "AGY_STREAM_PROTOCOL_ERROR"):
                run_stream_turn(["agy", "--conversation", "same"], "prompt", raw_path=Path("unused"))


class InitSnapshotOrderingTests(unittest.TestCase):
    def test_snapshot_precedes_user_content_and_preserves_full_unicode(self):
        import sys, hashlib
        from scripts.novel_automation.agy_author_transport import strict_turn
        with tempfile.TemporaryDirectory() as folder:
            marker=Path(folder)/'snapshot'; raw_path=Path(folder)/'raw.ndjson'
            prompt='原生正文中文'*2500+'🌙'
            program="""import sys,json,hashlib
from pathlib import Path
print(json.dumps({'event':'init','conversation_id':'same','init':{}}),flush=True)
user=json.loads(sys.stdin.readline())
assert Path(sys.argv[1]).exists()
text=''.join(v['text'] for v in user['message']['content'])
assert hashlib.sha256(text.encode()).hexdigest()==sys.argv[2]
print(json.dumps({'event':'result','result':{'conversation_id':'same','status':'SUCCESS','response':'ok'}}),flush=True)
"""
            result,raw=strict_turn([sys.executable,'-c',program,str(marker),hashlib.sha256(prompt.encode()).hexdigest()],prompt,timeout=10,raw_path=raw_path,on_init=lambda:marker.write_text('before-input'))
            self.assertEqual(result['status'],'SUCCESS')
            self.assertEqual(raw,raw_path.read_text())
