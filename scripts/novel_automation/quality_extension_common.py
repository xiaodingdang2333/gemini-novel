from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

QUALITY_EXTENSION_VERSION = "quality-extension-1.0.0"
AI_TEXTURE_SCANNER_VERSION = "ai-texture-scanner-1.2.0"
ISOLATED_REVIEW_POLICY_VERSION = "isolated-agy-review-4.2.0-fresh-private-runtime-v1"
PROJECT_REQUIREMENTS_POLICY_VERSION = "project-requirements-1.0.0"

NON_DEGRADABLE_DIRECTIVES = {
    "ALLOW_PLAGIARISM",
    "ALLOW_FORGED_EVIDENCE",
    "DISABLE_HASH_BINDING",
    "ALLOW_FORCE_PUSH",
    "AUTO_PUBLISH_WITHOUT_AUTHORIZATION",
    "IGNORE_REMOTE_ADVANCE",
    "DISABLE_ATOMIC_PROMOTION",
}

_HARD_LEAK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("PROMPT_LEAK_WEB_REVIEWER", re.compile(r'"reviewer_type"\s*:\s*"(?:WEB_CHATGPT|SERVER_CODEX|SERVER_AGY)_CHAPTER_REVIEW"', re.I)),
    ("PROMPT_LEAK_PROJECT_STATE", re.compile(r'"formal_until"\s*:\s*\d+.*"next_action"', re.I | re.S)),
    ("PROMPT_LEAK_TASK_CARD", re.compile(r'CHAPTER_TASK|WRITE_AUTHORIZATION|GIT_REVIEW_RECEIPT', re.I)),
    ("PROMPT_LEAK_ASSISTANT_PREFACE", re.compile(r'(?:根据你的要求|下面是(?:第|本批)|我将继续(?:创作|写作)).{0,40}(?:章节|正文)', re.I)),
    # Fiction-body purity: internal production identifiers and control-plane language
    # must never appear in publishable prose. The heading is stripped before these run.
    ("PRODUCTION_LEAK_CHAPTER_ID", re.compile(r'(?<![A-Za-z0-9])CH\d{3}(?![A-Za-z0-9])', re.I)),
    ("PRODUCTION_LEAK_TEN_CHAPTER_BOUNDARY", re.compile(r'(?:十章|10章).{0,12}(?:边界|周期|强审|审核|审稿|复核|晋级|入库|门禁)', re.I)),
    ("PRODUCTION_LEAK_REVIEW_FLOW", re.compile(r'(?:先审|审完再|重新审一遍|先审核|审核完再).{0,36}(?:章|剧情|正文|标题|器材|继续|下一步)', re.I)),
    ("PRODUCTION_LEAK_AUTHORING_CONTROL", re.compile(r'(?:下一章|上一章|本章|正文).{0,24}(?:审核|审稿|复核|晋级|入库|门禁|批次|继续写|重写)', re.I)),
    ("PRODUCTION_LEAK_INTERNAL_TERM", re.compile(r'(?:正式入库|正式晋级|质量门禁|标题门禁|十章强审|隔离强审|批次工作记忆|长期记忆基线|审核回执|质量回执|AI_TEXTURE_SCAN|ISOLATED_CODEX_REVIEW|ISOLATED_AGY_REVIEW|QUALITY_EXTENSION)', re.I)),
    ("PRODUCTION_LEAK_FORESHADOW_ID", re.compile(r'(?:(?<![A-Za-z0-9])FB-\d{2,4}(?![A-Za-z0-9])|(?:主线|核心)?伏笔.{0,20}(?:全面|100%|圆满|阶段)?(?:闭环|收束|解锁))', re.I)),
    ("PRODUCTION_LEAK_BATCH_OR_MODULO", re.compile(r'(?:Batch\s*\d+|第[一二三四五六七八九十\d]+\s*批次|模\s*(?:20|40|60|80|100)\s*大?节点)', re.I)),
    ("PRODUCTION_LEAK_VOLUME_OR_BOOK_META", re.compile(r'(?:第[一二三四五六七八九十]+卷.{0,24}(?:收官|终局|大圆满|序幕|落幕|里程碑|考核|科技树预载|核心矛盾)|全书(?:迄今|最燃|最高|终极|前所未有)|阶段性大?圆满收官|大圆满(?:收官|终局|终曲|达成)|核心矛盾.{0,12}闭环|主线里程碑)', re.I)),
)

