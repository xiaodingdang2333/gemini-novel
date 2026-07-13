#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Focused regression checks for the project-scoped Creative Craft gate."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from common import git_blob_sha
from creative_craft import scan_degradation, validate_range


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def profile() -> dict:
    return {
        "schema_version": "1.0",
        "profile_id": "FIXTURE_CREATIVE_CRAFT_V1",
        "status": "ACTIVE",
        "applies_from_chapter": 1,
        "migration": {"mode": "NEW_BOOK", "baseline_policy": "NOT_APPLICABLE"},
        "source_policy": {"method": "INDEPENDENT_FUNCTIONAL_SYNTHESIS", "no_source_text_reuse": True},
        "reader_promise": {
            "genre_promise": "用明确承诺验证故事类型。",
            "emotional_core": "角色在有限选择中承担代价。",
            "reader_delivery": "每章以具体场景交付转折。",
            "relationship_engine": "关系变化必须经过互动压力。",
        },
        "genre_delivery_card": {
            "reader_expectations": "清晰因果和情绪回报。",
            "story_specific_expression": "通过现场选择完成交付。",
            "prohibited_drift": "不得用说明书代替场景。",
        },
        "character_voice_card": {
            "narrative_distance": "贴近主角的有限视角。",
            "protagonist_agency": "主角主动做出有代价的选择。",
            "relationship_boundary": "关系推进遵守边界。",
        },
        "review_policy": {
            "sequential_lenses": ["architecture", "character_relationship", "prose_emotion", "continuity"],
            "hard_failures_block": True,
            "high_risk_requires_revision": True,
            "medium_low_record_and_window_audit": True,
            "max_revision_rounds": 3,
        },
        "audit_cadence": {"five_chapter_interval": 5, "ten_chapter_interval": 10, "arc_end_review": True},
        "contract_requirements": [
            "reader_promise", "emotional_start", "emotional_turn", "relationship_beat",
            "genre_delivery", "scene_texture", "anti_repeat_delta",
        ],
    }


