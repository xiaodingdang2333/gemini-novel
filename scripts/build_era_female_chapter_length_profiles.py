from __future__ import annotations

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "source-samples" / "inbox-large"
OUT_ROOT = ROOT / "market-kb" / "staging" / "ERA-FEMALE-20260708"

TARGETS = [
    {
        "sample_id": "ERA-FEMALE-SAMPLE-001",
        "title": "上交系统后，我挺着孕肚在七零搞科研",
        "author": "妖二凌",
        "filename": "上交系统后，我挺着孕肚在七零搞科研(妖二凌).txt",
    },
    {
        "sample_id": "ERA-FEMALE-SAMPLE-002",
        "title": "七零：科研大佬带飞签到锦鲤躺赢",
        "author": "归嫣",
        "filename": "七零：科研大佬带飞签到锦鲤躺赢(归嫣).txt",
    },
]

CHAPTER_RE = re.compile(
    r"^\s*(?:正文\s*)?第\s*([0-9零一二三四五六七八九十百千万两]+)\s*[章回]\s*(.*)\s*$"
)
PLACEHOLDER_PATTERNS = (
    "发错了",
    "跳过此章",
    "正在手打中",
    "内容更新后",
    "请稍后刷新",
    "本章完",
)
SITE_NOISE_PATTERNS = (
    "番茄小说",
    "加入书架",
    "下载客户端",
    "广告",
    "页面加载",
)


def read_text(path: Path) -> tuple[str, str]:
    data = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "gb18030", "utf-16", "utf-16-le", "utf-16-be"):
        try:
            return data.decode(enc), enc
        except UnicodeDecodeError:
            continue
    raise UnicodeError(f"Unable to decode {path}")


def percentile(values: list[int], p: float) -> float:
    if not values:
        return 0.0
    vals = sorted(values)
    if len(vals) == 1:
        return float(vals[0])
    pos = (len(vals) - 1) * p
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return float(vals[lo])
    frac = pos - lo
    return vals[lo] * (1 - frac) + vals[hi] * frac


def body_char_count(lines: list[str]) -> int:
    body = "\n".join(lines)
    return len(re.sub(r"\s+", "", body))


def parse_chapters(text: str) -> list[dict[str, object]]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    heads: list[tuple[int, str]] = []
    for idx, line in enumerate(lines):
        if CHAPTER_RE.match(line):
            heads.append((idx, line.strip()))

    chapters: list[dict[str, object]] = []
    for i, (start, heading) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(lines)
        body_lines = lines[start + 1:end]
        body_text = "\n".join(body_lines).strip()
        count = body_char_count(body_lines)
        placeholder_hits = [p for p in PLACEHOLDER_PATTERNS if p in body_text]
        site_noise_hits = [p for p in SITE_NOISE_PATTERNS if p in body_text]
        valid = True
        reasons: list[str] = []
        if count < 300:
            valid = False
            reasons.append("TOO_SHORT_TO_BE_VALID_CHAPTER")
        if placeholder_hits:
            valid = False
            reasons.append("PLACEHOLDER_OR_ERRONEOUS_CHAPTER")
        # Site strings alone do not invalidate a chapter; only record them.
        chapters.append({
            "chapter_index": i + 1,
            "heading": heading,
            "body_chars": count,
            "valid": valid,
            "invalid_reasons": reasons,
            "placeholder_hits": placeholder_hits,
            "site_noise_hits": site_noise_hits,
        })
    return chapters


def profile_sample(sample: dict[str, str]) -> dict[str, object]:
    path = SOURCE_ROOT / sample["filename"]
    text, encoding = read_text(path)
    chapters = parse_chapters(text)
    valid = [c for c in chapters if c["valid"]]
    lengths = [int(c["body_chars"]) for c in valid]
    early10 = lengths[:10]
    early30 = lengths[:30]
    return {
        "sample_id": sample["sample_id"],
        "title": sample["title"],
        "author": sample["author"],
        "source_path": str(path.relative_to(ROOT)),
        "encoding": encoding,
        "count_method": "NON_WHITESPACE_BODY_CHARACTERS",
        "detected_chapter_count": len(chapters),
        "valid_chapter_count": len(valid),
        "invalid_chapter_count": len(chapters) - len(valid),
        "invalid_chapters": [c for c in chapters if not c["valid"]],
        "p10": round(percentile(lengths, 0.10), 1),
        "p25": round(percentile(lengths, 0.25), 1),
        "median": round(percentile(lengths, 0.50), 1),
        "mean": round(sum(lengths) / len(lengths), 1) if lengths else 0,
        "p75": round(percentile(lengths, 0.75), 1),
        "p90": round(percentile(lengths, 0.90), 1),
        "min_observed": min(lengths) if lengths else 0,
        "max_observed": max(lengths) if lengths else 0,
        "early_10_mean": round(sum(early10) / len(early10), 1) if early10 else 0,
        "early_30_mean": round(sum(early30) / len(early30), 1) if early30 else 0,
        "source_quality_status": "PASS_WITH_SCOPED_EXCLUSIONS" if len(valid) >= 30 else "PARTIAL_LENGTH_PROFILE",
        "chapter_function_length_notes": "Length profile only; chapter-function classes were not inferred from raw sample text.",
    }


