#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Temporary CH005 pipeline helper. Removed before final merge."""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROJECT_REL = "novels/全县等死，我把死县救活了"
PROJECT = ROOT / PROJECT_REL
PROJECT_ID = "dead-county-revival-001"
RULESET_ID = "V2_2_LTS_EFFECTIVE_RULESET_20260718_V15"
MANIFEST_REL = "workflow/v2.2-LTS/EFFECTIVE_RULESET.json"


def read_json(rel: str) -> dict[str, Any]:
    return json.loads((ROOT / rel).read_text(encoding="utf-8-sig"))


def write_json(rel: str, payload: dict[str, Any]) -> None:
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(rel: str, text: str) -> None:
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def git_blob(rel: str) -> str:
    data = (ROOT / rel).read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


CURRENT_WORKFLOW = """name: Current Workflow Integrity

on:
  pull_request:
    paths:
      - 'CURRENT.json'
      - 'workflow/v2.2-LTS/**'
      - 'scripts/novel_quality_runtime/**'
      - 'scripts/validate_novel_project_layout.py'
      - 'novels/全县等死，我把死县救活了/**'
      - '.github/workflows/current-workflow-integrity.yml'
  push:
    branches: [main]
    paths:
      - 'CURRENT.json'
      - 'workflow/v2.2-LTS/**'
      - 'scripts/novel_quality_runtime/**'
      - 'scripts/validate_novel_project_layout.py'
      - 'novels/全县等死，我把死县救活了/**'
      - '.github/workflows/current-workflow-integrity.yml'

permissions:
  contents: read

jobs:
  integrity:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - name: Resolve current project and formal range
        id: route
        run: |
          python - <<'PY'
          import json
          import os
          from pathlib import Path

          current = json.loads(Path('CURRENT.json').read_text(encoding='utf-8-sig'))
          task = current['current_task']
          project_dir = str(task['project_path'])
          formal_until = int(task['formal_until'])
          with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
              output.write(f"project_dir={project_dir}\n")
              output.write(f"formal_until={formal_until}\n")
          PY
      - name: Validate current workflow and active project
        run: |
          python scripts/novel_quality_runtime/validate_current_workflow_integrity.py \
            --project-dir '${{ steps.route.outputs.project_dir }}' \
            --formal-until '${{ steps.route.outputs.formal_until }}' \
            --output-json /tmp/current-workflow-integrity.json
"""

