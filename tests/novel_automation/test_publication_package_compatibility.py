import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "scripts" / "novel_quality_runtime"
if str(RUNTIME) not in sys.path:
    sys.path.insert(0, str(RUNTIME))

from validate_project_phase_gate import validate_publication_package  # noqa: E402
from workflow_common import compatible_project_workflow_versions  # noqa: E402


class PublicationPackageCompatibilityTests(unittest.TestCase):
    project_id = "QIDIAN-FEMALE-UNCHOSEN-BEASTS-20260812-R1"

    @classmethod
    def setUpClass(cls):
        version = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8"))
        cls.compatible = compatible_project_workflow_versions(version)

    def package(self, **changes):
        payload = {
            "project_id": self.project_id,
            "workflow_version": "3.0.1",
            "human_confirmed": True,
            "status": "HUMAN_CONFIRMED_LOCKED",
        }
        payload.update(changes)
        return payload

    def assert_blocked(self, payload, code):
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaises(SystemExit):
            validate_publication_package(
                payload,
                project_id=self.project_id,
                compatible_versions=self.compatible,
            )
        self.assertEqual(json.loads(output.getvalue())["code"], code)

    def test_confirmed_historical_package_remains_valid_under_compatible_patch(self):
        self.assertIn("3.0.1", self.compatible)
        validate_publication_package(
            self.package(),
            project_id=self.project_id,
            compatible_versions=self.compatible,
        )

    def test_unconfirmed_package_is_still_blocked(self):
        self.assert_blocked(
            self.package(human_confirmed=False),
            "PUBLICATION_PACKAGE_NOT_HUMAN_CONFIRMED",
        )

    def test_incompatible_package_version_is_blocked(self):
        self.assert_blocked(
            self.package(workflow_version="2.2-LTS"),
            "PUBLICATION_PACKAGE_WORKFLOW_VERSION_INCOMPATIBLE",
        )

    def test_project_identity_mismatch_is_blocked_separately(self):
        self.assert_blocked(
            self.package(project_id="OTHER"),
            "PUBLICATION_PACKAGE_PROJECT_ID_MISMATCH",
        )


if __name__ == "__main__":
    unittest.main()
