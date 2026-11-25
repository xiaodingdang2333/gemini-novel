from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

TITLE_TYPES = (
    "极短异常型", "事件型", "疑问型", "数字结果型",
    "人物动作型", "反差型", "阶段里程碑型", "台词语气型",
)
HARD_GATES = (
    "truthful_to_chapter",
    "no_clickbait_fabrication",
    "no_severe_spoiler",
    "non_placeholder",
    "distinct_from_recent",
    "has_content_anchor",
    "platform_safe",
)
SCORE_MAX = {
    "truth_match": 25,
    "click_interest": 20,
    "specificity": 15,
    "chapter_distinctiveness": 15,
    "concise_naturalness": 10,
    "spoiler_control": 10,
    "book_tone_fit": 5,
}
_CHAPTER_FILE_RE = re.compile(r"^CH(?P<num>\d{3})_(?P<title>.+)\.md$")
_CN_HEADING_RE = re.compile(r"^第\s*0*(?P<num>\d+)\s*章\s*(?P<title>.+)$")
_CH_HEADING_RE = re.compile(r"^CH\s*0*(?P<num>\d+)\s*(?:[｜|:：\-]\s*)?(?P<title>.+)$", re.I)
_PLACEHOLDER_RE = re.compile(r"^(?:待定|暂无|章节标题|本章|无题|标题|todo|tbd|placeholder)$", re.I)
_METADATA_LEAK_RE = re.compile(r"(?:workflow|review|receipt|draft|candidate|正文文件|草稿文件|章节审查|CH\d{3})", re.I)


def _sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    parsed = parsed.astimezone(timezone.utc)
    if parsed > datetime.now(timezone.utc):
        return None
    return parsed


def _visible_length(title: str) -> int:
    return len(re.sub(r"\s+", "", title))


def _filename_identity(path: Path) -> tuple[int, str] | None:
    match = _CHAPTER_FILE_RE.fullmatch(path.name)
    if not match:
        return None
    return int(match.group("num")), match.group("title").strip()


def _heading_title(text: str, expected_number: int) -> str | None:
    for raw in text.splitlines()[:12]:
        line = raw.strip()
        if not line:
            continue
        if not line.startswith("#"):
            return None
        body = line.lstrip("#").strip()
        for pattern in (_CN_HEADING_RE, _CH_HEADING_RE):
            match = pattern.fullmatch(body)
            if match and int(match.group("num")) == expected_number:
                return match.group("title").strip()
        return None
    return None


def _title_from_existing_path(path: Path) -> tuple[int, str] | None:
    return _filename_identity(path)


def _recent_title_context(
    *,
    project_root: Path,
    formal_directory: str,
    formal_until: int,
    prior_candidate_titles: dict[int, str],
    current_number: int,
) -> list[dict[str, str]]:
    rows: dict[int, str] = {}
    formal_root = project_root / formal_directory
    start = max(1, current_number - 10)
    for number in range(start, min(formal_until, current_number - 1) + 1):
        matches = sorted(formal_root.glob(f"CH{number:03d}_*.md"))
        if len(matches) != 1:
            continue
        parsed = _title_from_existing_path(matches[0])
        if parsed is not None:
            rows[number] = parsed[1]
    for number, title in prior_candidate_titles.items():
        if start <= number < current_number:
            rows[number] = title
    return [
        {"chapter": f"CH{number:03d}", "title": rows[number]}
        for number in sorted(rows)[-10:]
    ]


def _heuristic_kind(title: str) -> str:
    if re.search(r"[？?]|为什么|会不会|什么才|谁能|吗[？?]?$", title):
        return "疑问"
    if re.search(r"\d|円|元|[一二三四五六七八九十百千]+件", title):
        return "数字"
    if _visible_length(title) <= 6:
        return "短标题"
    if re.search(r"反而|却|不收|不能|没钱|不该|不用|一件没", title):
        return "反差"
    if re.search(r"[，,：:！!]", title):
        return "标点节奏"
    if re.match(r"(小夫|大雄|静香|胖虎|父亲|别人|大家)", title):
        return "人物动作"
    return "陈述"


