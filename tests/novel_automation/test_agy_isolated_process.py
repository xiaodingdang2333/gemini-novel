import unittest
import json
import sys
import hashlib
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import jsonschema

from scripts.novel_quality_runtime.agy_isolated_process import parse_judgment, parse_stream_turn, run_stream_turn, native_agy_binary
from scripts.novel_quality_runtime.calibrate_isolated_reviewer import invoke, CASES, native_runtime_hashes
from scripts.novel_automation.isolated_review import _calibration_receipt


class NativeExecutablePinTests(unittest.TestCase):
    def test_pin_validates_actual_bytes_and_rejects_mutation(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            binary = home / "agy"
            binary.write_bytes(b"native executable fixture")
            pin = home / ".local/state/gemini-novel/agy-executable.json"
            pin.parent.mkdir(parents=True)
            pin.write_text(json.dumps({"path": str(binary), "sha256": hashlib.sha256(binary.read_bytes()).hexdigest()}))
            with patch("scripts.novel_quality_runtime.agy_isolated_process.Path.home", return_value=home):
                self.assertEqual(native_agy_binary(), str(binary))
                binary.write_bytes(b"changed executable")
                with self.assertRaisesRegex(RuntimeError, "AGY_PINNED_EXECUTABLE_INVALID"):
                    native_agy_binary()


class CalibrationBindingTests(unittest.TestCase):
    def test_native_helper_change_invalidates_previous_calibration(self):
        root = Path(__file__).resolve().parents[2]
        command = "python3 " + str(root / "scripts/novel_quality_runtime/isolated_agy_cli.py")
        receipt = {"schema_version": "1.0", "result": "PASS", "cases_total": 10,
                   "cases_passed": 10, "order_swap_stable": True, "executor": "fixture",
                   "reviewer_command_sha256": hashlib.sha256(command.encode()).hexdigest(),
                   "native_runtime_sha256": native_runtime_hashes(command)}
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "calibration.json"
            path.write_text(json.dumps(receipt))
            with patch.dict("os.environ", {"NOVEL_ISOLATED_REVIEW_CALIBRATION_RECEIPT": str(path)}):
                self.assertEqual(_calibration_receipt(command)[0], [])
                receipt["native_runtime_sha256"]["scripts/novel_quality_runtime/agy_isolated_process.py"] = "0" * 64
                path.write_text(json.dumps(receipt))
                self.assertIn("ISOLATED_REVIEW_CALIBRATION_NATIVE_RUNTIME_CHANGED", _calibration_receipt(command)[0])

    def test_diagnostics_keep_stable_codes_and_drop_arbitrary_error_text(self):
        diagnostic = {}
        failed = SimpleNamespace(returncode=2, stdout="", stderr=json.dumps({
            "error": "AGY_REVIEW_FAILED", "detail": "UNTRUSTED_PRIVATE_VALUE_FIXTURE"}))
        with patch("scripts.novel_quality_runtime.calibrate_isolated_reviewer.subprocess.run", return_value=failed):
            self.assertEqual(invoke("fixture-review", CASES[0], False, 10, diagnostic), (False, None))
        self.assertEqual(diagnostic["error"], "AGY_REVIEW_FAILED")
        self.assertNotIn("detail", diagnostic)


class StreamContractTests(unittest.TestCase):
    def stream(self, response="READY"):
        return [
            {"event": "init", "conversation_id": "fresh", "init": {}},
            {"event": "result", "result": {"conversation_id": "fresh", "status": "SUCCESS", "response": response}},
        ]

    def parse(self, events):
        return parse_stream_turn("\n".join(json.dumps(e) for e in events))

    def test_empty_success_is_failure(self):
        with self.assertRaisesRegex(ValueError, "EMPTY"):
            self.parse(self.stream(""))

    def test_multiple_terminal_results_rejected(self):
        events = self.stream()
        with self.assertRaisesRegex(ValueError, "COUNT"):
            self.parse(events + [events[-1]])

    def test_context_switch_rejected(self):
        events = self.stream()
        events[-1]["result"]["conversation_id"] = "other"
        with self.assertRaisesRegex(ValueError, "CONVERSATION_CHANGED"):
            self.parse(events)

    def test_actual_tool_call_rejected_even_with_valid_final(self):
        events = self.stream()
        events.insert(1, {"event": "step_update", "step_update": {
            "conversation_id": "fresh", "step_type": "tool", "tool_name": "run_command"}})
        with self.assertRaisesRegex(ValueError, "FORBIDDEN"):
            self.parse(events)

    def test_large_input_not_argv_and_stdin_kept_open(self):
        # The fake peer waits for its prompt, sends the result, then expects EOF.
        # An argv payload of this size cannot be executed on Linux.
        peer = """import sys,json
print(json.dumps({'event':'init','conversation_id':'fresh','init':{}}),flush=True)
msg=json.loads(sys.stdin.readline())
blocks=msg['message']['content']
assert all(b['type']=='text' and len(b['text'])<=6000 for b in blocks)
text=''.join(b['text'] for b in blocks)
assert len(text)==60008
print(json.dumps({'event':'result','result':{'conversation_id':'fresh','status':'SUCCESS','response':text[-8:]}}),flush=True)
assert sys.stdin.read()==''
"""
        envelope, _ = run_stream_turn([sys.executable, "-c", peer], "填" * 60000 + "ENDMARK!", timeout=5)
        self.assertEqual(envelope["response"], "ENDMARK!")

    def test_stalled_turn_times_out_and_preserves_partial_attempt(self):
        peer = """import sys,json,time
print(json.dumps({'event':'init','conversation_id':'fresh','init':{}}),flush=True)
sys.stdin.readline()
time.sleep(30)
"""
        with tempfile.TemporaryDirectory() as td:
            raw = Path(td) / "failed-attempt.ndjson"
            with self.assertRaisesRegex(RuntimeError, "AGY_STREAM_TURN_TIMEOUT"):
                run_stream_turn([sys.executable, "-c", peer], "fixture", timeout=0.2, raw_path=raw)
            self.assertEqual(json.loads(raw.read_text())["event"], "init")


class JudgmentContractTests(unittest.TestCase):
    schema = {"type": "object", "properties": {"result": {"enum": ["PASS", "BLOCKED"]}},
              "required": ["result"], "additionalProperties": False}

    def test_actual_cli_identical_schema_repetition(self):
        value, count = parse_judgment('{"result":"PASS"}\n{"result":"PASS"}\n', self.schema)
        self.assertEqual(value, {"result": "PASS"})
        self.assertEqual(count, 2)

    def test_conflicting_verdicts_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "CONFLICTING"):
            parse_judgment('{"result":"PASS"}\n{"result":"BLOCKED"}', self.schema)

    def test_extra_prose_is_not_silently_discarded(self):
        with self.assertRaises(ValueError):
            parse_judgment('{"result":"PASS"}\nActually, it failed.', self.schema)

    def test_fabricated_executor_field_is_rejected(self):
        with self.assertRaises(jsonschema.ValidationError):
            parse_judgment('{"result":"PASS","executor":"human"}', self.schema)

    def test_missing_result_is_rejected(self):
        with self.assertRaises(jsonschema.ValidationError):
            parse_judgment('{}', self.schema)

    def test_empty_response_does_not_pass(self):
        with self.assertRaisesRegex(ValueError, "EMPTY"):
            parse_judgment(' ', self.schema)
