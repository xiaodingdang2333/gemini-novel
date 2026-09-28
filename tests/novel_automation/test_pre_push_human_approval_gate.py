import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.novel_quality_runtime.pre_push_human_approval_gate import validate_update


def git(repo: Path, *args: str) -> str:
    cp = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True, text=True, check=True,
    )
    return cp.stdout.strip()


class PrePushHumanApprovalGateTests(unittest.TestCase):
    def make_repo(self, root: Path) -> tuple[Path, str]:
        repo = root / "repo"
        repo.mkdir()
        git(repo, "init", "-q")
        git(repo, "config", "user.name", "Test")
        git(repo, "config", "user.email", "test@example.com")
        formal = repo / "novels/测试书/正文"
        formal.mkdir(parents=True)
        contract_dir = repo / "novels/测试书/章节合同"
        contract_dir.mkdir(parents=True)
        (contract_dir / "CH001_CONTRACT.json").write_text(json.dumps({"planned_target_length": {"min": 10, "max": 100}}), encoding="utf-8")
        (formal / "CH001_旧版.md").write_text("# 第一章\n\n旧正文。\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "base")
        return repo, git(repo, "rev-parse", "HEAD")

    def test_blocks_formal_change_without_human_approval_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo, base = self.make_repo(Path(td))
            formal = repo / "novels/测试书/正文"
            (formal / "CH001_旧版.md").write_text("# 第一章\n\n未经人工确认的新正文。\n", encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-qm", "change without approval")
            head = git(repo, "rev-parse", "HEAD")
            reasons = validate_update(repo, base, head)
            self.assertEqual(
                reasons,
                ["HUMAN_APPROVAL_REQUIRED_BEFORE_GIT_PUSH:novels/测试书:CH001"],
            )

    def test_allows_new_summary_package_with_exact_char_count(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo, base = self.make_repo(Path(td))
            formal = repo / "novels/测试书/正文"
            target = formal / "CH001_旧版.md"
            target.write_text("# 第一章\n\n已经审核并准备提交的新正文。\n", encoding="utf-8")
            sha = hashlib.sha256(target.read_bytes()).hexdigest()
            receipt = repo / "novels/测试书/audits/HUMAN_BATCH_APPROVAL_CH001_CH005.json"
            receipt.parent.mkdir(parents=True)
            receipt.write_text(json.dumps({
                "schema_version": "1.0",
                "result": "APPROVED",
                "batch_range": "CH001_CH005",
                "chapter_sha256": {"CH001": sha},
                "briefing": {
                    "previous_story_summary": "此前剧情摘要足够完整，用于说明当前人物和冲突所处的位置。",
                    "current_five_chapters": [{
                        "chapter": "CH001",
                        "title": "第一章",
                        "summary": "这一章发生了明确事件，并推动人物状态产生具体变化。",
                        "actual_char_count": len("已经审核并准备提交的新正文。"),
                    }],
                    "next_five_plan": "后续规划会承接当前结果继续推进主线，并制造新的事件和兑现。",
                },
                "user_confirmation": {
                    "result": "APPROVED",
                    "explicit": True,
                    "review_package_displayed_before_confirmation": True,
                    "confirmation_text": "用户已看完逐章简介和实际字数并明确确认。",
                },
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-qm", "human approved summary package")
            head = git(repo, "rev-parse", "HEAD")
            self.assertEqual(validate_update(repo, base, head), [])


    def test_allows_short_quality_pass_with_exact_human_length_exception(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo, base = self.make_repo(Path(td))
            formal = repo / "novels/测试书/正文"
            target = formal / "CH001_旧版.md"
            body = "短，但内容完整。"
            target.write_text(f"# 第一章\n\n{body}\n", encoding="utf-8")
            sha = hashlib.sha256(target.read_bytes()).hexdigest()

            evidence = repo / "novels/测试书/evidence/CH001/CHAPTER_EVIDENCE_BUNDLE.json"
            evidence.parent.mkdir(parents=True)
            evidence.write_text(json.dumps({
                "numeric": {
                    "metrics": {"body_chars_non_whitespace": len(body)},
                    "quality_priority_length_exception": {
                        "result": "PASS",
                        "exact_formal_sha256": sha,
                        "human_approved": True,
                        "machine_issued": False,
                        "semantic_review_pass": True,
                        "rejected_padding_options": True,
                        "quality_degradation_risk": True,
                    },
                },
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

            receipt = repo / "novels/测试书/audits/HUMAN_BATCH_APPROVAL_CH001_CH005.json"
            receipt.parent.mkdir(parents=True)
            receipt.write_text(json.dumps({
                "schema_version": "1.0",
                "result": "APPROVED",
                "batch_range": "CH001_CH005",
                "chapter_sha256": {"CH001": sha},
                "briefing": {
                    "previous_story_summary": "此前剧情摘要足够完整，用于说明当前人物和冲突所处的位置。",
                    "current_five_chapters": [{
                        "chapter": "CH001",
                        "title": "第一章",
                        "summary": "这一章虽然较短，但完整发生了事件、选择和结果，没有为了字数重复扩写。",
                        "actual_char_count": len(body),
                    }],
                    "next_five_plan": "后续规划承接当前结果继续推进，不通过重复内容补足字数。",
                },
                "user_confirmation": {
                    "result": "APPROVED",
                    "explicit": True,
                    "review_package_displayed_before_confirmation": True,
                    "confirmation_text": "用户确认质量达标，仅字数较少，不要求凑字扩写。",
                },
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

            git(repo, "add", "-A")
            git(repo, "commit", "-qm", "approve short quality chapter")
            head = git(repo, "rev-parse", "HEAD")
            self.assertEqual(validate_update(repo, base, head), [])

    def test_allows_exact_text_bound_to_explicit_human_approval(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo, base = self.make_repo(Path(td))
            formal = repo / "novels/测试书/正文"
            target = formal / "CH001_旧版.md"
            target.write_text("# 第一章\n\n已经展示并人工确认的新正文。\n", encoding="utf-8")
            sha = hashlib.sha256(target.read_bytes()).hexdigest()
            receipt = repo / "novels/测试书/audits/HUMAN_BATCH_APPROVAL_CH001_CH005.json"
            receipt.parent.mkdir(parents=True)
            receipt.write_text(json.dumps({
                "schema_version": "1.0",
                "result": "APPROVED",
                "batch_range": "CH001_CH005",
                "chapter_sha256": {"CH001": sha},
                "user_confirmation": {
                    "result": "APPROVED",
                    "explicit": True,
                    "briefing_displayed_before_confirmation": True,
                    "full_text_displayed_before_confirmation": True,
                    "confirmation_text": "用户已看完并明确确认。",
                },
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-qm", "human approved change")
            head = git(repo, "rev-parse", "HEAD")
            self.assertEqual(validate_update(repo, base, head), [])


if __name__ == "__main__":
    unittest.main()