def _structure_signature(title: str) -> str:
    compact = re.sub(r"\s+", "", title)
    if compact.startswith(("“", "‘", "\"", "'")) or re.search(r"[“”‘’]", compact):
        return "DIALOGUE"
    if re.search(r"[？?]$", compact):
        return "QUESTION"
    if re.search(r"[！!]$", compact):
        return "EXCLAMATION"
    if re.search(r"[：:]", compact):
        return "COLON"
    comma_count = len(re.findall(r"[，,]", compact))
    if comma_count:
        if re.search(r"(?:却|但是|但|还是|仍|反而|也|没|不等于|才)", compact):
            return "COMMA_CONTRAST"
        return "COMMA_TWO_CLAUSE" if comma_count == 1 else "MULTI_CLAUSE"
    if re.search(r"[、；;]", compact):
        return "LIST_OR_PARALLEL"
    if re.match(
        r"^(?:\d+|[一二三四五六七八九十百千万半两]+(?:个|只|头|具|件|次|天|夜|更|丈|尺|寸|步|里|小时|分钟|円|元|两|文|折|成|票|人|招|掌|刀|剑|年|月|日|座|口|道|根|枚|颗))",
        compact,
    ) or re.search(r"(?:\d+|[一二三四五六七八九十百千]+(?:丈|尺|寸|步|里|更|夜|天|两|人|只|头))", compact):
        return "NUMBER_OR_TIME_PLAIN"
    if re.search(r"(?:不|没|无|非|未|别|莫|勿|假|伪|断|残|破|瞎)", compact):
        return "CONTRAST_OR_NEGATION_PLAIN"
    if re.search(r"(?:的|之|里|内|外|上|下|前|后|底|中)", compact):
        return "LOCATIVE_OR_MODIFIER_IMAGE"
    if re.search(r"(?:吞|吃|嚼|咬|撕|杀|斩|劈|砸|拔|掀|拦|截|闯|探|借|讨|送|开|封|镇|拜|叩)", compact):
        return "VERB_ACTION_PLAIN"
    if _visible_length(title) <= 6:
        return "SHORT_PLAIN"
    return "PLAIN"


def _surface_family(title: str) -> str:
    compact = re.sub(r"\s+", "", title)
    if re.search(r"[？?]$", compact) or re.search(r"(?:为什么|怎么会|是谁|谁在|谁把|哪一个|什么才|会不会)", compact):
        return "QUESTION_OR_OPEN_LOOP"
    if compact.startswith(("“", "‘", "\"", "'")) or re.search(r"[“”‘’]", compact):
        return "DIALOGUE_FRAGMENT"
    if re.search(r"[：:]", compact):
        return "COLON_FRAME"
    if re.search(r"[，,]", compact):
        return "COMMA_SENTENCE"
    declarative_signal = re.search(
        r"(?:终于|已经|开始|一起|都|又|仍|还是|没有|没能|不能|不会|"
        r"换了|响了|来了|走了|停了|开赛|结束|完成|成功|拿到|找到|"
        r"确认|揭开|抓到|切断|解决|贴着|绑着|写着|放着|变成|变得|"
        r"被[^，。！？!?]{0,10}(?:抓|拦|拿|送|换|发现)|"
        r"把[^，。！？!?]{0,10}(?:拿|送|换|放|留|交|关|拦))",
        compact,
    )
    if declarative_signal:
        return "DECLARATIVE_RECAP_SENTENCE"
    if _visible_length(title) <= 6:
        return "SHORT_IMAGE_OR_WORD"
    return "NOUN_IMAGE_OR_OTHER"


def _looks_closed_summary(title: str) -> bool:
    family = _surface_family(title)
    if family != "DECLARATIVE_RECAP_SENTENCE":
        return False
    if re.search(r"(?:竟|居然|偏偏|反而|却|明明|本来|差一点|还没|不但|不是.+而是)", title):
        return False
    return True


