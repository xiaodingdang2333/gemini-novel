from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.novel_quality_runtime.validate_target_execution_authority import validate


class TargetAuthorityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        source = Path(__file__).resolve().parents[2]
        for ref in (
            "VERSION.json", "CURRENT.json", "workflow/PROJECT_REGISTRY.json",
            "migration/OWNER_OPERATOR_DELEGATION.json",
            "workflow/current/TARGET_EXECUTION_AUTHORITY.json",
            "scripts/novel_automation/agy_author_session.py",
            "scripts/novel_automation/agy_batch_intake.py",
            "scripts/novel_quality_runtime/isolated_agy_cli.py",
        ):
            target = self.root / ref
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((source / ref).read_bytes())

    def mutate(self, ref: str, action) -> None:
        path = self.root / ref
        data = json.loads(path.read_text())
        action(data)
        path.write_text(json.dumps(data))

    def test_new_repository_without_novel_has_valid_target_config(self) -> None:
        self.assertEqual(validate(self.root), [])

    def test_legacy_reviewer_cannot_become_current(self) -> None:
        self.mutate("workflow/current/TARGET_EXECUTION_AUTHORITY.json",
                    lambda d: d.update(isolated_reviewer="SERVER_CODEX_CONTEXT_ISOLATED"))
        self.assertIn("TARGET_AUTHORITY_INVALID:isolated_reviewer", validate(self.root))

    def test_automatic_pass_without_explicit_operator_decision_cannot_be_enabled(self) -> None:
        self.mutate("workflow/current/TARGET_EXECUTION_AUTHORITY.json",
                    lambda d: d.update(human_decisions_and_five_chapter_approvals="AUTO_PASS"))
        self.assertIn("TARGET_AUTHORITY_INVALID:human_decisions_and_five_chapter_approvals", validate(self.root))

    def test_delegate_cannot_disable_quality_gates(self) -> None:
        self.mutate("migration/OWNER_OPERATOR_DELEGATION.json",
                    lambda d: d.update(quality_gates_still_mandatory=False))
        self.assertIn("TARGET_OPERATOR_DELEGATION_NOT_AUTHORIZED", validate(self.root))

    def test_lowering_chinese_length_cannot_pass(self) -> None:
        self.mutate("workflow/current/TARGET_EXECUTION_AUTHORITY.json",
                    lambda d: d.update(chapter_minimum_user_chinese_hanzi=2000))
        self.assertIn("TARGET_AUTHORITY_INVALID:chapter_minimum_user_chinese_hanzi", validate(self.root))

    def test_active_project_cannot_use_old_execution_owner(self) -> None:
        ref = "novels/TEST/工程元数据/PROJECT_STATE.json"
        path = self.root / ref
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"execution_origin": "antigravity", "execution_owner": "server_codex"}))
        self.mutate("workflow/PROJECT_REGISTRY.json", lambda d: d.update(projects=[{
            "project_id": "TEST", "project_status": "ACTIVE_PRODUCTION", "project_state_ref": ref,
        }]))
        self.assertIn("PROJECT_TARGET_ACTOR_INVALID:TEST:execution_owner", validate(self.root))


if __name__ == "__main__":
    unittest.main()
