from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CONFIG = {
    "SS009": {
        "title": "明天，全城会忘记我",
        "candidate": "short-stories/PILOT_BATCH_003/SS009/草稿/《明天，全城会忘记我》_连续正文_V1.md",
        "formal": "short-stories/PILOT_BATCH_003/SS009/正文/《明天，全城会忘记我》_正式正文_V1.md",
    },
    "SS010": {
        "title": "我收到了七天后的报案记录",
        "candidate": "short-stories/PILOT_BATCH_003/SS010/草稿/《我收到了七天后的报案记录》_连续正文_V1.md",
        "formal": "short-stories/PILOT_BATCH_003/SS010/正文/《我收到了七天后的报案记录》_正式正文_V1.md",
    },
}


def body_without_heading(text: str) -> str:
    lines = text.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines and lines[0].startswith("# "):
        lines.pop(0)
    return "\n".join(lines)


def main(story_id: str) -> None:
    if story_id not in CONFIG:
        raise SystemExit(f"unsupported story id: {story_id}")
    cfg = CONFIG[story_id]
    candidate = ROOT / cfg["candidate"]
    formal = ROOT / cfg["formal"]
    audit_dir = candidate.parents[1] / "audits"
    audit_dir.mkdir(parents=True, exist_ok=True)
    text = candidate.read_text(encoding="utf-8")
    body = body_without_heading(text)
    non_ws = len(re.sub(r"\s+", "", body))
    cjk = len(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]", body))
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    word_gate = "PASS" if 8000 <= non_ws <= 12000 else "FAIL"
    report = {
        "story_id": story_id,
        "candidate_path": cfg["candidate"],
        "non_whitespace_characters_excluding_title": non_ws,
        "cjk_characters_excluding_title": cjk,
        "target_non_whitespace_characters": [8000, 12000],
        "word_count_gate": word_gate,
        "sha256": digest,
    }
    (audit_dir / "EXACT_COUNT_AND_HASH_V1.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if word_gate != "PASS":
        return
    formal.parent.mkdir(parents=True, exist_ok=True)
    formal.write_bytes(candidate.read_bytes())
    ready = {
        "story_id": story_id,
        "title": cfg["title"],
        "status": "READY_ACCOUNT_UNASSIGNED",
        "final_text_path": cfg["formal"],
        "sha256": digest,
        "non_whitespace_characters": non_ws,
        "cjk_characters": cjk,
        "account_assignment": "UNASSIGNED",
        "source_candidate": cfg["candidate"],
        "count_report": str((audit_dir / "EXACT_COUNT_AND_HASH_V1.json").relative_to(ROOT)),
    }
    (candidate.parents[1] / "READY_STATUS.json").write_text(
        json.dumps(ready, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: promote_pilot_batch003_speculative.py SS009|SS010")
    main(sys.argv[1])
