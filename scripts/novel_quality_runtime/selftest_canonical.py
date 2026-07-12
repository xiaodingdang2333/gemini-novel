#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Focused negative tests for canonical 2.2-LTS quality controls."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from common import git_blob_sha, load_project_layout, measure_chapter, repo_root_from_script, resolve_chapter_file
from validate_ready_promotion_holistic import gate_passes


def command(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def main() -> None:
    root = repo_root_from_script(__file__)
    project_rel = "novels/夜班户籍员：我给非人办身份证"
    project = root / project_rel
    cases: list[dict[str, object]] = []

    with tempfile.TemporaryDirectory() as temp:
        copied = Path(temp) / "manifest.json"
        manifest = root / "workflow/v2.2-LTS/EFFECTIVE_RULESET.json"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data["required_rule_files"][0]["git_blob_sha"] = "0" * 40
        copied.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        # The loader resolves paths relative to repo, so inject this one altered
        # entry into a temporary manifest under the repository then clean it up.
        probe = root / "workflow/v2.2-LTS/.selftest-stale-manifest.json"
        probe.write_text(copied.read_text(encoding="utf-8"), encoding="utf-8")
        result = command(root, "scripts/novel_quality_runtime/validate_effective_ruleset_preflight.py", "--manifest", str(probe.relative_to(root)), "--output-json", "/tmp/selftest-ruleset.json")
        probe.unlink()
        cases.append({"name": "stale_ruleset_hash_fails_closed", "passed": result.returncode != 0})

    layout = load_project_layout(project)
    chapter = resolve_chapter_file(project, layout, 1)
    measured = measure_chapter(chapter, root, layout)
    cases.append({
        "name": "chapter_title_is_excluded_from_body_metrics",
        "passed": measured["title_removed"] is True and measured["body_non_whitespace_chars"] < len(chapter.read_text(encoding="utf-8").replace("\n", "")),
    })
    current_blob = git_blob_sha(chapter, root)
    ok, reason = gate_passes({"blob_sha": "f" * 40, "result": "PASS"}, current_blob, "length_gate", {})
    cases.append({"name": "wrong_blob_gate_is_rejected", "passed": not ok and reason == "length_gate:STALE_OR_WRONG_BLOB"})
    ok, reason = gate_passes({"blob_sha": current_blob, "result": "PASS_WITH_FORWARD_RISK_CONTROL"}, current_blob, "p0_semantic_gate", {})
    cases.append({"name": "uncontrolled_forward_risk_is_rejected", "passed": not ok and reason == "p0_semantic_gate:result=PASS_WITH_FORWARD_RISK_CONTROL"})
    sample_schema = json.loads((root / "server-integration/schemas/sample-request.schema.json").read_text(encoding="utf-8"))
    bases = sample_schema["properties"]["legal_access_basis"]["enum"]
    cases.append({"name": "automation_flag_is_not_a_legal_basis", "passed": "automation_allowed" not in bases})
    write_schema = json.loads((root / "server-integration/schemas/server-write-request.schema.json").read_text(encoding="utf-8"))
    required = set(write_schema["required"])
    cases.append({"name": "server_write_request_has_all_state_pins", "passed": {"base_commit_sha", "workflow_router_blob_sha", "quality_gate_registry_blob_sha", "project_layout_blob_sha"}.issubset(required)})

    failed = [case["name"] for case in cases if not case["passed"]]
    payload = {"gate": "CANONICAL_RUNTIME_SELFTEST_V1", "result": "PASS" if not failed else "FAIL", "cases": cases, "failed": failed}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