def _rolling_structure_blockers(titles: list[str], *, protected_prefix_count: int = 0) -> list[str]:
    blockers: list[str] = []
    if len(titles) < 5:
        return blockers
    for start in range(0, len(titles) - 4):
        window = titles[start:start + 5]
        sigs = [_structure_signature(title) for title in window]
        counts = {sig: sigs.count(sig) for sig in set(sigs)}
        dominant, count = max(counts.items(), key=lambda item: item[1])
        window_global_indexes = list(range(start, start + 5))
        unprotected_local = [
            local for local, global_index in enumerate(window_global_indexes)
            if global_index >= protected_prefix_count
        ]
        if count >= 4 and any(sigs[local] == dominant for local in unprotected_local):
            blockers.append(f"TITLE_DIRECTORY_STRUCTURE_CONCENTRATION:{start + 1}-{start + 5}:{dominant}:{count}/5")
        # Count the visible comma template directly instead of deriving it from
        # the primary structure signature. A title such as “前半句，后半句？”
        # is primarily QUESTION, but it still participates in the repeated
        # comma two-clause surface template and must not evade the 4/5 gate.
        comma_flags = [bool(re.search(r"[，,]", title)) for title in window]
        comma_family = sum(comma_flags)
        if comma_family >= 4 and any(comma_flags[local] for local in unprotected_local):
            blockers.append(f"TITLE_DIRECTORY_COMMA_TEMPLATE_CONCENTRATION:{start + 1}-{start + 5}:{comma_family}/5")
        surface_families = [_surface_family(title) for title in window]
        declarative_family = surface_families.count("DECLARATIVE_RECAP_SENTENCE")
        if (
            declarative_family >= 4
            and any(surface_families[local] == "DECLARATIVE_RECAP_SENTENCE" for local in unprotected_local)
        ):
            blockers.append(
                f"TITLE_DIRECTORY_DECLARATIVE_TEMPLATE_CONCENTRATION:{start + 1}-{start + 5}:{declarative_family}/5"
            )

        # Compound multi-clause long title concentration: no more than 2 in a 5-chapter window
        compound_flags = [
            bool(re.search(r"[，,]", title) or (_visible_length(title) >= 11 and re.search(r"[？?！!]", title)))
            for title in window
        ]
        if sum(compound_flags) > 2 and any(compound_flags[local] for local in unprotected_local):
            blockers.append(
                f"TITLE_DIRECTORY_COMPOUND_RUN_CONCENTRATION:{start + 1}-{start + 5}:{sum(compound_flags)}/5"
            )

        # Guard against uniform title length within a 5-chapter rolling window
        # (e.g. 4/5 or 5/5 titles having the exact same character count, or all 5 titles compressed into a 1-char span like 6-7 chars).
        w_lengths = [_visible_length(title) for title in window]
        len_counts = {l: w_lengths.count(l) for l in set(w_lengths)}
        dom_len, dom_len_count = max(len_counts.items(), key=lambda item: item[1])
        if (
            (dom_len_count >= 4 or (max(w_lengths) - min(w_lengths) <= 1 and min(w_lengths) >= 5))
            and any(w_lengths[local] == dom_len for local in unprotected_local)
        ):
            blockers.append(
                f"TITLE_DIRECTORY_WINDOW_LENGTH_CONCENTRATION:{start + 1}-{start + 5}:len={dom_len}:count={dom_len_count}/5:span={min(w_lengths)}-{max(w_lengths)}"
            )

    # Guard against single-length dominance across a multi-batch directory (e.g. 58% of all titles being 7-char zhanghui phrases).
    if len(titles) >= 15:
        all_lengths = [_visible_length(t) for t in titles]
        overall_counts = {l: all_lengths.count(l) for l in set(all_lengths)}
        top_len, top_count = max(overall_counts.items(), key=lambda item: item[1])
        if (
            top_len >= 5
            and top_count / len(titles) > 0.35
            and any(all_lengths[idx] == top_len for idx in range(protected_prefix_count, len(titles)))
        ):
            blockers.append(
                f"TITLE_DIRECTORY_SINGLE_LENGTH_DOMINANCE:len={top_len}:count={top_count}/{len(titles)}"
            )

    # Guard against the 5-chapter periodic punctuation cycle (e.g. every 5 chapters repeating
    # [PLAIN, QUESTION, DIALOGUE, EXCLAMATION, PLAIN]) and repetitive "谁在/谁敢...？" titles.
    unprotected_titles = titles[protected_prefix_count:]
    who_questions = [
        idx + 1 for idx, title in enumerate(titles)
        if idx >= protected_prefix_count and re.match(r"^谁(?:在|敢|能|是|把|去|动|偷|给)", re.sub(r"\s+", "", title))
    ]
    if len(who_questions) >= 3:
        blockers.append(f"TITLE_DIRECTORY_WHO_QUESTION_REPETITION:count={len(who_questions)}:chapters={who_questions[:5]}")

    if len(titles) >= 10:
        punct_families = {"QUESTION", "DIALOGUE", "EXCLAMATION"}
        def _punct_cycle_sig(t: str) -> str:
            sig = _structure_signature(t)
            return sig if sig in punct_families or sig in {"COLON", "COMMA_CONTRAST", "COMMA_TWO_CLAUSE", "MULTI_CLAUSE"} else "PLAIN"
        for batch_start in range(0, len(titles) - 9, 5):
            w1 = [_punct_cycle_sig(t) for t in titles[batch_start:batch_start + 5]]
            w2 = [_punct_cycle_sig(t) for t in titles[batch_start + 5:batch_start + 10]]
            if (
                w1 == w2
                and sum(1 for sig in w1 if sig in punct_families) >= 2
                and (batch_start + 9) >= protected_prefix_count
            ):
                blockers.append(
                    f"TITLE_DIRECTORY_PERIODIC_PUNCTUATION_CYCLE:{batch_start + 1}-{batch_start + 10}:{'-'.join(w1)}"
                )

    # Individual title length check: normally 2-8 chars, hard upper limit 12 chars for hook sentences.
    for idx, title in enumerate(titles):
        if idx < protected_prefix_count:
            continue
        vlen = _visible_length(title)
        max_allowed = 12
        if vlen > max_allowed:
            blockers.append(f"TITLE_LENGTH_EXCEEDS_MAXIMUM:{idx + 1}:{title}:{vlen}>{max_allowed}")
    return list(dict.fromkeys(blockers))


