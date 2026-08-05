from __future__ import annotations

import json
import hashlib
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    from .workflow_common import active_project_record, load_version, read_json
    from .workflow_migration_check import assess_active_project, historical_normalized_snapshot_bindings
except ImportError:
    from workflow_common import active_project_record, load_version, read_json
    from workflow_migration_check import assess_active_project, historical_normalized_snapshot_bindings
    from workflow_common import canonical_sha256, compute_metrics
else:
    from .workflow_common import canonical_sha256, compute_metrics


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _run(command: list[str], *, cwd: Path) -> None:
    completed = subprocess.run(command, cwd=cwd, text=True)
    if completed.returncode != 0:
        raise RuntimeError(f"MIGRATION_COMMAND_FAILED:{completed.returncode}:{' '.join(command)}")


def _backfill_legacy_evidence_metrics(project: Path) -> list[str]:
    """Upgrade legacy evidence bundles without changing prose or review claims."""
    changed: list[str] = []
    for prose in sorted((project / "正文").glob("CH*.md")):
        chapter = prose.name[:5]
        bundle_path = project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
        if not bundle_path.is_file():
            continue
        bundle = read_json(bundle_path)
        if isinstance(bundle.get("numeric"), dict) and isinstance(bundle["numeric"].get("metrics"), dict):
            continue
        legacy_length = bundle.get("length") or {}
        try:
            minimum = int(legacy_length["minimum"])
            maximum = int(legacy_length["maximum"])
        except (KeyError, TypeError, ValueError) as exc:
            raise RuntimeError(f"LEGACY_EVIDENCE_LENGTH_CONTRACT_INVALID:{chapter}") from exc
        bundle["numeric"] = {
            "metrics": compute_metrics(prose),
            "length_contract": {"min": minimum, "max": maximum},
        }
        _write_json(bundle_path, bundle)
        changed.append(f"BACKFILL_LEGACY_EVIDENCE_METRICS_{chapter}")
    return changed


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rebuild_legacy_evidence_index(project: Path, state: dict) -> list[str]:
    """Rebuild stale index pointers without dropping continuity/source authority."""
    formal_until = int(state.get("formal_until") or 0)
    index_path = project / "工程元数据/EVIDENCE_INDEX.json"
    old_index = read_json(index_path) if index_path.is_file() else {}
    entries: list[dict] = []
    for number in range(1, formal_until + 1):
        chapter = f"CH{number:03d}"
        prose_matches = sorted((project / "正文").glob(f"{chapter}_*.md"))
        contract = project / "章节合同" / f"{chapter}_CONTRACT.json"
        authorization = project / "章节授权" / f"{chapter}_PREWRITE_AUTHORIZATION.json"
        bundle = project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
        if len(prose_matches) != 1 or not contract.is_file() or not authorization.is_file() or not bundle.is_file():
            raise RuntimeError(f"LEGACY_EVIDENCE_INDEX_INPUT_MISSING:{chapter}")
        prose = prose_matches[0]
        entries.append({
            "chapter": chapter,
            "formal_path": prose.relative_to(project).as_posix(),
            "formal_utf8_sha256": _sha256_file(prose),
            "contract_ref": contract.relative_to(project).as_posix(),
            "authorization_ref": authorization.relative_to(project).as_posix(),
            "bundle_ref": bundle.relative_to(project).as_posix(),
            "bundle_sha256": _sha256_file(bundle),
            "result": "PASS",
        })
    source_ref = old_index.get("latest_source_review_ref")
    payload = {
        "schema_version": "1.0",
        "index_model": "ONE_BUNDLE_PER_CHAPTER",
        "project_id": state["project_id"],
        "workflow_version": state.get("workflow_version"),
        "formal_until": formal_until,
        "chapters": entries,
        "status": "CURRENT",
    }
    if source_ref:
        payload["latest_source_review_ref"] = source_ref
    _write_json(index_path, payload)

    continuity_path = project / "工程元数据/CONTINUITY_STATE.json"
    continuity = read_json(continuity_path)
    continuity["formal_until"] = formal_until
    inputs = dict(continuity.get("continuity_inputs") or {})
    inputs["evidence_index_sha256"] = _sha256_file(index_path)
    blob_set = [
        {"chapter": row["chapter"], "formal_utf8_sha256": row["formal_utf8_sha256"], "bundle_sha256": row["bundle_sha256"]}
        for row in entries
    ]
    inputs["formal_blob_set_sha256"] = canonical_sha256(blob_set)
    content_ref = continuity.get("last_full_range_review_ref")
    if content_ref and (project / str(content_ref)).is_file():
        inputs["content_review_sha256"] = _sha256_file(project / str(content_ref))
    if source_ref and (project / str(source_ref)).is_file():
        inputs["source_review_sha256"] = _sha256_file(project / str(source_ref))
    latest = f"CH{formal_until:03d}"
    tx = project / "提交事务" / f"COMMIT_{latest}_R1.json"
    ledger = project / "章节事实账本" / f"{latest}.json"
    if tx.is_file():
        inputs["latest_transaction_sha256"] = _sha256_file(tx)
    if ledger.is_file():
        inputs["latest_ledger_sha256"] = _sha256_file(ledger)
    continuity["continuity_inputs"] = inputs
    continuity["ready_root"] = canonical_sha256(inputs)
    _write_json(continuity_path, continuity)
    return ["REBUILD_LEGACY_EVIDENCE_INDEX", "REFRESH_LEGACY_CONTINUITY_EVIDENCE_INDEX"]


