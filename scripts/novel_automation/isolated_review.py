from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .quality_extension_common import (
    ISOLATED_REVIEW_POLICY_VERSION, ChapterInput, _FORBIDDEN_CLAIM_RE, _RESERVED_OUTPUT_KEYS,
    _atomic_write_json, _canonical_sha256, _chapter_range_name, _load_json, _safe_relative,
    _sha256_bytes, _sha256_text,
)
from .workflow_400_cycle import HISTORICAL_REREAD_SECTIONS, LONG_TERM_MEMORY_REF

DEFAULT_MAX_TARGETED_RECHECKS = 3
_CONVERGENCE_STATUSES = {"TARGETED_RECHECK_REQUIRED", "PASS", "MANUAL_ADJUDICATION_REQUIRED"}
_METADATA_BINDING_KEYS = ("review_reason", "range", "batch_sha256", "chapter_sha256", "requirements_sha256")
LEGACY_REVIEW_DIMENSIONS = (
    "promise_delivery",
    "causality_progression",
    "character_agency",
    "subtext_and_reality",
    "ai_texture",
    "non_replaceability",
)
FOUR_ZERO_REVIEW_DIMENSIONS = LEGACY_REVIEW_DIMENSIONS + (
    "long_range_continuity",
    "foreshadowing_and_open_tasks",
    "character_relationship_and_knowledge_consistency",
    "pacing_and_repetition",
    "originality_and_source_contamination",
    "fandom_character_fidelity",
    "chapter_title_quality",
)


def _required_review_dimensions(four_zero_project: bool) -> tuple[str, ...]:
    return FOUR_ZERO_REVIEW_DIMENSIONS if four_zero_project else LEGACY_REVIEW_DIMENSIONS


def _review_trigger(project_root: Path, chapters: list[ChapterInput]) -> tuple[bool, str | None, list[str]]:
    path = project_root / "工程元数据" / "QUALITY_REVIEW_TRIGGER.json"
    if not path.is_file():
        return False, None, []
    try:
        payload = _load_json(path)
    except (OSError, ValueError, json.JSONDecodeError):
        return False, None, ["QUALITY_REVIEW_TRIGGER_INVALID"]
    trigger = payload.get("trigger")
    if trigger not in {"STORY_STAGE_END", "MAJOR_REWRITE"}:
        return False, None, ["QUALITY_REVIEW_TRIGGER_TYPE_INVALID"]
    if payload.get("range") != _chapter_range_name(chapters):
        return False, None, ["QUALITY_REVIEW_TRIGGER_RANGE_MISMATCH"]
    expected = {chapter.chapter: chapter.raw_sha256 for chapter in chapters}
    if payload.get("chapter_sha256") != expected:
        return False, None, ["QUALITY_REVIEW_TRIGGER_SHA_MISMATCH"]
    return True, str(trigger), []


def isolated_review_due(
    *, formal_until: int, candidate_chapters: list[ChapterInput], config: dict[str, Any],
    forced_trigger: bool = False, forced_reason: str | None = None,
) -> tuple[bool, str | None, list[str]]:
    if not config.get("enabled", True) or not candidate_chapters:
        return False, None, []
    candidate_numbers = [chapter.number for chapter in candidate_chapters]
    end = max(candidate_numbers)
    reasons: list[str] = []
    if formal_until == 0 and config.get("opening_review_required"):
        if candidate_numbers != [1, 2, 3]:
            return False, None, ["OPENING_FIRST_BATCH_MUST_BE_EXACTLY_CH001_CH003"]
        return True, "OPENING_CH001_CH003", reasons
    boundaries = sorted({int(value) for value in config.get("initial_boundaries", [10, 20, 30]) if int(value) > 0})
    crossed = [boundary for boundary in boundaries if formal_until < boundary <= end]
    if crossed:
        return True, f"BOUNDARY_CH{crossed[-1]:03d}", reasons
    stable_interval = int(config.get("stable_interval", 20))
    if stable_interval < 1:
        return False, None, ["ISOLATED_REVIEW_STABLE_INTERVAL_INVALID"]
    boundary = max(boundaries or [0]) + stable_interval
    while boundary <= formal_until:
        boundary += stable_interval
    if formal_until < boundary <= end:
        return True, f"STABLE_BOUNDARY_CH{boundary:03d}", reasons
    if forced_trigger:
        return True, forced_reason or "EXPLICIT_TRIGGER", reasons
    return False, None, reasons


