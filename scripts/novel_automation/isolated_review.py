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
    if int(payload.get("cases_total", 0)) < 6 or int(payload.get("cases_passed", 0)) < 5:
        reasons.append("ISOLATED_REVIEW_CALIBRATION_CASES_INSUFFICIENT")
    if payload.get("order_swap_stable") is not True:
        reasons.append("ISOLATED_REVIEW_CALIBRATION_ORDER_UNSTABLE")
    executor = payload.get("executor")
    if not isinstance(executor, str) or not executor.strip():
        reasons.append("ISOLATED_REVIEW_CALIBRATION_EXECUTOR_MISSING")
    return reasons, payload


def _combined_batch_sha(chapters: list[ChapterInput]) -> str:
    return _canonical_sha256({chapter.chapter: chapter.raw_sha256 for chapter in chapters})


def _find_optional_context(project_root: Path) -> list[Path]:
    candidates = [
        project_root / "工程元数据/CREATIVE_CORE.json", project_root / "工程元数据/BOOK_PROMISE.json",
        project_root / "工程元数据/BOOK_VOICE_CARD.json", project_root / "工程元数据/PUBLICATION_PACKAGE.json",
        project_root / "发布资料/简介.md", project_root / "发布资料/书名与作者.md",
    ]
    return [path for path in candidates if path.is_file() and path.stat().st_size <= 300_000]


def _review_instruction(*, review_reason: str, requirements_present: bool) -> str:
    priority = "项目级要求是本书的最高创作与质量要求；与通用创作建议冲突时，以项目级要求为准。" if requirements_present else "本项目没有额外项目级要求。"
    return f"""# 隔离式商业小说审稿任务

你只能依据本目录中的匿名正文和白名单上下文审稿。不得假设你知道总纲、章节任务、作者意图、历史对话或其他仓库内容。

触发原因：{review_reason}

{priority}

不可被项目要求覆盖的底线：不得抄袭或复制受保护内容；不得伪造真人、平台、服务器或模型执行结果；回执必须绑定当前正文哈希；不得绕过Git并发、远端前进、原子晋升、强推限制或公开发布授权。

请检查六个维度：promise_delivery、causality_progression、character_agency、subtext_and_reality、ai_texture、non_replaceability。

只允许输出严格JSON。顶层结果只能是 PASS、TARGETED_REVISION_REQUIRED 或 BLOCKED。每个问题必须指出章节、位置、短证据、影响、最小修改范围和必须保留的优点。禁止给爆款概率、签约概率、百分比、打分或虚构真人读者意见。不得直接修改正文。
"""


