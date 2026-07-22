#!/usr/bin/env python3
"""Content gate for directional sample teardowns.

Existence of a Markdown file is not evidence that the isolated analyst could
read the supplied material.  This validator deliberately rejects common
sandbox/access placeholders and requires traceable, functional analysis.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path


BLOCKED = (
    "permission denied", "无法读取", "无法完成", "文件不存在", "请粘贴",
    "请提供文件", "当前沙箱", "当前工作区", "cannot read", "not found",
    "inaccessible", "access denied",
)
REQUIRED = (
    "材料范围", "证据", "开篇", "核心机制", "人物", "关系", "阶段",
    "风险", "污染", "禁止复用", "可迁移",
)


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--teardown", required=True, type=Path)
    parser.add_argument("--parent-task", required=True, type=Path)
    parser.add_argument("--direction-id", required=True)
    parser.add_argument("--title")
    parser.add_argument("--author")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    task = load(args.parent_task)
    direction = next((item for item in task["directions"] if item["direction_id"] == args.direction_id), None)
    if direction is None:
        raise SystemExit(f"unknown direction: {args.direction_id}")
    text = args.teardown.read_text(encoding="utf-8", errors="replace") if args.teardown.exists() else ""
    compact = re.sub(r"\s+", "", text)
    lower = text.lower()
    failures: list[str] = []
    if len(compact) < 900:
        failures.append(f"teardown too short: {len(compact)} characters (minimum 900)")
    for token in BLOCKED:
        if token.lower() in lower:
            failures.append(f"blocked/access placeholder found: {token}")
    title = args.title or direction["candidates"][0]["title"]
    author = args.author or direction["candidates"][0]["author"]
    for value, label in ((title, "title"), (author, "author"),
                         (direction["direction_id"], "direction id"), (direction["name"], "direction name"),
                         (direction["functional_duty"], "functional duty"), (direction["material_scope"], "material scope")):
        if value not in text:
            failures.append(f"missing {label}: {value}")
    missing = [heading for heading in REQUIRED if heading not in text]
    if missing:
        failures.append("missing required analysis coverage: " + ", ".join(missing))
    if direction["material_scope"] == "full_authorized_text" and not any(token in text for token in ("全文", "全本", "全书")):
        failures.append("full-text direction lacks explicit whole-book coverage")
    receipt = {
        "schema_version": "1.0",
        "validator": "validate_sample_teardown",
        "validated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "direction_id": direction["direction_id"],
        "title": title,
        "author": author,
        "material_scope": direction["material_scope"],
        "teardown_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "character_count": len(compact),
        "status": "passed" if not failures else "failed",
        "failures": failures,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, ensure_ascii=False))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
