#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run the mandatory current-blob dialogue/page-texture P0 gate for Border Water."""
from __future__ import annotations
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = '六零边疆：我把荒漠修成粮仓'
FORMAL = ROOT / 'novels' / BOOK / 'formal'
AUDIT = ROOT / 'novels' / BOOK / 'audits' / 'P0_DIALOGUE_VISUAL_HARD_GATE_CURRENT_BLOBS.json'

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
    str(ROOT / 'scripts' / 'p0_dialogue_visual_hard_gate_v2.py'),
    '--formal-dir', f'novels/{BOOK}/formal',
    '--reference-from', '1',
    '--reference-to', '10',
    '--target-from', '1',
    '--target-to', str(latest),
    '--output-json', str(AUDIT.relative_to(ROOT)),
]
print(f'Running current-blob dialogue visual P0 for CH001-CH{latest:03d}')
raise SystemExit(subprocess.call(cmd, cwd=ROOT))
