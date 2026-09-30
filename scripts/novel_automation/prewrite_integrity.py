from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from scripts.novel_quality_runtime.workflow_common import canonical_sha256
from scripts.novel_automation.historical_contract_hash import accepts_historical_contract_hash
from scripts.novel_automation.quality_policy_rebaseline import validate_quality_policy_rebaseline
from scripts.novel_automation.workflow_400_cycle import (
    BATCH_WORKING_MEMORY_REF,
    LONG_TERM_MEMORY_REF,
    batch_working_memory_prefix_sha256,
)


_CURRENT_CONTRACT_MARKERS = {
    "contract_state",
    "contract_content_sha256",
    "chapter_id",
    "planned_chapter_id",
}


def _read_json_object(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(payload, dict):
        raise ValueError(f"PREWRITE_JSON_OBJECT_REQUIRED:{path}")
    return payload


def is_current_immutable_contract(contract: dict[str, Any]) -> bool:
    """Distinguish current immutable chapter contracts from legacy/task fixtures.

    Historical and generic task artifacts may be valid JSON objects without the
    immutable-contract fields. They remain governed by their compatibility path.
    Once any current-contract marker is present, validation is fail-closed.
    """
    return bool(_CURRENT_CONTRACT_MARKERS.intersection(contract))


def canonical_contract_sha256(contract: dict[str, Any]) -> str:
    payload = dict(contract)
    payload.pop("contract_content_sha256", None)
    return canonical_sha256(payload)


def stamp_contract_hash(contract: dict[str, Any]) -> dict[str, Any]:
    """Return a copy with the canonical derived content hash filled in.

    This function intentionally does not authorize writing. It only derives the
    immutable contract digest from the exact substantive contract payload.
    """
    stamped = dict(contract)
    stamped["contract_content_sha256"] = canonical_contract_sha256(stamped)
    return stamped


def bind_authorization_to_contract(
    authorization: dict[str, Any], contract: dict[str, Any]
) -> dict[str, Any]:
    """Return a copy whose contract binding is derived from the same canonical function."""
    bound = dict(authorization)
    bound["authorized_contract_sha256"] = canonical_contract_sha256(contract)
    return bound


def _chapter_sha_map(directory: Path, numbers: range) -> dict[str, str]:
    result: dict[str, str] = {}
    for number in numbers:
        chapter = f"CH{number:03d}"
        matches = sorted(directory.glob(f"{chapter}_*.md"))
        if len(matches) != 1:
            raise ValueError(f"PREWRITE_PROSE_INPUT_INVALID:{chapter}:{len(matches)}")
        result[chapter] = hashlib.sha256(matches[0].read_bytes()).hexdigest()
    return result


def prewrite_prose_input_hashes(
    *,
    project_root: Path,
    formal_directory: str,
    draft_directory: str,
    formal_until: int,
    chapter_number: int,
    recent_formal_window: int = 10,
) -> tuple[str, str]:
    if formal_until < 0 or chapter_number <= formal_until:
        raise ValueError("PREWRITE_PROSE_INPUT_RANGE_INVALID")
    if recent_formal_window < 1:
        raise ValueError("PREWRITE_RECENT_FORMAL_WINDOW_INVALID")
    formal_start = max(1, formal_until - recent_formal_window + 1)
    formal_map = (
        _chapter_sha_map(project_root / formal_directory, range(formal_start, formal_until + 1))
        if formal_until >= 1
        else {}
    )
    candidate_map = (
        _chapter_sha_map(project_root / draft_directory, range(formal_until + 1, chapter_number))
        if chapter_number > formal_until + 1
        else {}
    )
    return canonical_sha256(formal_map), canonical_sha256(candidate_map)



def _title_only_aggregate_binding_compatibility(
    *,
    project_root: Path,
    recorded_sha256: str,
    directory: str,
    numbers: range,
    allowed_scope: str,
) -> bool:
    """Reconstruct an immutable aggregate hash across a proven title-only refresh."""
    if not re.fullmatch(r"[0-9a-f]{64}", recorded_sha256):
        return False
    try:
        current = _chapter_sha_map(project_root / directory, numbers)
    except (OSError, ValueError):
        return False
    if canonical_sha256(current) == recorded_sha256:
        return True

    audits = project_root / "audits"
    if not audits.is_dir():
        return False
    for path in sorted(audits.glob("CHAPTER_TITLE_ONLY_REVISION_*.json"), reverse=True):
        try:
            payload = _read_json_object(path)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
            continue
        rows = payload.get("chapters")
        if not isinstance(rows, list):
            continue
        by_chapter = {
            str(row.get("chapter")): row
            for row in rows
            if isinstance(row, dict) and re.fullmatch(r"CH\d{3}", str(row.get("chapter") or ""))
        }
        reconstructed = dict(current)
        valid = True
        changed = False
        for number in numbers:
            chapter = f"CH{number:03d}"
            row = by_chapter.get(chapter)
            if row is None:
                continue
            if row.get("scope") != allowed_scope or row.get("body_unchanged") is not True:
                valid = False
                break
            old_sha = str(row.get("old_full_sha256") or "")
            new_sha = str(row.get("new_full_sha256") or "")
            body_before = str(row.get("body_sha256_before") or "")
            body_after = str(row.get("body_sha256_after") or "")
            if not all(re.fullmatch(r"[0-9a-f]{64}", value) for value in (old_sha, new_sha, body_before, body_after)):
                valid = False
                break
            if body_before != body_after or current.get(chapter) != new_sha:
                valid = False
                break
            matches = sorted((project_root / directory).glob(f"{chapter}_*.md"))
            if len(matches) != 1:
                valid = False
                break
            raw = matches[0].read_bytes()
            newline = raw.find(b"\n")
            body_bytes = raw[newline + 1:] if newline >= 0 else b""
            if hashlib.sha256(body_bytes).hexdigest() != body_after:
                valid = False
                break
            reconstructed[chapter] = old_sha
            changed = changed or old_sha != new_sha
        if valid and changed and canonical_sha256(reconstructed) == recorded_sha256:
            return True
    return False


def _title_only_recent_formal_binding_compatibility(
    *,
    project_root: Path,
    authorization: dict[str, Any],
    formal_directory: str,
    formal_until: int,
    recent_formal_window: int = 10,
) -> bool:
    if formal_until < 1 or recent_formal_window < 1:
        return False
    start = max(1, formal_until - recent_formal_window + 1)
    return _title_only_aggregate_binding_compatibility(
        project_root=project_root,
        recorded_sha256=str(authorization.get("recent_formal_prose_sha256") or ""),
        directory=formal_directory,
        numbers=range(start, formal_until + 1),
        allowed_scope="FORMAL_AND_DRAFT_TITLE_ONLY",
    )


def _title_only_prior_candidate_binding_compatibility(
    *,
    project_root: Path,
    authorization: dict[str, Any],
    draft_directory: str,
    formal_until: int,
    chapter_number: int,
) -> bool:
    if chapter_number <= formal_until + 1:
        return False
    return _title_only_aggregate_binding_compatibility(
        project_root=project_root,
        recorded_sha256=str(authorization.get("prior_candidate_prose_sha256") or ""),
        directory=draft_directory,
        numbers=range(formal_until + 1, chapter_number),
        allowed_scope="DRAFT_TITLE_ONLY",
    )

def _historical_targeted_changed_chapters(project_root: Path, review_path: Path) -> set[int]:
    """Recover server-approved targeted revision ancestry from immutable git history."""
    try:
        repo = subprocess.check_output(
            ["git", "-C", str(project_root), "rev-parse", "--show-toplevel"], text=True, stderr=subprocess.DEVNULL
        ).strip()
        rel = review_path.resolve().relative_to(Path(repo).resolve()).as_posix()
        commits = subprocess.check_output(
            ["git", "-C", repo, "log", "--format=%H", "--", rel], text=True, stderr=subprocess.DEVNULL
        ).splitlines()
    except (OSError, subprocess.CalledProcessError, ValueError):
        return set()
    changed: set[int] = set()
    for commit in commits[:32]:
        try:
            raw = subprocess.check_output(
                ["git", "-C", repo, "show", f"{commit}:{rel}"], text=True, stderr=subprocess.DEVNULL
            )
            payload = json.loads(raw)
        except (OSError, subprocess.CalledProcessError, json.JSONDecodeError):
            continue
        if not isinstance(payload, dict) or payload.get("reviewer_type") != ("SERVER_AGY_CONTEXT_ISOLATED" if review_path.name.startswith("ISOLATED_AGY_") else "SERVER_CODEX_CONTEXT_ISOLATED") or payload.get("context_isolation") is not True:
            continue
        if payload.get("result") != "TARGETED_REVISION_REQUIRED":
            continue
        for finding in payload.get("findings") or []:
            if not isinstance(finding, dict):
                continue
            for key in ("chapter", "location", "evidence", "reason", "minimal_revision", "preserve"):
                value = finding.get(key)
                if isinstance(value, str):
                    changed.update(int(ch[2:]) for ch in re.findall(r"CH\d{3}", value))
    return changed


def _targeted_revision_dynamic_binding_compatibility(
    *, project_root: Path, chapter: str, draft_directory: str
) -> bool:
    """Allow downstream dynamic prewrite bindings to go stale after a server-required scoped revision.

    The original immutable contract and write authorization remain untouched and must still validate.
    Compatibility applies only when a SERVER_CODEX_CONTEXT_ISOLATED receipt for the current ten-chapter
    range explicitly identifies revision findings (including a BLOCKED verdict), every changed chapter is
    within the review's declared revision scope, and the current chapter is downstream of such a change.
    """
    try:
        number = int(chapter[2:])
    except (TypeError, ValueError):
        return False
    audits = project_root / "audits"
    if not audits.is_dir():
        return False
    # Legacy project receipts keep their original executor identity. Fresh agy
    # projects must never accept an old Codex receipt as current authority.
    state_path = project_root / "工程元数据/PROJECT_STATE.json"
    target_agy = False
    if state_path.is_file():
        try:
            target_agy = _read_json_object(state_path).get("execution_owner") == "antigravity"
        except (OSError, ValueError):
            return False
    review_paths = list(audits.glob("ISOLATED_AGY_REVIEW_CH*_CH*.json"))
    if not target_agy:
        review_paths.extend(audits.glob("ISOLATED_CODEX_REVIEW_CH*_CH*.json"))
    for path in sorted(review_paths, reverse=True):
        try:
            payload = _read_json_object(path)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
            continue
        if (
            payload.get("reviewer_type") != ("SERVER_AGY_CONTEXT_ISOLATED" if path.name.startswith("ISOLATED_AGY_") else "SERVER_CODEX_CONTEXT_ISOLATED")
            or payload.get("context_isolation") is not True
            or payload.get("result") not in {"TARGETED_REVISION_REQUIRED", "BLOCKED", "PASS"}
        ):
            continue
        chapter_sha = payload.get("chapter_sha256")
        findings = payload.get("findings")
        if not isinstance(chapter_sha, dict) or not isinstance(findings, list):
            continue
        if chapter not in chapter_sha:
            continue
        allowed: set[str] = set()
        for finding in findings:
            if not isinstance(finding, dict):
                continue
            for key in ("chapter", "location", "evidence", "reason", "minimal_revision", "preserve"):
                value = finding.get(key)
                if isinstance(value, str):
                    allowed.update(re.findall(r"CH\d{3}", value))
        changed: list[int] = sorted(_historical_targeted_changed_chapters(project_root, path))
        valid_scope = True
        prior_changed = payload.get("changed_chapters")
        if not isinstance(prior_changed, list):
            conv = project_root / "audits" / path.name.replace("ISOLATED_AGY_REVIEW_", "ISOLATED_REVIEW_CONVERGENCE_").replace("ISOLATED_CODEX_REVIEW_", "ISOLATED_REVIEW_CONVERGENCE_")
            if conv.is_file():
                try:
                    conv_payload = _read_json_object(conv)
                    prior_changed = conv_payload.get("changed_chapters")
                except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
                    prior_changed = None
        if isinstance(prior_changed, list):
            for item in prior_changed:
                if isinstance(item, str) and re.fullmatch(r"CH\d{3}", item):
                    changed.append(int(item[2:]))
        for ch, old_sha in chapter_sha.items():
            if not isinstance(ch, str) or not re.fullmatch(r"CH\d{3}", ch):
                valid_scope = False
                break
            matches = sorted((project_root / draft_directory).glob(f"{ch}_*.md"))
            if len(matches) != 1:
                valid_scope = False
                break
            current_sha = hashlib.sha256(matches[0].read_bytes()).hexdigest()
            if current_sha != old_sha:
                if ch not in allowed and int(ch[2:]) not in changed:
                    valid_scope = False
                    break
                changed.append(int(ch[2:]))
        if valid_scope and changed and min(changed) < number:
            return True
    return False

def validate_prewrite_integrity(
    *,
    project_root: Path,
    chapter: str,
    contract_path: Path,
    authorization_path: Path,
    project_state: dict[str, Any] | None = None,
    four_zero_project: bool = False,
    formal_directory: str = "正文",
    draft_directory: str = "草稿",
) -> list[str]:
    """Validate current immutable contract and authorization integrity before quality review.

    Current 3.1.x immutable contracts are checked with the same canonical digest
    semantics later required by the formal chapter pipeline. Legacy/generic task
    artifacts that do not claim this contract model stay on their compatibility
    path rather than being retroactively rebound.
    """
    reasons: list[str] = []
    if four_zero_project:
        reasons.extend(validate_quality_policy_rebaseline(
            project_root=project_root,
            project_state=project_state or {},
            formal_directory=formal_directory,
        ))
    if not contract_path.is_file() or not authorization_path.is_file():
        return reasons
    try:
        contract = _read_json_object(contract_path)
        authorization = _read_json_object(authorization_path)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        return ["PREWRITE_INTEGRITY_JSON_INVALID"]

    if not is_current_immutable_contract(contract):
        return reasons

    actual_contract_sha = canonical_contract_sha256(contract)
    historical_compat = accepts_historical_contract_hash(
        project_root=project_root, chapter=chapter, contract=contract, authorization=authorization
    )
    if contract.get("contract_content_sha256") != actual_contract_sha and not historical_compat:
        reasons.append("IMMUTABLE_CONTRACT_HASH_MISMATCH")
    if contract.get("contract_state") != "IMMUTABLE":
        reasons.append("CONTRACT_NOT_IMMUTABLE")

    expected_ref = contract_path.relative_to(project_root).as_posix()
    if authorization.get("immutable_contract_ref") != expected_ref:
        reasons.append("AUTHORIZATION_CONTRACT_REF_MISMATCH")
    if authorization.get("authorized_contract_sha256") != actual_contract_sha and not historical_compat:
        reasons.append("AUTHORIZATION_CONTRACT_MISMATCH")
    if authorization.get("chapter") != chapter:
        reasons.append("AUTHORIZATION_CHAPTER_MISMATCH")
    if authorization.get("write_authorized") is not True or authorization.get("result") != "AUTHORIZED":
        reasons.append("AUTHORIZATION_RESULT_INVALID")

    state_ref = str(authorization.get("authorized_state_ref") or "")
    state_path = (project_root / state_ref).resolve() if state_ref else project_root / "__missing__"
    safe = bool(state_ref) and not Path(state_ref).is_absolute() and ".." not in Path(state_ref).parts
    safe = safe and project_root.resolve() in state_path.parents
    if not safe or not state_path.is_file():
        reasons.append("AUTHORIZATION_STATE_SNAPSHOT_MISMATCH")
    else:
        state_sha = hashlib.sha256(state_path.read_bytes()).hexdigest()
        if authorization.get("authorized_state_fingerprint") != state_sha:
            reasons.append("AUTHORIZATION_STATE_SNAPSHOT_MISMATCH")

    if four_zero_project:
        state = project_state or {}
        targeted_revision_dynamic_compat = _targeted_revision_dynamic_binding_compatibility(
            project_root=project_root, chapter=chapter, draft_directory=draft_directory
        )
        long_path = project_root / LONG_TERM_MEMORY_REF
        working_path = project_root / BATCH_WORKING_MEMORY_REF
        if not long_path.is_file():
            reasons.append("AUTHORIZATION_LONG_TERM_MEMORY_MISSING")
        else:
            if authorization.get("long_term_memory_ref") != LONG_TERM_MEMORY_REF:
                reasons.append("AUTHORIZATION_LONG_TERM_MEMORY_REF_MISMATCH")
            if authorization.get("long_term_memory_sha256") != hashlib.sha256(long_path.read_bytes()).hexdigest():
                reasons.append("AUTHORIZATION_LONG_TERM_MEMORY_SHA_MISMATCH")
        if not working_path.is_file():
            reasons.append("AUTHORIZATION_BATCH_WORKING_MEMORY_MISSING")
        else:
            if authorization.get("batch_working_memory_ref") != BATCH_WORKING_MEMORY_REF:
                reasons.append("AUTHORIZATION_BATCH_WORKING_MEMORY_REF_MISMATCH")
            try:
                working = _read_json_object(working_path)
                base = int(state.get("formal_until", 0) or 0)
                number = int(chapter[2:])
                prior_count = number - base - 1
                expected_prefix = batch_working_memory_prefix_sha256(working, prior_count=prior_count)
                expected_through = f"CH{number - 1:03d}"
                if (
                    authorization.get("batch_working_memory_prefix_sha256") != expected_prefix
                    and not targeted_revision_dynamic_compat
                ):
                    reasons.append("AUTHORIZATION_BATCH_WORKING_MEMORY_PREFIX_MISMATCH")
                if authorization.get("batch_working_memory_read_through") != expected_through:
                    reasons.append("AUTHORIZATION_BATCH_WORKING_MEMORY_THROUGH_MISMATCH")
                if authorization.get("memory_inputs_read_before_write") is not True:
                    reasons.append("AUTHORIZATION_MEMORY_READ_ATTESTATION_MISSING")
            except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
                reasons.append("AUTHORIZATION_BATCH_WORKING_MEMORY_PREFIX_INVALID")

        try:
            number = int(chapter[2:])
            expected_formal_sha, expected_candidate_sha = prewrite_prose_input_hashes(
                project_root=project_root,
                formal_directory=formal_directory,
                draft_directory=draft_directory,
                formal_until=int(state.get("formal_until", 0) or 0),
                chapter_number=number,
            )
            if (
                authorization.get("recent_formal_prose_sha256") != expected_formal_sha
                and not _title_only_recent_formal_binding_compatibility(
                    project_root=project_root,
                    authorization=authorization,
                    formal_directory=formal_directory,
                    formal_until=int(state.get("formal_until", 0) or 0),
                )
            ):
                reasons.append("AUTHORIZATION_RECENT_FORMAL_PROSE_SHA_MISMATCH")
            if (
                authorization.get("prior_candidate_prose_sha256") != expected_candidate_sha
                and not targeted_revision_dynamic_compat
                and not _title_only_prior_candidate_binding_compatibility(
                    project_root=project_root,
                    authorization=authorization,
                    draft_directory=draft_directory,
                    formal_until=int(state.get("formal_until", 0) or 0),
                    chapter_number=number,
                )
            ):
                reasons.append("AUTHORIZATION_PRIOR_CANDIDATE_PROSE_SHA_MISMATCH")
        except (OSError, ValueError):
            reasons.append("AUTHORIZATION_PROSE_INPUT_BINDING_INVALID")

    return list(dict.fromkeys(reasons))
