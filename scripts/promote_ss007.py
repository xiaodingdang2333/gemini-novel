from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "short-stories/PILOT_BATCH_003/SS007"
SOURCE = STORY / "草稿/《事故名单上，签字的人是我》_连续正文_V2.md"
COUNT_REPORT = STORY / "audits/EXACT_COUNT_AND_ASSEMBLY_V2.json"
FINAL_QA = STORY / "audits/FINAL_QA_V2.md"
DEST = STORY / "正文/《事故名单上，签字的人是我》_正式正文_V1.md"
MANIFEST = STORY / "audits/FINAL_MANIFEST_V1.json"
PROJECT = STORY / "00_PROJECT.json"
EXPECTED_SHA256 = "9459d38d8c065132ff747e54f259a588804143c4eff908ec5fb6b7f9f853a260"


def main() -> None:
    report = json.loads(COUNT_REPORT.read_text(encoding="utf-8"))
    if report.get("word_count_gate") != "PASS":
        raise SystemExit("word count gate is not PASS")
    if report.get("sha256") != EXPECTED_SHA256:
        raise SystemExit("count report SHA does not match approved SHA")
    if "PASS_FOR_PROMOTION" not in FINAL_QA.read_text(encoding="utf-8"):
        raise SystemExit("final QA is not approved")

    data = SOURCE.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit("source SHA does not match approved SHA")

    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_bytes(data)

    project = json.loads(PROJECT.read_text(encoding="utf-8"))
    project["quality_state"] = "READY_ACCOUNT_UNASSIGNED"
    project["publication_state"] = "READY_NOT_SUBMITTED"
    project["assigned_account"] = "UNASSIGNED"
    project["final_text_path"] = str(DEST.relative_to(ROOT))
    project["final_text_sha256"] = digest
    project["final_non_whitespace_characters"] = report["non_whitespace_characters_excluding_title"]
    project["next_action"] = "draft SS008; do not assign account until SS007-SS010 are all READY"
    PROJECT.write_text(json.dumps(project, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    manifest = {
        "story_id": "SS007",
        "status": "READY_ACCOUNT_UNASSIGNED",
        "final_text_path": str(DEST.relative_to(ROOT)),
        "sha256": digest,
        "non_whitespace_characters": report["non_whitespace_characters_excluding_title"],
        "cjk_characters": report["cjk_characters_excluding_title"],
        "account_assignment": "UNASSIGNED",
        "source_candidate": str(SOURCE.relative_to(ROOT)),
        "count_report": str(COUNT_REPORT.relative_to(ROOT)),
        "final_qa": str(FINAL_QA.relative_to(ROOT)),
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