def recommend(profiles: list[dict[str, object]]) -> dict[str, object]:
    # Weight both samples equally by their profile center rather than allowing the longer book to dominate.
    medians = [float(p["median"]) for p in profiles]
    p10s = [float(p["p10"]) for p in profiles]
    p25s = [float(p["p25"]) for p in profiles]
    p75s = [float(p["p75"]) for p in profiles]
    p90s = [float(p["p90"]) for p in profiles]
    early30s = [float(p["early_30_mean"]) for p in profiles]

    sample_median_center = sum(medians) / len(medians)
    sample_p10_center = sum(p10s) / len(p10s)
    sample_p25_center = sum(p25s) / len(p25s)
    sample_p75_center = sum(p75s) / len(p75s)
    sample_p90_center = sum(p90s) / len(p90s)
    early30_center = sum(early30s) / len(early30s)
    arithmetic_average_target = 1_000_000 / 360

    # Conservative recommendation: normal range follows interquartile evidence but must contain project arithmetic target.
    normal_min = int(round(min(sample_p25_center, arithmetic_average_target) / 100.0) * 100)
    normal_max = int(round(max(sample_p75_center, arithmetic_average_target + 300) / 100.0) * 100)

    # hard_min follows the stronger of: average sample p10 center and 85% of normal_min.
    hard_floor = max(sample_p10_center, normal_min * 0.85)
    hard_min = int(math.ceil(hard_floor / 100.0) * 100)

    short_exception_min = int(math.floor((hard_min * 0.86) / 100.0) * 100)
    pivot_min = int(round(max(sample_median_center, arithmetic_average_target) / 100.0) * 100)
    pivot_max = int(round(max(sample_p90_center, pivot_min + 500) / 100.0) * 100)
    soft_max = int(math.ceil(max(sample_p90_center * 1.15, pivot_max + 300) / 100.0) * 100)

    return {
        "recommendation_id": "LL-BJ-WATER-LENGTH-RECOMMENDATION-002",
        "source_sample_set": [p["sample_id"] for p in profiles],
        "channel": "女频",
        "genre": "年代 / 专业能力成长 / 建设",
        "pacing_type": "ABILITY_CREATES_NEXT_PROBLEM",
        "target_total_words": 1_000_000,
        "planned_chapter_count": 360,
        "arithmetic_average_target": round(arithmetic_average_target, 1),
        "sample_length_evidence": {
            "sample_median_center": round(sample_median_center, 1),
            "sample_p10_center": round(sample_p10_center, 1),
            "sample_p25_center": round(sample_p25_center, 1),
            "sample_p75_center": round(sample_p75_center, 1),
            "sample_p90_center": round(sample_p90_center, 1),
            "early_30_mean_center": round(early30_center, 1),
        },
        "normal_target_min": normal_min,
        "normal_target_max": normal_max,
        "hard_min": hard_min,
        "short_exception_min": short_exception_min,
        "pivot_payoff_preferred_min": pivot_min,
        "pivot_payoff_preferred_max": pivot_max,
        "soft_max_review_threshold": soft_max,
        "rationale": "Derived from two audited era-female samples plus 1,000,000/360 arithmetic target. Samples are used for length distribution only; semantic exclusions from prior SOURCE_QUALITY_AUDIT remain active.",
        "retroactivity": "NON_RETROACTIVE_IF_CONTRACT_TIGHTENS_AFTER_CH001_CH010_STRONG_QA",
        "effective_scope": "CH011_AND_LATER_IF_ADOPTED",
    }


def main() -> None:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    profiles = [profile_sample(s) for s in TARGETS]
    recommendation = recommend(profiles)
    payload = {
        "profile_run_id": "ERA-FEMALE-CHAPTER-LENGTH-PROFILE-20260709",
        "profiles": profiles,
        "project_recommendation": recommendation,
    }
    out = OUT_ROOT / "CHAPTER_LENGTH_PROFILES_AND_PROJECT_RECOMMENDATION_20260709.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
