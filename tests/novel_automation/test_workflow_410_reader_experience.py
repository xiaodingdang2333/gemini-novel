from __future__ import annotations

import json
import tempfile
from pathlib import Path

from scripts.novel_quality_runtime.reader_experience import (
    reader_experience_ref,
    stage_requires_reader_experience,
    validate_chapter_reader_experience_binding,
    validate_reader_experience_payload,
    validate_stage_reader_experience_file,
)


def stage(version: str = "4.1.0") -> dict:
    return {
        "workflow_version": version,
        "project_id": "demo",
        "stage_id": "VOL01_STAGE01",
        "volume_id": "VOL01",
        "chapter_range": {"from": 1, "to": 10},
    }


def card() -> dict:
    return {
        "schema_version": "1.0",
        "workflow_version": "4.1.0",
        "project_id": "demo",
        "stage_id": "VOL01_STAGE01",
        "volume_id": "VOL01",
        "chapter_range": {"from": 1, "to": 10},
        "core_expectation": {"reader_question": "异常到底从哪里来？", "why_keep_reading": "每个证据都在逼近一个可验证答案。"},
        "expectation_mode": "MYSTERY_INFORMATION_GAP",
        "progression_signals": ["先排除设备故障", "再证明人物记忆并非唯一证据"],
        "emotional_arc": {"start": "好奇", "pressure": "怀疑升级", "intended_payoff": "接近真相的确认感"},
        "stage_payoff": {"resolved": "确认异常真实存在", "reader_reward": "前期不协调线索得到共同解释", "intentionally_left_open": "异常背后的制度原因仍未知"},
        "next_expectation": "既然异常真实存在，谁在维持它？",
        "reaction_design": {"mode": "MULTI_CHARACTER_DIFFERENTIATION", "notes": "人物根据各自知识和关系产生不同判断，不安排统一震惊。"},
        "anti_formula": {"structural_difference_from_recent_stages": "以证据校验而非追逐或打脸推进。", "forced_trope_avoidance": ["不强塞隐藏底牌", "不安排围观者集体震惊"]},
        "status": "READER_EXPERIENCE_LOCKED",
    }


def main() -> None:
    s41 = stage()
    assert stage_requires_reader_experience(s41)
    assert not stage_requires_reader_experience(stage("4.0.0"))
    assert not stage_requires_reader_experience(stage("3.1.4"))
    assert reader_experience_ref(s41) == "L2_读者体验/VOL01_STAGE01.json"
    assert validate_reader_experience_payload(card(), stage=s41, project_id="demo") == []

    broken = card(); broken["chapter_range"] = {"from": 2, "to": 10}
    assert "READER_EXPERIENCE_RANGE_MISMATCH" in validate_reader_experience_payload(broken, stage=s41, project_id="demo")

    with tempfile.TemporaryDirectory() as td:
        project = Path(td); (project / "L2_读者体验").mkdir()
        ref = project / "L2_读者体验/VOL01_STAGE01.json"
        ref.write_text(json.dumps(card(), ensure_ascii=False), encoding="utf-8")
        _, errors = validate_stage_reader_experience_file(project, stage=s41, project_id="demo")
        assert errors == []
        contract = {
            "reader_experience_ref": "L2_读者体验/VOL01_STAGE01.json",
            "stage_payoff_role": "CLUE",
            "reader_state_change_target": "读者第一次确认异常不是单纯设备误差。",
        }
        assert validate_chapter_reader_experience_binding(contract, stage=s41, project=project, project_id="demo") == []
        contract["stage_payoff_role"] = "PUBLIC_COMBAT_PAYOFF"
        assert validate_chapter_reader_experience_binding(contract, stage=s41, project=project, project_id="demo") == []
        contract["stage_payoff_role"] = "METHOD_DISCOVERY"
        assert validate_chapter_reader_experience_binding(contract, stage=s41, project=project, project_id="demo") == []
        contract["stage_payoff_role"] = "CURRENT_ERA_RESONANCE_TERM_COLLISION"
        assert validate_chapter_reader_experience_binding(contract, stage=s41, project=project, project_id="demo") == []
        contract["stage_payoff_role"] = "ALL_SHOCKED"
        assert "CHAPTER_STAGE_PAYOFF_ROLE_INVALID" in validate_chapter_reader_experience_binding(contract, stage=s41, project=project, project_id="demo")
        contract["stage_payoff_role"] = "freeform role"
        assert "CHAPTER_STAGE_PAYOFF_ROLE_INVALID" in validate_chapter_reader_experience_binding(contract, stage=s41, project=project, project_id="demo")

        # 4.0/3.x locked stages remain exempt and require no backfill card.
        assert validate_stage_reader_experience_file(project, stage=stage("4.0.0"), project_id="demo") == (None, [])

    print("workflow 4.1.0 reader-experience regression tests passed")


if __name__ == "__main__":
    main()
