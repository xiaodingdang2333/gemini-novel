from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ValidationPlanError(ValueError):
    pass


@dataclass(frozen=True)
class ChapterPlan:
    chapter: str
    draft_path: Path
    task_path: Path
    authorization_path: Path
    required_gates: tuple[str, ...]


def required_gates_for_profile(profile: str) -> tuple[str, ...]:
    common = (
        "chapter_task",
        "write_authorization",
        "length_contract",
        "continuity",
        "character_consistency",
        "creative_craft",
        "source_contamination",
        "originality_risk",
    )
    if profile == "chinese-commercial-fiction":
        return common + ("chinese_readability", "platform_readability")
    if profile == "english-commercial-fiction":
        return common + (
            "grammar_and_mechanics",
            "idiomatic_word_choice_and_collocation",
            "dialogue_naturalness",
            "narrative_rhythm",
            "cultural_and_genre_register",
            "chinese_to_english_transfer_risk",
            "voice_consistency",
            "platform_readability",
        )
    raise ValidationPlanError(f"unsupported validation profile: {profile}")


def build_validation_plan(project_root: Path, manifest: dict[str, Any], chapters: list[Path]) -> list[ChapterPlan]:
    profile = str(manifest["validation_profile"])
    gates = required_gates_for_profile(profile)
    task_dir = project_root / "章节任务"
    auth_dir = project_root / "写作授权"
    plans: list[ChapterPlan] = []
    for draft_path in chapters:
        chapter = draft_path.name[:5]
        task_path = task_dir / f"{chapter}_TASK.json"
        authorization_path = auth_dir / f"{chapter}_WRITE_AUTHORIZATION.json"
        plans.append(ChapterPlan(chapter, draft_path, task_path, authorization_path, gates))
    return plans


def validate_prerequisites(plan: ChapterPlan) -> list[str]:
    reasons: list[str] = []
    if not plan.task_path.is_file():
        reasons.append("CHAPTER_TASK_MISSING")
    if not plan.authorization_path.is_file():
        reasons.append("WRITE_AUTHORIZATION_MISSING")
    return reasons
