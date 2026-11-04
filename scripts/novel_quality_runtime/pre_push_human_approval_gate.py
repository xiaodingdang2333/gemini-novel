from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.novel_quality_runtime.quality_priority_length_exception import valid_quality_priority_length_exception

ZERO_SHA = "0" * 40
FORMAL_RE = re.compile(r"^(novels/[^/]+)/正文/(CH\d{3})_[^/]+\.md$")


class GateError(RuntimeError):
    pass


def _git(repo: Path, *args: str, text: bool = True, check: bool = True):
    cp = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=text,
        check=False,
    )
    if check and cp.returncode != 0:
        err = cp.stderr.strip() if text else cp.stderr.decode(errors="replace").strip()
        raise GateError(f"GIT_FAILED:{args[0] if args else 'git'}:{err}")
    return cp.stdout.strip() if text else cp.stdout


def _changed_formal_chapters(repo: Path, old_sha: str, new_sha: str) -> dict[str, set[str]]:
    if old_sha == ZERO_SHA:
        rows = _git(repo, "-c", "core.quotePath=false", "diff-tree", "--root", "--no-commit-id", "--name-status", "-r", new_sha)
    else:
        rows = _git(repo, "-c", "core.quotePath=false", "diff", "--name-status", old_sha, new_sha)
    changed: dict[str, set[str]] = {}
    for line in rows.splitlines():
        cols = line.split("\t")
        if not cols:
            continue
        status = cols[0]
        if status.startswith("R"):
            old_path = cols[1] if len(cols) > 1 else ""
            new_path = cols[2] if len(cols) > 2 else ""
            old_match = FORMAL_RE.match(old_path)
            new_match = FORMAL_RE.match(new_path)

            if new_match:
                new_project, new_chapter = new_match.groups()
                changed.setdefault(new_project, set()).add(new_chapter)

            if old_match:
                old_project, old_chapter = old_match.groups()
                if not new_match or new_match.groups()[1] != old_chapter:
                    changed.setdefault(old_project, set()).add(old_chapter)
        elif status.startswith("C"):
            target_path = cols[2] if len(cols) > 2 else ""
            target_match = FORMAL_RE.match(target_path)
            if target_match:
                p, c = target_match.groups()
                changed.setdefault(p, set()).add(c)
        else:
            for raw in cols[1:]:
                match = FORMAL_RE.match(raw)
                if not match:
                    continue
                project, chapter = match.groups()
                changed.setdefault(project, set()).add(chapter)
    return changed


def _tree_paths(repo: Path, commit: str, prefix: str) -> list[str]:
    out = _git(repo, "-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", commit, "--", prefix)
    return [row for row in out.splitlines() if row]


def _json_at(repo: Path, commit: str, path: str) -> dict:
    raw = _git(repo, "show", f"{commit}:{path}")
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise ValueError("object required")
    return payload


def _blob_sha256(repo: Path, commit: str, path: str) -> str:
    raw = _git(repo, "show", f"{commit}:{path}", text=False)
    return hashlib.sha256(raw).hexdigest()



def _chapter_length_check(repo: Path, commit: str, project: str, chapter: str, prose_path: str) -> str | None:
    try:
        state = _json_at(repo, commit, f"{project}/工程元数据/PROJECT_STATE.json")
        workflow_version = str(state.get("workflow_migration_version") or state.get("workflow_version") or "")
        if workflow_version in ("4.2.0", "4.2.1") or workflow_version.startswith("4.2"):
            return None
    except Exception:
        pass
    contract_path = f"{project}/章节合同/{chapter}_CONTRACT.json"
    try:
        contract = _json_at(repo, commit, contract_path)
    except Exception:
        return f"CHAPTER_LENGTH_CONTRACT_MISSING:{project}:{chapter}"
    planned = contract.get("planned_target_length")
    if not isinstance(planned, dict):
        return f"CHAPTER_LENGTH_CONTRACT_INVALID:{project}:{chapter}"
    try:
        minimum = int(planned["min"])
        maximum = int(planned["max"])
    except (KeyError, TypeError, ValueError):
        return f"CHAPTER_LENGTH_CONTRACT_INVALID:{project}:{chapter}"
    raw = _git(repo, "show", f"{commit}:{prose_path}", text=False)
    text = raw.decode("utf-8-sig")
    lines = text.splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        lines = lines[1:]
    measured = len(re.sub(r"\s+", "", "".join(lines)))
    if measured < minimum or measured > maximum:
        bundle_path = f"{project}/evidence/{chapter}/CHAPTER_EVIDENCE_BUNDLE.json"
        try:
            bundle = _json_at(repo, commit, bundle_path)
        except Exception:
            bundle = {}
        prose_sha = hashlib.sha256(raw).hexdigest()
        if valid_quality_priority_length_exception(bundle, prose_sha):
            return None
        return f"CHAPTER_LENGTH_OUT_OF_RANGE:{project}:{chapter}:measured={measured}:min={minimum}:max={maximum}"
    return None

