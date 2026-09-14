from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .project_identity import ProjectIdentityError


CONTROL_PATH = "workflow/PROJECT_AUTOMATION_CONTROL.json"
REGISTRY_PATH = "workflow/PROJECT_REGISTRY.json"


def _run(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if check and result.returncode:
        raise ProjectIdentityError(f"GIT_COMMAND_FAILED:{' '.join(args)}:{result.stderr.strip()}")
    return result


def _show_json(root: Path, ref: str, path: str) -> dict[str, Any]:
    result = _run(root, "show", f"{ref}:{path}", check=False)
    if result.returncode:
        raise ProjectIdentityError(f"CONTROL_FILE_READ_FAILED:{ref}:{path}:{result.stderr.strip()}")
    try:
        value = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ProjectIdentityError(f"INVALID_JSON:{ref}:{path}") from exc
    if not isinstance(value, dict):
        raise ProjectIdentityError(f"JSON_OBJECT_REQUIRED:{ref}:{path}")
    return value


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _rebuild_effective_ruleset(root: Path) -> str | None:
    manifest = root / "workflow/current/EFFECTIVE_RULESET.json"
    rebuild = root / "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"
    if not manifest.is_file() or not rebuild.is_file():
        return None
    completed = subprocess.run(
        [sys.executable, str(rebuild), "--root", str(root)],
        cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if completed.returncode:
        raise ProjectIdentityError(f"EFFECTIVE_RULESET_REBUILD_FAILED:{completed.stderr.strip()}")
    return "workflow/current/EFFECTIVE_RULESET.json"


def validate_control(control: dict[str, Any], registry: dict[str, Any]) -> None:
    if control.get("schema_version") != "1.0" or control.get("policy_id") != "PROJECT_AUTOMATION_PAUSE_V1":
        raise ProjectIdentityError("PROJECT_AUTOMATION_CONTROL_SCHEMA_INVALID")
    paused = control.get("paused_projects")
    if not isinstance(paused, list):
        raise ProjectIdentityError("PROJECT_AUTOMATION_PAUSED_PROJECTS_INVALID")
    active_rows = {
        row.get("project_id"): row
        for row in registry.get("projects", [])
        if isinstance(row, dict) and isinstance(row.get("project_id"), str)
    }
    seen: set[str] = set()
    for entry in paused:
        if not isinstance(entry, dict):
            raise ProjectIdentityError("PROJECT_AUTOMATION_PAUSE_ENTRY_INVALID")
        project_id = entry.get("project_id")
        branch = entry.get("production_branch")
        if not isinstance(project_id, str) or not project_id or project_id in seen:
            raise ProjectIdentityError(f"PROJECT_AUTOMATION_PAUSE_PROJECT_ID_INVALID:{project_id}")
        seen.add(project_id)
        row = active_rows.get(project_id)
        if not row:
            raise ProjectIdentityError(f"PROJECT_AUTOMATION_PAUSE_PROJECT_NOT_REGISTERED:{project_id}")
        if row.get("project_status") != "ACTIVE_PRODUCTION":
            raise ProjectIdentityError(f"PROJECT_AUTOMATION_PAUSE_PROJECT_NOT_ACTIVE:{project_id}")
        if not isinstance(branch, str) or branch != row.get("production_branch"):
            raise ProjectIdentityError(f"PROJECT_AUTOMATION_PAUSE_BRANCH_MISMATCH:{project_id}")
        if not isinstance(entry.get("reason"), str) or not entry["reason"].strip():
            raise ProjectIdentityError(f"PROJECT_AUTOMATION_PAUSE_REASON_REQUIRED:{project_id}")
        if not isinstance(entry.get("paused_at"), str) or not entry["paused_at"].strip():
            raise ProjectIdentityError(f"PROJECT_AUTOMATION_PAUSE_TIME_REQUIRED:{project_id}")


def _transaction(
    *, root: Path, project_id: str, reason: str, expected_main_sha: str,
    pause: bool, remote: str = "origin", push: bool = False,
) -> str:
    if not reason.strip():
        raise ProjectIdentityError("PROJECT_AUTOMATION_REASON_REQUIRED")
    current_branch = _run(root, "branch", "--show-current").stdout.strip()
    if current_branch != "main":
        raise ProjectIdentityError(f"PROJECT_AUTOMATION_CONTROL_REQUIRES_MAIN:{current_branch}")
    dirty = _run(root, "status", "--porcelain").stdout.strip()
    if dirty:
        raise ProjectIdentityError("PROJECT_AUTOMATION_CONTROL_REQUIRES_CLEAN_MAIN")
    _run(root, "fetch", remote)
    main_ref = f"{remote}/main"
    main_sha = _run(root, "rev-parse", main_ref).stdout.strip()
    if main_sha != expected_main_sha:
        raise ProjectIdentityError(f"MAIN_ADVANCED_RETRY_REQUIRED:{expected_main_sha}:{main_sha}")
    registry = _show_json(root, main_ref, REGISTRY_PATH)
    control = _show_json(root, main_ref, CONTROL_PATH)
    validate_control(control, registry)

    rows = [
        row for row in registry.get("projects", [])
        if isinstance(row, dict) and row.get("project_id") == project_id
    ]
    if len(rows) != 1:
        raise ProjectIdentityError(f"REGISTRY_PROJECT_COUNT_INVALID:{project_id}:{len(rows)}")
    row = rows[0]
    if row.get("project_status") != "ACTIVE_PRODUCTION":
        raise ProjectIdentityError(f"PROJECT_AUTOMATION_REQUIRES_ACTIVE_PRODUCTION:{project_id}")
    branch = row.get("production_branch")
    if not isinstance(branch, str) or not branch.startswith("novel/"):
        raise ProjectIdentityError(f"PROJECT_AUTOMATION_BRANCH_INVALID:{project_id}")

    paused = [entry for entry in control["paused_projects"] if entry.get("project_id") == project_id]
    if pause:
        if paused:
            return "ALREADY_PAUSED"
        control["paused_projects"].append({
            "project_id": project_id,
            "production_branch": branch,
            "reason": reason.strip(),
            "paused_at": datetime.now(timezone.utc).isoformat(),
        })
        action = "pause"
    else:
        if not paused:
            return "ALREADY_RUNNING"
        control["paused_projects"] = [
            entry for entry in control["paused_projects"] if entry.get("project_id") != project_id
        ]
        action = "resume"

    control["paused_projects"] = sorted(control["paused_projects"], key=lambda item: item["project_id"])
    validate_control(control, registry)
    _write_json(root / CONTROL_PATH, control)
    ruleset_ref = _rebuild_effective_ruleset(root)
    _run(root, "add", "--", CONTROL_PATH, *([ruleset_ref] if ruleset_ref else []))
    _run(root, "commit", "-m", f"automation-control({project_id}): {action}")
    commit = _run(root, "rev-parse", "HEAD").stdout.strip()
    if push:
        _run(root, "fetch", remote)
        current = _run(root, "rev-parse", main_ref).stdout.strip()
        if current != main_sha:
            raise ProjectIdentityError(f"MAIN_ADVANCED_RETRY_REQUIRED:{main_sha}:{current}")
        _run(root, "push", remote, "HEAD:main")
    return commit


def pause(**kwargs: Any) -> str:
    return _transaction(pause=True, **kwargs)


def resume(**kwargs: Any) -> str:
    return _transaction(pause=False, **kwargs)


def status(*, root: Path, project_id: str | None = None, remote: str = "origin") -> dict[str, Any]:
    _run(root, "fetch", remote)
    main_ref = f"{remote}/main"
    registry = _show_json(root, main_ref, REGISTRY_PATH)
    control = _show_json(root, main_ref, CONTROL_PATH)
    validate_control(control, registry)
    paused = {entry["project_id"]: entry for entry in control["paused_projects"]}
    rows: list[dict[str, Any]] = []
    for row in registry.get("projects", []):
        if not isinstance(row, dict) or row.get("project_status") != "ACTIVE_PRODUCTION":
            continue
        pid = str(row.get("project_id"))
        if project_id is not None and pid != project_id:
            continue
        entry = paused.get(pid)
        rows.append({
            "project_id": pid,
            "title": row.get("title"),
            "production_branch": row.get("production_branch"),
            "automation_status": "PAUSED" if entry else "RUNNING",
            "pause_reason": entry.get("reason") if entry else None,
            "paused_at": entry.get("paused_at") if entry else None,
        })
    if project_id is not None and not rows:
        raise ProjectIdentityError(f"ACTIVE_PROJECT_NOT_FOUND:{project_id}")
    return {"schema_version": "1.0", "projects": rows}


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("pause", "resume"):
        p = sub.add_parser(name)
        p.add_argument("--project-id", required=True)
        p.add_argument("--reason", required=True)
        p.add_argument("--expected-main-sha", required=True)
        p.add_argument("--push", action="store_true")
    st = sub.add_parser("status")
    st.add_argument("--project-id")
    args = parser.parse_args()
    try:
        if args.command == "pause":
            result: Any = pause(
                root=Path.cwd(), project_id=args.project_id, reason=args.reason,
                expected_main_sha=args.expected_main_sha, push=args.push,
            )
        elif args.command == "resume":
            result = resume(
                root=Path.cwd(), project_id=args.project_id, reason=args.reason,
                expected_main_sha=args.expected_main_sha, push=args.push,
            )
        else:
            result = status(root=Path.cwd(), project_id=args.project_id)
    except ProjectIdentityError as exc:
        print(str(exc))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2) if isinstance(result, dict) else result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
