from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

try:
    from jsonschema import Draft7Validator, FormatChecker
    try:
        from jsonschema import Draft202012Validator
    except ImportError:  # jsonschema 3.x
        Draft202012Validator = Draft7Validator
except ImportError:  # optional; deterministic fallback below enforces the current schema
    Draft202012Validator = None
    FormatChecker = None

FORMAL_RE = re.compile(r"^(novels/.+?)/正文/(CH[0-9]{3})_[^/]+\.md$")
APPROVAL_SCOPE = "PUBLISHED_FORMAL_EDIT"
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
PROJECT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
CHAPTER_RE = re.compile(r"^CH[0-9]{3}$")


class FormalChangeGateError(RuntimeError):
    pass


def _git_bytes(ref: str, path: str) -> bytes | None:
    completed = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, check=False)
    return completed.stdout if completed.returncode == 0 else None


def _sha256(data: bytes | None) -> str | None:
    return hashlib.sha256(data).hexdigest() if data is not None else None


def _changed_entries(base: str, head: str) -> list[tuple[str, str | None, str | None]]:
    completed = subprocess.run(
        ["git", "diff", "--name-status", "--find-renames", "--find-copies", f"{base}...{head}"],
        capture_output=True, text=True, check=True,
    )
    rows: list[tuple[str, str | None, str | None]] = []
    for line in completed.stdout.splitlines():
        parts = line.split("\t")
        status = parts[0][0]
        if status in {"R", "C"} and len(parts) >= 3:
            rows.append((status, parts[1], parts[2]))
        elif len(parts) >= 2:
            rows.append((status, None, parts[1]))
    return rows


def _changed_files(base: str, head: str) -> list[tuple[str, str]]:
    """Compatibility view; production validation uses both paths from _changed_entries."""
    return [(status, new or old or "") for status, old, new in _changed_entries(base, head)]


def _load_json(ref: str, path: str) -> dict:
    raw = _git_bytes(ref, path)
    if raw is None:
        raise FormalChangeGateError(f"REQUIRED_FILE_MISSING:{path}")
    try:
        payload = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FormalChangeGateError(f"INVALID_JSON:{path}") from exc
    if not isinstance(payload, dict):
        raise FormalChangeGateError(f"JSON_OBJECT_REQUIRED:{path}")
    return payload


def _valid_past_timestamp(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.astimezone(timezone.utc) <= datetime.now(timezone.utc)


def _validate_approval_schema_fallback(approval: dict) -> None:
    required = {
        "schema_version", "project_id", "chapter", "scope", "approved_by",
        "approved_at", "edit_kind", "evidence_ref", "evidence_sha256",
        "prior_sha256", "proposed_sha256",
    }
    if set(approval) != required:
        raise FormalChangeGateError("FORMAL_EDIT_APPROVAL_SCHEMA_INVALID")
    if approval.get("schema_version") != "2.0" or approval.get("scope") != APPROVAL_SCOPE or approval.get("edit_kind") != "FORMAL_PROSE_OR_TITLE_EDIT":
        raise FormalChangeGateError("FORMAL_EDIT_APPROVAL_SCHEMA_INVALID")
    project_id = approval.get("project_id")
    if not isinstance(project_id, str) or len(project_id) < 3 or not PROJECT_ID_RE.fullmatch(project_id):
        raise FormalChangeGateError("FORMAL_EDIT_APPROVAL_SCHEMA_INVALID")
    chapter = approval.get("chapter")
    if not isinstance(chapter, str) or not CHAPTER_RE.fullmatch(chapter):
        raise FormalChangeGateError("FORMAL_EDIT_APPROVAL_SCHEMA_INVALID")
    for key in ("approved_by", "evidence_ref"):
        value = approval.get(key)
        if not isinstance(value, str) or not value:
            raise FormalChangeGateError("FORMAL_EDIT_APPROVAL_SCHEMA_INVALID")
    evidence_ref = approval.get("evidence_ref")
    if evidence_ref.startswith("/") or evidence_ref.startswith("conversation:") or ".." in Path(evidence_ref).parts or not evidence_ref.endswith(".json"):
        raise FormalChangeGateError("FORMAL_EDIT_APPROVAL_SCHEMA_INVALID")
    if not isinstance(approval.get("evidence_sha256"), str) or not SHA_RE.fullmatch(approval["evidence_sha256"]):
        raise FormalChangeGateError("FORMAL_EDIT_APPROVAL_SCHEMA_INVALID")
    if not _valid_past_timestamp(approval.get("approved_at")):
        raise FormalChangeGateError("FORMAL_EDIT_APPROVAL_SCHEMA_INVALID")
    if not isinstance(approval.get("prior_sha256"), str) or not SHA_RE.fullmatch(approval["prior_sha256"]):
        raise FormalChangeGateError("FORMAL_EDIT_APPROVAL_SCHEMA_INVALID")
    if not isinstance(approval.get("proposed_sha256"), str) or not SHA_RE.fullmatch(approval["proposed_sha256"]):
        raise FormalChangeGateError("FORMAL_EDIT_APPROVAL_SCHEMA_INVALID")


def _validate_approval_schema(approval: dict) -> None:
    schema_path = Path(__file__).resolve().parents[2] / "workflow/current/FORMAL_EDIT_APPROVAL.schema.json"
    if not schema_path.is_file():
        raise FormalChangeGateError("FORMAL_EDIT_APPROVAL_SCHEMA_VALIDATOR_UNAVAILABLE")
    if Draft202012Validator is None:
        _validate_approval_schema_fallback(approval)
        return
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(approval), key=lambda error: list(error.path))
    if errors:
        raise FormalChangeGateError("FORMAL_EDIT_APPROVAL_SCHEMA_INVALID")


