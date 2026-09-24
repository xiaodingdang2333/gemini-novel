from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .promotion import apply_successful_promotion
from .promotion_finalize import _state_after_chapter, finalize_promoted_project
from .workflow_400_cycle import BATCH_WORKING_MEMORY_REF, LONG_TERM_MEMORY_REF, is_four_zero


class PromotionPreflightError(RuntimeError):
    pass


def _project_tree_fingerprint(project_root: Path) -> str:
    rows: list[dict[str, str]] = []
    for path in sorted(project_root.rglob("*")):
        rel = path.relative_to(project_root).as_posix()
        if path.is_symlink():
            rows.append({"path": rel, "kind": "symlink", "value": str(path.readlink())})
        elif path.is_file():
            rows.append({
                "path": rel,
                "kind": "file",
                "value": hashlib.sha256(path.read_bytes()).hexdigest(),
            })
        elif path.is_dir():
            rows.append({"path": rel, "kind": "dir", "value": ""})
    payload = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _structured_json_objects(text: str) -> list[dict[str, Any]]:
    """Extract top-level JSON objects from mixed validator stdout/stderr."""
    decoder = json.JSONDecoder()
    objects: list[dict[str, Any]] = []
    index = 0
    while index < len(text):
        start = text.find("{", index)
        if start < 0:
            break
        try:
            value, consumed = decoder.raw_decode(text[start:])
        except json.JSONDecodeError:
            index = start + 1
            continue
        if isinstance(value, dict):
            objects.append(value)
        index = start + consumed
    return objects


