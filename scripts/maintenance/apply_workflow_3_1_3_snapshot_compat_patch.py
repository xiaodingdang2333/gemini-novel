#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"SNAPSHOT_PATCH_EXPECTED_EXACTLY_ONCE:{path.relative_to(ROOT)}:{count}:{old[:100]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def insert_before(path: Path, marker: str, insertion: str) -> None:
    text = path.read_text(encoding="utf-8")
    if marker not in text:
        raise SystemExit(f"SNAPSHOT_PATCH_MARKER_MISSING:{path.relative_to(ROOT)}")
    if insertion.strip() in text:
        raise SystemExit(f"SNAPSHOT_PATCH_ALREADY_APPLIED:{path.relative_to(ROOT)}")
    path.write_text(text.replace(marker, insertion + marker, 1), encoding="utf-8")


def patch_migration_check() -> None:
    path = ROOT / "scripts/novel_quality_runtime/workflow_migration_check.py"
    replace_once(path, "import argparse\nimport json\n", "import argparse\nimport hashlib\nimport json\n")
    helper = '''\n\ndef historical_normalized_snapshot_bindings(root: Path, project_path: str, project_id: str) -> list[dict[str, str | bool]]:\n    project = root / project_path\n    rows: list[dict[str, str | bool]] = []\n    transaction_dir = project / "提交事务"\n    if not transaction_dir.is_dir():\n        return rows\n    for transaction_path in sorted(transaction_dir.glob("COMMIT_CH*_R1.json")):\n        transaction = read_json(transaction_path)\n        note = str(transaction.get("migration_note") or "")\n        after_ref = str(transaction.get("state_after_ref") or "")\n        if not note.startswith("Compatibility transaction generated") or not after_ref.endswith("_AFTER_MIGRATION.json"):\n            continue\n        after_path = project / after_ref\n        if not after_path.is_file():\n            raise RuntimeError(f"HISTORICAL_NORMALIZED_SNAPSHOT_MISSING:{after_ref}")\n        snapshot = read_json(after_path)\n        chapter = str(transaction.get("chapter") or "")\n        if not all([\n            snapshot.get("migration_normalized_after") is True,\n            snapshot.get("project_id") == project_id,\n            snapshot.get("chapter") == chapter,\n        ]):\n            raise RuntimeError(f"HISTORICAL_NORMALIZED_SNAPSHOT_IDENTITY_INVALID:{chapter}:{after_ref}")\n        rows.append({\n            "chapter": chapter,\n            "transaction_ref": transaction_path.relative_to(project).as_posix(),\n            "transaction_sha256": hashlib.sha256(transaction_path.read_bytes()).hexdigest(),\n            "historical_state_after_sha256": str(transaction.get("state_after_sha256") or ""),\n            "normalized_state_after_ref": after_ref,\n            "normalized_state_after_sha256": hashlib.sha256(after_path.read_bytes()).hexdigest(),\n            "migration_normalized_after": True,\n        })\n    return rows\n\n\n'''
    insert_before(path, "def _valid_receipt(\n", helper)
    replace_once(
        path,
        "    layout_standard_id: str,\n) -> bool:\n    return all([\n",
        "    layout_standard_id: str,\n    expected_snapshot_bindings: list[dict[str, str | bool]] | None = None,\n) -> bool:\n    checks = [\n",
    )
    replace_once(
        path,
        "        receipt.get(\"result\") == \"PASS\",\n    ])\n",
        "        receipt.get(\"result\") == \"PASS\",\n    ]\n    if expected_snapshot_bindings:\n        checks.append(receipt.get(\"historical_normalized_snapshot_bindings\") == expected_snapshot_bindings)\n    return all(checks)\n",
    )
    replace_once(
        path,
        "    receipt_ok = False\n    if receipt_path.is_file():\n",
        "    expected_snapshot_bindings = historical_normalized_snapshot_bindings(root, project_path, project_id)\n    receipt_ok = False\n    if receipt_path.is_file():\n",
    )
    replace_once(
        path,
        "                layout_standard_id=standard_id,\n            )\n",
        "                layout_standard_id=standard_id,\n                expected_snapshot_bindings=expected_snapshot_bindings,\n            )\n",
    )


