#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.novel_automation.git_review_receipt import (
    REQUIRED_DIMENSIONS,
    load_and_validate_receipt,
)
from scripts.novel_automation.semantic_evidence import (
    FOUR_ZERO_FACT_DELTA_KEYS,
    validate_four_zero_fact_delta,
    validate_legacy_fact_delta,
)
from scripts.novel_automation.validation_plan import (
    required_gates_for_profile,
    resolve_chapter_artifact,
)
from scripts.novel_automation.workflow_400_cycle import (
    BATCH_WORKING_MEMORY_REF,
    LONG_TERM_MEMORY_REF,
    merge_working_memory,
    validate_batch_working_memory,
    validate_long_term_memory,
)


class FourZeroMigrationError(RuntimeError):
    pass


def _read_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FourZeroMigrationError(f"MIGRATION_JSON_INVALID:{path}:{exc}") from exc
    if not isinstance(payload, dict):
        raise FourZeroMigrationError(f"MIGRATION_JSON_OBJECT_REQUIRED:{path}")
    return payload


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _chapter_files(directory: Path) -> dict[int, Path]:
    result: dict[int, Path] = {}
    if not directory.is_dir():
        return result
    for path in sorted(directory.glob("CH*.md")):
        name = path.name
        if len(name) < 5 or not name[2:5].isdigit():
            continue
        number = int(name[2:5])
        if number in result:
            raise FourZeroMigrationError(f"MIGRATION_CHAPTER_DUPLICATE:CH{number:03d}")
        result[number] = path
    return result


def _normalize_fact_delta(payload: Any, *, schema_version: str) -> dict[str, list[str]]:
    if schema_version == "2.2":
        errors = validate_four_zero_fact_delta(payload)
        if errors:
            raise FourZeroMigrationError("MIGRATION_FACT_DELTA_INVALID:" + ",".join(errors))
        return {key: list(payload[key]) for key in FOUR_ZERO_FACT_DELTA_KEYS}
    if schema_version == "2.1":
        errors = validate_legacy_fact_delta(payload)
        if errors:
            raise FourZeroMigrationError("MIGRATION_LEGACY_FACT_DELTA_INVALID:" + ",".join(errors))
        result = {key: [] for key in FOUR_ZERO_FACT_DELTA_KEYS}
        for key, rows in payload.items():
            result[key] = list(rows)
        return result
    raise FourZeroMigrationError(f"MIGRATION_REVIEW_SCHEMA_UNSUPPORTED:{schema_version}")


def _empty_long_term(project_id: str) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "project_id": project_id,
        "formal_until": 0,
        "facts": [],
        "character_states": [],
        "relationships": [],
        "knowledge_boundaries": [],
        "open_tasks": [],
        "open_debts": [],
        "foreshadowing": [],
        "promises": [],
        "causal_chains": [],
        "history_index": [],
    }


def _formal_memory_seed(project: Path, project_id: str, formal_until: int) -> dict[str, Any]:
    long_term = _empty_long_term(project_id)
    if formal_until == 0:
        return long_term
    formal_files = _chapter_files(project / "正文")
    rows: list[dict[str, Any]] = []
    for number in range(1, formal_until + 1):
        chapter = f"CH{number:03d}"
        prose = formal_files.get(number)
        if prose is None:
            raise FourZeroMigrationError(f"MIGRATION_FORMAL_PROSE_MISSING:{chapter}")
        ledger_path = project / "章节事实账本" / f"{chapter}.json"
        if not ledger_path.is_file():
            raise FourZeroMigrationError(f"MIGRATION_FORMAL_LEDGER_MISSING:{chapter}")
        ledger = _read_json(ledger_path)
        formal_ref = str(ledger.get("formal_path") or "")
        if formal_ref != prose.relative_to(project).as_posix():
            raise FourZeroMigrationError(f"MIGRATION_FORMAL_LEDGER_REF_MISMATCH:{chapter}")
        if ledger.get("formal_utf8_sha256") != _sha256(prose):
            raise FourZeroMigrationError(f"MIGRATION_FORMAL_LEDGER_SHA_MISMATCH:{chapter}")
        raw_delta = ledger.get("fact_delta")
        if not isinstance(raw_delta, dict):
            raise FourZeroMigrationError(f"MIGRATION_FORMAL_FACT_DELTA_MISSING:{chapter}")
        schema = "2.2" if set(raw_delta) == set(FOUR_ZERO_FACT_DELTA_KEYS) else "2.1"
        rows.append({
            "chapter": chapter,
            "fact_delta": _normalize_fact_delta(raw_delta, schema_version=schema),
        })
    merged = merge_working_memory(
        long_term,
        {"schema_version": "1.0", "project_id": project_id, "base_formal_until": 0, "chapters": rows},
        new_formal_until=formal_until,
    )
    errors = validate_long_term_memory(merged, project_id=project_id, formal_until=formal_until)
    if errors:
        raise FourZeroMigrationError("MIGRATION_LONG_TERM_MEMORY_INVALID:" + ",".join(errors))
    return merged