def _build_review_packet(*, project_root: Path, chapters: list[ChapterInput], requirements: dict[str, Any], review_reason: str, temp_root: Path) -> dict[str, Any]:
    text_parts = [f"\n\n<!-- {chapter.chapter} -->\n\n{chapter.text.strip()}\n" for chapter in chapters]
    (temp_root / "ANONYMIZED_TEXT.md").write_text("".join(text_parts), encoding="utf-8")
    (temp_root / "REVIEW_INSTRUCTION.md").write_text(_review_instruction(review_reason=review_reason, requirements_present=not requirements.get("is_empty", True)), encoding="utf-8")
    context_files: list[dict[str, str]] = []
    for source in _find_optional_context(project_root):
        target_name = "CONTEXT_" + re.sub(r"[^A-Za-z0-9._-]", "_", source.name)
        target = temp_root / target_name
        target.write_bytes(source.read_bytes())
        context_files.append({"source_ref": _safe_relative(project_root, source), "packet_file": target_name, "sha256": _sha256_bytes(target.read_bytes())})
    requirement_texts = []
    for row in requirements.get("source_files", []):
        source = project_root / row["path"]
        requirement_texts.append(f"\n\n## {row['path']}\n\n{source.read_text(encoding='utf-8-sig')}\n")
    (temp_root / "PROJECT_REQUIREMENTS.md").write_text("".join(requirement_texts), encoding="utf-8")
    metadata = {
        "schema_version": "1.0", "policy_version": ISOLATED_REVIEW_POLICY_VERSION,
        "review_reason": review_reason, "range": _chapter_range_name(chapters),
        "batch_sha256": _combined_batch_sha(chapters),
        "chapter_sha256": {chapter.chapter: chapter.raw_sha256 for chapter in chapters},
        "requirements_sha256": requirements.get("requirements_sha256"),
        "requirements_present": not requirements.get("is_empty", True), "context_files": context_files,
        "repository_material_excluded": ["full_master_plan", "chapter_task_cards", "write_authorizations", "web_review_receipts", "market_sample_text", "git_history", "other_novels", "author_explanations"],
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


def _validate_isolated_payload(*, payload: dict[str, Any], metadata: dict[str, Any], calibration: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    allowed = {"schema_version", "reviewer_type", "executor", "context_isolation", "repository_access", "review_reason", "range", "batch_sha256", "chapter_sha256", "requirements_sha256", "result", "dimensions", "findings", "completed_at"}
    if set(payload) - allowed or payload.get("schema_version") != "1.0": reasons.append("ISOLATED_REVIEW_SCHEMA_INVALID")
    if payload.get("reviewer_type") != "SERVER_CODEX_CONTEXT_ISOLATED": reasons.append("ISOLATED_REVIEW_REVIEWER_TYPE_INVALID")
    if payload.get("executor") != calibration.get("executor"): reasons.append("ISOLATED_REVIEW_EXECUTOR_NOT_CALIBRATED")
    if payload.get("context_isolation") is not True or payload.get("repository_access") is not False: reasons.append("ISOLATED_REVIEW_CONTEXT_ISOLATION_NOT_ATTESTED")
    for key in ("review_reason", "range", "batch_sha256", "chapter_sha256", "requirements_sha256"):
        if payload.get(key) != metadata.get(key): reasons.append(f"ISOLATED_REVIEW_{key.upper()}_MISMATCH")
    result = payload.get("result")
    if result not in {"PASS", "TARGETED_REVISION_REQUIRED", "BLOCKED"}: reasons.append("ISOLATED_REVIEW_RESULT_INVALID")
    required_dimensions = {"promise_delivery", "causality_progression", "character_agency", "subtext_and_reality", "ai_texture", "non_replaceability"}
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
        if not isinstance(row.get("findings"), list): reasons.append(f"ISOLATED_REVIEW_DIMENSION_FINDINGS_INVALID:{name}")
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


def _existing_isolated_review(*, path: Path, metadata: dict[str, Any], calibration: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    if not path.is_file(): return None, []
    try: payload = _load_json(path)
    except (OSError, ValueError, json.JSONDecodeError): return None, ["ISOLATED_REVIEW_EXISTING_RECEIPT_INVALID"]
    reasons = _validate_isolated_payload(payload=payload, metadata=metadata, calibration=calibration)
    return (None, reasons) if reasons else (payload, [])


def run_isolated_review(*, project_root: Path, chapters: list[ChapterInput], requirements: dict[str, Any], receipt_directory: str, review_reason: str) -> tuple[list[str], dict[str, Any] | None]:
    command = os.environ.get("NOVEL_ISOLATED_REVIEW_COMMAND", "").strip()
    if not command: return ["ISOLATED_REVIEW_COMMAND_NOT_CONFIGURED"], None
    calibration_reasons, calibration = _calibration_receipt(command)
    if calibration_reasons or calibration is None: return calibration_reasons, None
    range_name = _chapter_range_name(chapters)
    receipt_path = project_root / receipt_directory / f"ISOLATED_CODEX_REVIEW_{range_name}.json"
    with tempfile.TemporaryDirectory(prefix="novel-isolated-review-") as temp:
        temp_root = Path(temp)
        metadata = _build_review_packet(project_root=project_root, chapters=chapters, requirements=requirements, review_reason=review_reason, temp_root=temp_root)
        existing, _ = _existing_isolated_review(path=receipt_path, metadata=metadata, calibration=calibration)
        if existing is not None:
            evidence = {"ref": _safe_relative(project_root, receipt_path), "sha256": _sha256_bytes(receipt_path.read_bytes()), "result": existing.get("result"), "review_reason": review_reason, "executor": existing.get("executor")}
            return ([], evidence) if existing.get("result") == "PASS" else ([f"ISOLATED_REVIEW_{existing.get('result')}"] , evidence)
        timeout = int(os.environ.get("NOVEL_ISOLATED_REVIEW_TIMEOUT_SECONDS", "900"))
        try:
            completed = subprocess.run(shlex.split(command), cwd=temp_root, input=json.dumps({"schema_version": "1.0", "packet_files": sorted(path.name for path in temp_root.iterdir()), "output_contract": "STRICT_JSON_STDOUT"}, ensure_ascii=False), text=True, capture_output=True, timeout=timeout, check=False, env={**os.environ, "NOVEL_ISOLATED_PACKET_DIR": str(temp_root)})
        except (OSError, subprocess.TimeoutExpired) as exc:
            return [f"ISOLATED_REVIEW_EXECUTOR_ERROR:{type(exc).__name__}"], None
        if completed.returncode != 0: return [f"ISOLATED_REVIEW_EXECUTOR_EXIT:{completed.returncode}"], None
        try:
            payload = json.loads(completed.stdout)
            if not isinstance(payload, dict): raise ValueError
        except (json.JSONDecodeError, ValueError): return ["ISOLATED_REVIEW_EXECUTOR_INVALID_JSON"], None
        validation_reasons = _validate_isolated_payload(payload=payload, metadata=metadata, calibration=calibration)
        if validation_reasons: return validation_reasons, None
        _atomic_write_json(receipt_path, payload)
        evidence = {"ref": _safe_relative(project_root, receipt_path), "sha256": _sha256_bytes(receipt_path.read_bytes()), "result": payload["result"], "review_reason": review_reason, "executor": payload.get("executor")}
        return ([], evidence) if payload["result"] == "PASS" else ([f"ISOLATED_REVIEW_{payload['result']}"], evidence)
