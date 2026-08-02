from __future__ import annotations

import unittest

from scripts.novel_automation.server_git_backend import SubprocessGitBackend


class AutomationPathTests(unittest.TestCase):
    def test_server_quality_outputs_are_classified(self) -> None:
        for path in (
            "novels/x/audits/AI_TEXTURE_SCAN_CH001_CH003.json",
            "novels/x/audits/ISOLATED_CODEX_REVIEW_CH001_CH003.json",
            "novels/x/工程元数据/QUALITY_REVIEW_STATE.json",
            "novels/x/工程元数据/PROJECT_REQUIREMENTS_EFFECTIVE.json",
            "novels/x/evidence/CH001/CHAPTER_EVIDENCE_BUNDLE.json",
            "novels/x/正文/CH001_Test.md",
            "novels/x/工程元数据/PROJECT_STATE.json",
        ):
            self.assertTrue(SubprocessGitBackend.is_automation_output_path(path), path)

    def test_web_authored_inputs_are_not_hidden(self) -> None:
        for path in (
            "novels/x/项目级要求/tone.md",
            "novels/x/audits/PROJECT_REQUIREMENTS_COMPLIANCE_CH001_CH003.json",
            "novels/x/草稿/CH001_Test.md",
            "novels/x/工程元数据/BOOK_VOICE_CARD.json",
            "novels/x/检查点/WEB_SESSION_HANDOFF_CH010.json",
        ):
            self.assertFalse(SubprocessGitBackend.is_automation_output_path(path), path)

    def test_only_dispatcher_subject_can_skip_generated_paths(self) -> None:
        paths = [
            "novels/x/audits/AI_TEXTURE_SCAN_CH001_CH003.json",
            "novels/x/工程元数据/QUALITY_REVIEW_STATE.json",
        ]
        self.assertTrue(SubprocessGitBackend.is_automation_only_commit(subject="automation(book): validate and promote chapters", changed_paths=paths))
        self.assertFalse(SubprocessGitBackend.is_automation_only_commit(subject="review: manually inspect output", changed_paths=paths))


if __name__ == "__main__":
    unittest.main()
