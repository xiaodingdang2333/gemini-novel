import unittest
import json
import sys
import hashlib
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import jsonschema

from scripts.novel_quality_runtime.agy_isolated_process import parse_judgment, parse_stream_turn, run_stream_turn, native_agy_binary, parse_or_native_format_repair
from scripts.novel_quality_runtime.calibrate_isolated_reviewer import invoke, CASES, native_runtime_hashes
from scripts.novel_automation.isolated_review import _calibration_receipt


class NativePromptContractTests(unittest.TestCase):
    def test_production_shape_precedes_full_unmodified_packet(self):
        from scripts.novel_quality_runtime import isolated_agy_cli as cli
        schema = {"type": "object", "required": ["structural_audit"],
                  "properties": {"structural_audit": {"type": "object"}}}
        packet = "ANONYMIZED_TEXT全文：一段不可删除的待审文本。"
        native = SimpleNamespace(run_agy=lambda **kwargs: {"judgment": {"structural_audit": {}}})
        with patch.dict(sys.modules, {"agy_isolated_process": native}), patch.object(native, "run_agy", wraps=native.run_agy) as run:
            cli.invoke_agy(root=Path("."), schema=schema, prompt=packet)
        prompt = run.call_args.kwargs["prompt"]
        self.assertTrue(prompt.endswith(packet))
        encoded = prompt.split("以下Schema是本轮唯一输出格式：\n", 1)[1].split("\n\n", 1)[0]
        self.assertEqual(json.loads(encoded), schema)
        self.assertIn("structural_audit必须是对象，", prompt)
        self.assertIn("chapter_ledger数组与macro_repetition对象", prompt)
        self.assertNotIn("structural_audit必须是对象数组", prompt)

    def test_calibration_keeps_its_own_contract_without_production_fields(self):
        from scripts.novel_quality_runtime import isolated_agy_cli as cli
        schema = {"type": "object", "properties": {"choice": {"enum": ["A", "B"]}}}
        native = SimpleNamespace(run_agy=lambda **kwargs: {"judgment": {"choice": "A"}})
        with patch.dict(sys.modules, {"agy_isolated_process": native}), patch.object(native, "run_agy", wraps=native.run_agy) as run:
            cli.invoke_agy(root=Path("."), schema=schema, prompt="实际A/B样本")
        prompt = run.call_args.kwargs["prompt"]
        self.assertNotIn("chapter_ledger", prompt)
        self.assertTrue(prompt.endswith("实际A/B样本"))


class NativeFormatRepairTests(unittest.TestCase):
    schema = {"type": "object", "required": ["choice"], "additionalProperties": False,
              "properties": {"choice": {"enum": ["A", "B"]}}}

    def envelope(self, response):
        return {"response": response, "status": "SUCCESS", "conversation_id": "fixture",
                "stream_init": {"model": "gemini-3.1-pro-high", "agent": "novel-independent-review"}}

    def test_fenced_output_is_not_normalized_and_native_followup_supplies_verdict(self):
        initial = self.envelope('```json\n{"choice":"A"}\n```')
        with tempfile.TemporaryDirectory() as td, patch(
                "scripts.novel_quality_runtime.agy_isolated_process.run_stream_turn",
                return_value=(self.envelope('{"choice":"B"}'), "raw")) as run:
            judgment, _, proof = parse_or_native_format_repair(
                initial, self.schema, ["agy", "--new-project"], timeout=10, env={}, raw_directory=Path(td))
        self.assertEqual(judgment, {"choice": "B"})
        self.assertTrue(proof["format_repair_performed"])
        self.assertEqual(run.call_count, 1)
        self.assertEqual(run.call_args.args[0], ["agy", "--conversation", "fixture"])

    def test_valid_output_does_not_start_another_turn(self):
        with patch("scripts.novel_quality_runtime.agy_isolated_process.run_stream_turn") as run:
            judgment, _, proof = parse_or_native_format_repair(
                self.envelope('{"choice":"A"}'), self.schema, ["agy"], timeout=10, env={}, raw_directory=Path("."))
        self.assertFalse(proof["format_repair_performed"])
        run.assert_not_called()

    def test_second_invalid_output_fails_without_a_third_attempt(self):
        with tempfile.TemporaryDirectory() as td, patch(
                "scripts.novel_quality_runtime.agy_isolated_process.run_stream_turn",
                return_value=(self.envelope('```json\n{"choice":"A"}\n```'), "raw")) as run:
            with self.assertRaises(json.JSONDecodeError):
                parse_or_native_format_repair(self.envelope("invalid"), self.schema,
                    ["agy"], timeout=10, env={}, raw_directory=Path(td))
        self.assertEqual(run.call_count, 1)

    def test_conflicting_valid_judgments_are_rejected_without_format_repair(self):
        with patch("scripts.novel_quality_runtime.agy_isolated_process.run_stream_turn") as run:
            with self.assertRaisesRegex(ValueError, "CONFLICTING_JUDGMENTS"):
                parse_or_native_format_repair(self.envelope('{"choice":"A"}{"choice":"B"}'),
                    self.schema, ["agy"], timeout=10, env={}, raw_directory=Path("."))
        run.assert_not_called()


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
