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
from .workflow_400_cycle import HISTORICAL_REREAD_SECTIONS, LONG_TERM_MEMORY_REF, REQUIRED_LONG_TERM_SECTIONS

DEFAULT_MAX_TARGETED_RECHECKS = 3
_CONVERGENCE_STATUSES = {"TARGETED_RECHECK_REQUIRED", "PASS", "MANUAL_ADJUDICATION_REQUIRED"}
_METADATA_BINDING_KEYS = (
    "review_reason", "range", "batch_sha256", "chapter_sha256", "requirements_sha256",
    "review_policy_sha256", "review_runtime_sha256", "review_instruction_contract_sha256",
    "review_context_sha256", "review_contract_sha256",
)
_FORBIDDEN_STRUCTURAL_SIGNATURES = {
    "DISCOVER_TEST_DATA_EXPLAIN_SUMMARIZE",
    "PLAN_STRESS_TEST_LOOPHOLE_RULE_RETEST",
    "CLUE_VERIFY_LIMIT_CONCLUSION_ARCHIVE_NEXT",
}
_ANALYSIS_DOMINANT_MODES = {
    "TRAINING_EXPERIMENT", "RULE_VALIDATION", "INVESTIGATION_EVIDENCE", "PRODUCT_PROCESS",
}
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
    from scripts.novel_quality_runtime.calibrate_isolated_reviewer import native_runtime_hashes
    native_hashes = native_runtime_hashes(command)
    if native_hashes is not None and payload.get("native_runtime_sha256") != native_hashes:
        reasons.append("ISOLATED_REVIEW_CALIBRATION_NATIVE_RUNTIME_CHANGED")
    if int(payload.get("cases_total", 0)) < 10 or int(payload.get("cases_passed", 0)) < 10:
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


def _legacy_rewrite_pending_from(project_root: Path) -> int | None:
    state_path = project_root / "工程元数据/PROJECT_STATE.json"
    if not state_path.is_file():
        return None
    try:
        state = _load_json(state_path)
        value = int(state.get("legacy_rewrite_pending_from", 0) or 0)
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return None
    return value if value > 0 else None


