#!/usr/bin/env python3
from __future__ import annotations

import base64
import hashlib
import json
import lzma
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "novels/全县等死，我把死县救活了"
PART_DIR = ROOT / "scripts/migrations/vol01_payload_lzma"
META_PATH = ROOT / "scripts/migrations/vol01_ch008_ch035_meta.json"
EXPECTED_PAYLOAD_SHA256 = "542fcda60c423ba24e9f693e388c00f924b6a9a7704800dd754ac2c6dcb15703"
EXPECTED_KEYS = {f"CH{n:03d}.md" for n in range(12, 36)}


def main() -> None:
    parts = sorted(PART_DIR.glob("vol01_payload.part*"))
    if not parts:
        raise SystemExit("VOL01_PAYLOAD_PARTS_MISSING")

    encoded = "".join(path.read_text(encoding="ascii").strip() for path in parts)
    actual_sha = hashlib.sha256(encoded.encode("ascii")).hexdigest()
    if actual_sha != EXPECTED_PAYLOAD_SHA256:
        raise SystemExit(
            f"VOL01_PAYLOAD_HASH_FAIL:expected={EXPECTED_PAYLOAD_SHA256}:actual={actual_sha}"
        )

    payload = json.loads(lzma.decompress(base64.b64decode(encoded)).decode("utf-8"))
    if set(payload) != EXPECTED_KEYS:
        missing = sorted(EXPECTED_KEYS - set(payload))
        extra = sorted(set(payload) - EXPECTED_KEYS)
        raise SystemExit(f"VOL01_PAYLOAD_RANGE_FAIL:missing={missing}:extra={extra}")

    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    prose_dir = PROJECT / "正文"
    prose_dir.mkdir(parents=True, exist_ok=True)

    written = []
    for short_name in sorted(payload):
        match = re.fullmatch(r"CH(\d{3})\.md", short_name)
        if not match:
            raise SystemExit(f"VOL01_PAYLOAD_NAME_FAIL:{short_name}")
        key = match.group(1)
        text = payload[short_name]
        target = prose_dir / f"CH{key}_{meta['titles'][key]}.md"
        if target.exists() and target.read_text(encoding="utf-8") != text:
            raise SystemExit(f"VOL01_PROSE_CONFLICT:CH{key}")
        target.write_text(text, encoding="utf-8")
        written.append(target.relative_to(ROOT).as_posix())

    print(
        json.dumps(
            {
                "result": "PASS",
                "payload_sha256": actual_sha,
                "chapter_count": len(written),
                "range": "CH012-CH035",
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