def _calibration_receipt(command: str) -> tuple[list[str], dict[str, Any] | None]:
    path_value = os.environ.get("NOVEL_ISOLATED_REVIEW_CALIBRATION_RECEIPT", "").strip()
    if not path_value:
        return ["ISOLATED_REVIEW_CALIBRATION_RECEIPT_NOT_CONFIGURED"], None
    path = Path(path_value)
    if not path.is_file():
        return ["ISOLATED_REVIEW_CALIBRATION_RECEIPT_MISSING"], None
    try:
        payload = _load_json(path)
    except (OSError, ValueError, json.JSONDecodeError):
        return ["ISOLATED_REVIEW_CALIBRATION_RECEIPT_INVALID"], None
    reasons: list[str] = []
    if payload.get("schema_version") != "1.0" or payload.get("result") != "PASS":
        reasons.append("ISOLATED_REVIEW_CALIBRATION_NOT_PASS")
    if payload.get("reviewer_command_sha256") != _sha256_text(command):
        reasons.append("ISOLATED_REVIEW_CALIBRATION_COMMAND_MISMATCH")
    if int(payload.get("cases_total", 0)) < 6 or int(payload.get("cases_passed", 0)) < 5:
        reasons.append("ISOLATED_REVIEW_CALIBRATION_CASES_INSUFFICIENT")
    if payload.get("order_swap_stable") is not True:
        reasons.append("ISOLATED_REVIEW_CALIBRATION_ORDER_UNSTABLE")
    executor = payload.get("executor")
    if not isinstance(executor, str) or not executor.strip():
        reasons.append("ISOLATED_REVIEW_CALIBRATION_EXECUTOR_MISSING")
    return reasons, payload


def _combined_batch_sha(chapters: list[ChapterInput]) -> str:
    return _canonical_sha256({chapter.chapter: chapter.raw_sha256 for chapter in chapters})


def _safe_context_ref(project_root: Path, ref: str) -> Path | None:
    if not ref or Path(ref).is_absolute() or ".." in Path(ref).parts:
        return None
    candidate = (project_root / ref).resolve()
    if project_root.resolve() not in candidate.parents:
        return None
    return candidate if candidate.is_file() else None


def _find_optional_context(
    project_root: Path,
    *,
    chapters: list[ChapterInput],
    receipt_directory: str,
    four_zero_project: bool,
    formal_directory: str = "正文",
) -> list[Path]:
    candidates = [
        project_root / "工程元数据/CREATIVE_CORE.json", project_root / "工程元数据/BOOK_PROMISE.json",
        project_root / "工程元数据/BOOK_VOICE_CARD.json", project_root / "工程元数据/PUBLICATION_PACKAGE.json",
        project_root / "工程元数据/CONTINUITY_STATE.json", project_root / "工程元数据/长期记忆.json",
        project_root / "工程元数据/批次工作记忆.json", project_root / "全书总纲.md",
        project_root / "工程元数据/FIRST_100K_STORY_ENGINE.json",
        project_root / "L1_卷层/CURRENT_VOLUME.json",
        project_root / "发布资料/简介.md", project_root / "发布资料/书名与作者.md",
    ]
    if four_zero_project:
        long_memory_path = project_root / LONG_TERM_MEMORY_REF
        if long_memory_path.is_file():
            try:
                long_memory = _load_json(long_memory_path)
            except (OSError, ValueError, json.JSONDecodeError):
                long_memory = {}
            history = long_memory.get("history_index") if isinstance(long_memory, dict) else None
            if isinstance(history, list):
                refs = {
                    str(ref)
                    for row in history if isinstance(row, dict)
                    and str(row.get("section") or "") in HISTORICAL_REREAD_SECTIONS
                    for ref in (row.get("chapter_refs") or [])
                    if isinstance(ref, str)
                }
                formal_root = project_root / formal_directory
                for chapter in sorted(refs):
                    matches = sorted(formal_root.glob(f"{chapter}_*.md"))
                    if len(matches) == 1:
                        candidates.append(matches[0])

        state_path = project_root / "工程元数据/PROJECT_STATE.json"
        if state_path.is_file():
            candidates.append(state_path)
            try:
                state = _load_json(state_path)
            except (OSError, ValueError, json.JSONDecodeError):
                state = {}
            for key in ("current_volume_ref", "current_story_stage_ref"):
                resolved = _safe_context_ref(project_root, str(state.get(key) or ""))
                if resolved is not None:
                    candidates.append(resolved)
            stage_id = str(state.get("current_story_stage_id") or "")
            if stage_id:
                experience = project_root / "L2_读者体验" / f"{stage_id}.json"
                if experience.is_file():
                    candidates.append(experience)
        candidates.append(project_root / "工程元数据/QUALITY_REVIEW_STATE.json")
        if chapters:
            title_gate_ref = project_root / receipt_directory / f"CHAPTER_TITLE_GATE_{_chapter_range_name(chapters)}.json"
            candidates.append(title_gate_ref)
            previous_end = chapters[0].number - 1
            if previous_end >= 10:
                previous_start = previous_end - 9
                previous_range = f"CH{previous_start:03d}_CH{previous_end:03d}"
                audit_root = project_root / receipt_directory
                candidates.extend([
                    audit_root / f"ISOLATED_CODEX_REVIEW_{previous_range}.json",
                    audit_root / f"ISOLATED_WEB_REVIEW_{previous_range}.json",
                ])
    result: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        if not candidate.is_file() or candidate.stat().st_size > 300_000:
            continue
        ref = _safe_relative(project_root, candidate)
        if ref in seen:
            continue
        seen.add(ref)
        result.append(candidate)
    return result