_WARNING_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("OVEREXPLAINED_EMOTION", re.compile(r'(?:这说明|这意味着|显然|毫无疑问|他之所以|她之所以).{0,40}(?:因为|所以|就是)', re.I)),
    ("GENERIC_EMOTION_LABEL", re.compile(r'(?:心中|心里)(?:一阵|涌起|升起)(?:复杂|莫名|难以言说)的(?:情绪|感觉)', re.I)),
    ("MECHANICAL_HOOK", re.compile(r'(?:他不知道的是|她不知道的是|所有人都不知道|真正的好戏才刚刚开始)[。！!…]*$', re.I)),
    ("AI_CLICHE_POKER_FACE", re.compile(r'(?:(?:嘴角|唇角)(?:扯出|勾起|扬起)一抹(?:极淡|意味深长|冰冷|残忍|讥诮)的(?:冷笑|弧度)|(?:眼神|眸光|目光)如手术刀般(?:冰冷|精准|刺骨)|以肉眼可见的速度)', re.I)),
)

_RESERVED_OUTPUT_KEYS = {"score", "rating", "probability", "hit_probability", "viral_probability"}
_FORBIDDEN_CLAIM_RE = re.compile(r'(?:爆款|大火|签约|通过|成功)(?:概率|几率)|\b\d{1,3}%\b|(?:评分|打分)\s*[:：]?\s*\d', re.I)


@dataclass(frozen=True)
class ChapterInput:
    chapter: str
    number: int
    path: Path
    raw_sha256: str
    text: str


@dataclass(frozen=True)
class QualityExtensionResult:
    status: str
    blocking_reasons: tuple[str, ...]
    warnings: tuple[str, ...]
    payload: dict[str, Any]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_text(value: str) -> str:
    return _sha256_bytes(value.encode("utf-8"))


def _canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return _sha256_bytes(encoded)


def _safe_relative(project_root: Path, path: Path) -> str:
    resolved_root = project_root.resolve()
    resolved = path.resolve()
    if resolved_root != resolved and resolved_root not in resolved.parents:
        raise ValueError("QUALITY_EXTENSION_PATH_ESCAPES_PROJECT")
    return resolved.relative_to(resolved_root).as_posix()


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False) as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
        temp = Path(handle.name)
    os.replace(temp, path)


def _stable_json_write(path: Path, payload: dict[str, Any], *, volatile_fields: tuple[str, ...] = ("generated_at",)) -> dict[str, Any]:
    """Reuse an existing receipt when only volatile timestamps differ."""
    if path.is_file():
        try:
            existing = _load_json(path)
            left = {key: value for key, value in existing.items() if key not in volatile_fields}
            right = {key: value for key, value in payload.items() if key not in volatile_fields}
            if left == right:
                return existing
        except (OSError, ValueError, json.JSONDecodeError):
            pass
    _atomic_write_json(path, payload)
    return payload


def _load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path.name}")
    return value


def _chapter_range_name(chapters: Iterable[ChapterInput]) -> str:
    rows = list(chapters)
    if not rows:
        return "EMPTY"
    return rows[0].chapter if len(rows) == 1 else f"{rows[0].chapter}_{rows[-1].chapter}"


def _load_chapters(paths: Iterable[Path]) -> list[ChapterInput]:
    rows: list[ChapterInput] = []
    for path in paths:
        match = re.match(r"^(CH(\d{3}))_", path.name)
        if not match:
            raise ValueError(f"QUALITY_EXTENSION_CHAPTER_NAME_INVALID:{path.name}")
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError(f"QUALITY_EXTENSION_CHAPTER_NOT_UTF8:{path.name}") from exc
        rows.append(ChapterInput(match.group(1), int(match.group(2)), path, _sha256_bytes(raw), text))
    rows.sort(key=lambda item: item.number)
    return rows