def analyze_directory_rhythm(titles: list[str], *, protected_prefix_count: int = 0) -> dict[str, Any]:
    lengths = [_visible_length(title) for title in titles]
    kinds = [_heuristic_kind(title) for title in titles]
    structures = [_structure_signature(title) for title in titles]
    surface_families = [_surface_family(title) for title in titles]
    warnings: list[str] = []
    blocking_reasons = _rolling_structure_blockers(titles, protected_prefix_count=protected_prefix_count)
    if len(titles) >= 5 and max(lengths) - min(lengths) <= 1:
        warnings.append("TITLE_DIRECTORY_LENGTH_TOO_UNIFORM")
    if len(titles) >= 10 and len(set(kinds)) < 3:
        warnings.append("TITLE_DIRECTORY_TYPE_DIVERSITY_LOW")
    plain = [
        title for title in titles
        if _visible_length(title) >= 8
        and not re.search(r"[？?！!：:，,]", title)
        and not re.search(r"\d|为什么|会不会|什么才|谁能", title)
    ]
    if len(titles) >= 10 and len(plain) / len(titles) >= 0.7:
        warnings.append("TITLE_DIRECTORY_SUMMARY_LIKE_CONCENTRATION")
    summary_markers = sum(
        1 for title in titles
        if re.search(r"(?:先|不是|把|说|问|多了一|提出了|负责把)", title)
    )
    if len(titles) >= 10 and summary_markers / len(titles) >= 0.5:
        warnings.append("TITLE_DIRECTORY_SUMMARY_MARKER_CONCENTRATION")
    if len(titles) >= 5:
        for start in range(0, len(titles) - 4):
            window = titles[start:start + 5]
            flags = [_looks_closed_summary(title) for title in window]
            unprotected_local = [
                local for local, global_index in enumerate(range(start, start + 5))
                if global_index >= protected_prefix_count
            ]
            if sum(flags) >= 3 and any(flags[local] for local in unprotected_local):
                warnings.append("TITLE_DIRECTORY_CLOSED_SUMMARY_CONCENTRATION")
                break
    for size, code in ((2, "TITLE_DIRECTORY_PREFIX_RUN"), (-2, "TITLE_DIRECTORY_SUFFIX_RUN")):
        run = 1
        previous = None
        for title in titles:
            token = title[:2] if size > 0 else title[-2:]
            if token == previous and token:
                run += 1
            else:
                run = 1
                previous = token
            if run >= 3:
                warnings.append(code)
                break
    return {
        "titles": titles,
        "visible_lengths": lengths,
        "heuristic_types": kinds,
        "type_count": len(set(kinds)),
        "structure_signatures": structures,
        "structure_type_count": len(set(structures)),
        "surface_families": surface_families,
        "surface_family_count": len(set(surface_families)),
        "protected_prefix_count": protected_prefix_count,
        "blocking_reasons": blocking_reasons,
        "warnings": list(dict.fromkeys(warnings)),
    }