def _review_instruction(
    *, review_reason: str, requirements_present: bool, review_mode: str = "FULL_REVIEW",
    changed_chapters: list[str] | None = None, targeted_round: int | None = None,
    max_targeted_rechecks: int | None = None, four_zero_project: bool = False,
) -> str:
    priority = "项目级要求是本书的最高创作与质量要求；与通用创作建议冲突时，以项目级要求为准。" if requirements_present else "本项目没有额外项目级要求。"
    dimensions = "、".join(_required_review_dimensions(four_zero_project))
    base = f"""# 隔离式商业小说审稿任务

你只能依据本目录中的匿名正文和白名单上下文审稿。四点一零版沿用四点零零的十章审稿模型，白名单可以包含长期记忆、批次工作记忆、总纲、当前卷、当前故事阶段与对应读者体验卡；它们用于检查几十章跨度的设定、伏笔、任务、人物关系和知识边界。发现长期记忆中的历史疑点时，只能根据白名单提供的相关旧章定向复核，不得自由浏览仓库或其他小说。

触发原因：{review_reason}

{priority}

不可被项目要求覆盖的底线：不得抄袭或复制受保护内容；不得伪造真人、平台、服务器或模型执行结果；回执必须绑定当前正文哈希；不得绕过Git并发、远端前进、原子晋升、强推限制或公开发布授权。

必须完整检查以下维度：{dimensions}。
"""
    if four_zero_project:
        base += """

## 四点一零/四点零零十章强审附加要求

当前资料包中的十章完整正文是本轮直接审查对象。长期记忆、批次工作记忆、总纲、当前卷、当前故事阶段和上一轮十章审核结论是长程一致性依据。
必须同时检查人物状态和关系、人物知识边界、未完成任务、未回收伏笔、重要承诺、重大因果链、节奏拖沓或冲刺失衡、重复套路、爽点与承诺兑现、原创风险、来源污染、机械化文字，以及同人项目适用时的人物还原度。

若资料包包含 `L2_读者体验` 阶段体验卡，必须在现有 promise_delivery 与 pacing_and_repetition 维度内完成期待—兑现账：明确本阶段让读者期待什么、通过哪些实质信号推进、当前十章兑现了什么、哪些问题有充分因果理由延后、读者看完后知道/相信/担心/判断发生了什么变化，以及下一期待是否自然。不得强迫所有题材使用隐藏底牌、打脸、围观震惊或每章反转模板。
若资料包包含 `工程元数据/FIRST_100K_STORY_ENGINE.json`，必须把它当作前10万字剧情密度硬约束，在 causality_progression 与 pacing_and_repetition 中逐章检查：每章除增加知识外是否还改变了故事状态；是否出现连续两章以上以实验、查资料、看记录、解释规则为主体却没有实质事件；规则证明是否依附真实事件而非独立成章；外部人物/世界是否能主动制造压力；十章内是否有多个实质兑现而不只是铺垫。若某章删掉后只会少知道一条设定而人物目标、关系、风险、资源、线索控制权和外部局势都不变，应视为剧情推进不足；若连续出现此类章节，pacing_and_repetition 不得 PASS。
chapter_title_quality（章节标题质量）是强制维度：必须把当前十章标题单独作为目录并排审查，再回看对应完整正文，检查标题是否真实抓住本章值得记忆的事件/冲突/异常/反差/结果，是否具有区分度与点击欲，长短与句式是否自然错落，是否出现摘要腔、会议纪要腔、连续同模板、标题党或严重剧透。标题问题不能被其他维度高质量抵消。
如果正文无独立问题而仅标题失败，minimal_revision 只能要求修改标题，不得要求重写已经通过的正文。
若当前节点同时是卷末，不得请求新增服务器智能审核，应把卷末深审范围并入本次审核。
若当前节点是第一百章、第二百章等百章边界，不得请求新增服务器智能审核，应把本次升级为全书级审计，重点检查主线漂移、开篇承诺、长期伏笔、人物关系、世界规则、重大任务、重复套路和结局可达性。
只允许依据白名单资料形成结论；如果白名单中包含由长期记忆索引选出的旧章节原文，可用它们做定向历史复核，不得自行扩大读取范围。
"""
    if review_mode == "TARGETED_RECHECK":
        changed = "、".join(changed_chapters or []) or "（无）"
        base += f"""

## 定向复核模式

这是第 {targeted_round} / {max_targeted_rechecks} 轮 TARGETED_RECHECK，不是新的 FULL_REVIEW。`PRIOR_ISOLATED_REVIEW.json` 中的 findings 是上一轮已经封闭的审稿问题集合；本轮首要任务是逐项判断这些问题在当前正文中是否已经解决。

本轮正文发生变化的章节仅为：{changed}。

收敛规则：
1. 禁止重新从头自由扫描整批正文并挖掘上一轮已经存在、但上一轮没有提出的新问题。
2. 已经 PASS 的维度不得无理由重新打开。只有当本轮改动直接造成清晰的新回归时，才允许新增 finding。
3. 新增 finding 必须位于本轮发生变化的章节，并且必须是本轮修改直接造成的回归；不能把旧稿中早已存在但上一轮漏掉的问题当作新问题。
4. 禁止为了修复当前文本而倒推、发明或补写此前并不存在的培训、资质、器械能力、人物经历、历史事实或作者解释。若正文当前条件不足，应要求修改当前可见文本，而不是虚构前史。
5. 若上一轮 findings 均已解决，且本轮修改没有产生直接回归，应返回 PASS，不得为了“再保险”继续追加改稿要求。
6. 仍需修改时，只保留未解决的旧问题和本轮修改直接造成的回归，并给出最小修改范围。
"""
    base += """

只允许输出严格JSON。顶层结果只能是 PASS、TARGETED_REVISION_REQUIRED 或 BLOCKED。每个问题必须指出章节、位置、短证据、影响、最小修改范围和必须保留的优点。禁止给爆款概率、签约概率、百分比、打分或虚构真人读者意见。不得直接修改正文。
"""
    return base


