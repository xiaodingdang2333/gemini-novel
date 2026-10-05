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
            def archived(source, target):
                target.write_bytes(b"fixture backup")
                return before
            with patch("scripts.novel_automation.agy_author_transport.archive_trajectory", side_effect=archived), \
                 patch("scripts.novel_automation.agy_author_transport.trajectory_snapshot", return_value=after), \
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


class NativeCheckpointArchiveTests(CurrentTurnProofTests):
    def clear_fixture(self, folder):
        import sqlite3
        from scripts.novel_automation.agy_author_transport import archive_trajectory
        events,_,_=self.fixture()
        source=Path(folder)/'live.db';backup=Path(folder)/'history.db'
        with sqlite3.connect(source) as db:
            db.execute('CREATE TABLE steps(idx integer,step_type integer,status integer,error_details blob,step_payload blob)')
            db.execute('INSERT INTO steps VALUES(41,15,3,NULL,?)',(b'prior actual prose',))
            db.execute('INSERT INTO steps VALUES(42,17,3,NULL,?)',(events[-1]['result']['error'].encode(),))
        before=archive_trajectory(source,backup)
        after=copy.deepcopy(before);after['last_index']=45
        after['rows'][0].update(status=5,payload_sha256='native-cleared')
        after['rows'] += [{'index':i,'type':t,'status':3,'has_error_details':False,'payload_sha256':str(i),'quota_error':b''} for i,t in [(43,14),(44,23),(45,15)]]
        events[2]['step_update']['step_index']=45
        events.insert(2,{'event':'step_update','step_update':{'conversation_id':'same','step_index':44,'step_type':'checkpoint','state':'DONE','text_delta':''}})
        return events,before,after,source,backup

    def test_native_clear_requires_exact_archived_history(self):
        with tempfile.TemporaryDirectory() as folder:
            events,before,after,source,backup=self.clear_fixture(folder)
            proof=verify_current_turn(self.raw(events),before,after,'same',backup)
            self.assertEqual(proof['native_checkpoint_cleared_old_indices'],[41])
            self.assertFalse(proof['history_unchanged'])
            self.assertTrue(proof['historical_error_unchanged'])
            self.assertEqual(backup.stat().st_mode & 0o777,0o400)
            import sqlite3
            with sqlite3.connect(source) as db:self.assertEqual(db.execute('SELECT status FROM steps WHERE idx=41').fetchone()[0],3)

    def test_clear_without_backup_and_with_changed_error_remains_blocked(self):
        with tempfile.TemporaryDirectory() as folder:
            events,before,after,source,backup=self.clear_fixture(folder)
            with self.assertRaises(ValueError):verify_current_turn(self.raw(events),before,after,'same')
            after['rows'][1]['payload_sha256']='changed-error'
            with self.assertRaises(ValueError):verify_current_turn(self.raw(events),before,after,'same',backup)

    def test_clear_without_current_checkpoint_or_with_fresh_error_blocks(self):
        for fresh_error in [False,True]:
            with tempfile.TemporaryDirectory() as folder:
                events,before,after,source,backup=self.clear_fixture(folder)
                after['rows'][-2]['type']=17 if fresh_error else 101
                with self.assertRaises(ValueError):verify_current_turn(self.raw(events),before,after,'same',backup)

    def delayed_fixture(self, folder):
        import sqlite3
        from scripts.novel_automation.agy_author_transport import archive_trajectory
        events,before,after,source,backup=self.clear_fixture(folder)
        backup.unlink()
        with sqlite3.connect(source) as db:
            for index,kind in [(43,14),(44,101),(45,23),(46,15)]:
                db.execute('INSERT INTO steps VALUES(?,?,3,NULL,?)',(index,kind,str(index).encode()))
        before=archive_trajectory(source,backup)
        after=copy.deepcopy(before);after['last_index']=48
        after['rows'][0].update(status=5,payload_sha256='native-cleared')
        after['rows'] += [{'index':i,'type':t,'status':3,'has_error_details':False,'payload_sha256':str(i),'quota_error':b''} for i,t in [(47,14),(48,15)]]
        events,_,_=self.fixture()
        events[1]['step_update']['step_index']=47;events[2]['step_update']['step_index']=48
        return events,before,after,backup

    def test_delayed_clear_accepts_only_adjacent_complete_archived_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            events,before,after,backup=self.delayed_fixture(folder)
            proof=verify_current_turn(self.raw(events),before,after,'same',backup)
            self.assertEqual(proof['native_checkpoint_scope'],'IMMEDIATELY_PRECEDING_DONE_TURN')
            self.assertEqual(proof['native_checkpoint_index'],45)
            self.assertEqual(proof['native_checkpoint_cleared_old_indices'],[41])
            self.assertFalse(proof['history_unchanged'])

    def test_delayed_clear_rejects_changed_tail_missing_archive_and_fresh_error(self):
        for case in ['changed','incomplete','tool','missing_archive','fresh_error']:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as folder:
                events,before,after,backup=self.delayed_fixture(folder)
                if case=='changed':after['rows'][-3]['payload_sha256']='changed-checkpoint'
                if case=='incomplete':after['rows'][-3]['status']=1
                if case=='tool':after['rows'][-3]['type']=7
                if case=='fresh_error':after['rows'][-1]['type']=17
                with self.assertRaises(ValueError):verify_current_turn(self.raw(events),before,after,'same',None if case=='missing_archive' else backup)

    def test_native_error_trace_clearing_preserves_identity_and_archive(self):
        import sqlite3,hashlib
        from scripts.novel_automation.agy_author_transport import archive_trajectory,native_quota_error_identity
        def varint(value):
            out=bytearray()
            while value>127:out.append((value&127)|128);value>>=7
            out.append(value);return bytes(out)
        def field(number,data):return varint((number<<3)|2)+varint(len(data))+data
        def error_payload(message,trace):
            inner=field(1,message)+field(2,b'RESOURCE_EXHAUSTED (code 429): '+message)
            if trace:inner+=field(3,b'original HTTP trace')+field(10,b'metadata1')+field(10,b'metadata2')
            return field(24,field(3,inner))
        with tempfile.TemporaryDirectory() as folder:
            events,before,after,source,backup=self.clear_fixture(folder)
            message=events[-1]['result']['error'].encode();original=error_payload(message,True);cleared=error_payload(message,False)
            with sqlite3.connect(source) as db:db.execute('UPDATE steps SET step_payload=? WHERE idx=42',(original,))
            backup.unlink();before=archive_trajectory(source,backup)
            after['rows'][1].update(status=5,payload_sha256=hashlib.sha256(cleared).hexdigest(),quota_error=cleared,quota_error_identity=native_quota_error_identity(cleared))
            proof=verify_current_turn(self.raw(events),before,after,'same',backup)
            self.assertFalse(proof['historical_error_unchanged'])
            self.assertTrue(proof['historical_error_identity_unchanged'])
            self.assertEqual(proof['native_checkpoint_cleared_error_indices'],[42])
            after['rows'][1]['quota_error_identity']=native_quota_error_identity(error_payload(b'Individual quota reached. Resets in 5h.',False))
            with self.assertRaises(ValueError):verify_current_turn(self.raw(events),before,after,'same',backup)

    def test_missing_or_malformed_native_error_identity_is_never_trusted(self):
        from scripts.novel_automation.agy_author_transport import native_quota_error_identity
        for payload in [b'',b'Individual quota reached. Resets in 2h.',b'\xc2\x01\xff']:
            self.assertIsNone(native_quota_error_identity(payload))