def patch_migration_applier() -> None:
    path = ROOT / "scripts/novel_quality_runtime/apply_workflow_migration.py"
    replace_once(
        path,
        "    from .workflow_migration_check import assess_active_project\n",
        "    from .workflow_migration_check import assess_active_project, historical_normalized_snapshot_bindings\n",
    )
    replace_once(
        path,
        "    from workflow_migration_check import assess_active_project\n",
        "    from workflow_migration_check import assess_active_project, historical_normalized_snapshot_bindings\n",
    )
    replace_once(
        path,
        "                   result: str, note: str) -> dict:\n    return {\n",
        "                   result: str, note: str, snapshot_bindings: list[dict] | None = None) -> dict:\n    receipt = {\n",
    )
    replace_once(
        path,
        "        \"note\": note,\n    }\n\n\ndef main() -> int:\n",
        "        \"note\": note,\n    }\n    if snapshot_bindings:\n        receipt[\"historical_normalized_snapshot_bindings\"] = snapshot_bindings\n    return receipt\n\n\ndef main() -> int:\n",
    )
    replace_once(
        path,
        "        pass_receipt = _build_receipt(\n",
        "        snapshot_bindings = historical_normalized_snapshot_bindings(root, project_path, state[\"project_id\"])\n        if snapshot_bindings:\n            performed.append(\"BIND_HISTORICAL_NORMALIZED_SNAPSHOTS\")\n        pass_receipt = _build_receipt(\n",
    )
    replace_once(
        path,
        "            note=\"Backward-compatible patch migration. Project workflow version and historical prose evidence remain unchanged.\",\n        )\n",
        "            note=\"Backward-compatible patch migration. Project workflow version and historical prose evidence remain unchanged.\",\n            snapshot_bindings=snapshot_bindings,\n        )\n",
    )


def patch_chapter_validator() -> None:
    path = ROOT / "scripts/novel_quality_runtime/validate_chapter_pipeline.py"
    helper = '''\n\ndef normalized_migration_snapshot_allowed(\n    *, project: Path, transaction_path: Path, transaction: dict, chapter: str,\n    ref: str, snapshot_path: Path, project_workflow_version: str, runtime_workflow_version: str,\n) -> bool:\n    note = str(transaction.get("migration_note") or "")\n    if not note.startswith("Compatibility transaction generated") or not ref.endswith("_AFTER_MIGRATION.json"):\n        return False\n    try:\n        snapshot = read_json(snapshot_path)\n    except Exception:\n        return False\n    if not all([\n        snapshot.get("migration_normalized_after") is True,\n        snapshot.get("project_id") == transaction.get("project_id", snapshot.get("project_id")),\n        snapshot.get("chapter") == chapter,\n    ]):\n        return False\n    safe_from = re.sub(r"[^0-9A-Za-z]+", "_", project_workflow_version).strip("_")\n    safe_to = re.sub(r"[^0-9A-Za-z]+", "_", runtime_workflow_version).strip("_")\n    receipt_path = project / "audits" / f"WORKFLOW_MIGRATION_{safe_from}_TO_{safe_to}.json"\n    if not receipt_path.is_file():\n        return False\n    try:\n        receipt = read_json(receipt_path)\n    except Exception:\n        return False\n    if receipt.get("result") != "PASS":\n        return False\n    expected = {\n        "chapter": chapter,\n        "transaction_ref": transaction_path.relative_to(project).as_posix(),\n        "transaction_sha256": sha256_file(transaction_path),\n        "historical_state_after_sha256": str(transaction.get("state_after_sha256") or ""),\n        "normalized_state_after_ref": ref,\n        "normalized_state_after_sha256": sha256_file(snapshot_path),\n        "migration_normalized_after": True,\n    }\n    return expected in (receipt.get("historical_normalized_snapshot_bindings") or [])\n\n\n'''
    insert_before(path, "def main() -> None:\n", helper)
    old = '''            for side in ("before", "after"):\n                ref = str(transaction.get(f"state_{side}_ref") or "")\n                path = project / ref\n                if not ref.startswith("状态快照/") or not path.is_file() or transaction.get(f"state_{side}_sha256") != sha256_file(path):\n                    fail("CURRENT_TRANSACTION_STATE_SNAPSHOT_MISMATCH", {"chapter": chapter, "side": side})\n'''
    new = '''            for side in ("before", "after"):\n                ref = str(transaction.get(f"state_{side}_ref") or "")\n                path = project / ref\n                ref_valid = ref.startswith("状态快照/") and path.is_file()\n                sha_valid = ref_valid and transaction.get(f"state_{side}_sha256") == sha256_file(path)\n                if not sha_valid:\n                    compatible_normalized = (\n                        side == "after"\n                        and ref_valid\n                        and normalized_migration_snapshot_allowed(\n                            project=project,\n                            transaction_path=transaction_path,\n                            transaction=transaction,\n                            chapter=chapter,\n                            ref=ref,\n                            snapshot_path=path,\n                            project_workflow_version=project_workflow_version,\n                            runtime_workflow_version=workflow_version,\n                        )\n                    )\n                    if not compatible_normalized:\n                        fail("CURRENT_TRANSACTION_STATE_SNAPSHOT_MISMATCH", {"chapter": chapter, "side": side})\n'''
    replace_once(path, old, new)