def _current_metadata(*, chapters: list[ChapterInput], requirements: dict[str, Any], review_reason: str) -> dict[str, Any]:
    return {
        "review_reason": review_reason,
        "range": _chapter_range_name(chapters),
        "batch_sha256": _combined_batch_sha(chapters),
        "chapter_sha256": {chapter.chapter: chapter.raw_sha256 for chapter in chapters},
        "requirements_sha256": requirements.get("requirements_sha256"),
    }


def _build_review_packet(
    *, project_root: Path, chapters: list[ChapterInput], requirements: dict[str, Any], review_reason: str,
    receipt_directory: str, temp_root: Path, review_mode: str = "FULL_REVIEW",
    prior_review: dict[str, Any] | None = None, targeted_round: int | None = None,
    max_targeted_rechecks: int | None = None, changed_chapters: list[str] | None = None,
    four_zero_project: bool = False, formal_directory: str = "正文",
) -> dict[str, Any]:
    text_parts = [f"\n\n<!-- {chapter.chapter} -->\n\n{chapter.text.strip()}\n" for chapter in chapters]
    (temp_root / "ANONYMIZED_TEXT.md").write_text("".join(text_parts), encoding="utf-8")
    (temp_root / "REVIEW_INSTRUCTION.md").write_text(_review_instruction(
        review_reason=review_reason,
        requirements_present=not requirements.get("is_empty", True),
        review_mode=review_mode,
        changed_chapters=changed_chapters,
        targeted_round=targeted_round,
        max_targeted_rechecks=max_targeted_rechecks,
        four_zero_project=four_zero_project,
    ), encoding="utf-8")
    context_files: list[dict[str, str]] = []
    for source in _find_optional_context(
        project_root,
        chapters=chapters,
        receipt_directory=receipt_directory,
        four_zero_project=four_zero_project,
        formal_directory=formal_directory,
    ):
        target_name = "CONTEXT_" + re.sub(r"[^A-Za-z0-9._-]", "_", _safe_relative(project_root, source))
        target = temp_root / target_name
        target.write_bytes(source.read_bytes())
        context_files.append({"source_ref": _safe_relative(project_root, source), "packet_file": target_name, "sha256": _sha256_bytes(target.read_bytes())})
    requirement_texts = []
    for row in requirements.get("source_files", []):
        source = project_root / row["path"]
        requirement_texts.append(f"\n\n## {row['path']}\n\n{source.read_text(encoding='utf-8-sig')}\n")
    (temp_root / "PROJECT_REQUIREMENTS.md").write_text("".join(requirement_texts), encoding="utf-8")
    if review_mode == "TARGETED_RECHECK":
        if prior_review is None:
            raise ValueError("TARGETED_RECHECK_PRIOR_REVIEW_REQUIRED")
        _atomic_write_json(temp_root / "PRIOR_ISOLATED_REVIEW.json", prior_review)
    metadata = {
        "schema_version": "1.0", "policy_version": ISOLATED_REVIEW_POLICY_VERSION,
        **_current_metadata(chapters=chapters, requirements=requirements, review_reason=review_reason),
        "requirements_present": not requirements.get("is_empty", True), "context_files": context_files,
        "historical_prose_refs": [
            row["source_ref"] for row in context_files
            if str(row.get("source_ref") or "").startswith(f"{formal_directory.rstrip('/')}/CH")
        ],
        "review_profile": "FOUR_ZERO_TEN_CHAPTER" if four_zero_project else "LEGACY",
        "review_mode": review_mode,
        "targeted_recheck_round": targeted_round if review_mode == "TARGETED_RECHECK" else None,
        "max_targeted_rechecks": max_targeted_rechecks if review_mode == "TARGETED_RECHECK" else None,
        "changed_chapters": list(changed_chapters or []) if review_mode == "TARGETED_RECHECK" else [],
        "prior_batch_sha256": prior_review.get("batch_sha256") if prior_review is not None else None,
        "repository_material_excluded": ["chapter_task_cards", "write_authorizations", "web_review_receipts", "market_sample_text", "git_history", "other_novels", "author_explanations"],
    }
    _atomic_write_json(temp_root / "PACKET_METADATA.json", metadata)
    return metadata


