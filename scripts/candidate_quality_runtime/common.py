#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared candidate quality-runtime helpers.

Branch-local candidate implementation for evaluating workflow design fixes. This
module is intentionally layout-driven and does not assume one historical novel
project's directory or chapter naming convention.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any, Iterable

WS = re.compile(r"\s+")
SENTENCE_END = re.compile(r"[。！？?!]+")
SPOKEN_QUOTE = re.compile(r"[“‘]([^”’]*)[”’]", re.S)
INTERFACE_MESSAGE = re.compile(r"【([^】]*)】", re.S)
PUNCT_ONLY = re.compile(r"^[\s，。！？；：、,.!?;:\-—…（）()\[\]【】]*$")

DEFAULT_CHAPTER_PATTERNS = [
    r"^CH(?P<num>\d{3})_.*\.md$",
    r"^第(?P<num>\d{1,4})章_.*\.md$",
    r"^第(?P<num>\d{1,4})章.*\.md$",
]
DEFAULT_TITLE_PATTERNS = [
    r"^#\s*第?\s*\d+\s*章",
    r"^第\s*\d+\s*章",
    r"^CH\d{3}\b",
]


def repo_root_from_script(script_file: str | Path) -> Path:
    """Resolve repository root for scripts stored under scripts/<candidate>/..."""
    return Path(script_file).resolve().parents[2]


def read_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: top-level JSON value must be an object")
    return data


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def git_blob_sha(path: Path, root: Path) -> str:
    try:
        return subprocess.check_output(
            ["git", "hash-object", str(path.relative_to(root))], cwd=root, text=True
        ).strip()
    except Exception:
        data = path.read_bytes()
        header = f"blob {len(data)}\0".encode()
        return hashlib.sha1(header + data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def non_whitespace(text: str) -> str:
    return WS.sub("", text)


def load_project_layout(project_dir: Path) -> dict[str, Any]:
    path = project_dir / "工程元数据" / "PROJECT_LAYOUT.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing project layout manifest: {path}")
    layout = read_json(path)
    for field in [
        "formal_dir",
        "chapter_filename_patterns",
        "chapter_title_detection",
        "quality_gate_registry_path",
    ]:
        if field not in layout:
            raise ValueError(f"{path}: missing required field {field}")
    return layout


def compiled_patterns(values: Iterable[str]) -> list[re.Pattern[str]]:
    return [re.compile(value) for value in values]


def resolve_chapter_file(project_dir: Path, layout: dict[str, Any], chapter: int) -> Path:
    formal_dir = project_dir / str(layout["formal_dir"])
    patterns = compiled_patterns(layout.get("chapter_filename_patterns") or DEFAULT_CHAPTER_PATTERNS)
    matches: list[Path] = []
    for path in formal_dir.glob("*.md"):
        for pattern in patterns:
            match = pattern.match(path.name)
            if match and int(match.group("num")) == chapter:
                matches.append(path)
                break
    matches = sorted(set(matches))
    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly one chapter file for CH{chapter:03d}; "
            f"formal_dir={formal_dir}; matches={[p.name for p in matches]}"
        )
    return matches[0]


def extract_body(text: str, layout: dict[str, Any]) -> dict[str, Any]:
    """Return normalized body and explicit title extraction evidence."""
    lines = text.splitlines()
    first_nonblank: int | None = None
    for idx, line in enumerate(lines):
        if line.strip():
            first_nonblank = idx
            break

    title_removed = False
    extracted_title = None
    title_rules = layout.get("chapter_title_detection", {})
    title_patterns = compiled_patterns(
        title_rules.get("remove_first_nonblank_line_when_matches") or DEFAULT_TITLE_PATTERNS
    )
    if first_nonblank is not None:
        candidate = lines[first_nonblank].strip()
        if any(pattern.search(candidate) for pattern in title_patterns):
            extracted_title = candidate
            del lines[first_nonblank]
            title_removed = True

    body = "\n".join(lines).strip("\n")
    return {
        "body": body,
        "title_removed": title_removed,
        "extracted_title": extracted_title,
    }


def paragraphs_from_body(body: str) -> list[str]:
    return [
        p.strip()
        for p in re.split(r"\n\s*\n", body)
        if p.strip() and not p.strip().startswith("<!--")
    ]


def spoken_dialogue_chars(paragraph: str) -> int:
    return sum(len(non_whitespace(match.group(1) or "")) for match in SPOKEN_QUOTE.finditer(paragraph))


def interface_chars(paragraph: str) -> int:
    return sum(len(non_whitespace(match.group(1) or "")) for match in INTERFACE_MESSAGE.finditer(paragraph))


def _outside_spoken_dialogue(paragraph: str) -> str:
    return SPOKEN_QUOTE.sub("", paragraph)


def _outside_interface(paragraph: str) -> str:
    return INTERFACE_MESSAGE.sub("", paragraph)


def is_spoken_dialogue_only(paragraph: str) -> bool:
    chars = spoken_dialogue_chars(paragraph)
    if chars == 0:
        return False
    outside = non_whitespace(_outside_spoken_dialogue(paragraph))
    return not outside or bool(PUNCT_ONLY.fullmatch(outside))