def review_receipt(chapter_no: int, blob_sha: str, profile_sha: str) -> dict:
    chapter = f"CH{chapter_no:03d}"
    return {
        "gate": "CREATIVE_CRAFT_CHAPTER_REVIEW_V1",
        "chapter": chapter,
        "formal_blob_sha": blob_sha,
        "profile_id": "FIXTURE_CREATIVE_CRAFT_V1",
        "profile_blob_sha": profile_sha,
        "contract_ref": f"章节合同/CONTRACT_{chapter}.md",
        "result": "PASS",
        "evidence_complete": True,
        "review_sequence": [
            {"lens": "architecture", "result": "PASS", "evidence": {
                "chapter_function": "ADVANCE", "promise_delivery": "主角当场做出选择。", "causal_progress": "选择改变了下一场景的条件。",
            }},
            {"lens": "character_relationship", "result": "PASS", "evidence": {
                "character_pressure": "主角必须在时间限制内判断。", "agency_evidence": "她先拒绝捷径再自行承担后果。",
                "relationship_beat": {"applicability": "REQUIRED", "before": "彼此不信任。", "pressure_or_interaction": "共同处理失误。", "after": "允许有限协作。"},
            }},
            {"lens": "prose_emotion", "result": "PASS", "evidence": {
                "emotional_start": "戒备。", "emotional_turn": "她看见对方留下的证据。", "scene_texture": "雨水、手指和门锁共同承载压力。",
            }},
            {"lens": "continuity", "result": "PASS", "evidence": {
                "inherited_facts_checked": "前章限制仍然有效。", "state_change": "可用证据增加一项。", "open_debt": "仍要核实证据来源。",
            }},
        ],
        "findings": [],
        "degradation_report_ref": f"audits/CREATIVE_CRAFT_DEGRADATION_{chapter}.json",
    }


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="creative-craft-") as directory:
        root = Path(directory)
        project = root / "novels" / "fixture"
        formal = project / "正文"
        formal.mkdir(parents=True)
        chapter = formal / "第001章_雨里的证据.md"
        chapter.write_text(
            "# 第001章 雨里的证据\n\n"
            "雨声压着铁门，林岚把湿透的纸条按在掌心。她本可以把钥匙交给别人，却先把门锁重新扣上。\n\n"
            "对方没有催她，只把伞往她这边偏了一点。林岚看见纸条上的时间，决定先去找失主，再承担迟到的后果。\n",
            encoding="utf-8",
        )
        write_json(project / "工程元数据" / "PROJECT_LAYOUT.json", {
            "formal_dir": "正文",
            "quality_gate_registry_path": "工程元数据/QUALITY_GATE_REGISTRY.json",
            "chapter_filename_patterns": ["^第(?P<num>\\d{1,4})章.*\\.md$"],
            "chapter_title_detection": {"remove_first_nonblank_line_when_matches": ["^#\\s*第?\\s*\\d+\\s*章"]},
        })
        profile_path = project / "工程元数据" / "CREATIVE_CRAFT_PROFILE.json"
        write_json(profile_path, profile())
        profile_sha = git_blob_sha(profile_path, root)
        (project / "章节合同").mkdir(parents=True)
        (project / "章节合同" / "CONTRACT_CH001.md").write_text(
            "\n".join([
                "reader_promise：主角在雨中作出判断。", "emotional_start：戒备。", "emotional_turn：看见时间。",
                "relationship_beat：有限协作。", "genre_delivery：证据改变责任。", "scene_texture：雨声与铁门。", "anti_repeat_delta：不用对话结案。",
            ]),
            encoding="utf-8",
        )
        layout = json.loads((project / "工程元数据" / "PROJECT_LAYOUT.json").read_text(encoding="utf-8"))
        scan = scan_degradation(project, root, layout, 1)
        assert scan["result"] == "PASS", scan
        scan_path = project / "audits" / "CREATIVE_CRAFT_DEGRADATION_CH001.json"
        write_json(scan_path, scan)
        blob_sha = git_blob_sha(chapter, root)
        receipt = review_receipt(1, blob_sha, profile_sha)
        review_path = project / "audits" / "CREATIVE_CRAFT_CH001_R1.json"
        write_json(review_path, receipt)
        write_json(project / "工程元数据" / "CREATIVE_CRAFT_AUDIT_REGISTRY.json", {
            "schema_version": "1.0", "profile_id": "FIXTURE_CREATIVE_CRAFT_V1", "profile_blob_sha": profile_sha, "audits": [],
        })
        registry = {"chapters": {"CH001": {"creative_craft_gate": {
            "profile_id": "FIXTURE_CREATIVE_CRAFT_V1", "profile_blob_sha": profile_sha,
            "review_ref": "audits/CREATIVE_CRAFT_CH001_R1.json", "blob_sha": blob_sha,
            "result": "PASS", "evidence_complete": True,
        }}}}
        write_json(project / "工程元数据" / "QUALITY_GATE_REGISTRY.json", registry)
        passed = validate_range(project, root, 1, 1)
        assert passed["result"] == "PASS", passed

        for number in range(2, 6):
            current = formal / f"第{number:03d}章_不同的选择.md"
            current.write_text(
                f"# 第{number:03d}章 不同的选择\n\n"
                f"第{number}次钟声落下时，林岚把编号为{number}的纸条折进袖口。她先处理眼前的人，再决定承担新的迟到。\n\n"
                f"门外的风把雨伞吹偏，对方没有替她下结论，只等她把这次选择说清。\n",
                encoding="utf-8",
            )
            (project / "章节合同" / f"CONTRACT_CH{number:03d}.md").write_text(
                "\n".join([
                    "reader_promise：这次选择有可见后果。", "emotional_start：戒备。", "emotional_turn：编号改变。",
                    "relationship_beat：有限协作。", "genre_delivery：证据改变责任。", "scene_texture：风声与雨伞。", "anti_repeat_delta：选择对象不同。",
                ]),
                encoding="utf-8",
            )
            current_blob = git_blob_sha(current, root)
            current_scan = scan_degradation(project, root, layout, number)
            assert current_scan["result"] == "PASS", current_scan
            write_json(project / "audits" / f"CREATIVE_CRAFT_DEGRADATION_CH{number:03d}.json", current_scan)
            write_json(project / "audits" / f"CREATIVE_CRAFT_CH{number:03d}_R1.json", review_receipt(number, current_blob, profile_sha))
            registry["chapters"][f"CH{number:03d}"] = {"creative_craft_gate": {
                "profile_id": "FIXTURE_CREATIVE_CRAFT_V1", "profile_blob_sha": profile_sha,
                "review_ref": f"audits/CREATIVE_CRAFT_CH{number:03d}_R1.json", "blob_sha": current_blob,
                "result": "PASS", "evidence_complete": True,
            }}
        write_json(project / "工程元数据" / "QUALITY_GATE_REGISTRY.json", registry)
        missing_five_audit = validate_range(project, root, 5, 5)
        assert missing_five_audit["result"] == "FAIL" and any("FIVE_CHAPTER_AUDIT_MISSING" in item for item in missing_five_audit["blocking_reasons"]), missing_five_audit
        audit_blob_set = [
            {"chapter": f"CH{number:03d}", "blob_sha": registry["chapters"][f"CH{number:03d}"]["creative_craft_gate"]["blob_sha"]}
            for number in range(1, 6)
        ]
        five_review = project / "audits" / "CREATIVE_CRAFT_FIVE_CHAPTER_CH001_CH005.json"
        write_json(five_review, {"result": "PASS", "reviewed": "all five chapters"})
        write_json(project / "工程元数据" / "CREATIVE_CRAFT_AUDIT_REGISTRY.json", {
            "schema_version": "1.0", "profile_id": "FIXTURE_CREATIVE_CRAFT_V1", "profile_blob_sha": profile_sha,
            "audits": [{
                "audit_id": "FIXTURE_FIVE_CHAPTER", "type": "FIVE_CHAPTER", "from_chapter": 1, "to_chapter": 5,
                "result": "PASS", "review_ref": "audits/CREATIVE_CRAFT_FIVE_CHAPTER_CH001_CH005.json",
                "chapter_blob_set": audit_blob_set, "medium_low_risks_reviewed": [], "follow_up_actions": [],
            }],
        })
        passed_five_audit = validate_range(project, root, 5, 5)
        assert passed_five_audit["result"] == "PASS", passed_five_audit

        receipt["findings"] = [{"risk": "HIGH", "code": "ADJACENT_REUSE", "disposition": "RESOLVED_NOW"}]
        write_json(review_path, receipt)
        high_risk = validate_range(project, root, 1, 1)
        assert high_risk["result"] == "FAIL" and any("UNRESOLVED_HIGH" in item for item in high_risk["blocking_reasons"]), high_risk

        profile_path.unlink()
        missing_profile = validate_range(project, root, 1, 1)
        assert missing_profile["result"] == "FAIL" and any("PROFILE_MISSING" in item for item in missing_profile["blocking_reasons"]), missing_profile

    print("creative craft selftest: PASS")


if __name__ == "__main__":
    main()
