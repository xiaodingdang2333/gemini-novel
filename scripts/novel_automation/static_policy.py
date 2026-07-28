from __future__ import annotations

import json
import re
from pathlib import Path


_RANGE = re.compile(r"ch\d{3}[_-]ch\d{3}", re.IGNORECASE)
_FORBIDDEN_PREFIXES = ("finalize_", "verify_", "promote_")
_ALLOWED_GENERIC = {
    "validate_and_promote_project.py",
    "novel_dispatcher.py",
    "validate_manifest.py",
}


def _load_deprecated(root: Path) -> set[str]:
    path = root / "automation" / "DEPRECATED_PROJECT_SCRIPTS.json"
    if not path.is_file():
        return set()
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    entries = payload.get("entries", [])
    if not isinstance(entries, list):
        raise ValueError("DEPRECATED_SCRIPT_REGISTRY_ENTRIES_LIST_REQUIRED")
    deprecated: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("DEPRECATED_SCRIPT_REGISTRY_ENTRY_OBJECT_REQUIRED")
        # Migration 3.0.1 used script_ref/status names; accept that
        # explicitly versioned legacy shape without weakening the registry
        # requirements.
        script = entry.get("script") or entry.get("script_ref")
        replacement = entry.get("replacement_ref")
        disposition = entry.get("disposition")
        if not isinstance(script, str) or not script:
            raise ValueError("DEPRECATED_SCRIPT_PATH_REQUIRED")
        if not isinstance(replacement, str) or not replacement:
            raise ValueError(f"DEPRECATED_SCRIPT_REPLACEMENT_REQUIRED:{script}")
        if disposition not in {
            "DELETE_AFTER_MIGRATION",
            "ARCHIVE_NON_EXECUTABLE",
            "REMOVED_FROM_CANONICAL_PRODUCTION_BRANCH",
        }:
            raise ValueError(f"DEPRECATED_SCRIPT_DISPOSITION_INVALID:{script}")
        deprecated.add(script)
    return deprecated


def find_forbidden_validation_scripts(root: Path) -> list[str]:
    scripts_root = root / "scripts"
    if not scripts_root.is_dir():
        return []
    deprecated = _load_deprecated(root)
    violations: list[str] = []
    for path in scripts_root.rglob("*.py"):
        name = path.name.lower()
        relative = path.relative_to(root).as_posix()
        if path.name in _ALLOWED_GENERIC:
            continue
        suspicious = bool(_RANGE.search(name)) or (
            name.startswith(_FORBIDDEN_PREFIXES) and "novel_quality_runtime" in relative
        )
        if suspicious and relative not in deprecated:
            violations.append(relative)
    return sorted(set(violations))


def assert_no_forbidden_validation_scripts(root: Path) -> None:
    violations = find_forbidden_validation_scripts(root)
    if violations:
        raise ValueError("PROJECT_SPECIFIC_VALIDATION_SCRIPT_FORBIDDEN:" + ",".join(violations))