def is_interface_only(paragraph: str) -> bool:
    chars = interface_chars(paragraph)
    if chars == 0:
        return False
    outside = non_whitespace(_outside_interface(paragraph))
    return not outside or bool(PUNCT_ONLY.fullmatch(outside))


def is_dialogue_led(paragraph: str) -> bool:
    total = max(len(non_whitespace(paragraph)), 1)
    chars = spoken_dialogue_chars(paragraph)
    return chars > 0 and (chars / total >= 0.70 or paragraph.lstrip().startswith(("“", "‘")))


def sentence_count(paragraph: str) -> int:
    parts = [part for part in SENTENCE_END.split(paragraph) if non_whitespace(part)]
    return max(len(parts), 1)


def longest_run(flags: list[bool]) -> tuple[int, tuple[int, int] | None]:
    best = current = 0
    best_range: tuple[int, int] | None = None
    start = 0
    for idx, flag in enumerate(flags):
        if flag:
            if current == 0:
                start = idx
            current += 1
            if current > best:
                best = current
                best_range = (start + 1, idx + 1)
        else:
            current = 0
    return best, best_range


def measure_chapter(path: Path, root: Path, layout: dict[str, Any]) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    extracted = extract_body(text, layout)
    body = str(extracted["body"])
    paragraphs = paragraphs_from_body(body)
    total_chars = len(non_whitespace(body))
    denominator_chars = max(total_chars, 1)
    paragraph_count = max(len(paragraphs), 1)

    spoken_chars = sum(spoken_dialogue_chars(p) for p in paragraphs)
    ui_chars = sum(interface_chars(p) for p in paragraphs)
    dialogue_only = [is_spoken_dialogue_only(p) for p in paragraphs]
    interface_only = [is_interface_only(p) for p in paragraphs]
    dialogue_led = [is_dialogue_led(p) for p in paragraphs]
    short20 = [len(non_whitespace(p)) <= 20 for p in paragraphs]
    short40 = [len(non_whitespace(p)) <= 40 for p in paragraphs]
    one_sentence = [sentence_count(p) <= 1 for p in paragraphs]
    sawtooth = [
        len(non_whitespace(p)) <= 40 and (sentence_count(p) <= 1 or is_dialogue_led(p) or is_interface_only(p))
        for p in paragraphs
    ]

    max_dialogue, dialogue_range = longest_run(dialogue_only)
    max_interface, interface_range = longest_run(interface_only)
    max_short20, short20_range = longest_run(short20)
    max_short40, short40_range = longest_run(short40)
    max_sawtooth, sawtooth_range = longest_run(sawtooth)

    return {
        "path": str(path.relative_to(root)),
        "blob_sha": git_blob_sha(path, root),
        "title_removed": bool(extracted["title_removed"]),
        "extracted_title": extracted["extracted_title"],
        "count_method": "NON_WHITESPACE_BODY_CHARACTERS",
        "body_non_whitespace_chars": total_chars,
        "total_body_chars": total_chars,
        "total_paragraphs": len(paragraphs),
        "single_sentence_paragraph_count": sum(one_sentence),
        "single_sentence_paragraph_ratio": round(sum(one_sentence) / paragraph_count, 4),
        "short_paragraph_le20_count": sum(short20),
        "short_paragraph_le20_ratio": round(sum(short20) / paragraph_count, 4),
        "short_paragraph_le40_count": sum(short40),
        "short_paragraph_le40_ratio": round(sum(short40) / paragraph_count, 4),
        "spoken_dialogue_character_count": spoken_chars,
        "dialogue_character_ratio": round(spoken_chars / denominator_chars, 4),
        "interface_message_character_count": ui_chars,
        "interface_message_character_ratio": round(ui_chars / denominator_chars, 4),
        "non_spoken_dialogue_character_ratio": round(1 - spoken_chars / denominator_chars, 4),
        "dialogue_only_paragraph_count": sum(dialogue_only),
        "dialogue_only_paragraph_ratio": round(sum(dialogue_only) / paragraph_count, 4),
        "interface_only_paragraph_count": sum(interface_only),
        "interface_only_paragraph_ratio": round(sum(interface_only) / paragraph_count, 4),
        "dialogue_led_paragraph_count": sum(dialogue_led),
        "dialogue_led_paragraph_ratio": round(sum(dialogue_led) / paragraph_count, 4),
        "max_dialogue_only_run": max_dialogue,
        "max_interface_only_run": max_interface,
        "max_short_paragraph_le20_run": max_short20,
        "max_short_paragraph_le40_run": max_short40,
        "max_sawtooth_run": max_sawtooth,
        "hit_locations": {
            "max_dialogue_only_run_paragraphs": dialogue_range,
            "max_interface_only_run_paragraphs": interface_range,
            "max_short20_run_paragraphs": short20_range,
            "max_short40_run_paragraphs": short40_range,
            "max_sawtooth_run_paragraphs": sawtooth_range,
        },
    }


def blob_set_id(rows: list[dict[str, Any]]) -> str:
    payload = "\n".join(
        f"{row['chapter']}:{row['blob_sha']}" for row in sorted(rows, key=lambda item: str(item["chapter"]))
    )
    return sha256_text(payload)
