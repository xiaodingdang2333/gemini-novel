#!/usr/bin/env python3
"""One-time migration and normalization for every novel project.

The script copies the complete legacy project
`ai/txt/首辅绝嗣？我一胎三宝堵他满门` into this repository, then normalizes
all direct children of `novels/` to NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2.

It never fabricates PASS/READY evidence. Missing quality/publication evidence is
represented as REVALIDATION_REQUIRED and upload remains blocked.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
NOVELS = ROOT / "novels"
STANDARD_PATH = ROOT / "workflow/v2.2-LTS/NOVEL_PROJECT_LAYOUT_STANDARD.json"
SOURCE_ROOT = Path(os.environ.get("AI_SOURCE_ROOT", "/tmp/ai-source"))
SOURCE_TITLE = "首辅绝嗣？我一胎三宝堵他满门"
SOURCE_PROJECT = SOURCE_ROOT / "txt" / SOURCE_TITLE
TARGET_PROJECT = NOVELS / SOURCE_TITLE
MIGRATION_BRANCH = "chatgpt/unify-novel-layout-and-migrate-shoufu-20260714"
DATE = "2026-07-14"
TEXT_SUFFIXES = {".md", ".json", ".yml", ".yaml", ".py", ".txt", ".toml", ".ini", ".csv"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def same_file(a: Path, b: Path) -> bool:
    return a.is_file() and b.is_file() and a.stat().st_size == b.stat().st_size and sha256(a) == sha256(b)


def unique_conflict_path(path: Path, source: Path) -> Path:
    digest = sha256(source)[:8] if source.is_file() else "dir"
    candidate = path.with_name(f"{path.stem}__migrated_{digest}{path.suffix}")
    counter = 2
    while candidate.exists():
        candidate = path.with_name(f"{path.stem}__migrated_{digest}_{counter}{path.suffix}")
        counter += 1
    return candidate


def move_merge(src: Path, dst: Path, changes: list[dict[str, str]]) -> None:
    if not src.exists():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_file() or src.is_symlink():
        final = dst
        if dst.exists():
            if same_file(src, dst):
                src.unlink()
                changes.append({"action": "DEDUPLICATE", "from": str(src.relative_to(ROOT)), "to": str(dst.relative_to(ROOT))})
                return
            final = unique_conflict_path(dst, src)
        shutil.move(str(src), str(final))
        changes.append({"action": "MOVE", "from": str(src.relative_to(ROOT)), "to": str(final.relative_to(ROOT))})
        return

    dst.mkdir(parents=True, exist_ok=True)
    for child in sorted(src.iterdir(), key=lambda p: p.name):
        move_merge(child, dst / child.name, changes)
    try:
        src.rmdir()
    except OSError:
        pass


def copy_merge(src: Path, dst: Path, imported: list[dict[str, str]]) -> None:
    if src.is_dir():
        dst.mkdir(parents=True, exist_ok=True)
        for child in sorted(src.iterdir(), key=lambda p: p.name):
            copy_merge(child, dst / child.name, imported)
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    final = dst
    if dst.exists() and not same_file(src, dst):
        final = unique_conflict_path(dst, src)
    if not final.exists():
        shutil.copy2(src, final)
    imported.append(
        {
            "source_path": str(src.relative_to(SOURCE_ROOT)),
            "initial_target_path": str(final.relative_to(ROOT)),
            "sha256": sha256(src),
            "size_bytes": str(src.stat().st_size),
        }
    )


def parse_router(router: Path) -> dict[str, Any]:
    result: dict[str, Any] = {}
    if not router.exists():
        return result
    text = router.read_text(encoding="utf-8-sig", errors="replace")
    mapping = {
        "title": [r"作品名[：:]\s*(.+)", r"书名[：:]\s*(.+)"],
        "author": [r"作者名[：:]\s*(.+)", r"作者账号[：:]\s*(.+)"],
        "platform": [r"平台[：:]\s*(.+)"],
        "channel": [r"频道[：:]\s*(.+)"],
        "status": [r"(?:project_status|status)[：:]\s*(.+)"],
        "next_action": [r"next_action[：:]\s*(.+)"],
        "formal_until": [r"(?:canonical_formal_until|formal_until)[：:]\s*(\d+)"],
        "fanqie_book_id": [r"fanqie_book_id[：:]\s*([^\s]+)", r"番茄作品ID[：:]\s*(\d+)"],
    }
    for key, patterns in mapping.items():
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                value: Any = match.group(1).strip()
                if key == "formal_until":
                    value = int(value)
                if value in {"null", "NONE", "MISSING"}:
                    value = None
                result[key] = value
                break
    return result


def slug_id(title: str) -> str:
    known = {
        "她们都以为我只救了她": "male-harem-e2e-001",
        "零点之后，城市不承认他活着": "night-registrar-001",
        "夜班户籍员：我给非人办身份证": "night-registrar-legacy-001",
        "六零边疆：我把荒漠修成粮仓": "border-granary-001",
        "离婚当天我接手了他的烂尾楼": "unfinished-building-001",
        "离婚当天，我接手了他的烂尾楼": "unfinished-building-001",
        SOURCE_TITLE: "shoufu-triplets-001",
    }
    if title in known:
        return known[title]
    return "novel-" + hashlib.sha1(title.encode("utf-8")).hexdigest()[:12]


def source_commit() -> str | None:
    try:
        return subprocess.check_output(["git", "-C", str(SOURCE_ROOT), "rev-parse", "HEAD"], text=True).strip()
    except Exception:  # noqa: BLE001
        return None


def ensure_readme(directory: Path, purpose: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    readme = directory / "README.md"
    if not readme.exists():
        readme.write_text(
            f"# {directory.name}\n\n用途：{purpose}\n\n本目录属于统一小说项目结构。没有有效内容时保留本说明，不得用空目录缺失来绕过流程。\n",
            encoding="utf-8",
        )


def generic_router(project: Path, info: dict[str, Any]) -> str:
    title = info.get("title") or project.name
    author = info.get("author") or "待确认"
    platform = info.get("platform") or "待确认"
    channel = info.get("channel") or "待确认"
    status = info.get("status") or "MIGRATED_LAYOUT_REVALIDATION_REQUIRED"
    next_action = info.get("next_action") or "RUN_PROJECT_PREFLIGHT_AND_REVALIDATE_EXISTING_CONTENT"
    return f"""# 作品总控 / ROUTER ONLY

