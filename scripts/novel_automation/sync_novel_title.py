from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from .project_identity import (
    ProjectIdentityError,
    expected_production_branch,
    _safe_title_slug,
)


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _save_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _run_git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", "-C", str(root), "-c", "core.quotePath=false", *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and result.returncode != 0:
        raise RuntimeError(f"Git command failed: git {' '.join(args)}\nError: {result.stderr.strip()}")
    return result


def sync_novel_title(
    *,
    root: Path,
    title: str,
    project_id: str | None = None,
    push: bool = False,
    remote: str = "origin",
) -> dict[str, Any]:
    root = root.resolve()
    new_title = title.strip()
    if not new_title:
        raise ValueError("Title must not be empty.")

    new_branch = expected_production_branch(new_title)
    new_slug = _safe_title_slug(new_title)
    new_dir_name = new_slug
    new_project_path = f"novels/{new_dir_name}"

    current_path = root / "CURRENT.json"
    registry_path = root / "workflow/PROJECT_REGISTRY.json"
    char_registry_path = root / "workflow/CHARACTER_NAME_REGISTRY.json"

    if not current_path.is_file():
        raise FileNotFoundError(f"CURRENT.json not found in {root}")
    if not registry_path.is_file():
        raise FileNotFoundError(f"PROJECT_REGISTRY.json not found in {root}")

    current_data = _load_json(current_path)
    registry_data = _load_json(registry_path)

    # Identify project
    projects = registry_data.get("projects", [])
    target_project = None
    if project_id:
        for p in projects:
            if p.get("project_id") == project_id:
                target_project = p
                break
        if not target_project:
            raise ValueError(f"Project with ID '{project_id}' not found in registry.")
    else:
        # Default to active project from CURRENT.json or first in registry
        pid = current_data.get("system", {}).get("active_project_id")
        if pid:
            for p in projects:
                if p.get("project_id") == pid:
                    target_project = p
                    break
        if not target_project and len(projects) == 1:
            target_project = projects[0]
        if not target_project:
            raise ValueError("Multiple projects found; please specify --project-id.")

    resolved_pid = target_project["project_id"]
    old_project_path = target_project.get("project_path", "").rstrip("/")
    if not old_project_path:
        old_project_path = current_data.get("system", {}).get("active_project_path", "").rstrip("/")

    old_dir = root / old_project_path
    new_dir = root / new_project_path
    old_branch = target_project.get("production_branch") or current_data.get("current_task", {}).get("working_branch")

    changes: list[str] = []

    # 1. Directory rename
    if old_project_path != new_project_path:
        if old_dir.is_dir() and not new_dir.exists():
            # Check if tracked by git
            git_check = _run_git(root, "ls-files", "--error-unmatch", old_project_path, check=False)
            if git_check.returncode == 0:
                _run_git(root, "mv", old_project_path, new_project_path)
            else:
                old_dir.rename(new_dir)
                _run_git(root, "add", "-A", old_project_path, new_project_path, check=False)
            changes.append(f"Renamed directory {old_project_path} -> {new_project_path}")
        elif not new_dir.is_dir():
            raise FileNotFoundError(f"Neither old directory ({old_dir}) nor new directory ({new_dir}) exists.")

    # 2. Update CURRENT.json
    system = current_data.setdefault("system", {})
    if system.get("active_project_id") == resolved_pid or not system.get("active_project_id"):
        system["active_project_path"] = new_project_path
        system["project_state_ref"] = f"{new_project_path}/工程元数据/PROJECT_STATE.json"

    task = current_data.setdefault("current_task", {})
    if task.get("project_id") == resolved_pid or not task.get("project_id"):
        task["project_path"] = new_project_path
        task["project_state_ref"] = f"{new_project_path}/工程元数据/PROJECT_STATE.json"
        task["selected_title"] = new_title
    _save_json(current_path, current_data)
    changes.append("Updated CURRENT.json")

    # 3. Update PROJECT_REGISTRY.json
    target_project["title"] = new_title
    target_project["title_status"] = "CONFIRMED"
    target_project["project_path"] = new_project_path
    target_project["project_state_ref"] = f"{new_project_path}/工程元数据/PROJECT_STATE.json"
    target_project["project_layout_ref"] = f"{new_project_path}/工程元数据/PROJECT_LAYOUT.json"
    target_project["production_branch"] = new_branch
    target_project["branch_role"] = "PRODUCTION"
    target_project["project_status"] = "ACTIVE_PRODUCTION"
    _save_json(registry_path, registry_data)
    changes.append("Updated workflow/PROJECT_REGISTRY.json")

    # 4. Update CHARACTER_NAME_REGISTRY.json if present
    if char_registry_path.is_file():
        char_data = _load_json(char_registry_path)
        char_modified = False
        for entry in char_data.get("entries", char_data.get("names", [])):
            if entry.get("project_id") == resolved_pid or entry.get("project_path") == old_project_path:
                entry["project_path"] = new_project_path
                if isinstance(entry.get("source_ref"), str):
                    entry["source_ref"] = re.sub(r"^novels/[^/]+/", f"{new_project_path}/", entry["source_ref"])
                char_modified = True
        if char_modified:
            _save_json(char_registry_path, char_data)
            changes.append("Updated workflow/CHARACTER_NAME_REGISTRY.json")

    # 5. Update novel-internal metadata
    project_json_path = new_dir / "00_PROJECT.json"
    if project_json_path.is_file():
        pj_data = _load_json(project_json_path)
        pj_data["title"] = new_title
        pj_data["title_status"] = "CONFIRMED"
        _save_json(project_json_path, pj_data)
        changes.append(f"Updated {project_json_path.relative_to(root)}")

    project_control_path = new_dir / "00_作品总控.md"
    if project_control_path.is_file():
        content = project_control_path.read_text(encoding="utf-8")
        # Replace title heading
        content = re.sub(r"^#\s+.*", f"# 《{new_title}》", content, count=1)
        project_control_path.write_text(content, encoding="utf-8")
        changes.append(f"Updated {project_control_path.relative_to(root)}")

    layout_json_path = new_dir / "工程元数据/PROJECT_LAYOUT.json"
    if layout_json_path.is_file():
        ly_data = _load_json(layout_json_path)
        ly_data["project_root"] = new_project_path
        _save_json(layout_json_path, ly_data)
        changes.append(f"Updated {layout_json_path.relative_to(root)}")

    state_json_path = new_dir / "工程元数据/PROJECT_STATE.json"
    if state_json_path.is_file():
        st_data = _load_json(state_json_path)
        st_data["title"] = new_title
        st_data["branch"] = new_branch
        st_data["production_branch"] = new_branch
        st_data["project_path"] = new_project_path
        _save_json(state_json_path, st_data)
        changes.append(f"Updated {state_json_path.relative_to(root)}")

    manifest_json_path = new_dir / "工程元数据/AUTOMATION_MANIFEST.json"
    if manifest_json_path.is_file():
        mf_data = _load_json(manifest_json_path)
        mf_data["title"] = new_title
        mf_data["project_path"] = new_project_path
        mf_data["production_branch"] = new_branch
        mf_data["branch_role"] = "PRODUCTION"
        _save_json(manifest_json_path, mf_data)
        changes.append(f"Updated {manifest_json_path.relative_to(root)}")

    bootstrap_receipt_path = new_dir / "工程元数据/PROJECT_BOOTSTRAP_RECEIPT.json"
    if bootstrap_receipt_path.is_file():
        bs_data = _load_json(bootstrap_receipt_path)
        bs_data["project_path"] = new_project_path
        _save_json(bootstrap_receipt_path, bs_data)
        changes.append(f"Updated {bootstrap_receipt_path.relative_to(root)}")

    chinese_bootstrap_path = new_dir / "工程元数据/项目创建回执.json"
    if chinese_bootstrap_path.is_file():
        cb_data = _load_json(chinese_bootstrap_path)
        cb_data["实际目录"] = new_project_path
        _save_json(chinese_bootstrap_path, cb_data)
        changes.append(f"Updated {chinese_bootstrap_path.relative_to(root)}")

    # Update audit files referencing old_project_path
    audits_dir = new_dir / "audits"
    if audits_dir.is_dir():
        for audit_file in audits_dir.glob("*.json"):
            try:
                raw = audit_file.read_text(encoding="utf-8")
                if old_project_path in raw:
                    raw = raw.replace(old_project_path, new_project_path)
                    audit_file.write_text(raw, encoding="utf-8")
                    changes.append(f"Updated paths in {audit_file.relative_to(root)}")
            except Exception:
                pass

    # Update REBUILD_STATE.json if exists
    rebuild_state_path = root / "migration/REBUILD_STATE.json"
    if rebuild_state_path.is_file():
        try:
            raw = rebuild_state_path.read_text(encoding="utf-8")
            if old_project_path in raw:
                raw = raw.replace(old_project_path, new_project_path)
                rebuild_state_path.write_text(raw, encoding="utf-8")
                changes.append("Updated migration/REBUILD_STATE.json")
        except Exception:
            pass

    # 6. Rebuild effective ruleset
    rebuild_script = root / "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"
    if rebuild_script.is_file():
        res = subprocess.run(
            [sys.executable, str(rebuild_script), "--root", str(root)],
            cwd=str(root),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if res.returncode == 0:
            changes.append("Rebuilt workflow/current/EFFECTIVE_RULESET.json")

    # 7. Git branch management
    # Check if branch exists
    branch_check = _run_git(root, "rev-parse", "--verify", new_branch, check=False)
    if branch_check.returncode != 0:
        # Check if old branch exists to rename
        if old_branch and old_branch != new_branch and _run_git(root, "rev-parse", "--verify", old_branch, check=False).returncode == 0:
            _run_git(root, "branch", "-m", old_branch, new_branch)
            changes.append(f"Renamed Git branch {old_branch} -> {new_branch}")
        else:
            _run_git(root, "branch", new_branch)
            changes.append(f"Created Git branch {new_branch}")

    if push:
        _run_git(root, "push", "-u", remote, new_branch)
        changes.append(f"Pushed branch {new_branch} to {remote}")

    return {
        "project_id": resolved_pid,
        "title": new_title,
        "project_path": new_project_path,
        "production_branch": new_branch,
        "changes": changes,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Synchronously rename novel branch and directory upon title determination or change.")
    parser.add_argument("--title", required=True, help="Confirmed or updated novel title")
    parser.add_argument("--project-id", default=None, help="Project ID (default: active project in CURRENT.json)")
    parser.add_argument("--root", default=".", help="Repository root directory")
    parser.add_argument("--push", action="store_true", help="Push branch to remote origin")
    parser.add_argument("--remote", default="origin", help="Git remote name (default: origin)")
    args = parser.parse_args()

    try:
        result = sync_novel_title(
            root=Path(args.root),
            title=args.title,
            project_id=args.project_id,
            push=args.push,
            remote=args.remote,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
