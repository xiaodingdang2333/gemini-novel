from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.novel_quality_runtime.validate_chapter_pipeline import (
    _legacy_format_only_receipt_compatible,
)


ROOT = Path(__file__).resolve().parents[2]


class LegacyReceiptCompatibilityTests(unittest.TestCase):
    def test_format_only_change_passes_but_semantic_change_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)

            subprocess.run(
                ["git", "init", "-q", str(repo)],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(repo), "config", "user.email", "test@example.invalid"],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(repo), "config", "user.name", "Workflow Test"],
                check=True,
            )

            project = repo / "novels" / "Book"
            receipt = project / "章节审查" / "CH001_GIT_REVIEW_RECEIPT.json"
            receipt.parent.mkdir(parents=True)

            payload = {
                "schema_version": "2.0",
                "chapter": "CH001",
                "review_result": "PASS",
                "dimensions": {
                    "continuity": {
                        "result": "PASS",
                        "findings": ["chapter-specific evidence"],
                    }
                },
            }

            # Historical compact serialization.
            receipt.write_text(
                json.dumps(
                    payload,
                    ensure_ascii=False,
                    separators=(",", ":"),
                ),
                encoding="utf-8",
            )

            expected_raw_sha = hashlib.sha256(receipt.read_bytes()).hexdigest()

            subprocess.run(
                ["git", "-C", str(repo), "add", "."],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(repo), "commit", "-q", "-m", "historical receipt"],
                check=True,
            )

            # Same JSON semantics, different raw bytes.
            receipt.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

            self.assertNotEqual(
                hashlib.sha256(receipt.read_bytes()).hexdigest(),
                expected_raw_sha,
            )

            self.assertTrue(
                _legacy_format_only_receipt_compatible(
                    project=project,
                    receipt_path=receipt,
                    expected_raw_sha256=expected_raw_sha,
                )
            )

            # A real semantic mutation must not inherit the compatibility pass.
            mutated = json.loads(receipt.read_text(encoding="utf-8"))
            mutated["dimensions"]["continuity"]["result"] = "BLOCKED"
            receipt.write_text(
                json.dumps(mutated, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

            self.assertFalse(
                _legacy_format_only_receipt_compatible(
                    project=project,
                    receipt_path=receipt,
                    expected_raw_sha256=expected_raw_sha,
                )
            )


class QualityAuthorityAdversarialTests(unittest.TestCase):
    def _fixture(self, root: Path) -> None:
        shutil.copy2(ROOT / "VERSION.json", root / "VERSION.json")

        shutil.copytree(
            ROOT / "workflow" / "current",
            root / "workflow" / "current",
        )

        schema_dst = root / "server-integration" / "schemas"
        schema_dst.mkdir(parents=True)
        shutil.copy2(
            ROOT / "server-integration" / "schemas" / "server-write-request.schema.json",
            schema_dst / "server-write-request.schema.json",
        )

        (root / "scripts" / "maintenance").mkdir(parents=True)

    def _run(self, root: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/novel_quality_runtime/validate_quality_authority.py"),
                str(root),
            ],
            text=True,
            capture_output=True,
            check=False,
        )

    def test_clean_authority_fixture_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._fixture(root)

            result = self._run(root)

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('"result": "PASS"', result.stdout)

    def test_duplicate_migration_authority_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._fixture(root)

            path = root / "workflow/current/RELIABILITY_HARDENING_POLICY.json"
            payload = json.loads(path.read_text(encoding="utf-8"))

            payload["workflow_upgrade_migration"]["migration_receipt_required"] = True

            path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

            result = self._run(root)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn(
                "RELIABILITY_DUPLICATES_MIGRATION_AUTHORITY",
                result.stdout + result.stderr,
            )


if __name__ == "__main__":
    unittest.main()
