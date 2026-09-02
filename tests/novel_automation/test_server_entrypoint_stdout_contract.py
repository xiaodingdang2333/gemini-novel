from __future__ import annotations

import contextlib
import io
import unittest

from scripts.novel_automation.server_entrypoint import _call_with_stdout_quarantined


class ServerEntrypointStdoutContractTests(unittest.TestCase):
    def test_child_stdout_is_quarantined_and_mirrored_to_stderr(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()

        def noisy_call() -> int:
            print("PASS: child validator output")
            return 7

        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = _call_with_stdout_quarantined(noisy_call)

        self.assertEqual(result, 7)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("[dispatcher-child-stdout]", stderr.getvalue())
        self.assertIn("PASS: child validator output", stderr.getvalue())

    def test_child_exception_keeps_stdout_quarantined(self) -> None:
        stdout = io.StringIO()
        stderr = io.StringIO()

        def noisy_failure() -> None:
            print("before failure")
            raise RuntimeError("boom")

        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            with self.assertRaisesRegex(RuntimeError, "boom"):
                _call_with_stdout_quarantined(noisy_failure)

        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("before failure", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
