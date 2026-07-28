from __future__ import annotations

import re
from pathlib import Path


_RANGE = re.compile(r"ch\d{3}[_-]ch\d{3}", re.IGNORECASE)
_FORBIDDEN_PREFIXES = ("finalize_", "verify_", "promote_")
_ALLOWED_GENERIC = {
    "validate_and_promote_project.py",
    "novel_dispatcher.py",
    "validate_manifest.py",
}


def find_forbidden_validation_scripts(root: Path) -> list[str]:
    scripts_root = root / "scripts"
    if not scripts_root.is_dir():
        return []
    violations: list[str] = []
    for path in scripts_root.rglob("*.py"):
        name = path.name.lower()
        relative = path.relative_to(root).as_posix()
        if path.name in _ALLOWED_GENERIC:
            continue
        if _RANGE.search(name):
            violations.append(relative)
            continue
        if name.startswith(_FORBIDDEN_PREFIXES) and "novel_quality_runtime" in relative:
            violations.append(relative)
    return sorted(set(violations))


def assert_no_forbidden_validation_scripts(root: Path) -> None:
    violations = find_forbidden_validation_scripts(root)
    if violations:
        raise ValueError("PROJECT_SPECIFIC_VALIDATION_SCRIPT_FORBIDDEN:" + ",".join(violations))
