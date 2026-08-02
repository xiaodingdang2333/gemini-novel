from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_quality_runtime.validate_editorial_readiness_for_upload import validate_editorial_readiness


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class EditorialReadinessTests(unittest.TestCase):
    def fixture(self, root: Path) -> tuple[Path, Path]:
        project = root / "novels/book"; formal = project / "正文/CH001_A.md"
        formal.parent.mkdir(parents=True); formal.write_text("# CH001\n正文", encoding="utf-8")
        write_json(project / "工程元数据/AUTOMATION_MANIFEST.json", {"project_id":"book-1","formal_directory":"正文","receipt_directory":"audits"})
        isolated = project / "audits/ISOLATED_CODEX_REVIEW_EDITORIAL.json"
        write_json(isolated, {"result":"PASS","review_reason":"EDITORIAL_READINESS_BEFORE_SUBMISSION"})
        write_json(project / "audits/EDITORIAL_READINESS_REVIEW.json", {
            "schema_version":"1.0","project_id":"book-1","selected_chapters":["CH001"],
            "formal_sha256":{"CH001":hashlib.sha256(formal.read_bytes()).hexdigest()},
            "isolated_review_ref":"audits/ISOLATED_CODEX_REVIEW_EDITORIAL.json",
            "isolated_review_sha256":hashlib.sha256(isolated.read_bytes()).hexdigest(),"result":"PASS"
        })
        return project, formal

    def test_exact_bound_receipt_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project, _ = self.fixture(Path(tmp))
            self.assertEqual(validate_editorial_readiness(project=project)["result"], "PASS")

    def test_formal_or_review_tamper_invalidates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project, formal = self.fixture(Path(tmp)); formal.write_text("# CH001\n已改", encoding="utf-8")
            self.assertIn("EDITORIAL_READINESS_FORMAL_SHA_MISMATCH:CH001", validate_editorial_readiness(project=project)["blocking_reasons"])
        with tempfile.TemporaryDirectory() as tmp:
            project, _ = self.fixture(Path(tmp)); (project / "audits/ISOLATED_CODEX_REVIEW_EDITORIAL.json").write_text("{}", encoding="utf-8")
            self.assertEqual(validate_editorial_readiness(project=project)["result"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