def _validate_receipt(
    *,
    project_id: str,
    chapter: str,
    path: Path,
    raw: bytes,
    text: str,
    number: int,
    final_title: str,
    heading_title: str | None,
    recent_titles: list[dict[str, str]],
) -> tuple[list[str], list[str], dict[str, Any] | None]:
    blockers: list[str] = []
    warnings: list[str] = []
    receipt_path = path.parent.parent / "章节审查" / f"{chapter}_TITLE_REVIEW.json"
    if not receipt_path.is_file():
        return [f"TITLE_REVIEW_MISSING:{chapter}"], warnings, None
    try:
        payload = json.loads(receipt_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return [f"TITLE_REVIEW_INVALID_JSON:{chapter}"], warnings, None
    if not isinstance(payload, dict):
        return [f"TITLE_REVIEW_SCHEMA_INVALID:{chapter}"], warnings, None

    required = {
        "schema_version", "project_id", "chapter", "prose_sha256", "working_title", "final_title",
        "title_candidates", "selected_candidate_index", "selected_title_type", "title_anchor",
        "recent_titles", "hard_gates", "score", "review_result", "review_execution", "reviewed_at",
    }
    if set(payload) != required or payload.get("schema_version") != "1.0":
        blockers.append(f"TITLE_REVIEW_SCHEMA_INVALID:{chapter}")
    if payload.get("project_id") != project_id or payload.get("chapter") != chapter:
        blockers.append(f"TITLE_REVIEW_IDENTITY_MISMATCH:{chapter}")
    if payload.get("prose_sha256") != _sha256_bytes(raw):
        blockers.append(f"TITLE_REVIEW_PROSE_SHA_MISMATCH:{chapter}")
    if payload.get("final_title") != final_title:
        blockers.append(f"TITLE_REVIEW_FINAL_TITLE_MISMATCH:{chapter}")
    if heading_title is None or heading_title != final_title:
        blockers.append(f"TITLE_FILENAME_HEADING_MISMATCH:{chapter}")
    if payload.get("recent_titles") != recent_titles:
        blockers.append(f"TITLE_REVIEW_RECENT_CONTEXT_MISMATCH:{chapter}")

    candidates = payload.get("title_candidates")
    if not isinstance(candidates, list) or len(candidates) < 8:
        blockers.append(f"TITLE_CANDIDATES_INSUFFICIENT:{chapter}")
        candidates = []
    candidate_titles: list[str] = []
    candidate_types: list[str] = []
    for index, row in enumerate(candidates):
        if not isinstance(row, dict) or set(row) != {"title", "type", "anchor"}:
            blockers.append(f"TITLE_CANDIDATE_SCHEMA_INVALID:{chapter}:{index}")
            continue
        title = row.get("title")
        kind = row.get("type")
        anchor = row.get("anchor")
        if not isinstance(title, str) or not title.strip() or _visible_length(title) > 40:
            blockers.append(f"TITLE_CANDIDATE_TITLE_INVALID:{chapter}:{index}")
        if kind not in TITLE_TYPES:
            blockers.append(f"TITLE_CANDIDATE_TYPE_INVALID:{chapter}:{index}")
        if not isinstance(anchor, str) or len(anchor.strip()) < 4:
            blockers.append(f"TITLE_CANDIDATE_ANCHOR_INVALID:{chapter}:{index}")
        if isinstance(title, str):
            candidate_titles.append(title.strip())
        if isinstance(kind, str):
            candidate_types.append(kind)
    if len(set(candidate_titles)) < 8:
        blockers.append(f"TITLE_CANDIDATES_NOT_DISTINCT:{chapter}")
    if len(set(candidate_types)) < 4:
        blockers.append(f"TITLE_CANDIDATE_TYPE_DIVERSITY_LOW:{chapter}")
    candidate_structures = {_structure_signature(title) for title in candidate_titles}
    if len(candidate_titles) >= 8 and len(candidate_structures) < 4:
        blockers.append(f"TITLE_CANDIDATE_STRUCTURE_DIVERSITY_LOW:{chapter}:{len(candidate_structures)}")

    selected_index = payload.get("selected_candidate_index")
    if not isinstance(selected_index, int) or selected_index < 0 or selected_index >= len(candidates):
        blockers.append(f"TITLE_SELECTED_INDEX_INVALID:{chapter}")
    else:
        selected = candidates[selected_index]
        if isinstance(selected, dict):
            if selected.get("title") != final_title:
                blockers.append(f"TITLE_SELECTED_CANDIDATE_MISMATCH:{chapter}")
            if selected.get("type") != payload.get("selected_title_type"):
                blockers.append(f"TITLE_SELECTED_TYPE_MISMATCH:{chapter}")
            if selected.get("anchor") != payload.get("title_anchor"):
                blockers.append(f"TITLE_SELECTED_ANCHOR_MISMATCH:{chapter}")

    hard = payload.get("hard_gates")
    if not isinstance(hard, dict) or set(hard) != set(HARD_GATES):
        blockers.append(f"TITLE_HARD_GATE_SCHEMA_INVALID:{chapter}")
    else:
        for gate in HARD_GATES:
            if hard.get(gate) is not True:
                blockers.append(f"TITLE_HARD_GATE_FAIL:{chapter}:{gate}")

    score = payload.get("score")
    if not isinstance(score, dict) or set(score) != set(SCORE_MAX) | {"total"}:
        blockers.append(f"TITLE_SCORE_SCHEMA_INVALID:{chapter}")
    else:
        total = 0
        for key, maximum in SCORE_MAX.items():
            value = score.get(key)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0 or value > maximum:
                blockers.append(f"TITLE_SCORE_VALUE_INVALID:{chapter}:{key}")
            else:
                total += value
        if score.get("total") != total:
            blockers.append(f"TITLE_SCORE_TOTAL_MISMATCH:{chapter}")
        if not isinstance(score.get("total"), int) or score.get("total", 0) < 80:
            blockers.append(f"TITLE_SCORE_BELOW_80:{chapter}")

    execution = payload.get("review_execution")
    if not isinstance(execution, dict) or set(execution) != {
        "full_text_read", "source_byte_count", "source_line_count", "review_session_id"
    }:
        blockers.append(f"TITLE_REVIEW_EXECUTION_INVALID:{chapter}")
    else:
        if execution.get("full_text_read") is not True:
            blockers.append(f"TITLE_REVIEW_FULL_TEXT_NOT_READ:{chapter}")
        if execution.get("source_byte_count") != len(raw):
            blockers.append(f"TITLE_REVIEW_BYTE_COUNT_MISMATCH:{chapter}")
        if execution.get("source_line_count") != len(text.splitlines()):
            blockers.append(f"TITLE_REVIEW_LINE_COUNT_MISMATCH:{chapter}")
        session = execution.get("review_session_id")
        if not isinstance(session, str) or len(session) < 16:
            blockers.append(f"TITLE_REVIEW_SESSION_INVALID:{chapter}")
    if _parse_time(payload.get("reviewed_at")) is None:
        blockers.append(f"TITLE_REVIEW_TIME_INVALID:{chapter}")
    if payload.get("review_result") != "PASS":
        blockers.append(f"TITLE_REVIEW_NOT_PASS:{chapter}")

    length = _visible_length(final_title)
    if length > 8:
        blockers.append(f"TITLE_VISIBLE_LENGTH_OVER_8:{chapter}:{length}")
    elif length > 5:
        warnings.append(f"TITLE_VISIBLE_LENGTH_OVER_5_NOTICE:{chapter}:{length}")
    if _PLACEHOLDER_RE.fullmatch(final_title.strip()):
        blockers.append(f"TITLE_PLACEHOLDER:{chapter}")
    if _METADATA_LEAK_RE.search(final_title):
        blockers.append(f"TITLE_METADATA_LEAK:{chapter}")
    if any(row["title"] == final_title for row in recent_titles):
        blockers.append(f"TITLE_DUPLICATE_RECENT:{chapter}")

    return list(dict.fromkeys(blockers)), list(dict.fromkeys(warnings)), payload


def run_chapter_title_gate(
    *,
    project_root: Path,
    project_id: str,
    candidate_paths: Iterable[Path],
    formal_directory: str,
    formal_until: int,
) -> dict[str, Any]:
    identities: list[tuple[int, Path, str]] = []
    global_blockers: list[str] = []
    for path in candidate_paths:
        parsed = _filename_identity(path)
        if parsed is None:
            global_blockers.append(f"TITLE_FILENAME_INVALID:{path.name}")
            continue
        identities.append((parsed[0], path, parsed[1]))
    identities.sort(key=lambda row: row[0])

    prior_candidate_titles: dict[int, str] = {}
    rows: list[dict[str, Any]] = []
    all_titles: list[str] = []
    all_warnings: list[str] = []
    first_recent_titles: list[str] = []
    for number, path, final_title in identities:
        chapter = f"CH{number:03d}"
        try:
            raw = path.read_bytes()
            text = raw.decode("utf-8-sig")
        except (OSError, UnicodeDecodeError):
            global_blockers.append(f"TITLE_PROSE_UNREADABLE:{chapter}")
            continue
        heading = _heading_title(text, number)
        recent = _recent_title_context(
            project_root=project_root,
            formal_directory=formal_directory,
            formal_until=formal_until,
            prior_candidate_titles=prior_candidate_titles,
            current_number=number,
        )
        if not first_recent_titles:
            first_recent_titles = [row["title"] for row in recent]
        blockers, warnings, receipt = _validate_receipt(
            project_id=project_id,
            chapter=chapter,
            path=path,
            raw=raw,
            text=text,
            number=number,
            final_title=final_title,
            heading_title=heading,
            recent_titles=recent,
        )
        global_blockers.extend(blockers)
        all_warnings.extend(warnings)
        rows.append({
            "chapter": chapter,
            "final_title": final_title,
            "visible_length": _visible_length(final_title),
            "heading_title": heading,
            "recent_titles": recent,
            "receipt_present": receipt is not None,
            "score_total": (receipt.get("score") or {}).get("total") if isinstance(receipt, dict) else None,
            "blocking_reasons": blockers,
            "warnings": warnings,
        })
        prior_candidate_titles[number] = final_title
        all_titles.append(final_title)

    # Only bring the immediately preceding four titles into rolling five-title
    # structure checks. This catches a new title/batch continuing a stale template
    # without re-blocking production solely because an already-formal older window
    # was homogeneous.
    rhythm_titles = first_recent_titles[-4:] + all_titles
    rhythm = analyze_directory_rhythm(rhythm_titles)
    all_warnings.extend(rhythm["warnings"])
    global_blockers.extend(rhythm.get("blocking_reasons", []))
    return {
        "schema_version": "1.0",
        "policy_id": "CHAPTER_TITLE_GATE_V2",
        "status": "BLOCKED" if global_blockers else "PASS",
        "chapters": rows,
        "directory_rhythm": rhythm,
        "blocking_reasons": list(dict.fromkeys(global_blockers)),
        "warnings": list(dict.fromkeys(all_warnings)),
    }