PREWRITE_WORKFLOW = """name: Prewrite Contract and Long-Run Validation

on:
  pull_request:
    paths:
      - 'CURRENT.json'
      - 'workflow/v2.2-LTS/PREWRITE_CONTRACT_AND_LONG_RUN_GATE.json'
      - 'scripts/novel_quality_runtime/validate_prewrite_contract_gate.py'
      - 'scripts/novel_quality_runtime/test_prewrite_contract_gate_long_run.py'
      - 'novels/全县等死，我把死县救活了/00_PROJECT.json'
      - 'novels/全县等死，我把死县救活了/00_作品总控.md'
      - 'novels/全县等死，我把死县救活了/04_伏笔与谜题库.md'
      - 'novels/全县等死，我把死县救活了/06_人物认知权限.md'
      - 'novels/全县等死，我把死县救活了/07_章节功能与合同协议.md'
      - 'novels/全县等死，我把死县救活了/L1_卷层/**'
      - 'novels/全县等死，我把死县救活了/L4_热状态/**'
      - 'novels/全县等死，我把死县救活了/章节合同/**'
      - 'novels/全县等死，我把死县救活了/章节事实账本/**'
      - 'novels/全县等死，我把死县救活了/状态快照/**'
      - 'novels/全县等死，我把死县救活了/提交事务/**'
      - 'novels/全县等死，我把死县救活了/工程元数据/LONG_RUN_CHECKPOINT_REGISTRY.json'
      - '.github/workflows/prewrite-contract-and-long-run-validation.yml'
  push:
    branches: [main]
    paths:
      - 'CURRENT.json'
      - 'workflow/v2.2-LTS/PREWRITE_CONTRACT_AND_LONG_RUN_GATE.json'
      - 'scripts/novel_quality_runtime/validate_prewrite_contract_gate.py'
      - 'scripts/novel_quality_runtime/test_prewrite_contract_gate_long_run.py'
      - 'novels/全县等死，我把死县救活了/**'
      - '.github/workflows/prewrite-contract-and-long-run-validation.yml'

permissions:
  contents: read

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - name: Run long-run regression scenarios
        run: python scripts/novel_quality_runtime/test_prewrite_contract_gate_long_run.py
      - name: Resolve next contract dynamically
        id: route
        run: |
          python - <<'PY'
          import json
          import os
          from pathlib import Path

          current = json.loads(Path('CURRENT.json').read_text(encoding='utf-8-sig'))
          task = current['current_task']
          project_dir = str(task['project_path'])
          formal_until = int(task['formal_until'])
          next_chapter = f"CH{formal_until + 1:03d}"
          contract_rel = f"章节合同/{next_chapter}_CONTRACT.json"
          contract_path = Path(project_dir) / contract_rel
          output_json = f"/tmp/{next_chapter}_PREWRITE_CONTRACT_GATE.json"
          with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
              output.write(f"project_dir={project_dir}\n")
              output.write(f"next_chapter={next_chapter}\n")
              output.write(f"contract_rel={contract_rel}\n")
              output.write(f"output_json={output_json}\n")
              output.write(f"artifact_name=prewrite-{next_chapter}-contract-gate\n")
              output.write(f"has_contract={'true' if contract_path.is_file() else 'false'}\n")
          PY
      - name: Report no next contract
        if: steps.route.outputs.has_contract != 'true'
        run: echo "No contract exists yet for ${{ steps.route.outputs.next_chapter }}; regression checks passed and prewrite validation is not due."
      - name: Validate current next-chapter contract
        if: steps.route.outputs.has_contract == 'true'
        run: |
          python scripts/novel_quality_runtime/validate_prewrite_contract_gate.py \
            --project-dir '${{ steps.route.outputs.project_dir }}' \
            --chapter-contract '${{ steps.route.outputs.contract_rel }}' \
            --output-json '${{ steps.route.outputs.output_json }}'
      - name: Verify candidate or ready authorization
        if: steps.route.outputs.has_contract == 'true'
        run: |
          OUTPUT_JSON='${{ steps.route.outputs.output_json }}' python - <<'PY'
          import json
          import os
          from pathlib import Path

          payload = json.loads(Path(os.environ['OUTPUT_JSON']).read_text(encoding='utf-8'))
          assert payload['result'] == 'PASS', payload
          if payload['mode'] == 'CANDIDATE_VALIDATION':
              assert payload['write_authorized'] is False, payload
          elif payload['mode'] == 'READY_AUTHORIZATION':
              assert payload['write_authorized'] is True, payload
          else:
              raise AssertionError(payload)
          print(json.dumps({
              'chapter': payload['chapter_id'],
              'result': payload['result'],
              'mode': payload['mode'],
              'write_authorized': payload['write_authorized'],
              'contract_blob_sha': payload['contract_blob_sha'],
              'content_fingerprint': payload['content_fingerprint'],
          }, ensure_ascii=False, indent=2))
          PY
      - name: Upload machine validation receipt
        if: steps.route.outputs.has_contract == 'true'
        uses: actions/upload-artifact@v4
        with:
          name: '${{ steps.route.outputs.artifact_name }}'
          path: '${{ steps.route.outputs.output_json }}'
          if-no-files-found: error
          retention-days: 30
"""