def _build_receipt(*, state: dict, project_path: str, project_version: str, current_version: str,
                   performed: list[str], assessment: dict, active: dict, standard_id: str,
                   result: str, note: str, snapshot_bindings: list[dict] | None = None) -> dict:
    receipt = {
        "schema_version": "1.0",
        "project_id": state["project_id"],
        "project_path": project_path,
        "from_workflow_version": project_version,
        "to_workflow_version": current_version,
        "from_workflow": project_version,
        "to_workflow": current_version,
        "migration_actions": performed,
        "project_workflow_version_preserved": True,
        "story_change": False,
        "migration_boundary": state.get("migration_boundary"),
        "integrity_receipt_ref": assessment.get("integrity_receipt_ref"),
        "project_layout_ref": active["project_layout_ref"],
        "layout_standard_id_after": standard_id,
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "result": result,
        "note": note,
    }
    if snapshot_bindings:
        receipt["historical_normalized_snapshot_bindings"] = snapshot_bindings
    return receipt


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    assessment = assess_active_project(root)
    if assessment.get("result") == "PASS":
        print(json.dumps({"result": "PASS", "mode": "NO_MIGRATION_REQUIRED", "assessment": assessment}, ensure_ascii=False, indent=2))
        return 0
    if assessment.get("result") != "MIGRATION_REQUIRED":
        print(json.dumps({"result": "BLOCKED", "assessment": assessment}, ensure_ascii=False, indent=2))
        return 1

    version = load_version(root)
    current_version = str(version["canonical_workflow_version"])
    current, _, active = active_project_record(root)
    project_path = str(active["project_path"])
    project = root / project_path
    state = read_json(root / active["project_state_ref"])
    layout_path = root / active["project_layout_ref"]
    layout = read_json(layout_path)
    layout_standard = read_json(root / "workflow/current/PROJECT_LAYOUT_STANDARD.json")
    standard_id = str(layout_standard["standard_id"])
    project_version = str(state.get("workflow_version") or active.get("workflow_version") or "")
    actions = list(assessment.get("required_actions") or [])
    performed: list[str] = []
    receipt_ref = str(assessment["migration_receipt_ref"])
    receipt_path = project / receipt_ref

    try:
        if "GENERATE_EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY" in actions:
            performed.extend(_backfill_legacy_evidence_metrics(project))
        if "REBUILD_LEGACY_EVIDENCE_INDEX" in actions:
            performed.extend(_rebuild_legacy_evidence_index(project, state))
        if "GENERATE_EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY" in actions:
            _run([
                sys.executable,
                str(root / "scripts/novel_quality_runtime/validate_any_project_integrity.py"),
                str(root),
                project_path,
                "--write-manifest",
            ], cwd=root)
            performed.append("GENERATE_EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY")

        if "REFRESH_PROJECT_LAYOUT_STANDARD_ID" in actions:
            layout["layout_standard_id"] = standard_id
            layout["layout_standard_ref"] = "workflow/current/PROJECT_LAYOUT_STANDARD.json"
            _write_json(layout_path, layout)
            performed.append("REFRESH_PROJECT_LAYOUT_STANDARD_ID")

        # A PASS migration receipt must never exist before deterministic migration
        # work and the current layout validation have both succeeded.
        _run([
            sys.executable,
            str(root / "scripts/validate_novel_project_layout.py"),
            "--project-dir",
            project_path,
        ], cwd=root)

        snapshot_bindings = historical_normalized_snapshot_bindings(root, project_path, state["project_id"])
        if snapshot_bindings:
            performed.append("BIND_HISTORICAL_NORMALIZED_SNAPSHOTS")
        pass_receipt = _build_receipt(
            state=state,
            project_path=project_path,
            project_version=project_version,
            current_version=current_version,
            performed=performed + ["WRITE_WORKFLOW_MIGRATION_RECEIPT"],
            assessment=assessment,
            active=active,
            standard_id=standard_id,
            result="PASS",
            note="Backward-compatible patch migration. Project workflow version and historical prose evidence remain unchanged.",
            snapshot_bindings=snapshot_bindings,
        )
        _write_json(receipt_path, pass_receipt)
        performed.append("WRITE_WORKFLOW_MIGRATION_RECEIPT")

        after = assess_active_project(root)
        if after.get("result") != "PASS":
            fail_receipt = dict(pass_receipt)
            fail_receipt["result"] = "FAIL"
            fail_receipt["note"] = "Migration postcheck failed. PASS must not be trusted; rerun migration after fixing the reported blocker."
            _write_json(receipt_path, fail_receipt)
            print(json.dumps({"result": "BLOCKED", "code": "MIGRATION_POSTCHECK_FAILED", "assessment": after}, ensure_ascii=False, indent=2))
            return 1
    except Exception as exc:
        # Do not fabricate a PASS receipt when deterministic generation or layout
        # validation fails. Existing truthful artifacts are preserved for diagnosis.
        if receipt_path.is_file():
            try:
                existing = read_json(receipt_path)
                if existing.get("result") == "PASS":
                    existing["result"] = "FAIL"
                    existing["note"] = "Migration execution failed after receipt creation; PASS invalidated."
                    existing["failure"] = str(exc)
                    _write_json(receipt_path, existing)
            except Exception:
                pass
        print(json.dumps({
            "result": "BLOCKED",
            "code": "WORKFLOW_MIGRATION_EXECUTION_FAILED",
            "project_id": state.get("project_id"),
            "project_path": project_path,
            "performed_actions": performed,
            "error": str(exc),
        }, ensure_ascii=False, indent=2))
        return 1

    print(json.dumps({
        "result": "PASS",
        "workflow_version": current_version,
        "project_id": state["project_id"],
        "project_path": project_path,
        "performed_actions": performed,
        "migration_receipt_ref": receipt_ref,
        "project_workflow_version_preserved": True,
        "active_project_id": (current.get("system") or {}).get("active_project_id"),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
