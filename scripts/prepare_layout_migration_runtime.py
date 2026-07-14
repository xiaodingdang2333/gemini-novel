#!/usr/bin/env python3
"""Patch the one-time migration runtime without changing its committed source.

The initial dry-run exposed that bare relative replacements could rewrite already
normalized paths (for example 发布资料/发布资料/) and unrelated repository text.
Only full `novels/<project>/...` references are safe for repository-wide rewrite.
"""

from pathlib import Path

path = Path("scripts/migrate_and_normalize_novel_layout.py")
text = path.read_text(encoding="utf-8")
old = 'ordered = sorted(set(replacements), key=lambda item: len(item[0]), reverse=True)'
new = 'ordered = sorted({pair for pair in replacements if pair[0].startswith("novels/")}, key=lambda item: len(item[0]), reverse=True)'
if old not in text:
    raise SystemExit("migration runtime replacement anchor not found")
path.write_text(text.replace(old, new, 1), encoding="utf-8")
print("runtime patched: repository-wide replacements restricted to full novels/ paths")
