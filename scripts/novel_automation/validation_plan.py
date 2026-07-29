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
    length_contract_path: Path
    required_gates: tuple[str, ...]
    artifact_errors: tuple[str, ...] = ()
    retrospective_import: bool = False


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


DEFAULT_ARTIFACT_LAYOUT: dict[str, dict[str, list[str]]] = {
    "task": {"directories": ["章节任务"], "patterns": ["{chapter}_TASK.json"]},
    "authorization": {
        "directories": ["写作授权"],
        "patterns": ["{chapter}_WRITE_AUTHORIZATION.json"],
    },
    "length_contract": {
        "directories": ["章节合同"],
        "patterns": ["{chapter}_LENGTH_CONTRACT.json"],
    },
    "review_receipt": {
        "directories": ["章节审查"],
        "patterns": ["{chapter}_SEMANTIC_REVIEW.json"],
    },
}


def _safe_artifact_candidate(project_root: Path, directory: str, pattern: str, chapter: str) -> Path:
    if Path(directory).is_absolute() or ".." in Path(directory).parts:
        raise ValidationPlanError("ARTIFACT_DIRECTORY_PATH_TRAVERSAL")
    try:
        filename = pattern.format(chapter=chapter)
    except (KeyError, ValueError, IndexError) as exc:
        raise ValidationPlanError("ARTIFACT_PATTERN_INVALID") from exc
    filename_path = Path(filename)
    candidate = Path(directory) / filename_path
    if candidate.is_absolute() or ".." in candidate.parts or len(filename_path.parts) != 1:
        raise ValidationPlanError("ARTIFACT_PATTERN_PATH_TRAVERSAL")
    resolved = (project_root / candidate).resolve()
    if project_root.resolve() not in resolved.parents:
        raise ValidationPlanError("ARTIFACT_RESOLUTION_ESCAPES_PROJECT")
    return resolved


def resolve_chapter_artifact(
    project_root: Path,
    chapter: str,
    layout: dict[str, Any] | None,
    artifact_type: str,
    *,
    strict_unique: bool = False,
) -> Path:
    """Resolve one explicitly configured chapter artifact without fuzzy search."""
    config = (layout or {}).get(artifact_type) or DEFAULT_ARTIFACT_LAYOUT[artifact_type]
    directories = config.get("directories")
    patterns = config.get("patterns")
    if not isinstance(directories, list) or not isinstance(patterns, list):
        raise ValidationPlanError(f"ARTIFACT_LAYOUT_INVALID:{artifact_type}")
    candidates = [
        _safe_artifact_candidate(project_root, str(directory), str(pattern), chapter)
        for directory in directories
        for pattern in patterns
    ]
    existing = [path for path in candidates if path.is_file()]
    if not existing:
        return candidates[0]
    contents = {path.read_bytes() for path in existing}
    if strict_unique and len(existing) > 1:
        refs = ",".join(str(path.relative_to(project_root)) for path in existing)
        raise ValidationPlanError(f"AMBIGUOUS_ARTIFACT:{artifact_type}:{chapter}:{refs}")
    if len(contents) > 1:
        refs = ",".join(str(path.relative_to(project_root)) for path in existing)
        raise ValidationPlanError(f"AMBIGUOUS_ARTIFACT:{artifact_type}:{chapter}:{refs}")
    return existing[0]


def _is_retrospective_chapter(manifest: dict[str, Any], chapter: str) -> bool:
    config = manifest.get("retrospective_import")
    if not isinstance(config, dict) or config.get("enabled") is not True:
        return False
    through = config.get("through_chapter")
    if not isinstance(through, int) or through < 1:
        raise ValidationPlanError("RETROSPECTIVE_IMPORT_THROUGH_CHAPTER_INVALID")
    if config.get("prewrite_authorization_claimed") is not False:
        raise ValidationPlanError("RETROSPECTIVE_IMPORT_PREWRITE_CLAIM_FORBIDDEN")
    if config.get("approval_source") != "CHAPTER_REVIEW_RECEIPT":
        raise ValidationPlanError("RETROSPECTIVE_IMPORT_APPROVAL_SOURCE_INVALID")
    return int(chapter[2:]) <= through


def build_validation_plan(project_root: Path, manifest: dict[str, Any], chapters: list[Path]) -> list[ChapterPlan]:
    profile = str(manifest["validation_profile"])
    gates = required_gates_for_profile(profile)
    layout = manifest.get("artifact_layout")
    plans: list[ChapterPlan] = []
    for draft_path in chapters:
        chapter = draft_path.name[:5]
        retrospective = _is_retrospective_chapter(manifest, chapter)
        errors: list[str] = []
        paths: list[Path] = []
        for artifact_type in ("task", "authorization", "length_contract"):
            try:
                paths.append(resolve_chapter_artifact(project_root, chapter, layout, artifact_type))
            except ValidationPlanError as exc:
                errors.append(str(exc))
                paths.append(project_root / "__missing__" / chapter)
        plans.append(ChapterPlan(
            chapter,
            draft_path,
            paths[0],
            paths[1],
            paths[2],
            gates,
            tuple(errors),
            retrospective,
        ))
    return plans


def validate_prerequisites(plan: ChapterPlan) -> list[str]:
    reasons: list[str] = list(plan.artifact_errors)
    if plan.retrospective_import:
        return reasons
    if not plan.task_path.is_file():
        reasons.append("CHAPTER_TASK_MISSING")
    if not plan.authorization_path.is_file():
        reasons.append("WRITE_AUTHORIZATION_MISSING")
    return reasons