def _current_formal_path(repo: Path, commit: str, project: str, chapter: str) -> str:
    paths = [
        p for p in _tree_paths(repo, commit, f"{project}/正文")
        if p.startswith(f"{project}/正文/{chapter}_") and p.endswith(".md")
    ]
    if len(paths) != 1:
        raise GateError(f"HUMAN_APPROVAL_FORMAL_CHAPTER_INVALID:{project}:{chapter}:{len(paths)}")
    return paths[0]


def _review_package_covers_chapter(
    payload: dict, *, chapter: str, actual_char_count: int, batch_receipt: bool,
) -> bool:
    briefing = payload.get("briefing")
    if not isinstance(briefing, dict):
        return False
    rows = briefing.get("current_five_chapters")
    if not isinstance(rows, list):
        return False
    matched = [row for row in rows if isinstance(row, dict) and row.get("chapter") == chapter]
    if len(matched) != 1:
        return False
    row = matched[0]
    if not isinstance(row.get("summary"), str) or len(row["summary"].strip()) < 10:
        return False
    if row.get("actual_char_count") != actual_char_count:
        return False
    if batch_receipt:
        confirmation = payload.get("user_confirmation")
        return isinstance(confirmation, dict) and confirmation.get("review_package_displayed_before_confirmation") is True
    return payload.get("review_package_displayed_before_confirmation") is True


def _receipt_covers(
    repo: Path, commit: str, project: str, chapter: str, actual_sha: str, prose_path: str,
) -> bool:
    paths = _tree_paths(repo, commit, f"{project}/audits")
    candidates = [
        p for p in paths
        if Path(p).name.startswith("HUMAN_BATCH_APPROVAL_")
        or Path(p).name.startswith("HUMAN_REBASELINE_APPROVAL_")
    ]
    for path in candidates:
        try:
            payload = _json_at(repo, commit, path)
        except Exception:
            continue
        if payload.get("result") != "APPROVED":
            continue
        sha_map = payload.get("chapter_sha256")
        if not isinstance(sha_map, dict) or sha_map.get(chapter) != actual_sha:
            continue
        raw = _git(repo, "show", f"{commit}:{prose_path}", text=False)
        text = raw.decode("utf-8-sig")
        lines = text.splitlines()
        if lines and lines[0].lstrip().startswith("#"):
            lines = lines[1:]
        actual_char_count = len(re.sub(r"\s+", "", "".join(lines)))
        if Path(path).name.startswith("HUMAN_BATCH_APPROVAL_"):
            confirmation = payload.get("user_confirmation")
            legacy_ok = (
                isinstance(confirmation, dict)
                and confirmation.get("result") == "APPROVED"
                and confirmation.get("explicit") is True
                and confirmation.get("briefing_displayed_before_confirmation") is True
                and confirmation.get("full_text_displayed_before_confirmation") is True
            )
            new_ok = (
                isinstance(confirmation, dict)
                and confirmation.get("result") == "APPROVED"
                and confirmation.get("explicit") is True
                and _review_package_covers_chapter(
                    payload, chapter=chapter, actual_char_count=actual_char_count, batch_receipt=True,
                )
            )
            if not (legacy_ok or new_ok):
                continue
        else:
            legacy_ok = (
                payload.get("explicit") is True
                and payload.get("briefing_displayed_before_confirmation") is True
                and payload.get("full_text_displayed_before_confirmation") is True
            )
            new_ok = (
                payload.get("explicit") is True
                and _review_package_covers_chapter(
                    payload, chapter=chapter, actual_char_count=actual_char_count, batch_receipt=False,
                )
            )
            if not (legacy_ok or new_ok):
                continue
        return True
    return False