def _exact_post_validation_diagnostic(repo_root: Path, project_root: Path) -> str | None:
    """Re-run the canonical validator on the simulated promoted tree and capture its root blocker."""
    command = [
        sys.executable,
        str(repo_root / "scripts/novel_quality_runtime/validate_workflow.py"),
        str(repo_root),
        "--project-path",
        project_root.relative_to(repo_root).as_posix(),
    ]
    completed = subprocess.run(
        command,
        cwd=repo_root,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    mixed = "\n".join(part for part in (completed.stdout, completed.stderr) if part)
    blocked = [
        item for item in _structured_json_objects(mixed)
        if item.get("result") == "BLOCKED" and isinstance(item.get("code"), str)
    ]
    if not blocked:
        return None
    root = blocked[0]
    code = str(root["code"])
    detail = root.get("detail")
    if detail is None:
        return code
    if isinstance(detail, str):
        compact = detail
    else:
        compact = json.dumps(detail, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return f"{code}:{compact}"


@contextmanager
def restore_project_always(project_root: Path) -> Iterator[None]:
    """Run arbitrary mutations and restore the exact project tree even on success."""
    backup_parent = Path(tempfile.mkdtemp(prefix="novel-promotion-preflight-backup-"))
    backup = backup_parent / project_root.name
    shutil.copytree(project_root, backup, symlinks=True)
    try:
        yield
    finally:
        try:
            if project_root.exists():
                shutil.rmtree(project_root)
            shutil.copytree(backup, project_root, symlinks=True)
        finally:
            shutil.rmtree(backup_parent, ignore_errors=True)


def preflight_promotion_closure_inputs(
    *,
    repo_root: Path,
    project_root: Path,
    manifest: dict[str, Any],
    project_state_path: Path,
    status_payload: dict[str, Any],
) -> dict[str, Any]:
    """Fail closed on deterministic 4.0 promotion inputs before any server model call.

    This does not fabricate semantic evidence and does not mutate the project. It
    exercises the same volume/stage transition resolver used by finalization and
    verifies every pre-existing file that final promotion can require.
    """
    try:
        state = json.loads(project_state_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PromotionPreflightError(f"PROMOTION_CLOSURE_PROJECT_STATE_INVALID:{exc}") from exc
    if not isinstance(state, dict):
        raise PromotionPreflightError("PROMOTION_CLOSURE_PROJECT_STATE_NOT_OBJECT")
    if not is_four_zero(manifest, state):
        return {"result": "NOT_APPLICABLE", "workflow": "LEGACY"}

    try:
        version = json.loads((repo_root / "VERSION.json").read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PromotionPreflightError(f"PROMOTION_CLOSURE_RUNTIME_VERSION_INVALID:{exc}") from exc
    if version.get("canonical_workflow_version") not in {"4.0.0", "4.1.0", "4.2.0"}:
        raise PromotionPreflightError("PROMOTION_CLOSURE_FOUR_X_RUNTIME_NOT_CANONICAL")

    rows = list(status_payload.get("validation_results") or status_payload.get("chapter_results") or [])
    if not rows:
        raise PromotionPreflightError("PROMOTION_CLOSURE_ROWS_MISSING")
    before = int(status_payload.get("formal_until_before", state.get("formal_until", 0)) or 0)
    if int(state.get("formal_until", 0) or 0) != before:
        raise PromotionPreflightError("PROMOTION_CLOSURE_STATE_BOUNDARY_CHANGED")
    numbers = [int(str(row.get("chapter") or "")[2:]) for row in rows]
    if numbers != list(range(before + 1, before + 1 + len(rows))):
        raise PromotionPreflightError("PROMOTION_CLOSURE_CANDIDATE_RANGE_NOT_CONTIGUOUS")
    after = before + len(rows)
    declared_after = status_payload.get("formal_until_after")
    if declared_after is not None and int(declared_after) != after:
        raise PromotionPreflightError("PROMOTION_CLOSURE_DECLARED_RANGE_MISMATCH")

    for ref, code in (
        (LONG_TERM_MEMORY_REF, "PROMOTION_CLOSURE_LONG_TERM_MEMORY_MISSING"),
        (BATCH_WORKING_MEMORY_REF, "PROMOTION_CLOSURE_BATCH_WORKING_MEMORY_MISSING"),
    ):
        path = project_root / ref
        if not path.is_file():
            raise PromotionPreflightError(code)
        try:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise PromotionPreflightError(f"{code}:INVALID_JSON:{exc}") from exc
        if not isinstance(payload, dict):
            raise PromotionPreflightError(f"{code}:NOT_OBJECT")

    formal_root = project_root / str(manifest["formal_directory"])
    for number in range(1, before + 1):
        chapter = f"CH{number:03d}"
        matches = sorted(formal_root.glob(f"{chapter}_*.md"))
        if len(matches) != 1:
            raise PromotionPreflightError(f"PROMOTION_CLOSURE_HISTORICAL_FORMAL_INVALID:{chapter}:{len(matches)}")
        for ref in (
            f"evidence/{chapter}/CHAPTER_EVIDENCE_BUNDLE.json",
            f"章节合同/{chapter}_CONTRACT.json",
            f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json",
        ):
            if not (project_root / ref).is_file():
                raise PromotionPreflightError(f"PROMOTION_CLOSURE_HISTORICAL_INPUT_MISSING:{ref}")

    for row in rows:
        chapter = str(row.get("chapter") or "")
        for key, code in (
            ("draft_path", "DRAFT"),
            ("task_path", "CONTRACT"),
            ("authorization_path", "AUTHORIZATION"),
        ):
            ref = str(row.get(key) or "")
            if not ref or Path(ref).is_absolute() or ".." in Path(ref).parts:
                raise PromotionPreflightError(f"PROMOTION_CLOSURE_{code}_REF_INVALID:{chapter}")
            path = project_root / ref
            if not path.is_file():
                raise PromotionPreflightError(f"PROMOTION_CLOSURE_{code}_MISSING:{chapter}:{ref}")
        draft = project_root / str(row["draft_path"])
        if (formal_root / draft.name).exists():
            raise PromotionPreflightError(f"PROMOTION_CLOSURE_FORMAL_TARGET_EXISTS:{chapter}")

    rolling_state = json.loads(json.dumps(state, ensure_ascii=False))
    try:
        for number in numbers:
            rolling_state = _state_after_chapter(project_root, rolling_state, number)
    except Exception as exc:
        raise PromotionPreflightError(f"PROMOTION_CLOSURE_STATE_TRANSITION_INVALID:{exc}") from exc

    return {
        "result": "PASS",
        "workflow": str(state.get("workflow_migration_version") or state.get("workflow_version") or manifest.get("workflow_version") or ""),
        "formal_until_before": before,
        "formal_until_after": after,
        "chapters": [f"CH{number:03d}" for number in numbers],
        "next_action": rolling_state.get("next_action"),
        "phase": rolling_state.get("phase"),
    }


def preflight_successful_promotion(
    *,
    repo_root: Path,
    project_root: Path,
    manifest: dict[str, Any],
    project_state_path: Path,
    status_payload: dict[str, Any],
) -> dict[str, Any]:
    """Execute the real promotion/finalization path, then always restore it.

    This deliberately uses the same repository, runtime, project bytes and post-promotion
    validators as the real dispatcher path. It catches gates that only become active after
    formal_until advances, without leaving a promoted tree behind.
    """
    before = _project_tree_fingerprint(project_root)
    captured: dict[str, Any] = {}
    try:
        with restore_project_always(project_root):
            apply_successful_promotion(
                project_root=project_root,
                manifest=manifest,
                project_state_path=project_state_path,
                status_payload=status_payload,
            )
            try:
                finalize_promoted_project(
                    repo_root=repo_root,
                    project_root=project_root,
                    manifest=manifest,
                    project_state_path=project_state_path,
                    status_payload=status_payload,
                )
            except Exception as exc:
                exact = _exact_post_validation_diagnostic(repo_root, project_root)
                detail = exact or str(exc)
                raise PromotionPreflightError(
                    f"PROMOTION_PREFLIGHT_FAILED:{type(exc).__name__}:{detail}"
                ) from exc
            state = json.loads(project_state_path.read_text(encoding="utf-8-sig"))
            formal_rows = []
            formal_root = project_root / str(manifest["formal_directory"])
            for row in status_payload.get("chapter_results") or []:
                chapter = str(row["chapter"])
                matches = sorted(formal_root.glob(f"{chapter}_*.md"))
                if len(matches) != 1:
                    raise PromotionPreflightError(
                        f"PROMOTION_PREFLIGHT_FORMAL_PROSE_UNIQUE_FAIL:{chapter}:{len(matches)}"
                    )
                formal_rows.append({
                    "chapter": chapter,
                    "sha256": hashlib.sha256(matches[0].read_bytes()).hexdigest(),
                })
            captured = {
                "result": "PASS",
                "formal_until": int(state.get("formal_until", 0) or 0),
                "last_formal_chapter": state.get("last_formal_chapter"),
                "next_chapter": state.get("next_chapter"),
                "formal_chapters": formal_rows,
            }
    except PromotionPreflightError:
        raise
    except Exception as exc:
        raise PromotionPreflightError(f"PROMOTION_PREFLIGHT_FAILED:{type(exc).__name__}:{exc}") from exc

    after = _project_tree_fingerprint(project_root)
    if after != before:
        raise PromotionPreflightError(
            f"PROMOTION_PREFLIGHT_RESTORE_MISMATCH:{before}:{after}"
        )
    captured["project_tree_restored"] = True
    return captured
