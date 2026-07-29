from __future__ import annotations

import json
import hashlib
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.semantic_review import SemanticReviewResult
from scripts.novel_automation.novel_dispatcher import _blocked_only_status
from scripts.novel_automation.validate_and_promote_project import validate_project


class PassingReviewer:
    def review(self, *, text: str, language: str, profile: str, dimensions: tuple[str, ...]) -> SemanticReviewResult:
        return SemanticReviewResult(
            status="PASS",
            review_mode="TEST_REAL_EXECUTOR",
            executor="tests.PassingReviewer",
            dimensions={name: {"status": "PASS"} for name in dimensions},
        )


class ProjectEngineTests(unittest.TestCase):
    def test_blocked_only_converts_pass_without_advancing_state(self) -> None:
        status = {
            "project_id": "book-001", "project_path": "novels/Book", "branch": "novel/book",
            "workflow_version": "3.0.1", "validation_profile": "english-commercial-fiction",
            "formal_until_before": 0, "formal_until_after": 1, "status": "PASS", "input_commit": "abc",
            "discovered_range": "CH001-CH001", "processed_range": "CH001-CH001",
            "chapter_results": [{"chapter": "CH001", "result": "PASS"}], "blocking_reasons": [],
        }
        blocked = _blocked_only_status(status)
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["formal_until_before"], 0)
        self.assertEqual(blocked["formal_until_after"], 0)
        self.assertIn("PROMOTION_DISABLED_BY_MODE", blocked["blocking_reasons"])
    def _project(self, root: Path, *, language: str = "zh-CN") -> tuple[Path, dict, dict]:
        project = root / "novels" / "Book"
        for name in ("草稿", "章节任务", "写作授权", "章节合同"):
            (project / name).mkdir(parents=True, exist_ok=True)
        (project / "正文").mkdir(parents=True, exist_ok=True)
        for number in range(1, 6):
            chapter = f"CH{number:03d}"
            formal = project / "正文" / f"{chapter}_Legacy.md"
            formal.write_text(f"# {chapter}\nlegacy formal prose", encoding="utf-8")
            (project / "evidence" / chapter).mkdir(parents=True, exist_ok=True)
            (project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json").write_text(json.dumps({
                "chapter": chapter,
                "formal_ref": f"正文/{chapter}_Legacy.md",
                "formal_utf8_sha256": hashlib.sha256(formal.read_bytes()).hexdigest(),
                "final_decision": {"result": "PASS"},
            }), encoding="utf-8")
        profile = "chinese-commercial-fiction" if language == "zh-CN" else "english-commercial-fiction"
        manifest = {
            "project_id": "book-001",
            "project_path": "novels/Book",
            "production_branch": "novel/book",
            "workflow_version": "3.0.1",
            "language": language,
            "platform": "test",
            "enabled": True,
            "validation_profile": profile,
            "draft_directory": "草稿",
            "formal_directory": "正文",
            "receipt_directory": "audits",
            "chapter_naming_pattern": "CH{number:03d}_*.md",
        }
        return project, manifest, {"formal_until": 5, "branch": "novel/book"}

    def _write_chapter_inputs(self, project: Path, number: int, body: str, measurement: str, minimum: int) -> None:
        chapter = f"CH{number:03d}"
        (project / "草稿" / f"{chapter}_Test.md").write_text(f"# {chapter}\n{body}", encoding="utf-8")
        (project / "章节任务" / f"{chapter}_TASK.json").write_text("{}", encoding="utf-8")
        (project / "写作授权" / f"{chapter}_WRITE_AUTHORIZATION.json").write_text("{}", encoding="utf-8")
        contract = {"measurement": measurement, "minimum": minimum, "maximum": minimum + 100, "version": "1.0"}
        (project / "章节合同" / f"{chapter}_LENGTH_CONTRACT.json").write_text(json.dumps(contract), encoding="utf-8")

    def test_passes_contiguous_chapter_with_real_reviewer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project, manifest, state = self._project(Path(tmp))
            self._write_chapter_inputs(project, 6, "测试正文内容", "BODY_NON_WHITESPACE_CHARACTERS", 6)
            result = validate_project(
                project_root=project, manifest=manifest, project_state=state,
                branch="novel/book", input_commit="abc", reviewer=PassingReviewer(),
            )
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["formal_until_after"], 6)

    def test_unavailable_semantic_review_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project, manifest, state = self._project(Path(tmp))
            self._write_chapter_inputs(project, 6, "测试正文内容", "BODY_NON_WHITESPACE_CHARACTERS", 6)
            result = validate_project(
                project_root=project, manifest=manifest, project_state=state,
                branch="novel/book", input_commit="abc",
            )
            self.assertEqual(result["status"], "BLOCKED")
            self.assertIn("REVIEW_CAPABILITY_UNAVAILABLE", result["blocking_reasons"])

    def test_missing_intermediate_chapter_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project, manifest, state = self._project(Path(tmp))
            self._write_chapter_inputs(project, 7, "测试正文内容", "BODY_NON_WHITESPACE_CHARACTERS", 6)
            result = validate_project(
                project_root=project, manifest=manifest, project_state=state,
                branch="novel/book", input_commit="abc", reviewer=PassingReviewer(),
            )
            self.assertEqual(result["status"], "BLOCKED")
            self.assertEqual(result["first_blocked_chapter"], "CH006")


if __name__ == "__main__":
    unittest.main()
