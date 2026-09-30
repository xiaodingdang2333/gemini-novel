import unittest

import jsonschema

from scripts.novel_quality_runtime.agy_isolated_process import parse_judgment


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
