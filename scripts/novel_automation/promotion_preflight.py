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
from .promotion_finalize import finalize_promoted_project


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


def _exact_post_validation_diagnostic(repo_root: Path) -> str | None:
    """Re-run the canonical validator on the simulated promoted tree and capture its root blocker."""
    command = [
        sys.executable,
        str(repo_root / "scripts/novel_quality_runtime/validate_workflow.py"),
        str(repo_root),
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
                exact = _exact_post_validation_diagnostic(repo_root)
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
