from __future__ import annotations

import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Iterable

from .quality_extension_common import (
    AI_TEXTURE_SCANNER_VERSION, ChapterInput, _HARD_LEAK_PATTERNS, _WARNING_PATTERNS,
    _canonical_sha256, _chapter_range_name, _load_chapters, _utc_now,
)


def _normalized_paragraphs(text: str) -> list[tuple[int, str, str]]:
    paragraphs: list[tuple[int, str, str]] = []
    for index, raw in enumerate(re.split(r"\n\s*\n", text), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        normalized = re.sub(r"\s+", "", stripped)
        normalized = re.sub(r"[，。！？；：、“”‘’（）()—…,.!?;:'\"\-]", "", normalized)
        if len(normalized) >= 80:
            paragraphs.append((index, stripped, normalized))
    return paragraphs


def _all_paragraphs(text: str) -> list[tuple[int, str]]:
    rows: list[tuple[int, str]] = []
    for index, raw in enumerate(re.split(r"\n\s*\n", text), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        rows.append((index, stripped))
    return rows


def _body_without_title(text: str) -> str:
    lines = text.splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        lines = lines[1:]
    return "\n".join(lines)


def _non_ws_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def _dialogue_only(text: str) -> bool:
    stripped = text.strip()
    return bool(re.fullmatch(r'[“\"].+[”\"]', stripped, flags=re.S))


def _prose_structure_metrics(chapter: ChapterInput) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    body = _body_without_title(chapter.text)
    paragraphs = _all_paragraphs(body)
    dialogue_count = 0
    max_dialogue_run = 0
    dialogue_run = 0
    max_short_run = 0
    short_run = 0
    qa_run: list[tuple[int, str]] = []
    max_qa_run = 0
    max_qa_questions = 0
    max_qa_start = None
    findings: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    for paragraph_no, paragraph in paragraphs:
        plen = _non_ws_len(paragraph)
        is_dialogue = _dialogue_only(paragraph)
        if is_dialogue:
            dialogue_count += 1

        if is_dialogue and plen <= 30:
            dialogue_run += 1
            if dialogue_run > max_dialogue_run:
                max_dialogue_run = dialogue_run
        else:
            dialogue_run = 0

        if plen <= 20:
            short_run += 1
            if short_run > max_short_run:
                max_short_run = short_run
        else:
            short_run = 0

        if is_dialogue and plen <= 30:
            qa_run.append((paragraph_no, paragraph))
            questions = sum(1 for _, item in qa_run if "？" in item or "?" in item)
            if len(qa_run) > max_qa_run or (len(qa_run) == max_qa_run and questions > max_qa_questions):
                max_qa_run = len(qa_run)
                max_qa_questions = questions
                max_qa_start = qa_run[0][0]
        else:
            qa_run = []

    ratio = dialogue_count / max(len(paragraphs), 1)
    total_non_ws = max(_non_ws_len(body), 1)
    de_per_1k = round(body.count("的") / total_non_ws * 1000.0, 2)
    long_para_count = sum(1 for _, p in paragraphs if _non_ws_len(p) >= 80)
    long_para_ratio = round(long_para_count / max(len(paragraphs), 1), 4)
    avg_para_len = round(sum(_non_ws_len(p) for _, p in paragraphs) / max(len(paragraphs), 1), 1)
    exclamation_ending = bool(paragraphs and re.search(r'[！!][”\"\'’）\)]*\s*\*?\*?\s*$', paragraphs[-1][1]))
    if max_dialogue_run >= 8:
        findings.append({
            "code": "DIALOGUE_FRAGMENTATION", "severity": "HARD", "chapter": chapter.chapter,
            "location": "paragraph_run", "evidence": f"max_dialogue_only_short_run={max_dialogue_run}",
            "message": "连续短纯对白达到8段及以上，形成对白锯齿/字幕稿式页面。",
        })
    if max_short_run >= 12:
        findings.append({
            "code": "VISUAL_PAGE_FRAGMENTATION", "severity": "HARD", "chapter": chapter.chapter,
            "location": "paragraph_run", "evidence": f"max_all_short_paragraph_run={max_short_run}",
            "message": "连续短段达到12段及以上，页面视觉碎片化。",
        })
    if max_qa_run >= 6 and max_qa_questions >= 3:
        findings.append({
            "code": "SHORT_QA_CHAIN", "severity": "HARD", "chapter": chapter.chapter,
            "location": f"paragraph:{max_qa_start or 1}",
            "evidence": f"short_dialogue_run={max_qa_run};question_turns={max_qa_questions}",
            "message": "连续短纯对白中出现机械问答链，缺少动作、场景、认知或后果载体。",
        })
    if ratio > 0.45:
        warnings.append({
            "code": "DIALOGUE_DENSITY_HIGH", "severity": "WARNING", "chapter": chapter.chapter,
            "location": "chapter", "evidence": f"dialogue_paragraph_ratio={ratio:.4f}",
            "message": "对白段落占比超过45%；该指标不单独阻塞，但必须结合对白记录稿与叙事承重做语义复核。",
        })
    if total_non_ws >= 1500 and de_per_1k > 35.0:
        warnings.append({
            "code": "MODIFIER_DENSITY_HIGH", "severity": "WARNING", "chapter": chapter.chapter,
            "location": "chapter", "evidence": f"de_per_1k_chars={de_per_1k}",
            "message": "每千字“的”字修饰密度超过35（真人爆款基线约22~28），存在AI定语堆砌风险，应脱水精简修饰语。",
        })
    if len(paragraphs) >= 15 and long_para_ratio > 0.18:
        warnings.append({
            "code": "BLOATED_LONG_PARAGRAPH_RATIO", "severity": "WARNING", "chapter": chapter.chapter,
            "location": "chapter", "evidence": f"long_paragraph_ge_80_ratio={long_para_ratio};avg_paragraph_chars={avg_para_len}",
            "message": "80字以上大段块占比超过18%（真人网文基线<8%），段落呼吸感沉闷，应拆解臃肿环境与说明书式旁白。",
        })

    metrics = {
        "paragraphs": len(paragraphs),
        "avg_paragraph_chars": avg_para_len,
        "de_per_1k_chars": de_per_1k,
        "long_paragraph_ge_80_ratio": long_para_ratio,
        "exclamation_ending": exclamation_ending,
        "dialogue_only_paragraphs": dialogue_count,
        "dialogue_paragraph_ratio": round(ratio, 4),
        "max_dialogue_only_short_run": max_dialogue_run,
        "max_all_short_paragraph_run": max_short_run,
        "max_short_qa_run": max_qa_run,
        "max_short_qa_question_turns": max_qa_questions,
    }
    return metrics, findings, warnings


def scan_ai_texture(
    *,
    project_root: Path,
    candidate_chapters: list[ChapterInput],
    recent_formal_paths: Iterable[Path] = (),
    hard_warning_codes: Iterable[str] = (),
) -> dict[str, Any]:
    hard_warning_set = {str(item) for item in hard_warning_codes}
    findings: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    formal_chapters = _load_chapters(recent_formal_paths)
    prose_metrics: dict[str, dict[str, Any]] = {}

    paragraph_index: dict[str, list[tuple[str, int, str]]] = {}
    candidate_names = {chapter.chapter for chapter in candidate_chapters}
    for chapter in [*formal_chapters, *candidate_chapters]:
        body = _body_without_title(chapter.text)
        for code, pattern in _HARD_LEAK_PATTERNS:
            match = pattern.search(body)
            if match and chapter.chapter in candidate_names:
                findings.append({
                    "code": code, "severity": "HARD", "chapter": chapter.chapter,
                    "location": f"offset:{match.start()}", "evidence": match.group(0)[:160],
                    "message": "正文出现了创作流程、任务卡或助手答复痕迹。",
                })
        for code, pattern in _WARNING_PATTERNS:
            matches = list(pattern.finditer(body))
            if matches and chapter.chapter in candidate_names:
                target = findings if code in hard_warning_set else warnings
                target.append({
                    "code": code, "severity": "HIGH" if code in hard_warning_set else "WARNING",
                    "chapter": chapter.chapter, "location": f"offset:{matches[0].start()}",
                    "evidence": matches[0].group(0)[:160], "message": "检测到可能造成机械感或过度解释的表达。",
                })
        if chapter.chapter in candidate_names:
            metrics, structural_findings, structural_warnings = _prose_structure_metrics(chapter)
            prose_metrics[chapter.chapter] = metrics
            findings.extend(structural_findings)
            warnings.extend(structural_warnings)
        for paragraph_no, raw, normalized in _normalized_paragraphs(body):
            paragraph_index.setdefault(normalized, []).append((chapter.chapter, paragraph_no, raw))

    for normalized, occurrences in paragraph_index.items():
        candidate_occurrences = [item for item in occurrences if item[0] in candidate_names]
        if not candidate_occurrences:
            continue
        unique_locations = {(chapter, paragraph_no) for chapter, paragraph_no, _ in occurrences}
        if len(unique_locations) > 1:
            first = candidate_occurrences[0]
            findings.append({
                "code": "EXACT_PARAGRAPH_REUSE", "severity": "HARD", "chapter": first[0],
                "location": f"paragraph:{first[1]}", "evidence": first[2][:180],
                "message": "当前候选正文与同批或近期正式正文存在长段落重复。",
                "occurrences": [f"{chapter}:paragraph:{paragraph_no}" for chapter, paragraph_no, _ in occurrences],
            })

    candidate_paragraphs: list[tuple[str, int, str, str]] = []
    comparison_paragraphs: list[tuple[str, int, str, str]] = []
    for chapter in candidate_chapters:
        candidate_paragraphs.extend((chapter.chapter, no, raw, norm) for no, raw, norm in _normalized_paragraphs(_body_without_title(chapter.text)) if len(norm) >= 120)
    for chapter in [*formal_chapters, *candidate_chapters]:
        comparison_paragraphs.extend((chapter.chapter, no, raw, norm) for no, raw, norm in _normalized_paragraphs(_body_without_title(chapter.text)) if len(norm) >= 120)
    seen_pairs: set[tuple[str, int, str, int]] = set()
    for left_chapter, left_no, left_raw, left_norm in candidate_paragraphs:
        for right_chapter, right_no, right_raw, right_norm in comparison_paragraphs:
            if (left_chapter, left_no) == (right_chapter, right_no):
                continue
            key = (left_chapter, left_no, right_chapter, right_no)
            reverse = (right_chapter, right_no, left_chapter, left_no)
            if key in seen_pairs or reverse in seen_pairs or left_norm == right_norm:
                continue
            seen_pairs.add(key)
            length_ratio = min(len(left_norm), len(right_norm)) / max(len(left_norm), len(right_norm))
            if length_ratio < 0.9:
                continue
            ratio = SequenceMatcher(None, left_norm, right_norm, autojunk=False).ratio()
            if ratio >= 0.94:
                findings.append({
                    "code": "NEAR_PARAGRAPH_REUSE", "severity": "HARD", "chapter": left_chapter,
                    "location": f"paragraph:{left_no}", "evidence": left_raw[:180],
                    "message": "当前候选正文与另一章节存在高度近似的长段落。",
                    "compared_with": f"{right_chapter}:paragraph:{right_no}", "similarity": round(ratio, 4),
                })

    endings: dict[str, list[str]] = {}
    for chapter in candidate_chapters:
        body = re.sub(r"\s+", "", _body_without_title(chapter.text))
        ending = body[-90:]
        skeleton = re.sub(r"[\u4e00-\u9fffA-Za-z0-9]+", "X", ending)
        endings.setdefault(skeleton, []).append(chapter.chapter)
    for skeleton, chapters in endings.items():
        if len(chapters) >= 3:
            warnings.append({
                "code": "REPEATED_ENDING_SKELETON", "severity": "WARNING", "chapter": chapters[-1],
                "location": "chapter_end", "evidence": skeleton[:120],
                "message": "同批至少三章的章末句法骨架过于接近。", "chapters": chapters,
            })

    deduped: list[dict[str, Any]] = []
    fingerprints: set[str] = set()
    for finding in findings:
        marker = _canonical_sha256({key: finding.get(key) for key in ("code", "chapter", "location", "evidence")})
        if marker not in fingerprints:
            fingerprints.add(marker)
            deduped.append(finding)
    findings = deduped
    result = "BLOCKED" if findings else "PASS"
    return {
        "schema_version": "1.1", "scanner_version": AI_TEXTURE_SCANNER_VERSION, "result": result,
        "range": _chapter_range_name(candidate_chapters), "generated_at": _utc_now(),
        "chapter_sha256": {chapter.chapter: chapter.raw_sha256 for chapter in candidate_chapters},
        "recent_formal_sha256": {chapter.chapter: chapter.raw_sha256 for chapter in formal_chapters},
        "prose_structure_metrics": prose_metrics,
        "hard_findings": findings, "warnings": warnings, "hard_warning_codes": sorted(hard_warning_set),
        "external_ai_detector_authority": "OBSERVATION_ONLY_NOT_A_PASS_BLOCK_GATE",
    }