def patch_schema_and_ruleset() -> None:
    schema = ROOT / "workflow/current/MIGRATION_RECEIPT.schema.json"
    replace_once(
        schema,
        '    "validated_at": {"type": "string", "minLength": 1},\n    "result": {"enum": ["PASS", "FAIL"]}\n',
        '    "validated_at": {"type": "string", "minLength": 1},\n    "historical_normalized_snapshot_bindings": {\n      "type": "array",\n      "items": {\n        "type": "object",\n        "required": ["chapter", "transaction_ref", "transaction_sha256", "historical_state_after_sha256", "normalized_state_after_ref", "normalized_state_after_sha256", "migration_normalized_after"],\n        "properties": {\n          "chapter": {"type": "string", "pattern": "^CH[0-9]{3}$"},\n          "transaction_ref": {"type": "string", "minLength": 1},\n          "transaction_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},\n          "historical_state_after_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},\n          "normalized_state_after_ref": {"type": "string", "minLength": 1},\n          "normalized_state_after_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},\n          "migration_normalized_after": {"const": true}\n        },\n        "additionalProperties": false\n      }\n    },\n    "result": {"enum": ["PASS", "FAIL"]}\n',
    )
    ruleset = ROOT / "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"
    replace_once(
        ruleset,
        '    "scripts/maintenance/apply_workflow_3_1_3_followup_patch.py": "release_runtime",\n',
        '    "scripts/maintenance/apply_workflow_3_1_3_followup_patch.py": "release_runtime",\n    "scripts/maintenance/apply_workflow_3_1_3_snapshot_compat_patch.py": "release_runtime",\n',
    )


def write_test() -> None:
    path = ROOT / "tests/novel_automation/test_workflow_313_snapshot_compatibility.py"
    path.write_text(r'''from __future__ import annotations\n\nimport hashlib\nimport json\nimport tempfile\nimport unittest\nfrom pathlib import Path\n\nfrom scripts.novel_quality_runtime.workflow_migration_check import historical_normalized_snapshot_bindings\n\n\nclass SnapshotCompatibilityTests(unittest.TestCase):\n    def test_normalized_snapshot_binding_is_exact_and_deterministic(self) -> None:\n        with tempfile.TemporaryDirectory() as td:\n            root = Path(td)\n            project = root / "novels/Book"\n            (project / "提交事务").mkdir(parents=True)\n            (project / "状态快照").mkdir(parents=True)\n            tx = project / "提交事务/COMMIT_CH001_R1.json"\n            snap = project / "状态快照/CH001_AFTER_MIGRATION.json"\n            snap.write_text(json.dumps({\n                "project_id": "book", "chapter": "CH001", "migration_normalized_after": True\n            }), encoding="utf-8")\n            tx.write_text(json.dumps({\n                "chapter": "CH001",\n                "state_after_ref": "状态快照/CH001_AFTER_MIGRATION.json",\n                "state_after_sha256": "a" * 64,\n                "migration_note": "Compatibility transaction generated from existing committed prose and PASS review evidence."\n            }), encoding="utf-8")\n            rows = historical_normalized_snapshot_bindings(root, "novels/Book", "book")\n            self.assertEqual(len(rows), 1)\n            self.assertEqual(rows[0]["historical_state_after_sha256"], "a" * 64)\n            self.assertEqual(rows[0]["transaction_sha256"], hashlib.sha256(tx.read_bytes()).hexdigest())\n            self.assertEqual(rows[0]["normalized_state_after_sha256"], hashlib.sha256(snap.read_bytes()).hexdigest())\n\n\nif __name__ == "__main__":\n    unittest.main()\n'''.replace('\\n', '\n'), encoding="utf-8")
    ruleset = ROOT / "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"
    replace_once(
        ruleset,
        '    "tests/novel_automation/test_promotion_finalize.py": "test"\n',
        '    "tests/novel_automation/test_promotion_finalize.py": "test",\n    "tests/novel_automation/test_workflow_313_snapshot_compatibility.py": "test"\n',
    )


def main() -> int:
    patch_migration_check()
    patch_migration_applier()
    patch_chapter_validator()
    patch_schema_and_ruleset()
    write_test()
    print("APPLY_WORKFLOW_3_1_3_SNAPSHOT_COMPAT_PATCH:PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
