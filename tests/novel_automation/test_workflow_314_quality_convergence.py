from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.novel_automation.semantic_evidence import validate_fact_delta
from scripts.novel_quality_runtime.review_evidence import ReviewEvidenceError, validate_range_review
from scripts.novel_quality_runtime.workflow_migration_check import assess_record


class Workflow314QualityConvergenceTests(unittest.TestCase):
    def test_fact_delta_requires_real_progress(self) -> None:
        empty = {
            "facts_added": [],
            "debts_opened": [],
            "debts_resolved": [],
            "character_state_changes": [],
            "relationship_state_changes": [],
        }
        self.assertIn("SEMANTIC_FACT_DELTA_EMPTY_CHAPTER", validate_fact_delta(empty))
        valid = dict(empty)
        valid["facts_added"] = ["关键证词首次证明预测公布后当事人的行为发生变化"]
        self.assertEqual(validate_fact_delta(valid), [])

    def _review_fixture(self, root: Path) -> tuple[Path, Path]:
        project = root / "novels/Book"
        (project / "正文").mkdir(parents=True)
        sha_map = {}
        for number in range(1, 6):
            path = project / "正文" / f"CH{number:03d}_x.md"
            path.write_text(f"# CH{number:03d}\n正文{number}\n", encoding="utf-8")
            sha_map[f"CH{number:03d}"] = hashlib.sha256(path.read_bytes()).hexdigest()
        review = project / "review.json"
        review.write_text(json.dumps({
            "project_id": "book",
            "review_type": "FIVE_CHAPTER_SMALL_REVIEW",
            "chapter_range": "CH001-CH005",
            "chapter_sha256": sha_map,
            "progression": {"result": "PASS"},
            "repetition": {"result": "PASS"},
            "unresolved_information": {"result": "PASS"},
            "length_exception_impact": {"result": "PASS"},
            "next_group_adjustment": "下一组继续推进新的因果证据。",
            "result": "PASS",
        }, ensure_ascii=False), encoding="utf-8")
        return project, review

    def test_range_review_rejects_stale_formal_sha(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, review = self._review_fixture(Path(td))
            validate_range_review(
                project=project,
                path=review,
                project_id="book",
                expected_type="FIVE_CHAPTER_SMALL_REVIEW",
                expected_start=1,
                expected_end=5,
            )
            (project / "正文/CH005_x.md").write_text("# CH005\n正文已经改变\n", encoding="utf-8")
            with self.assertRaises(ReviewEvidenceError):
                validate_range_review(
                    project=project,
                    path=review,
                    project_id="book",
                    expected_type="FIVE_CHAPTER_SMALL_REVIEW",
                    expected_start=1,
                    expected_end=5,
                )

    def test_range_review_cannot_be_reused_for_wrong_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            project, review = self._review_fixture(Path(td))
            with self.assertRaises(ReviewEvidenceError):
                validate_range_review(
                    project=project,
                    path=review,
                    project_id="book",
                    expected_type="FIVE_CHAPTER_SMALL_REVIEW",
                    expected_start=6,
                    expected_end=10,
                )

    def test_compatible_patch_without_project_mutation_needs_no_new_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            project = root / "novels/demo"
            (project / "工程元数据").mkdir(parents=True)
            (project / "audits").mkdir(parents=True)
            state_ref = "novels/demo/工程元数据/PROJECT_STATE.json"
            layout_ref = "novels/demo/工程元数据/PROJECT_LAYOUT.json"
            (root / state_ref).write_text(json.dumps({
                "project_id": "demo", "workflow_version": "3.1.0", "formal_until": 0,
            }), encoding="utf-8")
            (root / layout_ref).write_text(json.dumps({
                "layout_standard_id": "CURRENT_LAYOUT",
            }), encoding="utf-8")
            result = assess_record(
                root,
                {
                    "project_id": "demo",
                    "project_path": "novels/demo",
                    "project_state_ref": state_ref,
                    "project_layout_ref": layout_ref,
                },
                current_version="3.1.4",
                compatible_versions={"3.1.0", "3.1.4"},
                policy={"migration_catalog": []},
                layout_standard={"standard_id": "CURRENT_LAYOUT", "authority": {}},
            )
            self.assertEqual(result["result"], "PASS")
            self.assertEqual(result["mode"], "COMPATIBLE_PATCH_NO_PROJECT_MUTATION")

    def test_current_repository_has_no_authority_conflict(self) -> None:
        root = Path(__file__).resolve().parents[2]
        completed = subprocess.run(
            [sys.executable, str(root / "scripts/novel_quality_runtime/validate_quality_authority.py"), str(root)],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


if __name__ == "__main__":
    unittest.main()

# ROUND 2.3 regression intent:
# - patch version difference alone must never manufacture migration work;
# - a real project-local obligation must not be bypassed by no-op compatibility;
# - receipt is evidence for an obligation, not the trigger that creates one.
