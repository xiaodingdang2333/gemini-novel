from __future__ import annotations

import base64
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from workflow_common import canonical_sha256, compute_metrics, read_json

ROOT = Path(__file__).resolve().parents[2]


def test_contract_hash_is_stable() -> None:
    data = {"chapter_id": "CH071", "chapter_jobs": ["推进剧情"], "contract_state": "IMMUTABLE"}
    assert canonical_sha256(data) == canonical_sha256(json.loads(json.dumps(data, ensure_ascii=False)))


def test_metrics_exclude_heading() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "CH071_test.md"
        path.write_text("# 第七十一章 标题\n\n正文一。\n\n“对白。”\n", encoding="utf-8")
        metrics = compute_metrics(path)
        assert metrics["body_chars_non_whitespace"] == len("正文一。“对白。”")
        assert metrics["paragraph_count"] == 2
        assert metrics["dialogue_led_paragraph_ratio"] == 0.5


def test_version_current_registry_routes_match() -> None:
    version = read_json(ROOT / "VERSION.json")
    current = read_json(ROOT / "CURRENT.json")
    registry = read_json(ROOT / "workflow/PROJECT_REGISTRY.json")
    assert version["workflow_storage_path"] == "workflow/current"
    assert current["system"]["workflow_version"] == version["canonical_workflow_version"]
    assert current["system"]["workflow_path"] == version["workflow_storage_path"]
    assert current["system"]["effective_ruleset_manifest"] == version["effective_ruleset_manifest"]
    assert registry["workflow_version"] == version["canonical_workflow_version"]
    assert registry["effective_ruleset_ref"] == version["effective_ruleset_manifest"]


def test_machine_entry_has_two_to_three_options_and_four_decisions() -> None:
    machine = read_json(ROOT / "workflow/current/WORKFLOW_CURRENT.json")
    phase = next(item for item in machine["phases"] if item["id"] == "P3")
    assert phase["option_count"] == {"min": 2, "max": 3}
    assert len(machine["human_decisions"]) == 4
    publication_order = str(machine.get("publication_order") or "").split(";")
    assert publication_order == [
        "MASTER_PLAN_LOCK_BEFORE_FINAL_TITLE_SYNOPSIS_TAGS_AND_COVER_DIRECTION",
        "CONFIRMED_PUBLICATION_TEXT_PACKAGE_BEFORE_CHAPTER_PRODUCTION",
        "FINAL_COVER_OPTIONAL_UNTIL_UPLOAD_OR_PUBLICATION",
    ]


def test_machine_entry_exposes_current_execution_policies() -> None:
    machine = read_json(ROOT / "workflow/current/WORKFLOW_CURRENT.json")
    assert machine["reliability_hardening"]["promotion_remote_atomicity"] is True
    assert machine["reliability_hardening"]["promotion_post_validation"] is True
    assert machine["production_branch_policy"]["latest_main_required_before_promotion"] is True
    assert machine["production_branch_policy"]["main_integration_method"] == "FAST_FORWARD_ONLY"


def _git_blob_sha(path: Path) -> str:
    raw = path.read_bytes()
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()


def _print_rebound_ruleset_diagnostic() -> None:
    manifest_path = ROOT / "workflow/current/EFFECTIVE_RULESET.json"
    payload = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    version = read_json(ROOT / "VERSION.json")
    payload["human_entry"] = version["human_entry"]
    for row in payload.get("required_rule_files", []):
        if not isinstance(row, dict) or not isinstance(row.get("path"), str):
            continue
        target = ROOT / row["path"]
        if target.is_file():
            row["git_blob_sha"] = _git_blob_sha(target)
    raw = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    print("CHINESE_RULESET_BASE64=" + base64.b64encode(raw).decode("ascii"))


def _run(command: list[str]) -> None:
    completed = subprocess.run(command, cwd=ROOT)
    if completed.returncode != 0:
        raise SystemExit(completed.returncode)


def main() -> None:
    test_contract_hash_is_stable()
    test_metrics_exclude_heading()
    test_version_current_registry_routes_match()
    test_machine_entry_has_two_to_three_options_and_four_decisions()
    test_machine_entry_exposes_current_execution_policies()
    _run([sys.executable, "tests/novel_automation/test_promotion_preflight.py"])
    _run([sys.executable, "scripts/novel_automation/ci_pending_promotion_preflight.py", "."])
    _print_rebound_ruleset_diagnostic()
    print("workflow regression tests passed")


if __name__ == "__main__":
    main()
