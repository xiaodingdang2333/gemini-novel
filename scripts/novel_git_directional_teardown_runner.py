#!/usr/bin/env python3
"""Rebuild directional teardowns from locally retained, authorized materials.

Raw prose is copied only to /tmp/novel-teardown-workspaces.  Git receives the
audit/index, batch-level abstract evidence, final teardown, and validation
receipt.  The runner intentionally processes directions in task-array order.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CODEX = Path("/root/.nvm/versions/node/v22.22.3/bin/codex")
LOCAL_ROOT = Path("/home/admin/ai/txt")
WORK_ROOT = Path("/tmp/novel-teardown-workspaces")
HEADING = re.compile(r"(?m)^\s*(第\s*([\d零一二三四五六七八九十百千两]+)\s*章[^\n]{0,100})")


def now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def find_full_text(title: str) -> Path:
    roots = [LOCAL_ROOT / "download" / "manual-directional", LOCAL_ROOT / "download"]
    candidates: list[Path] = []
    for root in roots:
        if root.exists():
            candidates.extend(path for path in root.rglob("*.txt") if title in path.name)
    if not candidates:
        raise FileNotFoundError(f"no local full text found for {title}")
    return max(candidates, key=lambda item: item.stat().st_size)


def find_packet(title: str) -> list[Path]:
    candidates = list((LOCAL_ROOT / "排行榜" / "拆书分析").glob(f"{title}/selected/*.txt"))
    if not candidates:
        raise FileNotFoundError(f"no selected chapter bodies found for {title}")
    return sorted(candidates)


def split_full_text(text: str, chapter_limit: int = 400) -> list[tuple[str, str]]:
    matches = list(HEADING.finditer(text))
    if len(matches) < 3:
        return [("全文（未识别章节标题）", text)]
    chunks: list[tuple[str, str]] = []
    for start in range(0, len(matches), chapter_limit):
        first = matches[start]
        end_index = min(start + chapter_limit, len(matches))
        end = matches[end_index].start() if end_index < len(matches) else len(text)
        chunks.append((f"{first.group(1).strip()} 至 {matches[end_index - 1].group(1).strip()}", text[first.start():end]))
    return chunks


def run_codex(workspace: Path, prompt: str, output: Path, timeout: int) -> tuple[bool, str]:
    command = [str(CODEX), "exec", "--cd", str(workspace), "--sandbox", "read-only", "--output-last-message", str(output), prompt]
    try:
        completed = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, f"Codex timeout after {timeout}s"
    if completed.returncode == 0 and output.exists() and output.stat().st_size > 200:
        return True, "ok"
    return False, ((completed.stderr or "") + "\n" + (completed.stdout or ""))[-1600:]


def prepare_workspace(repo: Path, task_id: str, direction: dict[str, Any], book: dict[str, Any]) -> tuple[Path, dict[str, Any]]:
    request_id = f"{task_id}-{direction['direction_id']}"
    workspace = WORK_ROOT / request_id
    if workspace.exists():
        shutil.rmtree(workspace)
    material = workspace / "material"
    material.mkdir(parents=True)
    result_dir = repo / "sample-results" / request_id
    manifest: dict[str, Any] = {
        "request_id": request_id, "direction_id": direction["direction_id"], "direction_name": direction["name"],
        "functional_duty": direction["functional_duty"], "title": book["title"], "author": book["author"],
        "material_scope": direction["material_scope"], "prepared_at": now(), "raw_material_git_excluded": True,
    }
    if direction["material_scope"] == "key_chapter_packet":
        sources = find_packet(book["title"])
        combined: list[str] = []
        for source in sources:
            body = source.read_text(encoding="utf-8", errors="replace")
            copy_file(source, material / "selected-chapters" / source.name)
            combined.append(f"\n\n===== {source.name} =====\n{body}")
        (material / "selected-chapters.txt").write_text("".join(combined), encoding="utf-8")
        manifest.update({"selected_chapter_count": len(sources), "raw_character_count": len(re.sub(r"\s+", "", "".join(combined))), "chapter_files": [item.name for item in sources]})
    else:
        source = find_full_text(book["title"])
        text = source.read_text(encoding="utf-8", errors="replace")
        copy_file(source, material / "full-text.txt")
        chunks = split_full_text(text)
        chunk_rows = []
        for number, (range_label, body) in enumerate(chunks, 1):
            filename = f"chunk-{number:03d}.txt"
            (material / "chunks").mkdir(exist_ok=True)
            (material / "chunks" / filename).write_text(body, encoding="utf-8")
            chunk_rows.append({"file": f"material/chunks/{filename}", "chapter_range": range_label, "characters": len(re.sub(r"\s+", "", body)), "sha256": hashlib.sha256(body.encode()).hexdigest()})
        manifest.update({"source_filename": source.name, "raw_character_count": len(re.sub(r"\s+", "", text)), "chunk_count": len(chunks), "chunks": chunk_rows})
    for source in list((result_dir / "full-text-audits").glob("*.json")) + list((result_dir / "packets").glob("*.json")):
        copy_file(source, material / "evidence" / source.name)
    write_json(workspace / "manifest.json", manifest)
    # Same-user read proof recorded without prose.
    proof = {"workspace": str(workspace), "files": []}
    for path in sorted(material.rglob("*")):
        if path.is_file():
            proof["files"].append({"relative_path": str(path.relative_to(workspace)), "bytes": path.stat().st_size, "readable": path.open("rb").read(1) is not None})
    write_json(workspace / "readability-proof.json", proof)
    if not proof["files"] or any(not item["readable"] or item["bytes"] == 0 for item in proof["files"]):
        raise RuntimeError("workspace material readability proof failed")
    return workspace, manifest


def build_teardown(repo: Path, task: dict[str, Any], direction: dict[str, Any], book: dict[str, Any], timeout: int) -> tuple[bool, str, Path, Path]:
    request_id = f"{task['task_id']}-{direction['direction_id']}"
    result_dir = repo / "sample-results" / request_id
    output_dir = result_dir / "teardowns"
    output_dir.mkdir(parents=True, exist_ok=True)
    workspace, manifest = prepare_workspace(repo, task["task_id"], direction, book)
    batch_dir = workspace / "batch-analysis"; batch_dir.mkdir()
    if direction["material_scope"] == "full_authorized_text":
        inputs = [(item["file"], item["chapter_range"]) for item in manifest["chunks"]]
    else:
        inputs = [("material/selected-chapters.txt", "所选十章真实正文")]
    def analyse_batch(number: int, relative: str, chapter_range: str) -> tuple[int, bool, str]:
        output = batch_dir / f"batch-{number:03d}.md"
        prompt = (
            "只阅读当前工作目录中的 manifest.json 与指定实际正文文件，不得要求外部路径。"
            f"方向ID：{direction['direction_id']}；方向名称：{direction['name']}；功能职责：{direction['functional_duty']}；"
            f"材料深度：{direction['material_scope']}；章节范围：{chapter_range}。\n"
            f"实际正文文件：{relative}\n"
            "输出该批次的去专名结构摘要，必须注明章节范围、可见的叙事承诺/机制/人物关系/节奏/风险；"
            "不复述原文，不使用人物名、地名或连续事件链。"
        )
        ok, detail = run_codex(workspace, prompt, output, timeout)
        return number, ok, detail
    # Chunk summaries are independent evidence reads within one already
    # selected direction.  Cap at two workers to preserve server headroom;
    # directions and candidate selection remain strictly sequential.
    with ThreadPoolExecutor(max_workers=min(2, len(inputs))) as pool:
        futures = [pool.submit(analyse_batch, number, relative, chapter_range) for number, (relative, chapter_range) in enumerate(inputs, 1)]
        for future in as_completed(futures):
            number, ok, detail = future.result()
            if not ok:
                return False, f"batch {number} failed: {detail}", output_dir / "PENDING.md", workspace
    teardown = output_dir / ("FULL_AUTHORIZED_TEXT_TEARDOWN.md" if direction["material_scope"] == "full_authorized_text" else "SERVER_CODEX_DEEP_TEARDOWN.md")
    staged_teardown = workspace / "final-teardown.md"
    prompt = (
        "只读取 manifest.json、readability-proof.json 和 batch-analysis 目录内所有摘要。"
        f"为《{book['title']}》/ {book['author']} 编写中文结构化拆书。开头必须原样写出：书名 {book['title']}；作者 {book['author']}；方向ID {direction['direction_id']}、"
        f"方向名称 {direction['name']}、功能职责 {direction['functional_duty']}、材料深度 {direction['material_scope']}。\n"
        "必须使用以下明确小节标题：材料范围与证据、开篇承诺、核心机制及升级、人物与关系引擎、阶段结构与章节范围、"
        "爽点与反馈循环、中后期兑现与重复风险、功能覆盖结论、来源隔离与污染防护、禁止复用项、可迁移抽象规律。"
        "全文材料还必须说明全文/全书覆盖、批次数和阶段结论。不可引用或复述原文，不可用专名、具体事件链、关系承重组合。"
    )
    ok, detail = run_codex(workspace, prompt, staged_teardown, timeout)
    if ok:
        copy_file(staged_teardown, teardown)
    return ok, detail, teardown, workspace


def commit(repo: Path, paths: list[Path], message: str, push: bool) -> None:
    rel = [str(item.relative_to(repo)) for item in paths]
    subprocess.run(["git", "add", "--", *rel], cwd=repo, check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=repo).returncode:
        subprocess.run(["git", "commit", "-m", message], cwd=repo, check=True)
        if push:
            subprocess.run(["git", "push"], cwd=repo, check=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True, type=Path); parser.add_argument("--task-id", required=True)
    parser.add_argument("--execute", action="store_true"); parser.add_argument("--git-commit", action="store_true"); parser.add_argument("--git-push", action="store_true")
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args(); repo = args.repo.resolve()
    task = read_json(repo / "sample-orchestrations/pending" / f"{args.task_id}.json")
    parent_path = repo / "sample-orchestrations/results" / args.task_id / "status.json"; parent = read_json(parent_path)
    for index, direction in enumerate(task["directions"]):
        child_id = f"{args.task_id}-{direction['direction_id']}"; child_path = repo / "sample-results" / child_id / "status.json"; child = read_json(child_path)
        book = next((item for item in child.get("books", []) if item.get("title") == parent["directions"][index].get("effective_title")), None)
        if not book:
            raise RuntimeError(f"no downloaded selected book for {direction['direction_id']}")
        if (parent["directions"][index].get("teardown_validation_status") == "passed"
                and book.get("teardown_validation_status") == "passed"
                and book.get("kb_merge_eligible") is True):
            continue
        parent["status"] = "running"; parent["current_direction_index"] = index
        book.update({"download_status": "completed", "download_quality_status": "effective", "teardown_status": "running", "teardown_validation_status": "pending", "kb_merge_eligible": False})
        if args.execute: write_json(child_path, child); write_json(parent_path, parent)
        ok, detail, teardown, workspace = build_teardown(repo, task, direction, book, args.timeout)
        receipt = repo / "sample-results" / child_id / "teardown-validations" / "validation.json"
        if ok:
            validation = subprocess.run([sys.executable, str(repo / "scripts/validate_sample_teardown.py"), "--teardown", str(teardown), "--parent-task", str(repo / "sample-orchestrations/pending" / f"{args.task_id}.json"), "--direction-id", direction["direction_id"], "--title", book["title"], "--author", book["author"], "--output", str(receipt)], text=True, stdout=subprocess.PIPE)
            ok = validation.returncode == 0
            detail = validation.stdout[-1000:] if not ok else str(teardown.relative_to(repo))
        book.update({"teardown_status": "completed" if ok else "blocked", "teardown_validation_status": "passed" if ok else "failed", "kb_merge_eligible": bool(ok), "teardown_path": str(teardown.relative_to(repo)) if ok else None, "teardown_validation_path": str(receipt.relative_to(repo)) if receipt.exists() else None, "failure_reason": None if ok else detail})
        parent_state = parent["directions"][index]
        parent_state.update({"status": "completed" if ok else "teardown_blocked", "teardown_status": book["teardown_status"], "teardown_validation_status": book["teardown_validation_status"], "kb_merge_eligible": bool(ok)})
        parent["completed_direction_count"] = sum(1 for item in parent["directions"] if item.get("teardown_validation_status") == "passed")
        parent["effective_teardown_count"] = parent["completed_direction_count"]; parent["kb_merge_eligible_count"] = parent["completed_direction_count"]; parent["updated_at"] = now()
        parent["status"] = "completed" if parent["completed_direction_count"] == len(task["directions"]) else ("teardown_blocked" if not ok else "running")
        if args.execute:
            write_json(child_path, child); write_json(parent_path, parent)
            if args.git_commit: commit(repo, [child_path, parent_path, teardown, receipt], f"sample(teardown): validate {args.task_id} {direction['direction_id']}", args.git_push)
        print(json.dumps({"direction_id": direction["direction_id"], "ok": ok, "detail": detail, "workspace": str(workspace)}, ensure_ascii=False))
        if not ok: return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