## 基本信息

作品名：{title}
作者名：{author}
平台：{platform}
频道：{channel}
workflow_version：2.2-LTS
layout_standard_id：NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2

## 工程路由

canonical_formal_until：0
formal_until：0
candidate_chapters：[]
current_volume_id：VOL01
current_arc_id：ARC001_PENDING_REVALIDATION
current_hot_state_id：HOT_PENDING_REVALIDATION
current_contract_id：CONTRACT_PENDING_REVALIDATION
next_action：{next_action}

## 状态

project_status：{status}
publication_upload_status：BLOCKED_PENDING_EXACT_BLOB_REVALIDATION

## 最新证据指针

latest_checkpoint：工程元数据/LAYOUT_NORMALIZATION_RECEIPT.json
latest_chapter_ledger：NONE
latest_commit_id：NONE
latest_commit_status：REVALIDATION_REQUIRED

## 规则

1. 本文件只保存故事与工作流路由，不保存服务器传输状态。
2. 缺少exact-blob质量证据时不得把旧章节标记为正式READY。
3. `00_PROJECT.json`只管理账号、book_id和上传传输状态。
"""


def generic_project_json(project: Path, info: dict[str, Any]) -> dict[str, Any]:
    title = info.get("title") or project.name
    author = info.get("author") or "待确认"
    platform = info.get("platform") or "待确认"
    channel = info.get("channel") or "待确认"
    return {
        "schema_version": "1.3",
        "book_id": slug_id(title),
        "book_title": title,
        "workflow_version": "2.2-LTS",
        "project_status": info.get("status") or "LAYOUT_NORMALIZED_REVALIDATION_REQUIRED",
        "channel": channel,
        "target_platform": platform,
        "fanqie_account": None,
        "expected_author_name": author,
        "fanqie_book_id": info.get("fanqie_book_id"),
        "ai_use": "unknown_or_legacy",
        "auto_upload_to_drafts": False,
        "upload_status": "BLOCKED_PENDING_EXACT_BLOB_REVALIDATION",
        "workflow_router_ref": "00_作品总控.md",
        "quality_gate_registry_ref": "工程元数据/QUALITY_GATE_REGISTRY.json",
        "ready_receipt_ref": None,
        "effective_ruleset_id": "V2_2_LTS_EFFECTIVE_RULESET_20260714_V8",
        "effective_ruleset_manifest_ref": "workflow/v2.2-LTS/EFFECTIVE_RULESET.json",
        "project_layout_ref": "工程元数据/PROJECT_LAYOUT.json",
        "layout_standard_id": "NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2",
    }


def migrated_router(chapter_count: int, source_sha: str | None) -> str:
    return f"""# 作品总控 / ROUTER ONLY

## 基本信息

作品名：{SOURCE_TITLE}
作者名：西大水怪
平台：番茄小说
频道：女频
workflow_version：2.2-LTS
project_id：shoufu-triplets-001
layout_standard_id：NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2

## 迁移状态

source_repository：xiaodingdang2333/ai
source_path：txt/{SOURCE_TITLE}
source_commit：{source_sha or 'UNKNOWN'}
legacy_imported_until：{chapter_count}
canonical_formal_until：0
formal_until：0
migration_status：MIGRATED_COMPLETE_REVALIDATION_REQUIRED

## 工程路由

candidate_chapters：LEGACY_IMPORTED_CH001_CH{chapter_count:03d}
current_volume_id：VOL01_PENDING_REVALIDATION
current_arc_id：ARC_PENDING_REVALIDATION
current_hot_state_id：HOT_PENDING_REVALIDATION
current_contract_id：CONTRACT_PENDING_REVALIDATION
next_action：RUN_LEGACY_CH001_CH{chapter_count:03d}_SOURCE_CONTAMINATION_CREATIVE_CRAFT_P0_STRONG_QA_AND_HOLISTIC_REVALIDATION

## 发布创建信息