def _walk_forbidden_output(value: Any, path: str = "$") -> list[str]:
    reasons: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).lower() in _RESERVED_OUTPUT_KEYS:
                reasons.append(f"ISOLATED_REVIEW_FORBIDDEN_SCORE_FIELD:{path}.{key}")
            reasons.extend(_walk_forbidden_output(item, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            reasons.extend(_walk_forbidden_output(item, f"{path}[{index}]"))
    elif isinstance(value, str) and _FORBIDDEN_CLAIM_RE.search(value):
        reasons.append(f"ISOLATED_REVIEW_FORBIDDEN_PROBABILITY_CLAIM:{path}")
    return reasons


def _validate_isolated_payload(
    *, payload: dict[str, Any], metadata: dict[str, Any], calibration: dict[str, Any],
    four_zero_project: bool = False,
) -> list[str]:
    reasons: list[str] = []
    allowed = {"schema_version", "reviewer_type", "executor", "context_isolation", "repository_access", "review_reason", "range", "batch_sha256", "chapter_sha256", "requirements_sha256", "result", "dimensions", "findings", "completed_at"}
    if set(payload) - allowed or payload.get("schema_version") != "1.0": reasons.append("ISOLATED_REVIEW_SCHEMA_INVALID")
    if payload.get("reviewer_type") != "SERVER_CODEX_CONTEXT_ISOLATED": reasons.append("ISOLATED_REVIEW_REVIEWER_TYPE_INVALID")
    if payload.get("executor") != calibration.get("executor"): reasons.append("ISOLATED_REVIEW_EXECUTOR_NOT_CALIBRATED")
    if payload.get("context_isolation") is not True or payload.get("repository_access") is not False: reasons.append("ISOLATED_REVIEW_CONTEXT_ISOLATION_NOT_ATTESTED")
    for key in _METADATA_BINDING_KEYS:
        if payload.get(key) != metadata.get(key): reasons.append(f"ISOLATED_REVIEW_{key.upper()}_MISMATCH")
    result = payload.get("result")
    if result not in {"PASS", "TARGETED_REVISION_REQUIRED", "BLOCKED"}: reasons.append("ISOLATED_REVIEW_RESULT_INVALID")
    required_dimensions = set(_required_review_dimensions(four_zero_project))
    dimensions = payload.get("dimensions")
    if not isinstance(dimensions, dict) or set(dimensions) != required_dimensions:
        reasons.append("ISOLATED_REVIEW_DIMENSIONS_INVALID"); dimensions = {}
    blocked_dimension = False
    for name in required_dimensions:
        row = dimensions.get(name)
        if not isinstance(row, dict) or set(row) - {"result", "findings"}:
            reasons.append(f"ISOLATED_REVIEW_DIMENSION_SCHEMA_INVALID:{name}"); continue
        if row.get("result") not in {"PASS", "WARNING", "BLOCKED"}: reasons.append(f"ISOLATED_REVIEW_DIMENSION_RESULT_INVALID:{name}")
        blocked_dimension = blocked_dimension or row.get("result") == "BLOCKED"
        if not isinstance(row.get("findings"), list): reasons.append(f"ISOLATED_REVIEW_DIMENSION_FINDINGS_INVALID:{name}")
    findings = payload.get("findings")
    if not isinstance(findings, list):
        reasons.append("ISOLATED_REVIEW_FINDINGS_INVALID")
    else:
        for index, finding in enumerate(findings):
            required = {"severity", "chapter", "location", "evidence", "reason", "minimal_revision", "preserve"}
            if not isinstance(finding, dict) or not required.issubset(finding) or any(not isinstance(finding.get(key), str) or not finding[key].strip() for key in required):
                reasons.append(f"ISOLATED_REVIEW_FINDING_SCHEMA_INVALID:{index}")
    if result == "PASS" and blocked_dimension: reasons.append("ISOLATED_REVIEW_RESULT_INCONSISTENT")
    reasons.extend(_walk_forbidden_output(payload))
    try:
        parsed = datetime.fromisoformat(str(payload.get("completed_at")).replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed > datetime.now(timezone.utc): raise ValueError
    except (TypeError, ValueError): reasons.append("ISOLATED_REVIEW_COMPLETED_AT_INVALID")
    return list(dict.fromkeys(reasons))


def _load_receipt(path: Path) -> tuple[dict[str, Any] | None, list[str]]:
    if not path.is_file():
        return None, []
    try:
        payload = _load_json(path)
    except (OSError, ValueError, json.JSONDecodeError):
        return None, ["ISOLATED_REVIEW_EXISTING_RECEIPT_INVALID"]
    return payload, []


def _existing_isolated_review(
    *, path: Path, metadata: dict[str, Any], calibration: dict[str, Any], four_zero_project: bool = False,
) -> tuple[dict[str, Any] | None, list[str]]:
    payload, reasons = _load_receipt(path)
    if payload is None:
        return None, reasons
    reasons = _validate_isolated_payload(
        payload=payload, metadata=metadata, calibration=calibration, four_zero_project=four_zero_project,
    )
    return (None, reasons) if reasons else (payload, [])


def _prior_review_for_recheck(
    *, path: Path, current_metadata: dict[str, Any], calibration: dict[str, Any],
    four_zero_project: bool = False,
) -> tuple[dict[str, Any] | None, list[str]]:
    payload, reasons = _load_receipt(path)
    if payload is None:
        return None, reasons
    prior_metadata = {key: payload.get(key) for key in _METADATA_BINDING_KEYS}
    validation = _validate_isolated_payload(
        payload=payload, metadata=prior_metadata, calibration=calibration, four_zero_project=four_zero_project,
    )
    if validation:
        return None, ["ISOLATED_REVIEW_PRIOR_RECEIPT_INVALID", *validation]
    stable_keys = ("review_reason", "range", "requirements_sha256")
    if any(payload.get(key) != current_metadata.get(key) for key in stable_keys):
        return None, []
    prior_sha = payload.get("chapter_sha256")
    current_sha = current_metadata.get("chapter_sha256")
    if not isinstance(prior_sha, dict) or not isinstance(current_sha, dict) or set(prior_sha) != set(current_sha):
        return None, []
    if payload.get("batch_sha256") == current_metadata.get("batch_sha256"):
        return None, []
    if payload.get("result") not in {"PASS", "TARGETED_REVISION_REQUIRED"}:
        return None, []
    return payload, []


def _changed_chapters(prior_review: dict[str, Any], current_metadata: dict[str, Any]) -> list[str]:
    prior = prior_review.get("chapter_sha256") or {}
    current = current_metadata.get("chapter_sha256") or {}
    return sorted(chapter for chapter, sha in current.items() if prior.get(chapter) != sha)


def _max_targeted_rechecks() -> int:
    raw = os.environ.get("NOVEL_ISOLATED_REVIEW_MAX_TARGETED_RECHECKS", "").strip()
    if not raw:
        return DEFAULT_MAX_TARGETED_RECHECKS
    try:
        value = int(raw)
    except ValueError:
        return DEFAULT_MAX_TARGETED_RECHECKS
    return value if value >= 1 else DEFAULT_MAX_TARGETED_RECHECKS


def _convergence_path(*, project_root: Path, receipt_directory: str, range_name: str) -> Path:
    return project_root / receipt_directory / f"ISOLATED_REVIEW_CONVERGENCE_{range_name}.json"


def _convergence_identity(metadata: dict[str, Any]) -> dict[str, Any]:
    return {
        "review_reason": metadata.get("review_reason"),
        "range": metadata.get("range"),
        "requirements_sha256": metadata.get("requirements_sha256"),
    }


def _load_convergence_state(*, path: Path, metadata: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    if not path.is_file():
        return None, []
    try:
        payload = _load_json(path)
    except (OSError, ValueError, json.JSONDecodeError):
        return None, ["ISOLATED_REVIEW_CONVERGENCE_STATE_INVALID"]
    if payload.get("schema_version") != "1.0":
        return None, ["ISOLATED_REVIEW_CONVERGENCE_STATE_INVALID"]
    identity = _convergence_identity(metadata)
    if any(payload.get(key) != value for key, value in identity.items()):
        return None, []
    status = payload.get("status")
    completed = payload.get("targeted_rechecks_completed")
    maximum = payload.get("max_targeted_rechecks")
    if status not in _CONVERGENCE_STATUSES or not isinstance(completed, int) or completed < 0 or not isinstance(maximum, int) or maximum < 1:
        return None, ["ISOLATED_REVIEW_CONVERGENCE_STATE_INVALID"]
    for key in ("initial_batch_sha256", "last_batch_sha256", "last_receipt_sha256"):
        if not isinstance(payload.get(key), str) or not payload[key].strip():
            return None, ["ISOLATED_REVIEW_CONVERGENCE_STATE_INVALID"]
    return payload, []


def _new_convergence_state(
    *, metadata: dict[str, Any], prior_review: dict[str, Any], receipt_path: Path,
    maximum: int, status: str = "TARGETED_RECHECK_REQUIRED",
) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        **_convergence_identity(metadata),
        "initial_batch_sha256": prior_review.get("batch_sha256"),
        "last_batch_sha256": prior_review.get("batch_sha256"),
        "last_receipt_sha256": _sha256_bytes(receipt_path.read_bytes()),
        "targeted_rechecks_completed": 0,
        "max_targeted_rechecks": maximum,
        "status": status,
        "changed_chapters": [],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def _write_convergence_state(path: Path, state: dict[str, Any]) -> None:
    state = dict(state)
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    _atomic_write_json(path, state)


def _manual_adjudication(state: dict[str, Any], path: Path) -> tuple[list[str], None]:
    state = dict(state)
    state["status"] = "MANUAL_ADJUDICATION_REQUIRED"
    _write_convergence_state(path, state)
    return ["ISOLATED_REVIEW_MANUAL_ADJUDICATION_REQUIRED"], None


def _validate_targeted_output(payload: dict[str, Any], changed_chapters: list[str], prior_review: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    allowed_chapters = set(changed_chapters)
    for finding in prior_review.get("findings") or []:
        if isinstance(finding, dict) and isinstance(finding.get("chapter"), str):
            allowed_chapters.add(finding["chapter"])
    findings = payload.get("findings") or []
    for finding in findings:
        if isinstance(finding, dict) and finding.get("chapter") not in allowed_chapters:
            reasons.append(f"ISOLATED_REVIEW_TARGETED_FINDING_OUTSIDE_CONVERGENCE_SCOPE:{finding.get('chapter')}")
    if payload.get("result") == "TARGETED_REVISION_REQUIRED" and not findings:
        reasons.append("ISOLATED_REVIEW_TARGETED_RESULT_WITHOUT_FINDINGS")
    return list(dict.fromkeys(reasons))


def _evidence(*, project_root: Path, receipt_path: Path, payload: dict[str, Any], review_reason: str) -> dict[str, Any]:
    return {
        "ref": _safe_relative(project_root, receipt_path),
        "sha256": _sha256_bytes(receipt_path.read_bytes()),
        "result": payload.get("result"),
        "review_reason": review_reason,
        "executor": payload.get("executor"),
    }


def run_isolated_review(
    *, project_root: Path, chapters: list[ChapterInput], requirements: dict[str, Any],
    receipt_directory: str, review_reason: str, four_zero_project: bool = False,
    formal_directory: str = "正文",
) -> tuple[list[str], dict[str, Any] | None]:
    command = os.environ.get("NOVEL_ISOLATED_REVIEW_COMMAND", "").strip()
    if not command:
        return ["ISOLATED_REVIEW_COMMAND_NOT_CONFIGURED"], None
    calibration_reasons, calibration = _calibration_receipt(command)
    if calibration_reasons or calibration is None:
        return calibration_reasons, None

    range_name = _chapter_range_name(chapters)
    receipt_path = project_root / receipt_directory / f"ISOLATED_CODEX_REVIEW_{range_name}.json"
    metadata = _current_metadata(chapters=chapters, requirements=requirements, review_reason=review_reason)
    convergence_path = _convergence_path(project_root=project_root, receipt_directory=receipt_directory, range_name=range_name)
    maximum = _max_targeted_rechecks()

    existing, exact_reasons = _existing_isolated_review(
        path=receipt_path, metadata=metadata, calibration=calibration, four_zero_project=four_zero_project,
    )
    if existing is not None:
        evidence = _evidence(project_root=project_root, receipt_path=receipt_path, payload=existing, review_reason=review_reason)
        if existing.get("result") == "PASS":
            state, state_reasons = _load_convergence_state(path=convergence_path, metadata=metadata)
            if state_reasons:
                return state_reasons, None
            if state is not None and state.get("status") != "PASS":
                state = dict(state)
                state["status"] = "PASS"
                _write_convergence_state(convergence_path, state)
            return [], evidence
        if existing.get("result") == "TARGETED_REVISION_REQUIRED":
            state, state_reasons = _load_convergence_state(path=convergence_path, metadata=metadata)
            if state_reasons:
                return state_reasons, None
            if state is None:
                state = _new_convergence_state(metadata=metadata, prior_review=existing, receipt_path=receipt_path, maximum=maximum)
                _write_convergence_state(convergence_path, state)
            if state.get("status") == "MANUAL_ADJUDICATION_REQUIRED" or int(state.get("targeted_rechecks_completed", 0)) >= int(state.get("max_targeted_rechecks", maximum)):
                state = dict(state)
                state["status"] = "MANUAL_ADJUDICATION_REQUIRED"
                _write_convergence_state(convergence_path, state)
                return ["ISOLATED_REVIEW_MANUAL_ADJUDICATION_REQUIRED"], evidence
            return ["ISOLATED_REVIEW_TARGETED_REVISION_REQUIRED"], evidence
        return [f"ISOLATED_REVIEW_{existing.get('result')}"], evidence

    # Hash mismatches are expected after prose revision. Structural receipt errors are not.
    non_binding_exact_errors = {
        reason for reason in exact_reasons
        if reason.startswith("ISOLATED_REVIEW_BATCH_SHA256_MISMATCH")
        or reason.startswith("ISOLATED_REVIEW_CHAPTER_SHA256_MISMATCH")
    }
    unexpected_exact_errors = [reason for reason in exact_reasons if reason not in non_binding_exact_errors]
    if unexpected_exact_errors and receipt_path.is_file():
        prior_probe, prior_probe_reasons = _prior_review_for_recheck(
            path=receipt_path, current_metadata=metadata, calibration=calibration,
            four_zero_project=four_zero_project,
        )
        if prior_probe is None and prior_probe_reasons:
            return prior_probe_reasons, None

    prior_review, prior_reasons = _prior_review_for_recheck(
        path=receipt_path, current_metadata=metadata, calibration=calibration,
        four_zero_project=four_zero_project,
    )
    if prior_reasons:
        return prior_reasons, None

    review_mode = "FULL_REVIEW"
    changed_chapters: list[str] = []
    targeted_round: int | None = None
    state: dict[str, Any] | None = None
    if prior_review is not None:
        changed_chapters = _changed_chapters(prior_review, metadata)
        if not changed_chapters:
            return ["ISOLATED_REVIEW_PRIOR_BATCH_RELATION_INVALID"], None
        state, state_reasons = _load_convergence_state(path=convergence_path, metadata=metadata)
        if state_reasons:
            return state_reasons, None
        if state is None:
            state = _new_convergence_state(metadata=metadata, prior_review=prior_review, receipt_path=receipt_path, maximum=maximum)
            _write_convergence_state(convergence_path, state)
        if state.get("status") == "MANUAL_ADJUDICATION_REQUIRED":
            return ["ISOLATED_REVIEW_MANUAL_ADJUDICATION_REQUIRED"], None
        stored_maximum = int(state.get("max_targeted_rechecks", maximum))
        completed_rounds = int(state.get("targeted_rechecks_completed", 0))
        if completed_rounds >= stored_maximum:
            return _manual_adjudication(state, convergence_path)
        review_mode = "TARGETED_RECHECK"
        targeted_round = completed_rounds + 1
        maximum = stored_maximum
    else:
        stale_state, state_reasons = _load_convergence_state(path=convergence_path, metadata=metadata)
        if state_reasons:
            return state_reasons, None
        if stale_state is not None and stale_state.get("status") == "MANUAL_ADJUDICATION_REQUIRED":
            return ["ISOLATED_REVIEW_MANUAL_ADJUDICATION_REQUIRED"], None

    with tempfile.TemporaryDirectory(prefix="novel-isolated-review-") as temp:
        temp_root = Path(temp)
        packet_metadata = _build_review_packet(
            project_root=project_root, chapters=chapters, requirements=requirements,
            review_reason=review_reason, receipt_directory=receipt_directory, temp_root=temp_root,
            review_mode=review_mode, prior_review=prior_review, targeted_round=targeted_round,
            max_targeted_rechecks=maximum, changed_chapters=changed_chapters,
            four_zero_project=four_zero_project, formal_directory=formal_directory,
        )
        timeout = int(os.environ.get("NOVEL_ISOLATED_REVIEW_TIMEOUT_SECONDS", "900"))
        try:
            completed = subprocess.run(
                shlex.split(command), cwd=temp_root,
                input=json.dumps({"schema_version": "1.0", "packet_files": sorted(path.name for path in temp_root.iterdir()), "output_contract": "STRICT_JSON_STDOUT"}, ensure_ascii=False),
                text=True, capture_output=True, timeout=timeout, check=False,
                env={**os.environ, "NOVEL_ISOLATED_PACKET_DIR": str(temp_root)},
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return [f"ISOLATED_REVIEW_EXECUTOR_ERROR:{type(exc).__name__}"], None
        if completed.returncode != 0:
            return [f"ISOLATED_REVIEW_EXECUTOR_EXIT:{completed.returncode}"], None
        try:
            payload = json.loads(completed.stdout)
            if not isinstance(payload, dict):
                raise ValueError
        except (json.JSONDecodeError, ValueError):
            return ["ISOLATED_REVIEW_EXECUTOR_INVALID_JSON"], None
        validation_reasons = _validate_isolated_payload(
            payload=payload, metadata=packet_metadata, calibration=calibration,
            four_zero_project=four_zero_project,
        )
        if review_mode == "TARGETED_RECHECK":
            validation_reasons.extend(_validate_targeted_output(payload, changed_chapters, prior_review or {}))
        if validation_reasons:
            return list(dict.fromkeys(validation_reasons)), None
        _atomic_write_json(receipt_path, payload)

    evidence = _evidence(project_root=project_root, receipt_path=receipt_path, payload=payload, review_reason=review_reason)
    if review_mode == "TARGETED_RECHECK" and state is not None and targeted_round is not None:
        state = dict(state)
        prior_changed = [
            str(chapter)
            for chapter in (state.get("changed_chapters") or [])
            if isinstance(chapter, str)
        ]
        cumulative_changed = sorted(set(prior_changed).union(changed_chapters))
        state.update({
            "last_batch_sha256": metadata["batch_sha256"],
            "last_receipt_sha256": evidence["sha256"],
            "targeted_rechecks_completed": targeted_round,
            "changed_chapters": cumulative_changed,
        })
        if payload["result"] == "PASS":
            state["status"] = "PASS"
            _write_convergence_state(convergence_path, state)
            return [], evidence
        if payload["result"] == "TARGETED_REVISION_REQUIRED":
            if targeted_round >= maximum:
                state["status"] = "MANUAL_ADJUDICATION_REQUIRED"
                _write_convergence_state(convergence_path, state)
                return ["ISOLATED_REVIEW_MANUAL_ADJUDICATION_REQUIRED"], evidence
            state["status"] = "TARGETED_RECHECK_REQUIRED"
            _write_convergence_state(convergence_path, state)
            return ["ISOLATED_REVIEW_TARGETED_REVISION_REQUIRED"], evidence
        _write_convergence_state(convergence_path, state)
        return [f"ISOLATED_REVIEW_{payload['result']}"], evidence

    if payload["result"] == "TARGETED_REVISION_REQUIRED":
        state = _new_convergence_state(metadata=metadata, prior_review=payload, receipt_path=receipt_path, maximum=maximum)
        _write_convergence_state(convergence_path, state)
        return ["ISOLATED_REVIEW_TARGETED_REVISION_REQUIRED"], evidence
    return ([], evidence) if payload["result"] == "PASS" else ([f"ISOLATED_REVIEW_{payload['result']}"], evidence)
