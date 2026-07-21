from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "short-stories/PILOT_BATCH_003/SS008"
MID = STORY / "草稿/连续正文_至中点_V1.md"
SUPPLEMENT = STORY / "草稿/公共项目决策与员工选择补强_V2.md"
END = STORY / "草稿/后半段与结尾_V1.md"
OUT = STORY / "草稿/《项目出事那天，合伙人已经成立了新公司》_连续正文_V2.md"
REPORT = STORY / "audits/EXACT_COUNT_AND_ASSEMBLY_V2.json"
FORMAL = STORY / "正文/《项目出事那天，合伙人已经成立了新公司》_正式正文_V1.md"
STATUS = STORY / "READY_STATUS.json"
PROJECT = STORY / "00_PROJECT.json"


def body_without_heading(text: str) -> str:
    lines = text.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines and lines[0].startswith("# "):
        lines.pop(0)
    while lines and not lines[0].strip():
        lines.pop(0)
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    mid = MID.read_text(encoding="utf-8").rstrip() + "\n"
    supplement = body_without_heading(SUPPLEMENT.read_text(encoding="utf-8"))
    ending = body_without_heading(END.read_text(encoding="utf-8"))
    assembled = mid + "\n" + supplement + "\n" + ending
    OUT.write_text(assembled, encoding="utf-8")

    count_source = body_without_heading(assembled)
    non_ws = len(re.sub(r"\s+", "", count_source))
    cjk = len(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]", count_source))
    digest = hashlib.sha256(assembled.encode("utf-8")).hexdigest()
    passed = 8000 <= non_ws <= 12000

    report = {
        "story_id": "SS008",
        "source_files": [
            str(MID.relative_to(ROOT)),
            str(SUPPLEMENT.relative_to(ROOT)),
            str(END.relative_to(ROOT)),
        ],
        "output_file": str(OUT.relative_to(ROOT)),
        "assembly": "verbatim concatenation; duplicate supplement and ending headings removed",
        "non_whitespace_characters_excluding_title": non_ws,
        "cjk_characters_excluding_title": cjk,
        "target_non_whitespace_characters": [8000, 12000],
        "word_count_gate": "PASS" if passed else "FAIL",
        "sha256": digest,
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if not passed:
        return

    FORMAL.parent.mkdir(parents=True, exist_ok=True)
    FORMAL.write_text(assembled, encoding="utf-8")
    formal_digest = hashlib.sha256(FORMAL.read_bytes()).hexdigest()
    if formal_digest != digest:
        raise RuntimeError("formal copy hash mismatch")

    status = {
        "story_id": "SS008",
        "status": "READY_ACCOUNT_UNASSIGNED",
        "final_text_path": str(FORMAL.relative_to(ROOT)),
        "sha256": digest,
        "non_whitespace_characters": non_ws,
        "cjk_characters": cjk,
        "account_assignment": "UNASSIGNED",
        "source_candidate": str(OUT.relative_to(ROOT)),
        "count_report": str(REPORT.relative_to(ROOT)),
        "final_qa": "short-stories/PILOT_BATCH_003/SS008/audits/FINAL_QA_V2.md",
    }
    STATUS.write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    project = json.loads(PROJECT.read_text(encoding="utf-8"))
    project["quality_state"] = "READY_ACCOUNT_UNASSIGNED"
    project["publication_state"] = "READY"
    project["assigned_account"] = "UNASSIGNED"
    project["final_text_path"] = str(FORMAL.relative_to(ROOT))
    project["final_sha256"] = digest
    project["final_non_whitespace_characters"] = non_ws
    project["next_action"] = "hold account assignment until SS007-SS010 are all READY"
    PROJECT.write_text(json.dumps(project, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
