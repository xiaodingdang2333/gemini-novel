from __future__ import annotations

import hashlib
import json
import shutil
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
            finalize_promoted_project(
                repo_root=repo_root,
                project_root=project_root,
                manifest=manifest,
                project_state_path=project_state_path,
                status_payload=status_payload,
            )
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
    except Exception as exc:
        raise PromotionPreflightError(f"PROMOTION_PREFLIGHT_FAILED:{type(exc).__name__}:{exc}") from exc

    after = _project_tree_fingerprint(project_root)
    if after != before:
        raise PromotionPreflightError(
            f"PROMOTION_PREFLIGHT_RESTORE_MISMATCH:{before}:{after}"
        )
    captured["project_tree_restored"] = True
    return captured