def _formal_edit_approval_covers(
    repo: Path, commit: str, project: str, chapter: str, actual_sha: str,
) -> bool:
    approval_path = f"{project}/章节审查/{chapter}_FORMAL_EDIT_APPROVAL.json"
    revalidation_path = f"{project}/章节审查/{chapter}_FORMAL_EDIT_REVALIDATION.json"
    unlock_path = f"{project}/audits/HUMAN_FORMAL_EDIT_UNLOCK_{chapter}.json"
    try:
        approval = _json_at(repo, commit, approval_path)
        revalidation = _json_at(repo, commit, revalidation_path)
        unlock = _json_at(repo, commit, unlock_path)
    except Exception:
        return False
    if not (
        approval.get("scope") == "PUBLISHED_FORMAL_EDIT"
        and approval.get("chapter") == chapter
        and approval.get("edit_kind") == "FORMAL_PROSE_OR_TITLE_EDIT"
        and approval.get("proposed_sha256") == actual_sha
    ):
        return False
    prior_sha = approval.get("prior_sha256")
    if not (
        isinstance(prior_sha, str)
        and unlock.get("result") == "APPROVED"
        and unlock.get("explicit_user_authorization") is True
        and unlock.get("chapter") == chapter
        and unlock.get("prior_sha256") == prior_sha
    ):
        return False
    if not (
        revalidation.get("result") == "PASS"
        and revalidation.get("chapter") == chapter
        and revalidation.get("prior_sha256") == prior_sha
        and revalidation.get("proposed_sha256") == actual_sha
    ):
        return False
    evidence_ref = approval.get("evidence_ref")
    evidence_sha = approval.get("evidence_sha256")
    if evidence_ref != f"章节审查/{chapter}_FORMAL_EDIT_REVALIDATION.json":
        return False
    try:
        raw = _git(repo, "show", f"{commit}:{project}/{evidence_ref}", text=False)
    except Exception:
        return False
    return isinstance(evidence_sha, str) and hashlib.sha256(raw).hexdigest() == evidence_sha


def _rechapter_deletion_authorized(repo: Path, commit: str, project: str, chapter: str) -> bool:
    for path in _tree_paths(repo, commit, f"{project}/audits"):
        if not Path(path).name.startswith("RECHAPTER_PROMOTION_"):
            continue
        try:
            payload = _json_at(repo, commit, path)
        except Exception:
            continue
        if (
            payload.get("result") == "APPROVED_FOR_GIT_PROMOTION"
            and payload.get("explicit_user_authorization") is True
            and chapter in (payload.get("superseded_deleted_formal_chapters") or [])
        ):
            return True
    return False


def validate_update(repo: Path, old_sha: str, new_sha: str) -> list[str]:
    changed = _changed_formal_chapters(repo, old_sha, new_sha)
    reasons: list[str] = []
    for project, chapters in sorted(changed.items()):
        for chapter in sorted(chapters):
            try:
                path = _current_formal_path(repo, new_sha, project, chapter)
            except GateError as exc:
                if _rechapter_deletion_authorized(repo, new_sha, project, chapter):
                    continue
                reasons.append(str(exc))
                continue
            actual_sha = _blob_sha256(repo, new_sha, path)
            length_reason = _chapter_length_check(repo, new_sha, project, chapter, path)
            if length_reason:
                reasons.append(length_reason)
                continue
            if not (
                _receipt_covers(repo, new_sha, project, chapter, actual_sha, path)
                or _formal_edit_approval_covers(repo, new_sha, project, chapter, actual_sha)
            ):
                reasons.append(f"HUMAN_APPROVAL_REQUIRED_BEFORE_GIT_PUSH:{project}:{chapter}")
    return reasons


def validate_stdin(repo: Path, lines: list[str]) -> list[str]:
    reasons: list[str] = []
    for line in lines:
        cols = line.strip().split()
        if len(cols) != 4:
            continue
        _local_ref, local_sha, remote_ref, remote_sha = cols
        if remote_ref != "refs/heads/main" or local_sha == ZERO_SHA:
            continue
        reasons.extend(validate_update(repo, remote_sha, local_sha))
    return list(dict.fromkeys(reasons))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=".")
    parser.add_argument("--old-sha")
    parser.add_argument("--new-sha")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    if args.old_sha and args.new_sha:
        reasons = validate_update(repo, args.old_sha, args.new_sha)
    else:
        reasons = validate_stdin(repo, sys.stdin.read().splitlines())
    if reasons:
        print("Pre-push human approval gate blocked:", file=sys.stderr)
        for reason in reasons:
            print(f"- {reason}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