publication_account_or_author：account-a / 西大水怪
publication_setup_status：MIGRATED_REVALIDATION_REQUIRED
publication_setup_ref：发布资料/作品信息_番茄上传.md
fanqie_book_id：7652965171274468376
publication_upload_status：BLOCKED_PENDING_MIGRATED_EXACT_BLOB_REVALIDATION

## 最新证据指针

latest_checkpoint：检查点/MIGRATION_FROM_AI_REPOSITORY_20260714.json
latest_chapter_ledger：NONE
latest_commit_id：NONE
latest_commit_status：REVALIDATION_REQUIRED

## 规则

1. 从旧仓库导入的CH001—CH{chapter_count:03d}仅表示文件迁移完成，不表示通过2.2-LTS质量、来源或上传门禁。
2. 在逐章exact-blob复验、Creative Craft、P0、Strong QA、窗口审计和Holistic READY完成前，canonical_formal_until保持0。
3. 原番茄book_id只作为历史发布绑定输入，上传前必须由服务器重新回读确认。
"""


def migrated_project_json(chapter_count: int, source_sha: str | None) -> dict[str, Any]:
    return {
        "schema_version": "1.3",
        "book_id": "shoufu-triplets-001",
        "book_title": SOURCE_TITLE,
        "workflow_version": "2.2-LTS",
        "project_status": f"MIGRATED_LEGACY_CH001_CH{chapter_count:03d}_REVALIDATION_REQUIRED",
        "channel": "女频",
        "target_platform": "番茄小说",
        "fanqie_account": "account-a",
        "expected_author_name": "西大水怪",
        "fanqie_book_id": "7652965171274468376",
        "ai_use": "no_legacy_metadata_claim_preserved",
        "auto_upload_to_drafts": False,
        "upload_status": "BLOCKED_PENDING_MIGRATED_EXACT_BLOB_REVALIDATION",
        "workflow_router_ref": "00_作品总控.md",
        "quality_gate_registry_ref": "工程元数据/QUALITY_GATE_REGISTRY.json",
        "ready_receipt_ref": None,
        "effective_ruleset_id": "V2_2_LTS_EFFECTIVE_RULESET_20260714_V8",
        "effective_ruleset_manifest_ref": "workflow/v2.2-LTS/EFFECTIVE_RULESET.json",
        "project_layout_ref": "工程元数据/PROJECT_LAYOUT.json",
        "layout_standard_id": "NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2",
        "canonical_formal_until": 0,
        "legacy_imported_until": chapter_count,
        "source_repository": "xiaodingdang2333/ai",
        "source_path": f"txt/{SOURCE_TITLE}",
        "source_commit": source_sha,
    }


def authority_templates(project: Path) -> dict[str, str]:
    title = project.name
    return {
        "01_世界观索引.md": f"# 世界观索引 / WORLD INDEX\n\n作品：{title}\n\n当前索引入口：`L0_永久圣经/`、`设定/`。本文件只定位权威来源，不复制动态剧情事实。\n",
        "02_人物状态库.md": f"# 人物基线库 / ACTOR BASELINE\n\n作品：{title}\n\n长期人物基线位于本文件或`设定/角色/`。当前位置、伤势、短期目标和关系温度必须写入`L4_热状态/`或状态快照。\n",
        "03_时间线.md": f"# 历史时间线 / HISTORICAL TIMELINE\n\n作品：{title}\n\n旧工作区时间线若存在，迁移到`状态快照/legacy-tracking/时间线.md`。新正式事件必须由章节事实账本追加。\n",
        "04_伏笔与谜题库.md": f"# 伏笔与谜题库\n\n作品：{title}\n\n旧工作区伏笔若存在，迁移到`状态快照/legacy-tracking/伏笔.md`。后续按正式章节事实账本维护生命周期。\n",
        "05_物品流转表.md": f"# 物品流转表 / PROP AUTHORITY\n\n作品：{title}\n\n当前未建立可验证的统一物品账本。状态：`REVALIDATION_REQUIRED`。不得从旧正文自动推定当前持有人或位置。\n",
        "06_人物认知权限.md": f"# 人物认知权限 / KNOWLEDGE AUTHORITY\n\n作品：{title}\n\n当前未建立可验证的统一认知权限账本。状态：`REVALIDATION_REQUIRED`。\n",
        "07_章节功能与合同协议.md": "# 章节功能与合同协议\n\n每章写作前必须在`章节合同/`建立绑定当前ARC、读者承诺、情绪转折、关系推进、类型兑现、场景质感和反重复差异的合同。旧稿迁移不自动生成合同。\n",
        "CHAPTER_LENGTH_CONTRACT.md": "# 章节长度合同\n\nstatus：REVALIDATION_REQUIRED\n\n迁移或补齐目录时不得凭空设定项目长度阈值。下一次正文生产前，必须根据平台、项目既有合格章节和有效规则集锁定机器可读长度合同。\n",
    }


def placeholder_engineering(project: Path, info: dict[str, Any], standard: dict[str, Any]) -> None:
    title = info.get("title") or project.name
    project_id = info.get("project_id") or slug_id(title)
    meta = project / "工程元数据"
    meta.mkdir(parents=True, exist_ok=True)

    layout_path = meta / "PROJECT_LAYOUT.json"
    layout = read_json(layout_path, {}) or {}
    layout.update(
        {
            "schema_version": "1.3",
            "layout_id": f"{project_id}-LAYOUT-20260714-V1",
            "layout_standard_id": standard["standard_id"],
            "project_root": f"novels/{project.name}",
            "workflow_router_path": "00_作品总控.md",
            "formal_dir": "正文",
            "candidate_dir": "草稿",
            "checkpoint_dir": "检查点",
            "commit_transaction_dir": "提交事务",
            "audit_dir": "audits",
            "chapter_ledger_dir": "章节事实账本",
            "state_snapshot_dir": "状态快照",
            "chapter_contract_dir": "章节合同",
            "publication_dir": "发布资料",
            "archive_dir": "归档",
            "quality_gate_registry_path": "工程元数据/QUALITY_GATE_REGISTRY.json",
            "creative_craft_profile_path": "工程元数据/CREATIVE_CRAFT_PROFILE.json",
            "creative_craft_audit_registry_path": "工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json",
            "source_contamination_baseline_path": "工程元数据/SOURCE_CONTAMINATION_BASELINE.json",
            "source_contamination_audit_registry_path": "工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json",
            "publication_profile_path": "工程元数据/PUBLICATION_PROFILE.json",
            "chapter_filename_patterns": [
                "^CH(?P<num>\\d{3})_(?P<title>.+)\\.md$",
            ],
            "chapter_filename_format": "CH{num:03d}_{title}.md",
            "chapter_filename_example": "CH001_章节标题.md",
            "chapter_title_detection": {
                "remove_first_nonblank_line_when_matches": ["^#\\s*第?\\s*\\d+\\s*章", "^第\\s*\\d+\\s*章", "^CH\\d{3}\\b"],
                "must_record_extracted_title": True,
                "must_record_title_removed": True,
            },
            "status": "CANONICAL_LAYOUT_STANDARD_ACTIVE",
        }
    )
    write_json(layout_path, layout)

    files: dict[str, Any] = {
        "QUALITY_GATE_REGISTRY.json": {
            "schema_version": "1.0",
            "registry_id": f"{project_id}-QUALITY-GATE-REGISTRY",
            "project": title,
            "status": "REVALIDATION_REQUIRED",
            "exact_blob_entries": [],
            "truthfulness_note": "Layout normalization created this registry without granting PASS or READY.",
        },
        "CREATIVE_CRAFT_PROFILE.json": {
            "schema_version": "1.0",
            "profile_id": f"{project_id}-CREATIVE-CRAFT-PROFILE",
            "project": title,
            "status": "REVALIDATION_REQUIRED",
            "reader_promise": None,
            "architecture": None,
            "character_relationship": None,
            "prose_emotion": None,
            "continuity": None,
        },
        "CREATIVE_CRAFT_AUDIT_REGISTRY.json": {
            "schema_version": "1.0",
            "project": title,
            "status": "REVALIDATION_REQUIRED",
            "audits": [],
        },
        "SOURCE_CONTAMINATION_BASELINE.json": {
            "schema_version": "1.0",
            "project": title,
            "status": "REVIEW_REQUIRED",
            "protected_sources": [],
            "external_collision_watchlist": [],
            "originality_anchors": {},
            "result": "NOT_RUN",
        },
        "SOURCE_CONTAMINATION_AUDIT_REGISTRY.json": {
            "schema_version": "1.0",
            "project": title,
            "status": "REVIEW_REQUIRED",
            "range_reviews": [],
            "result": "NOT_RUN",
        },
        "PUBLICATION_PROFILE.json": {
            "schema_version": "1.0",
            "project": title,
            "author": info.get("author") or "待确认",
            "platform": info.get("platform") or "待确认",
            "channel": info.get("channel") or "待确认",
            "fanqie_account": info.get("fanqie_account"),
            "fanqie_book_id": info.get("fanqie_book_id"),
            "status": "REVALIDATION_REQUIRED",
            "upload_allowed": False,
        },
        "PRODUCTION_PREFLIGHT.json": {
            "schema_version": "1.0",
            "project": title,
            "layout_standard_id": standard["standard_id"],
            "status": "BLOCKED",
            "result": "FAIL",
            "blocking_reasons": [
                "QUALITY_GATE_REGISTRY_REVALIDATION_REQUIRED",
                "CREATIVE_CRAFT_PROFILE_REVALIDATION_REQUIRED",
                "SOURCE_CONTAMINATION_REVIEW_REQUIRED",
                "PUBLICATION_PROFILE_REVALIDATION_REQUIRED",
            ],
            "truthfulness_note": "Directory normalization is not production readiness.",
        },
    }
    for name, payload in files.items():
        path = meta / name
        if not path.exists():
            write_json(path, payload)


def sanitize_project_json(project: Path, info: dict[str, Any], migrated_count: int | None, source_sha: str | None) -> None:
    path = project / "00_PROJECT.json"
    if project.name == SOURCE_TITLE:
        data = migrated_project_json(migrated_count or 0, source_sha)
    else:
        data = read_json(path, None) or generic_project_json(project, info)
        for field in ["next_action", "current_arc_id", "current_volume_id", "current_contract_id", "story_state", "chapter_contract"]:
            data.pop(field, None)
        data["workflow_router_ref"] = "00_作品总控.md"
        data["quality_gate_registry_ref"] = "工程元数据/QUALITY_GATE_REGISTRY.json"
        data["project_layout_ref"] = "工程元数据/PROJECT_LAYOUT.json"
        data["layout_standard_id"] = "NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2"
        data.setdefault("schema_version", "1.3")
        data.setdefault("book_id", slug_id(project.name))
        data.setdefault("book_title", project.name)
        data.setdefault("workflow_version", "2.2-LTS")
        data.setdefault("auto_upload_to_drafts", False)
        data.setdefault("upload_status", "BLOCKED_PENDING_REVALIDATION")
    write_json(path, data)


def normalize_project(
    project: Path,
    standard: dict[str, Any],
    registry_info: dict[str, Any],
    global_changes: list[dict[str, str]],
    replacements: list[tuple[str, str]],
    migrated_count: int | None,
    source_sha: str | None,
) -> dict[str, Any]:
    changes: list[dict[str, str]] = []
    old_project_rel = f"novels/{project.name}"

    directory_map = dict(standard.get("deprecated_root_directories", {}))
    directory_map.update(
        {
            "L0_全书层": "L0_永久圣经/legacy-L0_全书层",
            "角色账本": "L0_永久圣经/角色账本",
            "关系账本": "L0_永久圣经/关系账本",
            "成长锁": "L0_永久圣经/成长锁",
            "尺度账本": "L0_永久圣经/尺度账本",
        }
    )
    for old, new in directory_map.items():
        src = project / old
        if src.exists():
            dst = project / new
            move_merge(src, dst, changes)
            replacements.extend(
                [
                    (f"{old_project_rel}/{old}/", f"{old_project_rel}/{new}/"),
                    (f"{old}/", f"{new}/"),
                ]
            )

    file_map = dict(standard.get("deprecated_root_files", {}))
    for old, new in file_map.items():
        src = project / old
        if src.exists():
            dst = project / new
            move_merge(src, dst, changes)
            replacements.extend([(f"{old_project_rel}/{old}", f"{old_project_rel}/{new}"), (old, new)])

    for entry in sorted(list(project.iterdir()), key=lambda p: p.name):
        if entry.is_file() and entry.name.startswith("作品信息_"):
            new = f"发布资料/{entry.name}"
            move_merge(entry, project / new, changes)
            replacements.extend([(f"{old_project_rel}/{entry.name}", f"{old_project_rel}/{new}"), (entry.name, new)])
        elif entry.is_file() and entry.suffix.lower() in IMAGE_SUFFIXES:
            new = f"发布资料/封面/{entry.name}"
            move_merge(entry, project / new, changes)
            replacements.extend([(f"{old_project_rel}/{entry.name}", f"{old_project_rel}/{new}"), (entry.name, new)])

    required_dirs = set(standard["required_root_directories"])
    required_files = set(standard["required_root_files"])
    optional_patterns = [re.compile(p) for p in standard.get("allowed_optional_root_file_patterns", [])]

    for entry in sorted(list(project.iterdir()), key=lambda p: p.name):
        if entry.is_dir() and entry.name not in required_dirs:
            new = f"归档/原结构/{entry.name}"
            move_merge(entry, project / new, changes)
            replacements.extend([(f"{old_project_rel}/{entry.name}/", f"{old_project_rel}/{new}/"), (f"{entry.name}/", f"{new}/")])
        elif entry.is_file():
            if entry.name in required_files or any(p.match(entry.name) for p in optional_patterns):
                continue
            new = f"归档/原结构/根文件/{entry.name}"
            move_merge(entry, project / new, changes)
            replacements.extend([(f"{old_project_rel}/{entry.name}", f"{old_project_rel}/{new}"), (entry.name, new)])

    purpose = {
        "L0_永久圣经": "长期锁定世界规则、人物稳定基线和不可变事实。",
        "L1_卷层": "分卷目标、卷级承诺和收束条件。",
        "L2_线路层": "ARC与剧情线路状态。",
        "L3_章层": "当前章节功能与机器层合同材料。",
        "L4_热状态": "当前时间、位置、伤势、关系温度和短期状态。",
        "设定": "人类可读设定材料；不得与L0形成双权威。",
        "大纲": "全书、分卷和旧工作区细纲材料。",
        "章节合同": "逐章或范围章节合同。",
        "正文": "正式或迁移待复验的章节正文。",
        "草稿": "未晋级候选正文。",
        "章节事实账本": "正式章节产生的事实增量。",
        "状态快照": "轻量状态、十章快照和旧追踪材料。",
        "工程元数据": "布局、质量、来源、发布和预检机器状态。",
        "audits": "P0、Strong QA、Creative Craft、来源与上传审计。",
        "检查点": "安全恢复点与门禁决定。",
        "提交事务": "章节提交事务状态。",
        "handoff": "跨会话和跨执行器交接。",
        "发布资料": "平台建书、简介、标签、封面和账号绑定资料。",
        "归档": "旧结构和非活动历史材料；默认生产不得读取。",
    }
    for name in standard["required_root_directories"]:
        ensure_readme(project / name, purpose.get(name, "统一小说工程目录。"))

    router_info = parse_router(project / "00_作品总控.md")
    info = {**registry_info, **{k: v for k, v in router_info.items() if v is not None}}
    info.setdefault("title", project.name)
    info.setdefault("project_id", slug_id(project.name))

    if project.name == SOURCE_TITLE:
        (project / "00_作品总控.md").write_text(migrated_router(migrated_count or 0, source_sha), encoding="utf-8")
    elif not (project / "00_作品总控.md").exists():
        (project / "00_作品总控.md").write_text(generic_router(project, info), encoding="utf-8")

    templates = authority_templates(project)
    for name, text in templates.items():
        path = project / name
        if not path.exists():
            path.write_text(text, encoding="utf-8")

    outline = project / "全书总纲.md"
    if not outline.exists():
        candidates = [project / "大纲/大纲.md", project / "大纲/总纲.md", project / "大纲/全书总纲.md"]
        source = next((p for p in candidates if p.exists()), None)
        if source:
            outline.write_text(source.read_text(encoding="utf-8-sig", errors="replace"), encoding="utf-8")
        else:
            outline.write_text(f"# 《{project.name}》全书总纲\n\nstatus：REVALIDATION_REQUIRED\n\n尚未发现可确认的全书总纲。下一次生产前必须补齐并通过结构审查。\n", encoding="utf-8")

    sanitize_project_json(project, info, migrated_count, source_sha)
    project_json = read_json(project / "00_PROJECT.json", {})
    info.update(
        {
            "author": project_json.get("expected_author_name") or info.get("author"),
            "platform": project_json.get("target_platform") or info.get("platform"),
            "channel": project_json.get("channel") or info.get("channel"),
            "fanqie_account": project_json.get("fanqie_account"),
            "fanqie_book_id": project_json.get("fanqie_book_id"),
        }
    )
    placeholder_engineering(project, info, standard)

    receipt = {
        "schema_version": "1.0",
        "receipt_id": f"LAYOUT-NORMALIZATION-{slug_id(project.name)}-20260714",
        "project": project.name,
        "layout_standard_id": standard["standard_id"],
        "normalized_at": DATE,
        "branch": MIGRATION_BRANCH,
        "created_missing_files_truthfully": True,
        "quality_or_ready_status_granted": False,
        "root_changes": changes,
        "result": "PASS_PENDING_GLOBAL_VALIDATOR",
    }
    write_json(project / "工程元数据/LAYOUT_NORMALIZATION_RECEIPT.json", receipt)
    global_changes.extend(changes)
    return {"project": project.name, "change_count": len(changes)}


def update_text_references(replacements: Iterable[tuple[str, str]]) -> int:
    ordered = sorted(set(replacements), key=lambda item: len(item[0]), reverse=True)
    changed = 0
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            original = path.read_text(encoding="utf-8-sig")
        except (UnicodeDecodeError, OSError):
            continue
        updated = original
        for old, new in ordered:
            updated = updated.replace(old, new)
        if updated != original:
            path.write_text(updated, encoding="utf-8")
            changed += 1
    return changed


def update_registries(projects: list[Path], migrated_count: int, source_sha: str | None) -> None:
    registry_path = ROOT / "workflow/PROJECT_REGISTRY.json"
    registry = read_json(registry_path, {"schema_version": "1.1", "projects": []})
    entries = registry.setdefault("projects", [])
    by_path = {entry.get("project_path"): entry for entry in entries if entry.get("project_path")}
    legacy_paths = {entry.get("legacy_project_path") for entry in entries if entry.get("legacy_project_path")}

    for project in projects:
        rel = f"novels/{project.name}"
        if rel in legacy_paths and rel not in by_path:
            continue
        entry = by_path.get(rel)
        if entry is None:
            title = project.name
            entry = {
                "project_id": slug_id(title),
                "title": title,
                "project_path": rel,
                "workflow_router_ref": f"{rel}/00_作品总控.md",
                "status": "LAYOUT_NORMALIZED_REVALIDATION_REQUIRED",
                "active_branch_or_ref": MIGRATION_BRANCH,
            }
            entries.append(entry)
            by_path[rel] = entry
        entry["layout_standard_id"] = "NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2"
        entry["project_layout_ref"] = f"{rel}/工程元数据/PROJECT_LAYOUT.json"
        entry["layout_status"] = "NORMALIZED"

    migrated_rel = f"novels/{SOURCE_TITLE}"
    migrated = by_path.get(migrated_rel)
    if migrated is None:
        migrated = {}
        entries.append(migrated)
    migrated.update(
        {
            "project_id": "shoufu-triplets-001",
            "title": SOURCE_TITLE,
            "project_path": migrated_rel,
            "workflow_router_ref": f"{migrated_rel}/00_作品总控.md",
            "status": f"MIGRATED_LEGACY_CH001_CH{migrated_count:03d}_REVALIDATION_REQUIRED",
            "active_branch_or_ref": MIGRATION_BRANCH,
            "canonical_formal_until": 0,
            "legacy_imported_until": migrated_count,
            "expected_author_name": "西大水怪",
            "fanqie_book_id": "7652965171274468376",
            "source_repository": "xiaodingdang2333/ai",
            "source_commit": source_sha,
            "layout_standard_id": "NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2",
            "project_layout_ref": f"{migrated_rel}/工程元数据/PROJECT_LAYOUT.json",
            "layout_status": "NORMALIZED",
            "publication_upload_status": "BLOCKED_PENDING_MIGRATED_EXACT_BLOB_REVALIDATION",
            "next_action": f"RUN_LEGACY_CH001_CH{migrated_count:03d}_SOURCE_CONTAMINATION_CREATIVE_CRAFT_P0_STRONG_QA_AND_HOLISTIC_REVALIDATION",
        }
    )
    registry["registry_id"] = "PROJECT_REGISTRY_20260714_LAYOUT_UNIFIED_V1"
    registry["layout_standard_ref"] = "workflow/v2.2-LTS/NOVEL_PROJECT_LAYOUT_STANDARD.json"
    write_json(registry_path, registry)

    current_path = ROOT / "CURRENT.json"
    current = read_json(current_path, {})
    current["novel_layout_standard"] = {
        "id": "NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2",
        "ref": "workflow/v2.2-LTS/NOVEL_PROJECT_LAYOUT_STANDARD.json",
        "status": "ACTIVE",
        "all_discovered_projects_normalized": True,
    }
    novels = current.setdefault("novels", {})
    novels["shoufu-triplets-001"] = {
        "title": SOURCE_TITLE,
        "project_path": migrated_rel,
        "status": f"MIGRATED_LEGACY_CH001_CH{migrated_count:03d}_REVALIDATION_REQUIRED",
        "fanqie_account": "account-a",
        "expected_author_name": "西大水怪",
        "fanqie_book_id": "7652965171274468376",
        "canonical_formal_until": 0,
        "formal_until": 0,
        "legacy_imported_until": migrated_count,
        "working_branch": MIGRATION_BRANCH,
        "project_layout_ref": f"{migrated_rel}/工程元数据/PROJECT_LAYOUT.json",
        "layout_standard_id": "NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2",
        "publication_upload_status": "BLOCKED_PENDING_MIGRATED_EXACT_BLOB_REVALIDATION",
        "prose_production_status": "BLOCKED_PENDING_LEGACY_FULL_REVALIDATION",
        "next_action": f"RUN_LEGACY_CH001_CH{migrated_count:03d}_SOURCE_CONTAMINATION_CREATIVE_CRAFT_P0_STRONG_QA_AND_HOLISTIC_REVALIDATION",
        "source_repository": "xiaodingdang2333/ai",
        "source_commit": source_sha,
    }
    for project in projects:
        rel = f"novels/{project.name}"
        for item in novels.values():
            if isinstance(item, dict) and item.get("project_path") == rel:
                item["project_layout_ref"] = f"{rel}/工程元数据/PROJECT_LAYOUT.json"
                item["layout_standard_id"] = "NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2"
    current["updated_at"] = DATE
    write_json(current_path, current)


def main() -> None:
    if not SOURCE_PROJECT.is_dir():
        raise SystemExit(f"Missing sparse-cloned source project: {SOURCE_PROJECT}")
    standard = read_json(STANDARD_PATH)
    if not standard:
        raise SystemExit(f"Missing standard: {STANDARD_PATH}")

    imported: list[dict[str, str]] = []
    TARGET_PROJECT.mkdir(parents=True, exist_ok=True)
    copy_merge(SOURCE_PROJECT, TARGET_PROJECT, imported)

    source_sha = source_commit()
    chapters = sorted((TARGET_PROJECT / "正文").glob("第*章*.md")) if (TARGET_PROJECT / "正文").exists() else []
    outlines = sorted((TARGET_PROJECT / "大纲").glob("细纲_第*章.md")) if (TARGET_PROJECT / "大纲").exists() else []
    chapter_numbers = []
    for path in chapters:
        match = re.search(r"第(\d+)章", path.name)
        if match:
            chapter_numbers.append(int(match.group(1)))
    chapter_count = max(chapter_numbers, default=len(chapters))

    migration_manifest = {
        "schema_version": "1.0",
        "migration_id": "AI-TO-CHATGPT-NOVEL-SHOUFU-20260714",
        "source_repository": "xiaodingdang2333/ai",
        "source_commit": source_sha,
        "source_path": f"txt/{SOURCE_TITLE}",
        "target_repository": "xiaodingdang2333/chatgpt-novel-production-system",
        "target_branch": MIGRATION_BRANCH,
        "target_path": f"novels/{SOURCE_TITLE}",
        "imported_file_count": len(imported),
        "detected_chapter_file_count": len(chapters),
        "highest_chapter_number": chapter_count,
        "detected_detailed_outline_count": len(outlines),
        "files": imported,
        "content_authority": "TARGET_REPOSITORY_AFTER_MIGRATION",
        "quality_status": "REVALIDATION_REQUIRED",
    }
    write_json(TARGET_PROJECT / "工程元数据/AI_REPOSITORY_MIGRATION_MANIFEST.json", migration_manifest)

    registry = read_json(ROOT / "workflow/PROJECT_REGISTRY.json", {"projects": []})
    registry_by_path: dict[str, dict[str, Any]] = {}
    for entry in registry.get("projects", []):
        if entry.get("project_path"):
            registry_by_path[entry["project_path"]] = entry
        if entry.get("legacy_project_path"):
            registry_by_path.setdefault(entry["legacy_project_path"], {"title": Path(entry["legacy_project_path"]).name, "status": "LEGACY_QUARANTINED"})

    global_changes: list[dict[str, str]] = []
    replacements: list[tuple[str, str]] = []
    summaries: list[dict[str, Any]] = []
    projects = sorted((p for p in NOVELS.iterdir() if p.is_dir()), key=lambda p: p.name)
    for project in projects:
        rel = f"novels/{project.name}"
        info = registry_by_path.get(rel, {"title": project.name})
        summaries.append(
            normalize_project(
                project,
                standard,
                info,
                global_changes,
                replacements,
                chapter_count if project.name == SOURCE_TITLE else None,
                source_sha,
            )
        )

    changed_reference_files = update_text_references(replacements)
    update_registries(projects, chapter_count, source_sha)

    migration_checkpoint = {
        "schema_version": "1.0",
        "checkpoint_id": "MIGRATION-FROM-AI-REPOSITORY-SHOUFU-20260714",
        "project": SOURCE_TITLE,
        "source_repository": "xiaodingdang2333/ai",
        "source_commit": source_sha,
        "chapter_count": len(chapters),
        "highest_chapter_number": chapter_count,
        "detailed_outline_count": len(outlines),
        "migration_result": "PASS",
        "new_workflow_status": "REVALIDATION_REQUIRED",
        "canonical_formal_until": 0,
        "upload_status": "BLOCKED_PENDING_MIGRATED_EXACT_BLOB_REVALIDATION",
        "next_action": f"RUN_LEGACY_CH001_CH{chapter_count:03d}_SOURCE_CONTAMINATION_CREATIVE_CRAFT_P0_STRONG_QA_AND_HOLISTIC_REVALIDATION",
    }
    write_json(TARGET_PROJECT / "检查点/MIGRATION_FROM_AI_REPOSITORY_20260714.json", migration_checkpoint)

    (TARGET_PROJECT / "handoff/MIGRATION_FROM_AI_REPOSITORY_20260714.md").write_text(
        f"""# 《{SOURCE_TITLE}》迁移交接

