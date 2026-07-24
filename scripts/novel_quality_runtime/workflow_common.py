from __future__ import annotations

import hashlib
import json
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


def load_current(root: Path) -> dict[str, Any]:
    return read_json(root / "CURRENT.json")


def load_registry(root: Path, current: dict[str, Any] | None = None) -> dict[str, Any]:
    current = current or load_current(root)
    ref = (current.get("system") or {}).get("project_registry") or "workflow/PROJECT_REGISTRY.json"
    return read_json(root / ref)


def active_project_record(root: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    current = load_current(root)
    project_id = (current.get("system") or {}).get("active_project_id")
    task = current.get("current_task") or {}
    if not project_id:
        project_id = task.get("project_id")
    registry = load_registry(root, current)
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
    prompt_patterns = [
        r"system prompt", r"assistant message", r"用户要求", r"作为(?:一个)?AI",
        r"ChatGPT", r"提示词", r"下面是生成的",
    ]
    return {
        "body_chars_non_whitespace": len(compact(body)),
        "paragraph_count": len(paragraphs),
        "short_paragraph_le40_ratio": round(sum(len(compact(p)) <= 40 for p in paragraphs) / len(paragraphs), 4) if paragraphs else 0.0,
        "dialogue_led_paragraph_ratio": round(sum(bool(re.match(r'^[“"「『]', p)) for p in paragraphs) / len(paragraphs), 4) if paragraphs else 0.0,
        "prompt_leak": any(re.search(pattern, body, flags=re.I) for pattern in prompt_patterns),
        "duplicated_long_paragraphs": len(long_paragraphs) - len(set(long_paragraphs)),
    }