def _filtered_long_term_memory_bytes(project_root: Path, source: Path) -> bytes:
    pending_from = _legacy_rewrite_pending_from(project_root)
    if pending_from is None:
        return source.read_bytes()
    try:
        payload = _load_json(source)
    except (OSError, ValueError, json.JSONDecodeError):
        return source.read_bytes()
    history = payload.get("history_index")
    if not isinstance(history, list):
        return source.read_bytes()

    kept_rows: list[dict[str, Any]] = []
    kept_items: dict[str, set[str]] = {section: set() for section in REQUIRED_LONG_TERM_SECTIONS}
    for row in history:
        if not isinstance(row, dict):
            continue
        section = str(row.get("section") or "")
        item = str(row.get("memory_item") or "")
        refs = []
        for ref in row.get("chapter_refs") or []:
            text = str(ref)
            if len(text) == 5 and text.startswith("CH") and text[2:].isdigit():
                if int(text[2:]) < pending_from:
                    refs.append(text)
        if section in kept_items and item and refs:
            kept = dict(row)
            kept["chapter_refs"] = list(dict.fromkeys(refs))
            kept_rows.append(kept)
            kept_items[section].add(item)

    filtered = dict(payload)
    for section in REQUIRED_LONG_TERM_SECTIONS:
        filtered[section] = [
            item for item in (payload.get(section) or [])
            if str(item) in kept_items[section]
        ]
    filtered["history_index"] = kept_rows
    filtered["review_context_rewrite_filter"] = {
        "legacy_rewrite_pending_from": f"CH{pending_from:03d}",
        "continuity_authoritative_through": f"CH{pending_from - 1:03d}",
        "future_legacy_memory_excluded": True,
        "future_legacy_prose_excluded": True,
        "note": "目标边界之后的旧正式稿仍保存在仓库，但处于用户授权的历史重写范围，不能反向约束当前重写窗口。",
    }
    return (json.dumps(filtered, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _context_source_bytes(project_root: Path, source: Path) -> bytes:
    if _safe_relative(project_root, source) == LONG_TERM_MEMORY_REF:
        return _filtered_long_term_memory_bytes(project_root, source)
    return source.read_bytes()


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
        project_root / "工程元数据/RECENT_APPROVED_CONTEXT.json",
        project_root / "工程元数据/开局设计/LONGFORM_OPENING_DESIGN.json",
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
                pending_from = _legacy_rewrite_pending_from(project_root)
                refs = {
                    str(ref)
                    for row in history if isinstance(row, dict)
                    and str(row.get("section") or "") in HISTORICAL_REREAD_SECTIONS
                    for ref in (row.get("chapter_refs") or [])
                    if isinstance(ref, str)
                    and (
                        pending_from is None
                        or not (len(str(ref)) == 5 and str(ref).startswith("CH") and str(ref)[2:].isdigit())
                        or int(str(ref)[2:]) < pending_from
                    )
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
            pending_from = _legacy_rewrite_pending_from(project_root)
            volume_ref = _safe_context_ref(project_root, str(state.get("current_volume_ref") or ""))
            if volume_ref is not None:
                candidates.append(volume_ref)
                if volume_ref.suffix.lower() == ".json":
                    try:
                        volume_pointer = _load_json(volume_ref)
                        current_volume = volume_pointer.get("current_volume") or {}
                        plan_ref = current_volume.get("plan_ref") if isinstance(current_volume, dict) else None
                    except (OSError, ValueError, json.JSONDecodeError):
                        plan_ref = None
                    if not isinstance(plan_ref, str) or not plan_ref:
                        raise ValueError("ISOLATED_REVIEW_CURRENT_VOLUME_PLAN_REF_MISSING")
                    volume_plan = _safe_context_ref(project_root, plan_ref)
                    if volume_plan is None or not volume_plan.is_file():
                        raise ValueError("ISOLATED_REVIEW_CURRENT_VOLUME_PLAN_REF_INVALID")
                    candidates.append(volume_plan)

            stage_ref = _safe_context_ref(project_root, str(state.get("current_story_stage_ref") or ""))
            include_stage = stage_ref is not None
            if include_stage and pending_from is not None:
                try:
                    stage_payload = _load_json(stage_ref)
                    chapter_range = stage_payload.get("chapter_range") if isinstance(stage_payload, dict) else None
                    stage_from = int((chapter_range or {}).get("from", 0) or 0)
                except (OSError, ValueError, TypeError, json.JSONDecodeError):
                    stage_from = 0
                if stage_from >= pending_from > 0:
                    include_stage = False
            if include_stage and stage_ref is not None:
                candidates.append(stage_ref)

            stage_id = str(state.get("current_story_stage_id") or "")
            if stage_id and include_stage:
                experience = project_root / "L2_读者体验" / f"{stage_id}.json"
                if experience.is_file():
                    candidates.append(experience)
        candidates.append(project_root / "工程元数据/QUALITY_REVIEW_STATE.json")
        if chapters:
            title_gate_ref = project_root / receipt_directory / f"CHAPTER_TITLE_GATE_{_chapter_range_name(chapters)}.json"
            candidates.append(title_gate_ref)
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


def _review_profile(chapters: list[ChapterInput], four_zero_project: bool, review_reason: str = "") -> str:
    if not four_zero_project:
        return "LEGACY"
    if review_reason == "EDITORIAL_READINESS_BEFORE_SUBMISSION":
        return "FOUR_X_EDITORIAL"
    if review_reason.startswith("CROSS_WINDOW_"):
        return "FOUR_X_CROSS_WINDOW"
    # 4.2.0 uses a five-chapter cadence, but a re-chaptered terminal window can
    # legitimately contain fewer than five chapters. Such a 1–5 chapter local
    # batch is still a current-workflow review; it must never fall back to the
    # historical 4.0/4.1 ten-chapter compatibility profile.
    if 1 <= len(chapters) <= 5:
        return "FOUR_X_FIVE_CHAPTER"
    return "FOUR_ZERO_TEN_CHAPTER"


def _blocking_structural_chapters(metadata: dict[str, Any]) -> set[str]:
    expected = list(metadata.get("chapter_sha256") or {})
    reason = str(metadata.get("review_reason") or "")
    if reason.startswith("FORMAL_EDIT_REVALIDATION:"):
        match = re.search(r"(?:^|:)EDITABLE_(CH\d{3})(?::|_|$)", reason)
        if match is not None and match.group(1) in expected:
            return {match.group(1)}
        return set(expected)
    if not reason.startswith("CROSS_WINDOW_"):
        return set(expected)
    match = re.search(r"(?:^|_)EDITABLE_(CH\d{3})_(CH\d{3})(?:_|$)", reason)
    if match is None:
        return set(expected)
    start = int(match.group(1)[2:])
    end = int(match.group(2)[2:])
    if start > end:
        start, end = end, start
    editable = {
        chapter for chapter in expected
        if re.fullmatch(r"CH\d{3}", chapter) and start <= int(chapter[2:]) <= end
    }
    return editable or set(expected)


def _review_instruction(
    *, review_reason: str, requirements_present: bool, review_mode: str = "FULL_REVIEW",
    changed_chapters: list[str] | None = None, targeted_round: int | None = None,
    max_targeted_rechecks: int | None = None, four_zero_project: bool = False,
    review_profile: str = "LEGACY",
) -> str:
    priority = "项目级要求是本书的最高创作与质量要求；与通用创作建议冲突时，以项目级要求为准。" if requirements_present else "本项目没有额外项目级要求。"
    dimensions = "、".join(_required_review_dimensions(four_zero_project))
    if review_profile == "FOUR_X_FIVE_CHAPTER":
        cadence = "4.2.0 当前流程采用每五章一个服务器独立审稿批次"
    elif review_profile == "FOUR_X_CROSS_WINDOW":
        cadence = "4.2.1 当前流程的跨窗口结构强审，直接审查最近最多二十章的整体结构"
    elif review_profile == "FOUR_X_EDITORIAL":
        cadence = "4.2.1 投稿前商业编辑审查：连续阅读开篇、风险中段和结尾"
    else:
        cadence = "当前资料包按其声明的历史兼容审稿范围执行"
    base = f"""# 隔离式商业小说审稿任务

你只能依据本目录中的匿名正文和白名单上下文审稿。{cadence}。白名单可以包含长期记忆、批次工作记忆、总纲、当前卷、当前故事阶段与对应读者体验卡；它们用于检查几十章跨度的设定、伏笔、任务、人物关系和知识边界。发现长期记忆中的历史疑点时，只能根据白名单提供的相关旧章定向复核，不得自由浏览仓库或其他小说。

触发原因：{review_reason}

{priority}

不可被项目要求覆盖的底线：不得抄袭或复制受保护内容；不得伪造真人、平台、服务器或模型执行结果；回执必须绑定当前正文哈希；候选正文不得在服务器 PASS 前写入 Git；审核通过后的 Git 提交必须保持远端前进、精确字节绑定、禁止强推，并保持公开发布需单独授权。

必须完整检查以下维度：{dimensions}。
"""
    if review_reason.startswith("FORMAL_EDIT_REVALIDATION:"):
        match = re.search(r"(?:^|:)EDITABLE_(CH\d{3})(?::|_|$)", review_reason)
        editable = match.group(1) if match else "UNKNOWN"
        base += f"""

## 已发布正式章精确复审范围

这是对已经人工批准并进入 main 的正式历史章做显式解锁后的精确复审。当前唯一允许整改、也唯一允许以普通质量问题阻断本轮的章节是：{editable}。
同一资料包中的其他章节全部属于 HUMAN_APPROVED_FROZEN_CONTEXT，只用于检查这次修改是否破坏连续性、人物状态、知识边界和前后因果。除生产元信息泄漏、来源污染/抄袭、或这次修改直接造成的明确新回归等不可冻结硬底线外，不得因为其他冻结章节原有的普通文风、节奏、承诺兑现、局部因果或措辞问题返回 TARGETED_REVISION_REQUIRED；此类问题只能作为 advisory 写入维度说明。
finding 的 minimal_revision 必须限定在 {editable}；若问题只能通过修改其他冻结章解决，本轮应说明需要另行显式解锁，但不得因此要求自动改动其他章节。
"""
    if four_zero_project and review_profile == "FOUR_X_EDITORIAL":
        base += """
## 4.2.1 投稿前编辑审查
这是连续章节阅读和整稿绑定的投稿前审查，不是签约保证。
必须评估前十章的具体追读动力、人物自主性、情感触发、差异化、
连续场景的疲劳程度、中段的冲突变式和结尾的兑现。
对说明/调查/训练的重复必须给出连续章节证据。
只要存在严重拖沓、重复说明、人物僵硬或者缺乏实质兑现，不得PASS。
"""
    if four_zero_project and review_profile == "FOUR_X_FIVE_CHAPTER":
        base += """

## 4.2.0 五章服务器强审附加要求

当前资料包中的本批完整正文是本轮直接审查对象。标准批次为五章；如果历史重切分、合章或阶段收束后只剩 1–4 章尾批，这仍属于 4.2.0 当前流程的本地强审，不得切回历史十章兼容审查，也不得因为“不足十章/不足五章”本身判 BLOCK。长期记忆、批次工作记忆、总纲、当前卷和当前故事阶段是长程一致性依据。FULL_REVIEW 不读取上一轮局部质量 PASS 结论，避免旧结论对本轮形成锚定。
必须同时检查人物状态和关系、人物知识边界、未完成任务、未回收伏笔、重要承诺、重大因果链、节奏拖沓或冲刺失衡、重复套路、爽点与承诺兑现、原创风险、来源污染、机械化文字，以及同人项目适用时的人物还原度。

必须完成逐章 structural_audit。结构判断看“读者实际经历的章法”，不能看表面变量是否变化：不同训练项目、不同客户、不同线索、不同数字，不自动构成结构变化。以下三类连续循环是明确高风险模式：
1. 修炼实验报告化：发现/假设 → 测试 → 数据 → 解释 → 总结或再测；
2. 产品经理/服务设计案例化：方案 → 压测/用户验证 → 漏洞 → 新规则/清单 → 复测；
3. 调查卷宗/证据链化：线索 → 核验 → 限定可得结论 → 记录/归档 → 下一线索。
如果当前五章主要靠这些循环推进，即使每章变量、地点或对象不同，也不得以“功能不同”为理由 PASS。必须检查外部事件是否主动打断主角自设流程、人物关系/目标/资源/风险是否产生不可逆变化、是否有真正兑现而非只增加知识。
正文与生产系统必须硬隔离：CHxxx、批次边界、审核/审稿、晋级/正式入库、门禁、批次工作记忆、审核回执等生产元信息一旦进入小说正文，必须报告，不能被其他优点抵消。

若资料包包含 `L2_读者体验` 阶段体验卡，必须在现有 promise_delivery 与 pacing_and_repetition 维度内完成期待—兑现账：明确本阶段让读者期待什么、通过哪些实质信号推进、当前五章兑现了什么、哪些问题有充分因果理由延后、读者看完后知道/相信/担心/判断发生了什么变化，以及下一期待是否自然。不得强迫所有题材使用隐藏底牌、打脸、围观震惊或每章反转模板。
若资料包包含 `工程元数据/FIRST_100K_STORY_ENGINE.json`，必须把它当作前10万字剧情密度硬约束，在 causality_progression 与 pacing_and_repetition 中逐章检查：每章除增加知识外是否还改变了故事状态；是否出现连续两章以上以实验、查资料、看记录、解释规则为主体却没有实质事件；规则证明是否依附真实事件而非独立成章；外部人物/世界是否能主动制造压力；五章内是否有足够的实质推进和兑现而不只是铺垫。若某章删掉后只会少知道一条设定而人物目标、关系、风险、资源、线索控制权和外部局势都不变，应视为剧情推进不足；若连续出现此类章节，pacing_and_repetition 不得 PASS。
chapter_title_quality（章节标题质量）是强制维度：必须把当前五章标题单独作为目录并排审查，再回看对应完整正文。章节标题首先是读者进入本章前的“钩子/框架”，不是本章结束后的摘要。优先检查：标题在读前是否留下一个具体未闭合信息（问题、异常物件、人物原话、反差、冲突、人物选择或鲜明意象）；读完后是否会对标题产生更完整的理解（delayed click）；是否真实抓住本章最值得记忆的具体锚点；是否具有区分度、点击欲和目录记忆点；是否控制剧透和标题党。必须明确识别“正确但无聊”的标题：例如把正文结果改写成“X终于发生了 / X一起响了 / X换了人 / X绑着Y / X都贴着Z”这类事后陈述，即使每章主语、数字、物件、长度不同，也仍可能是同一种总结句法。长度不同、数字不同、物件不同不等于句式或钩子多样。若五章中四章及以上共享完整陈述/总结句家族，或共享“前半句，后半句”的逗号双分句家族，chapter_title_quality 必须判 FAIL / TARGETED_REVISION_REQUIRED。若五章中三章及以上主要只是事后概括正文结果，且没有足够的异常、反差、悬念、对白、人物选择或鲜明意象钩子，同样不得 PASS。标题应尽量“提出本章的问题而不是提前写出本章的答案”；只有在作者有明确叙事目的时才允许故意剧透结果。标题问题不能被其他维度高质量抵消。
如果正文无独立问题而仅标题失败，minimal_revision 只能要求修改标题，不得要求重写已经通过的正文。
若当前节点同时是卷末，不得请求新增服务器智能审核，应把卷末深审范围并入本次审核。
若当前节点是第一百章、第二百章等百章边界，不得请求新增服务器智能审核，应把本次升级为全书级审计，重点检查主线漂移、开篇承诺、长期伏笔、人物关系、世界规则、重大任务、重复套路和结局可达性。
只允许依据白名单资料形成结论；如果白名单中包含由长期记忆索引选出的旧章节原文，可用它们做定向历史复核，不得自行扩大读取范围。
"""
    elif four_zero_project and review_profile == "FOUR_X_CROSS_WINDOW":
        base += """

## 4.2.0 跨窗口结构强审

这是独立于五章局部强审的长程门禁。直接审查资料包中的最近最多二十章完整正文，重点不是逐句润色，而是检查多个五章窗口拼在一起后是否仍然是一部持续推进的小说。

必须重点检查：
1. 主线是否持续前进，是否出现多个五章各自合格、整体却原地打转；
2. 是否跨窗口重复同一种发动机、冲突结构或解决结构；
3. 主角目标、人物关系、资源、风险、线索控制权和外部局势是否形成累计且不可逆的变化；
4. 人物成长是否反复归零，角色是否只是换场景重复同一功能；
5. 伏笔、任务、承诺是否长期只开不收，或兑现密度明显不足；
6. FIRST_100K_STORY_ENGINE 是否仍然成立，前十万字是否出现连续铺垫、报告化、案例化、卷宗化；
7. 读者期待—推进—兑现链是否跨窗口成立；
8. 五章局部审可能看不出的宏观重复、主线漂移和结构疲劳。

若发现问题，finding 必须指出涉及的章节范围和最小整改范围；不得因为问题跨章就要求无差别重写整段。若整体结构成立，应 PASS。不得重复要求已在五章局部审解决的普通语病和单章细节。

跨窗口审核不是对已经人工批准章节重新开审。review_reason 中 EDITABLE_CHxxx_CHyyy 标出的当前五章才是本轮可整改范围；此前已经人工批准并进入 main 的章节全部视为 HUMAN_APPROVED_FROZEN_CONTEXT，只允许作为连续性和结构背景读取，不得要求修改其正文、标题或重新取得普通质量 PASS。若仅在冻结历史中发现普通文风、措辞、节奏或局部结构问题，只能作为非阻断 advisory 记录，不能单独触发 TARGETED_REVISION_REQUIRED。若冻结历史造成的长程问题在当前可编辑五章中已经再次出现、被放大或使当前五章无法成立，finding 必须把最小整改范围限定在 EDITABLE 五章，优先用向前修复解决。若确实只能通过改动冻结历史解决，则不得自动改章，应返回需要显式人工解冻的说明，由用户另行授权。
"""
    elif four_zero_project:
        base += """

## 历史 4.0/4.1 十章兼容强审

当前资料包属于旧十章流程兼容路径。按十章完整范围检查长程一致性、结构重复、标题质量、人物关系与知识边界；不得把旧十章兼容路径误写成当前 4.2.0 的新生产规则。
"""
    if review_mode == "TARGETED_RECHECK":
        changed = "、".join(changed_chapters or []) or "（无）"
        base += f"""

## 定向复核模式

这是第 {targeted_round} / {max_targeted_rechecks} 轮 TARGETED_RECHECK，不是新的 FULL_REVIEW。`PRIOR_ISOLATED_REVIEW.json` 中的 findings 是上一轮已经封闭的审稿问题集合；本轮首要任务是逐项判断这些问题在当前正文中是否已经解决。

本轮正文发生变化的章节仅为：{changed}。

收敛规则：
1. 一般问题仍以上一轮 findings 为收敛范围，不得借复核无限扩张普通审稿意见。
2. 不可冻结的硬底线例外：无论上一轮是否漏报、章节本轮是否修改，正文生产元信息泄漏、叙事/生产世界混入、连续知识型空转，以及 structural_audit 发现的修炼实验报告化、产品/服务设计案例化、调查卷宗/证据链化宏观同构，都必须重新检查；发现后必须新增 HARD finding，不能因为上一轮 PASS 而忽略。
3. 已经 PASS 的普通维度只有在本轮改动直接造成清晰新回归时才重新打开；上述不可冻结硬底线不受此限制。
4. 新增普通 finding 必须位于本轮变化章节；新增 HARD finding 可以位于未改章节，但必须属于上述不可冻结硬底线，且给出明确原文证据。
5. 禁止为了修复当前文本而倒推、发明或补写此前并不存在的培训、资质、器械能力、人物经历、历史事实或作者解释。若正文当前条件不足，应要求修改当前可见文本，而不是虚构前史。
6. 若上一轮 findings 均已解决，且本轮没有直接回归或不可冻结硬底线问题，应返回 PASS，不得为了再保险继续追加普通改稿要求。
7. 仍需修改时，只保留未解决旧问题、直接回归以及不可冻结硬底线问题，并给出最小修改范围。
"""
    base += """

只允许输出严格JSON。顶层结果只能是 PASS、TARGETED_REVISION_REQUIRED 或 BLOCKED。每个问题必须指出章节、位置、短证据、影响、最小修改范围和必须保留的优点。禁止给爆款概率、签约概率、百分比、打分或虚构真人读者意见。不得直接修改正文。
"""
    return base


def _review_contract_metadata(
    *, project_root: Path, chapters: list[ChapterInput], requirements: dict[str, Any],
    review_reason: str, receipt_directory: str, four_zero_project: bool,
    formal_directory: str = "正文",
) -> dict[str, Any]:
    repo_root = Path(__file__).resolve().parents[2]
    policy_path = repo_root / "workflow/current/ISOLATED_AGY_REVIEW_POLICY.json"
    runtime_paths = [
        Path(__file__).resolve(),
        repo_root / "scripts/novel_quality_runtime/isolated_agy_cli.py",
        repo_root / "scripts/novel_quality_runtime/agy_isolated_process.py",
    ]
    context_rows = []
    for source in _find_optional_context(
        project_root,
        chapters=chapters,
        receipt_directory=receipt_directory,
        four_zero_project=four_zero_project,
        formal_directory=formal_directory,
    ):
        context_bytes = _context_source_bytes(project_root, source)
        context_rows.append({
            "ref": _safe_relative(project_root, source),
            "sha256": _sha256_bytes(context_bytes),
        })
    for row in requirements.get("source_files", []):
        source = project_root / str(row.get("path") or "")
        if source.is_file():
            context_rows.append({
                "ref": str(row.get("path")),
                "sha256": _sha256_bytes(source.read_bytes()),
                "kind": "project_requirement",
            })
    context_rows.sort(key=lambda row: (str(row.get("kind") or ""), str(row.get("ref") or "")))
    review_profile = _review_profile(chapters, four_zero_project, review_reason)
    instruction_contract = _review_instruction(
        review_reason=review_reason,
        requirements_present=not requirements.get("is_empty", True),
        review_mode="FULL_REVIEW",
        four_zero_project=four_zero_project,
        review_profile=review_profile,
    )
    policy_sha = _sha256_bytes(policy_path.read_bytes())
    runtime_sha = _canonical_sha256({
        path.relative_to(repo_root).as_posix(): _sha256_bytes(path.read_bytes())
        for path in runtime_paths
    })
    instruction_contract_sha = _sha256_text(instruction_contract)
    context_sha = _canonical_sha256({
        "context_files": context_rows,
        "requirements_sha256": requirements.get("requirements_sha256"),
    })
    contract_sha = _canonical_sha256({
        "policy_version": ISOLATED_REVIEW_POLICY_VERSION,
        "policy_sha256": policy_sha,
        "runtime_sha256": runtime_sha,
        "instruction_contract_sha256": instruction_contract_sha,
        "context_sha256": context_sha,
        "four_zero_project": four_zero_project,
        "review_profile": review_profile,
    })
    return {
        "review_policy_sha256": policy_sha,
        "review_runtime_sha256": runtime_sha,
        "review_instruction_contract_sha256": instruction_contract_sha,
        "review_context_sha256": context_sha,
        "review_contract_sha256": contract_sha,
    }


def _current_metadata(
    *, chapters: list[ChapterInput], requirements: dict[str, Any], review_reason: str,
    contract_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "review_reason": review_reason,
        "range": _chapter_range_name(chapters),
        "batch_sha256": _combined_batch_sha(chapters),
        "chapter_sha256": {chapter.chapter: chapter.raw_sha256 for chapter in chapters},
        "requirements_sha256": requirements.get("requirements_sha256"),
        **(contract_metadata or {}),
    }


def _build_review_packet(
    *, project_root: Path, chapters: list[ChapterInput], requirements: dict[str, Any], review_reason: str,
    receipt_directory: str, temp_root: Path, review_mode: str = "FULL_REVIEW",
    prior_review: dict[str, Any] | None = None, targeted_round: int | None = None,
    max_targeted_rechecks: int | None = None, changed_chapters: list[str] | None = None,
    four_zero_project: bool = False, formal_directory: str = "正文",
) -> dict[str, Any]:
    text_parts = [f"\n\n---\n\n{chapter.text.strip()}\n" for chapter in chapters]
    (temp_root / "ANONYMIZED_TEXT.md").write_text("".join(text_parts), encoding="utf-8")
    review_profile = _review_profile(chapters, four_zero_project, review_reason)
    instruction_text = _review_instruction(
        review_reason=review_reason,
        requirements_present=not requirements.get("is_empty", True),
        review_mode=review_mode,
        changed_chapters=changed_chapters,
        targeted_round=targeted_round,
        max_targeted_rechecks=max_targeted_rechecks,
        four_zero_project=four_zero_project,
        review_profile=review_profile,
    )
    (temp_root / "REVIEW_INSTRUCTION.md").write_text(instruction_text, encoding="utf-8")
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
        context_bytes = _context_source_bytes(project_root, source)
        target.write_bytes(context_bytes)
        context_files.append({"source_ref": _safe_relative(project_root, source), "packet_file": target_name, "sha256": _sha256_bytes(context_bytes)})
    requirement_texts = []
    for row in requirements.get("source_files", []):
        source = project_root / row["path"]
        requirement_texts.append(f"\n\n## {row['path']}\n\n{source.read_text(encoding='utf-8-sig')}\n")
    (temp_root / "PROJECT_REQUIREMENTS.md").write_text("".join(requirement_texts), encoding="utf-8")
    if review_mode == "TARGETED_RECHECK":
        if prior_review is None:
            raise ValueError("TARGETED_RECHECK_PRIOR_REVIEW_REQUIRED")
        _atomic_write_json(temp_root / "PRIOR_ISOLATED_REVIEW.json", prior_review)
    contract_metadata = _review_contract_metadata(
        project_root=project_root, chapters=chapters, requirements=requirements,
        review_reason=review_reason, receipt_directory=receipt_directory,
        four_zero_project=four_zero_project, formal_directory=formal_directory,
    )
    metadata = {
        "schema_version": "2.0", "policy_version": ISOLATED_REVIEW_POLICY_VERSION,
        "project_id": str(requirements.get("project_id") or "UNKNOWN_PROJECT"),
        **_current_metadata(
            chapters=chapters, requirements=requirements, review_reason=review_reason,
            contract_metadata=contract_metadata,
        ),
        "review_instruction_sha256": _sha256_text(instruction_text),
        "requirements_present": not requirements.get("is_empty", True), "context_files": context_files,
        "historical_prose_refs": [
            row["source_ref"] for row in context_files
            if str(row.get("source_ref") or "").startswith(f"{formal_directory.rstrip('/')}/CH")
        ],
        "review_profile": review_profile,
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
    allowed = {
        "schema_version", "reviewer_type", "executor", "context_isolation", "repository_access",
        "review_reason", "range", "batch_sha256", "chapter_sha256", "requirements_sha256",
        "review_policy_sha256", "review_runtime_sha256", "review_instruction_contract_sha256",
        "review_context_sha256", "review_contract_sha256", "review_instruction_sha256",
        "review_mode", "result", "dimensions", "structural_audit", "findings", "completed_at", "agy_execution",
    }
    if set(payload) - allowed or payload.get("schema_version") != "1.0": reasons.append("ISOLATED_REVIEW_SCHEMA_INVALID")
    if payload.get("reviewer_type") != "SERVER_AGY_CONTEXT_ISOLATED": reasons.append("ISOLATED_REVIEW_REVIEWER_TYPE_INVALID")
    if payload.get("executor") != calibration.get("executor"): reasons.append("ISOLATED_REVIEW_EXECUTOR_NOT_CALIBRATED")
    execution = payload.get("agy_execution")
    if not isinstance(execution, dict) or not execution.get("conversation_id") or execution.get("filesystem_boundary_probe") != "BOUNDARY_VERIFIED" or execution.get("filesystem_boundary") != "BWRAP_PRIVATE_ROOT_PACKET_READ_ONLY":
        reasons.append("ISOLATED_REVIEW_AGY_EXECUTION_EVIDENCE_MISSING")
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
        if not isinstance(row.get("findings"), list) or not row.get("findings"):
            reasons.append(f"ISOLATED_REVIEW_DIMENSION_FINDINGS_INVALID:{name}")

    structural = payload.get("structural_audit")
    expected_chapters = list(metadata.get("chapter_sha256") or {})
    if not isinstance(structural, dict):
        reasons.append("ISOLATED_REVIEW_STRUCTURAL_AUDIT_MISSING")
    else:
        ledger = structural.get("chapter_ledger")
        macro = structural.get("macro_repetition")
        if not isinstance(ledger, list):
            reasons.append("ISOLATED_REVIEW_STRUCTURAL_LEDGER_INVALID")
            ledger = []
        actual_chapters = [row.get("chapter") for row in ledger if isinstance(row, dict)]
        if actual_chapters != expected_chapters or len(set(actual_chapters)) != len(actual_chapters):
            reasons.append("ISOLATED_REVIEW_STRUCTURAL_LEDGER_CHAPTER_COVERAGE_INVALID")
        blocking_chapters = _blocking_structural_chapters(metadata)
        signatures = []
        modes = []
        weak_run = 0
        max_weak_run = 0
        for index, row in enumerate(ledger):
            required_structural = {
                "chapter", "dominant_mode", "structural_signature", "material_event",
                "story_state_change", "external_pressure", "irreversible_or_relationship_consequence",
                "reader_payoff", "deletion_test", "production_metadata_leakage",
            }
            if not isinstance(row, dict) or set(row) != required_structural:
                reasons.append(f"ISOLATED_REVIEW_STRUCTURAL_LEDGER_ROW_INVALID:{index}")
                continue
            signature = row.get("structural_signature")
            mode = row.get("dominant_mode")
            chapter = row.get("chapter")
            if chapter in blocking_chapters:
                signatures.append(signature)
                modes.append(mode)
            if row.get("deletion_test") not in {"MATERIAL_CHANGE", "KNOWLEDGE_ONLY", "NO_MATERIAL_CHANGE"}:
                reasons.append(f"ISOLATED_REVIEW_STRUCTURAL_DELETION_TEST_INVALID:{index}")
            if not isinstance(row.get("production_metadata_leakage"), bool):
                reasons.append(f"ISOLATED_REVIEW_STRUCTURAL_PRODUCTION_LEAK_FIELD_INVALID:{index}")
            for key in (
                "material_event", "story_state_change", "external_pressure",
                "irreversible_or_relationship_consequence", "reader_payoff",
            ):
                if not isinstance(row.get(key), str) or not row[key].strip():
                    reasons.append(f"ISOLATED_REVIEW_STRUCTURAL_EVIDENCE_EMPTY:{index}:{key}")
            if chapter in blocking_chapters:
                if row.get("deletion_test") in {"KNOWLEDGE_ONLY", "NO_MATERIAL_CHANGE"}:
                    weak_run += 1
                    max_weak_run = max(max_weak_run, weak_run)
                else:
                    weak_run = 0
        if result == "PASS":
            if any(
                isinstance(row, dict)
                and row.get("chapter") in blocking_chapters
                and row.get("production_metadata_leakage")
                for row in ledger
            ):
                reasons.append("ISOLATED_REVIEW_PASS_WITH_PRODUCTION_METADATA_LEAK")
            if max_weak_run >= 2:
                reasons.append("ISOLATED_REVIEW_PASS_WITH_CONSECUTIVE_KNOWLEDGE_ONLY_CHAPTERS")
            for signature in _FORBIDDEN_STRUCTURAL_SIGNATURES:
                indices = [i for i, value in enumerate(signatures) if value == signature]
                if len(indices) >= 3:
                    reasons.append(f"ISOLATED_REVIEW_REPEATED_STRUCTURAL_SIGNATURE:{signature}")
                if any(signatures[i] == signatures[i + 1] == signature for i in range(max(0, len(signatures) - 1))):
                    reasons.append(f"ISOLATED_REVIEW_CONSECUTIVE_STRUCTURAL_SIGNATURE:{signature}")
            # 4.2.1 rejects a homogeneous self-declared ledger with generic
            # identical event/payoff claims, regardless of the claimed mode.
            if four_zero_project and len(ledger) >= 5:
                for field in ("material_event", "story_state_change", "reader_payoff"):
                    claim_counts: dict[str, int] = {}
                    for row in ledger:
                        if not isinstance(row, dict) or row.get("chapter") not in blocking_chapters:
                            continue
                        claim = re.sub(r"\s+", "", str(row.get(field) or ""))
                        if claim:
                            claim_counts[claim] = claim_counts.get(claim, 0) + 1
                    if any(count >= 3 for count in claim_counts.values()):
                        reasons.append(f"ISOLATED_REVIEW_GENERIC_REPEATED_CLAIM:{field}")
            if len(modes) >= 5 and sum(mode in _ANALYSIS_DOMINANT_MODES for mode in modes) * 2 >= len(modes):
                code = (
                    "ISOLATED_REVIEW_ANALYSIS_DOMINANT_FIVE_CHAPTER_WINDOW"
                    if metadata.get("review_profile") == "FOUR_X_FIVE_CHAPTER"
                    else "ISOLATED_REVIEW_ANALYSIS_DOMINANT_TEN_CHAPTER_WINDOW"
                )
                reasons.append(code)
        if not isinstance(macro, dict) or set(macro) != {"result", "repeated_pattern_chapters", "reason"}:
            reasons.append("ISOLATED_REVIEW_MACRO_REPETITION_INVALID")
        else:
            if macro.get("result") not in {"PASS", "BLOCKED"}:
                reasons.append("ISOLATED_REVIEW_MACRO_REPETITION_RESULT_INVALID")
            if not isinstance(macro.get("repeated_pattern_chapters"), list):
                reasons.append("ISOLATED_REVIEW_MACRO_REPETITION_CHAPTERS_INVALID")
            if not isinstance(macro.get("reason"), str) or not macro["reason"].strip():
                reasons.append("ISOLATED_REVIEW_MACRO_REPETITION_REASON_EMPTY")
            if result == "PASS" and macro.get("result") != "PASS":
                reasons.append("ISOLATED_REVIEW_RESULT_INCONSISTENT_WITH_MACRO_REPETITION")

    if payload.get("review_mode") not in {"FULL_REVIEW", "TARGETED_RECHECK"}:
        reasons.append("ISOLATED_REVIEW_MODE_INVALID")
    instruction_sha = payload.get("review_instruction_sha256")
    if not isinstance(instruction_sha, str) or not re.fullmatch(r"[0-9a-f]{64}", instruction_sha):
        reasons.append("ISOLATED_REVIEW_INSTRUCTION_SHA_INVALID")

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
    stable_keys = ("review_reason", "range", "requirements_sha256")
    if any(payload.get(key) != current_metadata.get(key) for key in stable_keys):
        return None, []
    # A reviewer policy/runtime/context change makes the old receipt stale, not corrupt.
    # Never try to converge across two different review contracts: force a fresh FULL_REVIEW.
    if payload.get("review_contract_sha256") != current_metadata.get("review_contract_sha256"):
        return None, []
    prior_metadata = {key: payload.get(key) for key in _METADATA_BINDING_KEYS}
    validation = _validate_isolated_payload(
        payload=payload, metadata=prior_metadata, calibration=calibration, four_zero_project=four_zero_project,
    )
    if validation:
        return None, ["ISOLATED_REVIEW_PRIOR_RECEIPT_INVALID", *validation]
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
        "review_contract_sha256": metadata.get("review_contract_sha256"),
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
        if not isinstance(finding, dict):
            continue
        if isinstance(finding.get("chapter"), str):
            allowed_chapters.add(finding["chapter"])
        location = str(finding.get("location") or "")
        allowed_chapters.update(re.findall(r"CH\d{3}", location))
    findings = payload.get("findings") or []
    for finding in findings:
        if not isinstance(finding, dict):
            continue
        if finding.get("chapter") not in allowed_chapters and finding.get("severity") != "HARD":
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
    receipt_path = project_root / receipt_directory / f"ISOLATED_AGY_REVIEW_{range_name}.json"
    contract_metadata = _review_contract_metadata(
        project_root=project_root, chapters=chapters, requirements=requirements,
        review_reason=review_reason, receipt_directory=receipt_directory,
        four_zero_project=four_zero_project, formal_directory=formal_directory,
    )
    metadata = _current_metadata(
        chapters=chapters, requirements=requirements, review_reason=review_reason,
        contract_metadata=contract_metadata,
    )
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
        if completed.returncode == 75:
            try:
                busy_payload = json.loads(completed.stderr.strip())
            except (json.JSONDecodeError, ValueError):
                busy_payload = {}
            if isinstance(busy_payload, dict) and busy_payload.get("error") == "REVIEW_GLOBAL_BUSY":
                return ["REVIEW_GLOBAL_BUSY"], None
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
    if payload["result"] == "PASS":
        state = _new_convergence_state(
            metadata=metadata,
            prior_review=payload,
            receipt_path=receipt_path,
            maximum=maximum,
            status="PASS",
        )
        _write_convergence_state(convergence_path, state)
        return [], evidence
    return [f"ISOLATED_REVIEW_{payload['result']}"], evidence