- 来源仓库：`xiaodingdang2333/ai`
- 来源提交：`{source_sha or 'UNKNOWN'}`
- 来源目录：`txt/{SOURCE_TITLE}`
- 目标目录：`novels/{SOURCE_TITLE}`
- 检测正文文件：{len(chapters)}
- 最高章节号：CH{chapter_count:03d}
- 检测逐章细纲：{len(outlines)}
- 番茄作品ID：`7652965171274468376`
- 作者：西大水怪

迁移只确认文件完整复制和目录标准化，不确认旧正文已经通过2.2-LTS来源审计、P0、Creative Craft、Strong QA或Holistic READY。正式正文指针保持0，上传继续阻断。
""",
        encoding="utf-8",
    )

    report = {
        "schema_version": "1.0",
        "report_id": "NOVEL-LAYOUT-UNIFICATION-AND-SHOUFU-MIGRATION-20260714",
        "layout_standard_id": standard["standard_id"],
        "branch": MIGRATION_BRANCH,
        "project_count": len(projects),
        "projects": summaries,
        "root_change_count": len(global_changes),
        "text_reference_files_updated": changed_reference_files,
        "migrated_project": {
            "title": SOURCE_TITLE,
            "source_commit": source_sha,
            "imported_file_count": len(imported),
            "chapter_file_count": len(chapters),
            "highest_chapter_number": chapter_count,
            "detailed_outline_count": len(outlines),
        },
        "result": "PENDING_VALIDATOR",
    }
    write_json(ROOT / "workflow/NOVEL_LAYOUT_UNIFICATION_REPORT_20260714.json", report)

    handoff = ROOT / "handoff/NOVEL_LAYOUT_UNIFICATION_AND_SHOUFU_MIGRATION_20260714.md"
    handoff.parent.mkdir(parents=True, exist_ok=True)
    handoff.write_text(
        f"""# 小说目录统一与《{SOURCE_TITLE}》迁移

- 统一标准：`workflow/v2.2-LTS/NOVEL_PROJECT_LAYOUT_STANDARD.json`
- 迁移分支：`{MIGRATION_BRANCH}`
- 已扫描项目：{len(projects)}
- 顶层旧结构移动/去重：{len(global_changes)}项
- 仓库文本引用更新：{changed_reference_files}个文件
- 《{SOURCE_TITLE}》导入文件：{len(imported)}
- 正文文件：{len(chapters)}，最高章节CH{chapter_count:03d}
- 逐章细纲：{len(outlines)}

所有缺失门禁文件均以`REVALIDATION_REQUIRED`补齐，没有伪造PASS。所有非标准顶层目录已合并到标准目录或项目内`归档/`；正文、审计和历史材料未被静默删除。
""",
        encoding="utf-8",
    )

    one_time_workflow = ROOT / ".github/workflows/unify-novel-layout-and-migrate-shoufu.yml"
    if one_time_workflow.exists():
        one_time_workflow.unlink()


if __name__ == "__main__":
    main()
