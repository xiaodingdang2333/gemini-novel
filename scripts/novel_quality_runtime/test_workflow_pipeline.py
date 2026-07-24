from __future__ import annotations
import json
import tempfile
from pathlib import Path
from workflow_common import canonical_sha256, compute_metrics


def test_contract_hash_is_stable() -> None:
    data = {"chapter_id": "CH008", "chapter_jobs": ["推进剧情"], "contract_state": "IMMUTABLE"}
    assert canonical_sha256(data) == canonical_sha256(json.loads(json.dumps(data, ensure_ascii=False)))


def test_metrics_exclude_heading() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "CH001_test.md"
        path.write_text("# 第一章 标题\n\n正文一。\n\n“对白。”\n", encoding="utf-8")
        metrics = compute_metrics(path)
        assert metrics["body_chars_non_whitespace"] == len("正文一。“对白。”")
        assert metrics["paragraph_count"] == 2
        assert metrics["dialogue_led_paragraph_ratio"] == 0.5


if __name__ == "__main__":
    test_contract_hash_is_stable()
    test_metrics_exclude_heading()
    print("WORKFLOW_RUNTIME_TESTS_PASS")
