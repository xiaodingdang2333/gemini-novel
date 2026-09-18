from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def canonical_sha256(data: Any) -> str:
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_blob_sha_file(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode("utf-8") + data).hexdigest()


def load_version(root: Path) -> dict[str, Any]:
    return read_json(root / "VERSION.json")


def compatible_project_workflow_versions(version: dict[str, Any]) -> set[str]:
    values = version.get("compatible_project_workflow_versions")
    if isinstance(values, list) and values and all(isinstance(item, str) and item for item in values):
        return set(values)
    canonical = str(version.get("canonical_workflow_version") or "")
    return {canonical} if canonical else set()


def new_project_quality_workflow_versions(version: dict[str, Any]) -> set[str]:
    values = version.get("new_project_quality_workflow_versions")
    if isinstance(values, list) and values and all(isinstance(item, str) and item for item in values):
        return set(values)
    canonical = str(version.get("canonical_workflow_version") or "")
    return {canonical} if canonical else set()


def project_workflow_version(*, static: dict[str, Any] | None = None, state: dict[str, Any] | None = None) -> str | None:
    static = static or {}
    state = state or {}
    value = state.get("workflow_migration_version") or state.get("workflow_version") or static.get("workflow_version")
    return str(value) if value else None


def project_is_created_under_current(*, version: dict[str, Any], static: dict[str, Any]) -> bool:
    """Return whether the project belongs to the current new-project quality family.

    Patch releases must not silently demote a project created under the preceding
    compatible 3.1.x release into legacy behavior. VERSION.json therefore declares
    the exact project versions that retain new-project-only gates.
    """
    return static.get("workflow_version") in new_project_quality_workflow_versions(version)


def project_version_is_compatible(*, version: dict[str, Any], static: dict[str, Any] | None = None, state: dict[str, Any] | None = None) -> bool:
    return project_workflow_version(static=static, state=state) in compatible_project_workflow_versions(version)


def project_ruleset_is_compatible(*, version: dict[str, Any], ruleset_id: str | None) -> bool:
    current = str(version.get("effective_ruleset_id") or "")
    allowed = set(str(item) for item in (version.get("compatible_project_ruleset_ids") or []) if item)
    if current:
        allowed.add(current)
    return bool(ruleset_id) and str(ruleset_id) in allowed


def load_current(root: Path) -> dict[str, Any]:
    return read_json(root / "CURRENT.json")


def load_registry(root: Path, current: dict[str, Any] | None = None) -> dict[str, Any]:
    current = current or load_current(root)
    ref = (current.get("system") or {}).get("project_registry") or "workflow/PROJECT_REGISTRY.json"
    return read_json(root / ref)


def active_project_record(root: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    current = load_current(root)
    registry = load_registry(root, current)
    override = str(os.environ.get("NOVEL_VALIDATION_PROJECT_PATH") or "").strip()
    if override:
        wanted = Path(override).as_posix().strip("/")
        matches = [
            row for row in registry.get("projects", [])
            if Path(str(row.get("project_path") or "")).as_posix().strip("/") == wanted
        ]
        if len(matches) != 1:
            raise ValueError(f"VALIDATION_PROJECT_REGISTRY_COUNT:{wanted}:{len(matches)}")
        return current, registry, matches[0]

    project_id = (current.get("system") or {}).get("active_project_id")
    task = current.get("current_task") or {}
    if not project_id:
        project_id = task.get("project_id")
    matches = [row for row in registry.get("projects", []) if row.get("project_id") == project_id]
    if len(matches) != 1:
        raise ValueError(f"ACTIVE_PROJECT_REGISTRY_COUNT:{project_id}:{len(matches)}")
    return current, registry, matches[0]


def resolve_repo_ref(root: Path, ref: str, *, project: Path | None = None) -> Path:
    candidate = Path(str(ref))
    if candidate.is_absolute():
        return candidate
    if project is not None and not str(candidate).startswith(("workflow/", "scripts/", "novels/", ".github/", "market-", "server-")):
        return project / candidate
    return root / candidate


def body_text(path: Path) -> str:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        lines = lines[1:]
    return "\n".join(lines).strip()


def compute_metrics(path: Path) -> dict[str, Any]:
    body = body_text(path)
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    if len(paragraphs) <= 1:
        paragraphs = [line.strip() for line in body.splitlines() if line.strip()]
    compact = lambda value: re.sub(r"\s+", "", value)
    long_paragraphs = [compact(p) for p in paragraphs if len(compact(p)) >= 80]
    prompt_patterns = [r"system prompt", r"assistant message", r"用户要求", r"作为(?:一个)?AI", r"ChatGPT", r"提示词", r"下面是生成的"]
    return {
        "body_chars_non_whitespace": len(compact(body)),
        "paragraph_count": len(paragraphs),
        "short_paragraph_le40_ratio": round(sum(len(compact(p)) <= 40 for p in paragraphs) / len(paragraphs), 4) if paragraphs else 0.0,
        "dialogue_led_paragraph_ratio": round(sum(bool(re.match(r'^[“"「『]', p)) for p in paragraphs) / len(paragraphs), 4) if paragraphs else 0.0,
        "prompt_leak": any(re.search(pattern, body, flags=re.I) for pattern in prompt_patterns),
        "duplicated_long_paragraphs": len(long_paragraphs) - len(set(long_paragraphs)),
    }
