#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate Border Water READY promotion against the latest current-blob P0 manifest.

The scope is resolved dynamically from CH001 through the latest formal chapter.
"""
from __future__ import annotations
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = '六零边疆：我把荒漠修成粮仓'
FORMAL = ROOT / 'novels' / BOOK / 'formal'
MANIFEST = ROOT / 'novels' / BOOK / 'audits' / 'P0_DIALOGUE_VISUAL_HARD_GATE_CURRENT_BLOBS.json'
OUTPUT = ROOT / 'novels' / BOOK / 'audits' / 'READY_PROMOTION_CURRENT_P0_VALIDATION.json'

chapters = []
for path in FORMAL.glob('CH*.md'):
    m = re.match(r'CH(\d{3})_', path.name)
    if m:
        chapters.append(int(m.group(1)))
if not chapters:
    raise SystemExit('No formal chapters found')
latest = max(chapters)
expected = set(range(1, latest + 1))
missing = sorted(expected - set(chapters))
if missing:
    raise SystemExit(f'Missing formal chapters before current max CH{latest:03d}: {missing}')

cmd = [
    sys.executable,
    str(ROOT / 'scripts' / 'validate_ready_promotion_v22.py'),
    '--formal-dir', f'novels/{BOOK}/formal',
    '--p0-manifest', str(MANIFEST.relative_to(ROOT)),
    '--from-chapter', '1',
    '--to-chapter', str(latest),
    '--output-json', str(OUTPUT.relative_to(ROOT)),
]
print(f'Validating READY promotion for CH001-CH{latest:03d} against current P0 blobs')
raise SystemExit(subprocess.call(cmd, cwd=ROOT))