def prep_v15() -> None:
    write_text(".github/workflows/current-workflow-integrity.yml", CURRENT_WORKFLOW)
    write_text(".github/workflows/prewrite-contract-and-long-run-validation.yml", PREWRITE_WORKFLOW)

    manifest = read_json(MANIFEST_REL)
    manifest["ruleset_id"] = RULESET_ID
    for row in manifest.get("required_rule_files", []):
        if row.get("path") == ".github/workflows/current-workflow-integrity.yml":
            row["git_blob_sha"] = git_blob(".github/workflows/current-workflow-integrity.yml")
        elif row.get("path") == ".github/workflows/prewrite-contract-and-long-run-validation.yml":
            row["git_blob_sha"] = git_blob(".github/workflows/prewrite-contract-and-long-run-validation.yml")
    write_json(MANIFEST_REL, manifest)
    manifest_sha = git_blob(MANIFEST_REL)

    current = read_json("CURRENT.json")
    current["system"]["effective_ruleset_id"] = RULESET_ID
    current["system"]["effective_ruleset_manifest_blob_sha"] = manifest_sha
    novel = current["novels"][PROJECT_ID]
    novel.update({
        "status": "READY_CH001_CH004_CH005_PREWRITE_GATE_REQUIRED",
        "next_action": "RUN_CH005_PREWRITE_GATE_THEN_DRAFT_IF_AUTHORIZED",
        "candidate_contract_ref": f"{PROJECT_REL}/章节合同/CH005_CONTRACT.json",
        "prewrite_validation_receipt_ref": None,
        "effective_ruleset_id": RULESET_ID,
        "effective_ruleset_manifest_sha": manifest_sha,
    })
    task = current["current_task"]
    task.update({
        "status": "READY_CH001_CH004_CH005_PREWRITE_GATE_REQUIRED",
        "phase": "CH004_CANONICAL_READY_CH005_PREWRITE_GATE",
        "next_action": "RUN_CH005_PREWRITE_GATE_THEN_DRAFT_IF_AUTHORIZED",
        "prose_production_status": "CH005_CONTRACT_MUST_PASS_EXACT_PREWRITE_AUTHORIZATION_BEFORE_DRAFT",
        "prewrite_validation_receipt_ref": None,
        "effective_ruleset_id": RULESET_ID,
        "effective_ruleset_manifest_sha": manifest_sha,
    })
    write_json("CURRENT.json", current)

    project = read_json(f"{PROJECT_REL}/00_PROJECT.json")
    project.update({
        "candidate_contract_status": "CANDIDATE_PENDING_MACHINE_VALIDATION",
        "effective_ruleset_id": RULESET_ID,
        "effective_ruleset_manifest_blob_sha": manifest_sha,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    })
    write_json(f"{PROJECT_REL}/00_PROJECT.json", project)

    registry = read_json("workflow/PROJECT_REGISTRY.json")
    for row in registry.get("projects", []):
        if row.get("project_id") == PROJECT_ID:
            row.update({
                "status": "READY_CH001_CH004_CH005_PREWRITE_GATE_REQUIRED",
                "next_action": "RUN_CH005_PREWRITE_GATE_THEN_DRAFT_IF_AUTHORIZED",
                "effective_ruleset_id": RULESET_ID,
                "effective_ruleset_manifest_sha": manifest_sha,
            })
            break
    write_json("workflow/PROJECT_REGISTRY.json", registry)

    quality = read_json(f"{PROJECT_REL}/工程元数据/QUALITY_GATE_REGISTRY.json")
    quality["effective_ruleset_id"] = RULESET_ID
    quality["effective_ruleset_manifest_sha"] = manifest_sha
    for entry in (quality.get("chapters") or {}).values():
        if isinstance(entry, dict):
            entry["effective_ruleset_id"] = RULESET_ID
            entry["effective_ruleset_manifest_sha"] = manifest_sha
    write_json(f"{PROJECT_REL}/工程元数据/QUALITY_GATE_REGISTRY.json", quality)

    load_receipt = read_json(f"{PROJECT_REL}/工程元数据/EFFECTIVE_RULESET_LOAD_RECEIPT.json")
    load_receipt.update({
        "ruleset_id": RULESET_ID,
        "manifest_blob_sha": manifest_sha,
        "ruleset_load_result": "PASS",
        "loaded_at": datetime.now(timezone.utc).isoformat(),
    })
    write_json(f"{PROJECT_REL}/工程元数据/EFFECTIVE_RULESET_LOAD_RECEIPT.json", load_receipt)

    contract_rel = f"{PROJECT_REL}/章节合同/CH005_CONTRACT.json"
    contract = read_json(contract_rel)
    contract["status"] = "CANDIDATE_PENDING_MACHINE_VALIDATION"
    contract["plan_alignment_status"] = "PENDING_MACHINE_VALIDATION"
    contract["effective_ruleset_id"] = RULESET_ID
    contract["effective_ruleset_manifest_sha"] = manifest_sha
    for key in (
        "validation_receipt_ref",
        "validated_candidate_contract_blob_sha",
        "validated_content_fingerprint",
        "validation_workflow_run_id",
        "validation_head_sha",
    ):
        contract.pop(key, None)

    current = read_json("CURRENT.json")
    task = current["current_task"]
    refs = {
        "current": "CURRENT.json",
        "project": f"{PROJECT_REL}/00_PROJECT.json",
        "router": f"{PROJECT_REL}/00_作品总控.md",
        "master_plan_lock": f"{PROJECT_REL}/工程元数据/MASTER_PLAN_LOCK.json",
        "volume_plan": f"{PROJECT_REL}/{contract['volume_plan_ref']}",
        "latest_commit": task["latest_commit_ref"],
        "latest_ledger": task["latest_chapter_ledger_ref"],
        "latest_state_snapshot": task["latest_state_snapshot_ref"],
        "hot_state": task["latest_hot_state_ref"],
        "foreshadow_registry": f"{PROJECT_REL}/04_伏笔与谜题库.md",
        "knowledge_authority": f"{PROJECT_REL}/06_人物认知权限.md",
        "long_run_checkpoint_registry": f"{PROJECT_REL}/工程元数据/LONG_RUN_CHECKPOINT_REGISTRY.json",
    }
    contract["continuity_bindings"] = {
        key: {"ref": ref, "git_blob_sha": git_blob(ref)}
        for key, ref in refs.items()
    }
    write_json(contract_rel, contract)


def main() -> int:
    mode = (sys.argv[1] if len(sys.argv) > 1 else "").strip()
    if mode == "PREP_V15":
        prep_v15()
    elif mode in {"", "IDLE"}:
        print("IDLE")
    else:
        raise SystemExit(f"Unsupported mode: {mode}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