def build_four_zero_migration_payloads(
    *,
    repo_root: Path,
    project_path: str,
    confirmed: bool,
) -> dict[str, Any]:
    if not confirmed:
        raise FourZeroMigrationError("EXPLICIT_FOUR_ZERO_MIGRATION_CONFIRMATION_REQUIRED")
    root = repo_root.resolve()
    project = (root / project_path).resolve()
    novels_root = (root / "novels").resolve()
    if project == novels_root or novels_root not in project.parents:
        raise FourZeroMigrationError("MIGRATION_PROJECT_PATH_INVALID")

    version = _read_json(root / "VERSION.json")
    target_version = str(version.get("canonical_workflow_version") or "")
    if target_version not in {"4.0.0", "4.1.0", "4.2.0"}:
        raise FourZeroMigrationError("MIGRATION_REQUIRES_CANONICAL_FOUR_X_RUNTIME")
    ruleset_id = str(version.get("effective_ruleset_id") or "")
    if not ruleset_id:
        raise FourZeroMigrationError("MIGRATION_CURRENT_RULESET_MISSING")

    state_path = project / "工程元数据/PROJECT_STATE.json"
    manifest_path = project / "工程元数据/AUTOMATION_MANIFEST.json"
    state = _read_json(state_path)
    manifest = _read_json(manifest_path)
    project_id = str(state.get("project_id") or manifest.get("project_id") or "")
    if not project_id or project_id != manifest.get("project_id"):
        raise FourZeroMigrationError("MIGRATION_PROJECT_ID_MISMATCH")

    source_version = str(state.get("workflow_version") or manifest.get("workflow_version") or "")
    if source_version != "3.1.4":
        raise FourZeroMigrationError(f"MIGRATION_SOURCE_VERSION_UNSUPPORTED:{source_version}")
    if state.get("workflow_migration_version") == target_version:
        raise FourZeroMigrationError("PROJECT_ALREADY_MIGRATED_TO_CURRENT_FOUR_X")

    formal_until = int(state.get("formal_until", 0) or 0)
    batch_boundary = 5 if target_version == "4.2.0" else 10
    if formal_until < 0 or formal_until % batch_boundary != 0:
        if target_version == "4.2.0":
            raise FourZeroMigrationError(f"FOUR_TWO_MIGRATION_REQUIRES_FORMAL_FIVE_BOUNDARY:{formal_until}")
        raise FourZeroMigrationError(f"FOUR_ZERO_MIGRATION_REQUIRES_FORMAL_TEN_BOUNDARY:{formal_until}")

    draft_directory = str(manifest.get("draft_directory") or "草稿")
    draft_files = _chapter_files(project / draft_directory)
    candidate_numbers = sorted(number for number in draft_files if number > formal_until)
    if candidate_numbers:
        expected = list(range(formal_until + 1, candidate_numbers[-1] + 1))
        if candidate_numbers != expected:
            raise FourZeroMigrationError("MIGRATION_CANDIDATE_RANGE_NOT_CONTIGUOUS")
        if candidate_numbers[-1] - formal_until > batch_boundary:
            if target_version == "4.2.0":
                raise FourZeroMigrationError("MIGRATION_CANDIDATE_CROSSES_FIVE_CHAPTER_BOUNDARY")
            raise FourZeroMigrationError("MIGRATION_CANDIDATE_CROSSES_TEN_CHAPTER_BOUNDARY")
    last_historical = candidate_numbers[-1] if candidate_numbers else formal_until
    if last_historical < 1:
        raise FourZeroMigrationError("MIGRATION_REQUIRES_EXISTING_HISTORICAL_CHAPTER")

    migration_boundary = {
        "last_historical_chapter": f"CH{last_historical:03d}",
        "first_current_workflow_chapter": f"CH{last_historical + 1:03d}",
        "historical_body_mutation_forbidden": True,
    }
    receipt_ref = f"audits/WORKFLOW_MIGRATION_3_1_4_TO_{target_version.replace('.', '_')}_EXPLICIT.json"
    migrated_state = dict(state)
    migrated_state.update({
        "workflow_migration_version": target_version,
        "workflow_migration_ref": receipt_ref,
        "migration_boundary": migration_boundary,
        "draft_until": max(int(state.get("draft_until", 0) or 0), last_historical),
        "ruleset_id": ruleset_id,
        "long_term_memory_ref": LONG_TERM_MEMORY_REF,
        "batch_working_memory_ref": BATCH_WORKING_MEMORY_REF,
        "long_term_memory_formal_until": formal_until,
    })

    long_term = _formal_memory_seed(project, project_id, formal_until)
    working_rows: list[dict[str, Any]] = []
    layout = manifest.get("artifact_layout")
    for number in candidate_numbers:
        chapter = f"CH{number:03d}"
        draft = draft_files[number]
        draft_sha = _sha256(draft)
        try:
            review_path = resolve_chapter_artifact(
                project, chapter, layout, "review_receipt", strict_unique=True
            )
        except Exception as exc:
            raise FourZeroMigrationError(f"MIGRATION_REVIEW_RESOLUTION_FAILED:{chapter}:{exc}") from exc
        if not review_path.is_file():
            raise FourZeroMigrationError(f"MIGRATION_REVIEW_MISSING:{chapter}")
        try:
            profile_gates = tuple(
                gate for gate in required_gates_for_profile(str(manifest.get("validation_profile") or ""))
                if gate not in {"chapter_task", "write_authorization", "length_contract"}
            )
        except Exception as exc:
            raise FourZeroMigrationError(f"MIGRATION_VALIDATION_PROFILE_INVALID:{exc}") from exc
        semantic_gates = tuple(dict.fromkeys((*REQUIRED_DIMENSIONS, *profile_gates)))
        semantic = load_and_validate_receipt(
            project_root=project,
            manifest=manifest,
            chapter=chapter,
            draft_path=draft,
            required_dimensions=semantic_gates,
            receipt_path=review_path,
            semantic_review_executor=str(manifest.get("semantic_review_executor") or ""),
        )
        if semantic.status != "PASS" or semantic.fact_delta is None:
            raise FourZeroMigrationError(
                f"MIGRATION_REVIEW_INVALID:{chapter}:{','.join(semantic.required_revisions)}"
            )
        schema_version = str(semantic.receipt_schema_version or "")
        delta = _normalize_fact_delta(semantic.fact_delta, schema_version=schema_version)
        review = _read_json(review_path)
        review_result = str(review.get("review_result") or "")
        if review_result not in {"PASS", "PASS_WITH_OWNER_APPROVAL"}:
            raise FourZeroMigrationError(f"MIGRATION_REVIEW_RESULT_INVALID:{chapter}:{review_result}")
        working_rows.append({
            "chapter": chapter,
            "draft_sha256": draft_sha,
            "review_ref": review_path.relative_to(project).as_posix(),
            "review_sha256": str(semantic.receipt_sha256 or ""),
            "review_result": review_result,
            "review_origin": "HISTORICAL_PRESERVED",
            "fact_delta": delta,
        })

    working = {
        "schema_version": "1.0",
        "project_id": project_id,
        "base_formal_until": formal_until,
        "chapters": working_rows,
        "status": "MIGRATED_HISTORICAL_CANDIDATES" if working_rows else "READY_FOR_NEXT_QUALITY_CYCLE",
    }
    working_errors = validate_batch_working_memory(
        working,
        project_id=project_id,
        base_formal_until=formal_until,
        candidate_numbers=candidate_numbers,
        project_root=project,
        draft_directory=draft_directory,
        project_state=migrated_state,
    )
    if working_errors:
        raise FourZeroMigrationError("MIGRATION_BATCH_WORKING_MEMORY_INVALID:" + ",".join(working_errors))

    prose_hashes = {
        path.relative_to(project).as_posix(): _sha256(path)
        for directory in (project / "正文", project / draft_directory)
        if directory.is_dir()
        for path in sorted(directory.glob("CH*.md"))
    }
    receipt = {
        "schema_version": "1.0",
        "migration_type": "EXPLICIT_PROJECT_MAJOR_WORKFLOW_MIGRATION",
        "project_id": project_id,
        "project_path": project_path,
        "from_workflow_version": source_version,
        "to_workflow_version": target_version,
        "from_workflow": source_version,
        "to_workflow": target_version,
        "project_manifest_workflow_version_preserved": True,
        "story_change": False,
        "migration_boundary": migration_boundary,
        "formal_until": formal_until,
        "historical_candidate_range": (
            f"CH{candidate_numbers[0]:03d}_CH{candidate_numbers[-1]:03d}" if candidate_numbers else None
        ),
        "prose_hashes_before": prose_hashes,
        "server_intelligent_review_calls": 0,
        "historical_review_reused": True,
        "historical_prose_mutation": False,
        "long_term_memory_ref": LONG_TERM_MEMORY_REF,
        "batch_working_memory_ref": BATCH_WORKING_MEMORY_REF,
        "effective_chapter_semantic_owner": "WEB_CHATGPT",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "result": "PASS",
    }
    return {
        "state_path": state_path,
        "manifest_path": manifest_path,
        "receipt_path": project / receipt_ref,
        "migrated_state": migrated_state,
        "long_term_memory": long_term,
        "batch_working_memory": working,
        "receipt": receipt,
        "prose_hashes": prose_hashes,
    }


