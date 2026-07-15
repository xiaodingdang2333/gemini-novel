#!/usr/bin/env python3
"""Generate and validate clickable README navigation for every market-kb book."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

REPO_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = REPO_ROOT / "market-kb" / "01_SAMPLE_REGISTRY.json"
BOOKS_ROOT = REPO_ROOT / "market-kb" / "books"

REGISTRY_REL = "../../../../01_SAMPLE_REGISTRY.json"
INDEX_REL = "../../../../书目索引.md"
SELECTION_REL = "../../../../FOUNDATION_SAMPLE_SELECTION_2026-07.md"
KB_README_REL = "../../../../README.md"
LIB03_REL = "../../../../03_STRUCTURAL_TROPE_LIBRARY.json"
LIB09_REL = "../../../../09_LIFECYCLE_MODEL_LIBRARY.json"
ISOLATION_POLICY_REL = (
    "../../../../../workflow/v2.2-LTS/SAMPLE_AND_FINAL_AUDIT_POLICY.json"
)


def markdown_path(path: str) -> str:
    """Percent-encode unsafe characters while retaining relative path syntax."""
    return quote(path, safe="/._-#?=&")


def registry_line_numbers(raw_text: str, sample_ids: set[str]) -> dict[str, int]:
    """Return 1-based line numbers for one-line sample records in the registry."""
    line_numbers: dict[str, int] = {}
    for line_no, line in enumerate(raw_text.splitlines(), start=1):
        match = re.match(r'^\s+"([^"]+)":\s*\{', line)
        if match and match.group(1) in sample_ids:
            line_numbers[match.group(1)] = line_no
    missing = sorted(sample_ids - line_numbers.keys())
    if missing:
        raise ValueError(f"Cannot locate sample registry lines for: {missing}")
    return line_numbers


def book_dir(sample: dict[str, object]) -> Path:
    return (
        BOOKS_ROOT
        / str(sample["platform"])
        / str(sample["channel"])
        / f'{sample["title"]}__{sample["author"]}'
    )


def source_link(sample: dict[str, object], current_book_dir: Path, registry_link: str) -> tuple[str, str, str]:
    source_ref = str(sample["source_ref"])
    if source_ref.startswith("repo:"):
        source_path = REPO_ROOT / source_ref.removeprefix("repo:")
        relative = source_path.relative_to(REPO_ROOT)
        target = "../../../../../" + relative.as_posix()
        note = ""
        provenance = "仓库内原文可直接打开。"
        return markdown_path(target), note, provenance

    note = "（外部上传源；仓库未保留原文件，点击查看精确来源记录）"
    provenance = (
        "原始上传文件未纳入 Git 仓库；当前只能跳转到精确来源记录，"
        "不能伪造原文路径。"
    )
    return registry_link, note, provenance


def render_readme(sample_id: str, sample: dict[str, object], registry_line: int) -> str:
    registry_link = f"{REGISTRY_REL}#L{registry_line}"
    source_target, source_note, provenance = source_link(
        sample, book_dir(sample), registry_link
    )

    teardown_status = str(sample["teardown_status"])
    source_quality = str(sample.get("source_quality_status", "UNKNOWN"))
    partial = "CLEAN_WINDOWS" in teardown_status or source_quality == "PARTIAL_USABLE"
    scope_note = (
        "该样本只基于已验证干净窗口，不能视为全文完整拆书。"
        if partial
        else "历史流程未统一保留单书结构化拆书包；结论以注册表和聚合知识库为准。"
    )

    return f"""# 《{sample["title"]}》—作者：{sample["author"]}

> 快捷入口：[书目索引]({INDEX_REL}) · [样本登记]({registry_link}) · [知识库总览]({KB_README_REL})

- 平台／频道：[{sample["platform"]}／{sample["channel"]}]({INDEX_REL})
- 样本职责：[{sample["sample_duty"]}]({SELECTION_REL})
- 历史拆书：[{teardown_status}]({registry_link})
- 来源质量：[{source_quality}]({registry_link})
- 原文：[`{sample["source_ref"]}`]({source_target}){source_note}
- 内容指纹：[`{sample["content_hash"]}`]({registry_link})
- 章节索引：[`{sample["chapter_index"]}`]({registry_link})（历史仅保留摘要）
- 知识库：[`KB-FOUNDATION-023-SATURATED`]({KB_README_REL})
- 聚合结论：[`03_STRUCTURAL_TROPE_LIBRARY.json`]({LIB03_REL}) 至 [`09_LIFECYCLE_MODEL_LIBRARY.json`]({LIB09_REL})
- 来源隔离：[旧样本使用前必须补审]({ISOLATION_POLICY_REL})

> {provenance} {scope_note}
"""


def load_registry() -> tuple[str, dict[str, dict[str, object]]]:
    raw = REGISTRY_PATH.read_text(encoding="utf-8")
    payload = json.loads(raw)
    samples = payload.get("samples")
    if not isinstance(samples, dict):
        raise ValueError("market-kb/01_SAMPLE_REGISTRY.json has no samples object")
    return raw, samples


def validate_repo_source(sample_id: str, sample: dict[str, object]) -> str | None:
    source_ref = str(sample["source_ref"])
    if not source_ref.startswith("repo:"):
        return None
    target = REPO_ROOT / source_ref.removeprefix("repo:")
    if not target.is_file():
        return f"{sample_id}: repository source is missing: {target.relative_to(REPO_ROOT)}"
    return None


def run(write: bool) -> int:
    raw, samples = load_registry()
    line_numbers = registry_line_numbers(raw, set(samples))
    errors: list[str] = []

    for sample_id, sample in samples.items():
        target_dir = book_dir(sample)
        readme_path = target_dir / "README.md"
        expected = render_readme(sample_id, sample, line_numbers[sample_id])

        source_error = validate_repo_source(sample_id, sample)
        if source_error:
            errors.append(source_error)

        if write:
            target_dir.mkdir(parents=True, exist_ok=True)
            readme_path.write_text(expected, encoding="utf-8")
        elif not readme_path.is_file():
            errors.append(f"{sample_id}: missing {readme_path.relative_to(REPO_ROOT)}")
        elif readme_path.read_text(encoding="utf-8") != expected:
            errors.append(f"{sample_id}: README navigation is stale or non-clickable")

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1

    action = "updated" if write else "validated"
    print(f"{action} {len(samples)} clickable market-kb book README files")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="rewrite all book README files")
    mode.add_argument("--check", action="store_true", help="fail if generated README files differ")
    args = parser.parse_args()
    return run(write=args.write)


if __name__ == "__main__":
    sys.exit(main())
