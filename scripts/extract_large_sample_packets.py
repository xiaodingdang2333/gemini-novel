from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "source-samples" / "inbox-large"
OUT_ROOT = ROOT / "market-kb" / "staging" / "ERA-FEMALE-20260708" / "source-packets"
TARGETS = [
    "上交系统后，我挺着孕肚在七零搞科研(妖二凌).txt",
    "七零：科研大佬带飞签到锦鲤躺赢(归嫣).txt",
]
CHAPTER_RE = re.compile(r"^\s*(?:第\s*[0-9零一二三四五六七八九十百千万两]+\s*[章回卷节].*|(?:正文\s*)?第\d+章.*)\s*$")
MOJIBAKE = ("锟斤拷", "烫烫烫", "屯屯屯", "\ufffd")


def read_text(path: Path) -> tuple[str, str]:
    data = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "gb18030", "utf-16", "utf-16-le", "utf-16-be"):
        try:
            return data.decode(enc), enc
        except UnicodeDecodeError:
            continue
    raise UnicodeError(f"Unable to decode {path}")


def compact(lines: list[str], start: int, end: int) -> str:
    return "\n".join(lines[max(0, start): min(len(lines), end)]).strip()


def main() -> None:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, object] = {
        "packet_id": "ERA-FEMALE-LARGE-SAMPLE-PACKETS-20260708",
        "purpose": "SOURCE_QUALITY_AUDIT_AND_MARKET_SAMPLE_TEARDOWN_INPUT",
        "source_root": str(SOURCE_ROOT.relative_to(ROOT)),
        "targets": [],
    }

    for filename in TARGETS:
        path = SOURCE_ROOT / filename
        raw = path.read_bytes()
        text, encoding = read_text(path)
        lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        chapters = [(i + 1, line.strip()) for i, line in enumerate(lines) if CHAPTER_RE.match(line)]
        replacement_count = text.count("\ufffd")
        mojibake_hits = {token: text.count(token) for token in MOJIBAKE if text.count(token)}
        nonempty = [x for x in lines if x.strip()]
        very_short_ratio = (sum(1 for x in nonempty if len(x.strip()) <= 3) / len(nonempty)) if nonempty else 1.0
        unique_ratio = (len(set(nonempty)) / len(nonempty)) if nonempty else 0.0

        # Sample the beginning, the first/last part of representative chapters,
        # and 11 evenly distributed windows across the full source.
        blocks: list[str] = []
        blocks.append("## BEGINNING_WINDOW\n" + compact(lines, 0, 260))
        if chapters:
            chapter_positions = [0, len(chapters) // 10, len(chapters) // 4, len(chapters) // 2,
                                 (len(chapters) * 3) // 4, (len(chapters) * 9) // 10, len(chapters) - 1]
            seen: set[int] = set()
            for pos in chapter_positions:
                if pos in seen:
                    continue
                seen.add(pos)
                line_no, title = chapters[pos]
                start = line_no - 1
                blocks.append(f"## CHAPTER_SAMPLE chapter_index={pos + 1} source_line={line_no} title={title}\n" + compact(lines, start, start + 220))
        for pct in range(0, 101, 10):
            center = int((len(lines) - 1) * pct / 100) if lines else 0
            blocks.append(f"## DISTRIBUTED_WINDOW pct={pct} source_line={center + 1}\n" + compact(lines, center, center + 140))
        blocks.append("## ENDING_WINDOW\n" + compact(lines, max(0, len(lines) - 320), len(lines)))

        stem = path.stem
        packet_path = OUT_ROOT / f"{stem}.packet.txt"
        audit_path = OUT_ROOT / f"{stem}.audit.json"
        index_path = OUT_ROOT / f"{stem}.chapters.json"

        packet_path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
        audit = {
            "title_author_filename": filename,
            "source_path": str(path.relative_to(ROOT)),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "bytes": len(raw),
            "encoding": encoding,
            "line_count": len(lines),
            "nonempty_line_count": len(nonempty),
            "chapter_heading_count": len(chapters),
            "first_chapter_heading": chapters[0] if chapters else None,
            "last_chapter_heading": chapters[-1] if chapters else None,
            "replacement_character_count": replacement_count,
            "mojibake_hits": mojibake_hits,
            "very_short_line_ratio": round(very_short_ratio, 6),
            "unique_nonempty_line_ratio": round(unique_ratio, 6),
            "source_quality_precheck": "PASS" if replacement_count == 0 and not mojibake_hits and len(chapters) >= 10 else "REVIEW_REQUIRED",
            "note": "Heuristic precheck only. Identity, placeholder and cross-book contamination require semantic review of packet/full source.",
        }
        audit_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        index_path.write_text(json.dumps([{"source_line": n, "heading": h} for n, h in chapters], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        manifest["targets"].append({
            "source": str(path.relative_to(ROOT)),
            "packet": str(packet_path.relative_to(ROOT)),
            "audit": str(audit_path.relative_to(ROOT)),
            "chapter_index": str(index_path.relative_to(ROOT)),
        })

    (OUT_ROOT.parent / "PACKET_MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