def apply_four_zero_migration(
    *,
    repo_root: Path,
    project_path: str,
    confirmed: bool,
) -> dict[str, Any]:
    payloads = build_four_zero_migration_payloads(
        repo_root=repo_root, project_path=project_path, confirmed=confirmed
    )
    paths = [
        payloads["state_path"],
        payloads["state_path"].parent / "长期记忆.json",
        payloads["state_path"].parent / "批次工作记忆.json",
        payloads["receipt_path"],
    ]
    before = {path: path.read_bytes() if path.is_file() else None for path in paths}
    manifest_before = payloads["manifest_path"].read_bytes()
    project = payloads["state_path"].parents[1]
    try:
        for path, payload in (
            (payloads["state_path"].parent / "长期记忆.json", payloads["long_term_memory"]),
            (payloads["state_path"].parent / "批次工作记忆.json", payloads["batch_working_memory"]),
            (payloads["state_path"], payloads["migrated_state"]),
            (payloads["receipt_path"], payloads["receipt"]),
        ):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        after_hashes = {
            ref: _sha256(project / ref)
            for ref in payloads["prose_hashes"]
        }
        if after_hashes != payloads["prose_hashes"]:
            raise FourZeroMigrationError("MIGRATION_PROSE_HASH_CHANGED")
        if _read_bytes_or_fail(payloads["manifest_path"]) != manifest_before:
            raise FourZeroMigrationError("MIGRATION_MANIFEST_CHANGED")
    except Exception:
        for path, raw in before.items():
            if raw is None:
                if path.exists():
                    path.unlink()
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
        raise
    return payloads["receipt"]


def _read_bytes_or_fail(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise FourZeroMigrationError(f"MIGRATION_FILE_UNREADABLE:{path}:{exc}") from exc


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root")
    parser.add_argument("project_path")
    parser.add_argument("--confirm-explicit-four-zero-migration", action="store_true")
    args = parser.parse_args()
    try:
        receipt = apply_four_zero_migration(
            repo_root=Path(args.root),
            project_path=args.project_path,
            confirmed=args.confirm_explicit_four_zero_migration,
        )
    except FourZeroMigrationError as exc:
        print(json.dumps({"result": "BLOCKED", "reason": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