def _validate_added(head: str, project_root: str, chapter: str, path: str, *, project_id: str | None = None) -> None:
    formal = _git_bytes(head, path)
    evidence_path = f"{project_root}/evidence/{chapter}/CHAPTER_EVIDENCE_BUNDLE.json"
    evidence = _load_json(head, evidence_path)
    expected = _sha256(formal)
    required = ("workflow_version", "project_id", "chapter", "formal_ref", "formal_utf8_sha256",
                "draft_ref", "draft_utf8_sha256", "review_receipt_ref", "review_receipt_sha256",
                "length", "semantic_review", "task_ref", "authorization_ref", "validation_fingerprint",
                "final_decision")
    if any(key not in evidence for key in required) or not isinstance(evidence.get("workflow_version"), str):
        raise FormalChangeGateError(f"EVIDENCE_INCOMPLETE:{chapter}")
    if project_id is not None and evidence.get("project_id") != project_id:
        raise FormalChangeGateError(f"EVIDENCE_PROJECT_MISMATCH:{chapter}")
    if evidence.get("chapter") != chapter:
        raise FormalChangeGateError(f"EVIDENCE_CHAPTER_MISMATCH:{chapter}")
    if evidence.get("formal_ref") != path:
        raise FormalChangeGateError(f"EVIDENCE_FORMAL_REF_MISMATCH:{chapter}")
    if not isinstance(expected, str) or evidence.get("formal_utf8_sha256") != expected:
        raise FormalChangeGateError(f"EVIDENCE_FORMAL_SHA_MISMATCH:{chapter}")
    if evidence.get("draft_utf8_sha256") != expected:
        raise FormalChangeGateError(f"EVIDENCE_DRAFT_SHA_MISMATCH:{chapter}")
    receipt_ref = evidence.get("review_receipt_ref")
    receipt = _git_bytes(head, str(receipt_ref)) if isinstance(receipt_ref, str) else None
    if receipt is None or _sha256(receipt) != evidence.get("review_receipt_sha256"):
        raise FormalChangeGateError(f"EVIDENCE_RECEIPT_INVALID:{chapter}")
    if (evidence.get("semantic_review") or {}).get("status") != "PASS":
        raise FormalChangeGateError(f"EVIDENCE_SEMANTIC_RESULT_INVALID:{chapter}")
    length = evidence.get("length") or {}
    if length.get("result") != "PASS" or length.get("body_sha256") is None:
        raise FormalChangeGateError(f"EVIDENCE_LENGTH_INVALID:{chapter}")
    if (evidence.get("final_decision") or {}).get("result") != "PASS":
        raise FormalChangeGateError(f"EVIDENCE_FINAL_DECISION_NOT_PASS:{chapter}")


