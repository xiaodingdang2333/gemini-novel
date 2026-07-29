from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

FORMAL_RE = re.compile(r"^(novels/.+?)/正文/(CH[0-9]{3})_.+\.md$")
APPROVAL_SCOPE = "PUBLISHED_FORMAL_EDIT"


class FormalChangeGateError(RuntimeError):
    pass


def _git_bytes(ref: str, path: str) -> bytes | None:
    completed = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, check=False)
    return completed.stdout if completed.returncode == 0 else None


def _sha256(data: bytes | None) -> str | None:
    return hashlib.sha256(data).hexdigest() if data is not None else None


def _changed_files(base: str, head: str) -> list[tuple[str, str]]:
    completed = subprocess.run(
        ["git", "diff", "--name-status", "--find-renames", f"{base}...{head}"],
        capture_output=True, text=True, check=True,
    )
    rows: list[tuple[str, str]] = []
    for line in completed.stdout.splitlines():
        parts = line.split("\t")
        status = parts[0][0]
        path = parts[-1]
        if FORMAL_RE.match(path):
            rows.append((status, path))
    return rows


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


def _validate_added(head: str, project_root: str, chapter: str, path: str) -> None:
    formal = _git_bytes(head, path)
    evidence_path = f"{project_root}/evidence/{chapter}/CHAPTER_EVIDENCE_BUNDLE.json"
    evidence = _load_json(head, evidence_path)
    expected = _sha256(formal)
    if evidence.get("chapter") != chapter:
        raise FormalChangeGateError(f"EVIDENCE_CHAPTER_MISMATCH:{chapter}")
    if evidence.get("formal_ref") != path:
        raise FormalChangeGateError(f"EVIDENCE_FORMAL_REF_MISMATCH:{chapter}")
    if evidence.get("formal_utf8_sha256") != expected:
        raise FormalChangeGateError(f"EVIDENCE_FORMAL_SHA_MISMATCH:{chapter}")
    if (evidence.get("final_decision") or {}).get("result") != "PASS":
        raise FormalChangeGateError(f"EVIDENCE_FINAL_DECISION_NOT_PASS:{chapter}")


def _validate_edit_or_delete(base: str, head: str, project_root: str, chapter: str, path: str) -> None:
    before = _git_bytes(base, path)
    after = _git_bytes(head, path)
    approval_path = f"{project_root}/章节审查/{chapter}_FORMAL_EDIT_APPROVAL.json"
    approval = _load_json(head, approval_path)
    required = {"schema_version", "chapter", "scope", "approved_by", "approved_at", "evidence_ref", "prior_sha256", "proposed_sha256"}
    if set(approval) != required or approval.get("schema_version") != "1.0":
        raise FormalChangeGateError(f"FORMAL_EDIT_APPROVAL_SCHEMA_INVALID:{chapter}")
    if approval.get("chapter") != chapter or approval.get("scope") != APPROVAL_SCOPE:
        raise FormalChangeGateError(f"FORMAL_EDIT_APPROVAL_SCOPE_INVALID:{chapter}")
    if not all(isinstance(approval.get(k), str) and approval[k].strip() for k in ("approved_by", "approved_at", "evidence_ref")):
        raise FormalChangeGateError(f"FORMAL_EDIT_APPROVAL_EVIDENCE_MISSING:{chapter}")
    if approval.get("prior_sha256") != _sha256(before):
        raise FormalChangeGateError(f"FORMAL_EDIT_PRIOR_SHA_MISMATCH:{chapter}")
    expected_after = _sha256(after) if after is not None else "DELETED"
    if approval.get("proposed_sha256") != expected_after:
        raise FormalChangeGateError(f"FORMAL_EDIT_PROPOSED_SHA_MISMATCH:{chapter}")


def validate_formal_changes(base: str, head: str) -> None:
    for status, path in _changed_files(base, head):
        match = FORMAL_RE.match(path)
        assert match is not None
        project_root, chapter = match.groups()
        if status == "A":
            _validate_added(head, project_root, chapter, path)
        else:
            _validate_edit_or_delete(base, head, project_root, chapter, path)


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