def _validate_formal_edit_revalidation(
    head: str, project_root: str, chapter: str, proposed_sha256: str, approval: dict,
    *, project_id: str | None = None,
) -> None:
    ref = str(approval.get("evidence_ref") or "")
    if ref.startswith("/") or ref.startswith("conversation:") or ".." in Path(ref).parts or not ref.endswith(".json"):
        raise FormalChangeGateError(f"FORMAL_EDIT_EVIDENCE_REF_INVALID:{chapter}")
    evidence_path = f"{project_root}/{ref}" if not ref.startswith(f"{project_root}/") else ref
    raw = _git_bytes(head, evidence_path)
    if raw is None:
        raise FormalChangeGateError(f"FORMAL_EDIT_EVIDENCE_MISSING:{chapter}")
    if _sha256(raw) != approval.get("evidence_sha256"):
        raise FormalChangeGateError(f"FORMAL_EDIT_EVIDENCE_SHA_MISMATCH:{chapter}")
    try:
        evidence = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FormalChangeGateError(f"FORMAL_EDIT_EVIDENCE_INVALID_JSON:{chapter}") from exc
    required = {
        "schema_version", "project_id", "chapter", "prior_sha256", "proposed_sha256",
        "result", "ai_texture_scan", "isolated_review", "completed_at",
    }
    if not isinstance(evidence, dict) or set(evidence) != required or evidence.get("schema_version") != "1.0" or evidence.get("result") != "PASS":
        raise FormalChangeGateError(f"FORMAL_EDIT_EVIDENCE_SCHEMA_INVALID:{chapter}")
    if project_id is not None and evidence.get("project_id") != project_id:
        raise FormalChangeGateError(f"FORMAL_EDIT_EVIDENCE_PROJECT_MISMATCH:{chapter}")
    if evidence.get("chapter") != chapter or evidence.get("proposed_sha256") != proposed_sha256:
        raise FormalChangeGateError(f"FORMAL_EDIT_EVIDENCE_PROPOSED_SHA_MISMATCH:{chapter}")
    if evidence.get("prior_sha256") != approval.get("prior_sha256"):
        raise FormalChangeGateError(f"FORMAL_EDIT_EVIDENCE_PRIOR_SHA_MISMATCH:{chapter}")

    scan = evidence.get("ai_texture_scan")
    review = evidence.get("isolated_review")
    for label, row in (("AI_TEXTURE", scan), ("ISOLATED_REVIEW", review)):
        if not isinstance(row, dict) or row.get("result") != "PASS" or row.get("chapter_sha256") != proposed_sha256:
            raise FormalChangeGateError(f"FORMAL_EDIT_{label}_NOT_EXACT_PASS:{chapter}")
        evidence_ref = row.get("ref")
        evidence_sha = row.get("sha256")
        if not isinstance(evidence_ref, str) or evidence_ref.startswith("/") or ".." in Path(evidence_ref).parts:
            raise FormalChangeGateError(f"FORMAL_EDIT_{label}_REF_INVALID:{chapter}")
        target_path = f"{project_root}/{evidence_ref}" if not evidence_ref.startswith(f"{project_root}/") else evidence_ref
        target_raw = _git_bytes(head, target_path)
        if target_raw is None or _sha256(target_raw) != evidence_sha:
            raise FormalChangeGateError(f"FORMAL_EDIT_{label}_SHA_MISMATCH:{chapter}")
        try:
            target = json.loads(target_raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise FormalChangeGateError(f"FORMAL_EDIT_{label}_INVALID_JSON:{chapter}") from exc
        if target.get("result") != "PASS" or (target.get("chapter_sha256") or {}).get(chapter) != proposed_sha256:
            raise FormalChangeGateError(f"FORMAL_EDIT_{label}_CURRENT_SHA_NOT_PASS:{chapter}")
    if not isinstance(review.get("review_contract_sha256"), str) or not SHA_RE.fullmatch(review["review_contract_sha256"]):
        raise FormalChangeGateError(f"FORMAL_EDIT_ISOLATED_REVIEW_CONTRACT_MISSING:{chapter}")
    review_ref = str(review.get("ref") or "")
    review_path = f"{project_root}/{review_ref}" if not review_ref.startswith(f"{project_root}/") else review_ref
    review_raw = _git_bytes(head, review_path)
    review_payload = json.loads(review_raw.decode("utf-8-sig")) if review_raw is not None else {}
    if review_payload.get("review_contract_sha256") != review.get("review_contract_sha256"):
        raise FormalChangeGateError(f"FORMAL_EDIT_ISOLATED_REVIEW_CONTRACT_MISMATCH:{chapter}")


def _validate_edit_or_delete(base: str, head: str, project_root: str, chapter: str, path: str, *, new_path: str | None = None, project_id: str | None = None) -> None:
    before = _git_bytes(base, path)
    after_path = new_path if new_path is not None else path
    after = _git_bytes(head, after_path)
    if after is None:
        raise FormalChangeGateError(f"FORMAL_EDIT_DELETE_REQUIRES_MANUAL_MIGRATION:{chapter}")
    approval_path = f"{project_root}/章节审查/{chapter}_FORMAL_EDIT_APPROVAL.json"
    approval = _load_json(head, approval_path)
    _validate_approval_schema(approval)
    if project_id is not None and approval.get("project_id") != project_id:
        raise FormalChangeGateError(f"FORMAL_EDIT_APPROVAL_PROJECT_MISMATCH:{chapter}")
    if approval.get("chapter") != chapter or approval.get("scope") != APPROVAL_SCOPE:
        raise FormalChangeGateError(f"FORMAL_EDIT_APPROVAL_SCOPE_INVALID:{chapter}")
    if approval.get("edit_kind") != "FORMAL_PROSE_OR_TITLE_EDIT":
        raise FormalChangeGateError(f"FORMAL_EDIT_KIND_INVALID:{chapter}")
    if approval.get("prior_sha256") != _sha256(before):
        raise FormalChangeGateError(f"FORMAL_EDIT_PRIOR_SHA_MISMATCH:{chapter}")
    expected_after = _sha256(after)
    if approval.get("proposed_sha256") != expected_after:
        raise FormalChangeGateError(f"FORMAL_EDIT_PROPOSED_SHA_MISMATCH:{chapter}")
    _validate_formal_edit_revalidation(
        head, project_root, chapter, expected_after, approval, project_id=project_id,
    )


def validate_formal_changes(base: str, head: str) -> None:
    manifests: dict[str, dict] = {}
    for status, old, new in _changed_entries(base, head):
        old_match = FORMAL_RE.match(old or "")
        new_match = FORMAL_RE.match(new or "")
        if not old_match and not new_match:
            continue
        if new_match and not old_match:
            project_root, chapter = new_match.groups()
            manifest = manifests.setdefault(project_root, _load_json(head, f"{project_root}/工程元数据/AUTOMATION_MANIFEST.json"))
            _validate_added(head, project_root, chapter, new or "", project_id=manifest.get("project_id"))
        else:
            match = old_match or new_match
            assert match is not None
            project_root, old_chapter = match.groups()
            if new_match and new_match.group(1) != project_root:
                raise FormalChangeGateError(f"FORMAL_MOVE_CROSS_PROJECT:{old or new}")
            manifest = manifests.setdefault(project_root, _load_json(head, f"{project_root}/工程元数据/AUTOMATION_MANIFEST.json"))
            _validate_edit_or_delete(base, head, project_root, old_chapter, old or new or "", new_path=new, project_id=manifest.get("project_id"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("base")
    parser.add_argument("head")
    args = parser.parse_args()
    try:
        validate_formal_changes(args.base, args.head)
    except (FormalChangeGateError, subprocess.CalledProcessError) as exc:
        print(f"BLOCKED:{exc}")
        return 1
    print("PASS:FORMAL_CHANGE_GATE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
