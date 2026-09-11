#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def patch(path: str, old: str, new: str) -> None:
    target = ROOT / path
    text = target.read_text(encoding="utf-8")
    if old not in text:
        raise RuntimeError(f"PATCH_ANCHOR_MISSING:{path}:{old[:100]}")
    target.write_text(text.replace(old, new, 1), encoding="utf-8")


def append_before(path: str, marker: str, addition: str) -> None:
    target = ROOT / path
    text = target.read_text(encoding="utf-8")
    if marker not in text:
        raise RuntimeError(f"PATCH_MARKER_MISSING:{path}:{marker[:100]}")
    target.write_text(text.replace(marker, addition + marker, 1), encoding="utf-8")


def patch_memory_runtime() -> None:
    path = "scripts/novel_automation/workflow_400_cycle.py"
    patch(path, '"open_tasks", "foreshadowing", "promises", "causal_chains",', '"open_tasks", "open_debts", "foreshadowing", "promises", "causal_chains",')
    patch(path, 'if int(payload.get("formal_until", -1) or -1) != formal_until:', 'if int(payload.get("formal_until", -1)) != formal_until:')
    patch(path, 'if int(payload.get("base_formal_until", -1) or -1) != base_formal_until:', 'if int(payload.get("base_formal_until", -1)) != base_formal_until:')
    marker = '\ndef validate_batch_working_memory('
    addition = '''\n\ndef merge_working_memory(long_term: dict[str, Any], working: dict[str, Any], *, new_formal_until: int) -> dict[str, Any]:\n    result = {key: value for key, value in long_term.items()}\n    for key in REQUIRED_LONG_TERM_SECTIONS:\n        result[key] = list(result.get(key) or [])\n\n    def add_unique(section: str, rows: list[Any]) -> None:\n        for item in rows:\n            if item not in result[section]:\n                result[section].append(item)\n\n    def resolve(section: str, rows: list[Any]) -> None:\n        for item in rows:\n            while item in result[section]:\n                result[section].remove(item)\n\n    for row in working.get("chapters") or []:\n        if not isinstance(row, dict):\n            continue\n        delta = row.get("fact_delta") or {}\n        add_unique("facts", list(delta.get("facts_added") or []))\n        add_unique("character_states", list(delta.get("character_state_changes") or []))\n        add_unique("relationships", list(delta.get("relationship_changes") or []))\n        add_unique("knowledge_boundaries", list(delta.get("knowledge_changes") or []))\n        add_unique("open_tasks", list(delta.get("tasks_opened") or []))\n        resolve("open_tasks", list(delta.get("tasks_resolved") or []))\n        add_unique("open_debts", list(delta.get("debts_opened") or []))\n        resolve("open_debts", list(delta.get("debts_resolved") or []))\n        add_unique("foreshadowing", list(delta.get("foreshadowing_opened") or []))\n        resolve("foreshadowing", list(delta.get("foreshadowing_resolved") or []))\n        add_unique("promises", list(delta.get("promises_opened") or []))\n        resolve("promises", list(delta.get("promises_resolved") or []))\n        add_unique("causal_chains", list(delta.get("causal_links_added") or []))\n    result["formal_until"] = new_formal_until\n    result["working_memory_merged_through"] = f"CH{new_formal_until:03d}"\n    return result\n\n\ndef validate_four_zero_project_memory(*, project_root, project_id: str, formal_until: int, candidate_numbers: list[int]) -> list[str]:\n    import json\n    from pathlib import Path\n    project_root = Path(project_root)\n    errors: list[str] = []\n    long_path = project_root / LONG_TERM_MEMORY_REF\n    working_path = project_root / BATCH_WORKING_MEMORY_REF\n    if not long_path.is_file():\n        errors.append("LONG_TERM_MEMORY_MISSING")\n    else:\n        try:\n            errors.extend(validate_long_term_memory(json.loads(long_path.read_text(encoding="utf-8-sig")), project_id=project_id, formal_until=formal_until))\n        except Exception:\n            errors.append("LONG_TERM_MEMORY_INVALID")\n    if not working_path.is_file():\n        errors.append("BATCH_WORKING_MEMORY_MISSING")\n    else:\n        try:\n            errors.extend(validate_batch_working_memory(json.loads(working_path.read_text(encoding="utf-8-sig")), project_id=project_id, base_formal_until=formal_until, candidate_numbers=candidate_numbers))\n        except Exception:\n            errors.append("BATCH_WORKING_MEMORY_INVALID")\n    return list(dict.fromkeys(errors))\n'''
    append_before(path, marker, addition)


def patch_quality_memory_gate() -> None:
    path = "scripts/novel_automation/quality_extensions.py"
    patch(path,
          'from .isolated_review_resilience import run_resilient_isolated_review\n',
          'from .isolated_review_resilience import run_resilient_isolated_review\nfrom .workflow_400_cycle import validate_four_zero_project_memory\n')
    marker = '''    blockers.extend(_validate_new_project_creative_artifacts(\n        project_root=project_root, manifest=manifest, project_state=project_state,\n        chapters=chapters, requirements=requirements, config=config,\n    ))\n'''
    addition = marker + '''\n    if str(manifest.get("workflow_version") or "") == "4.0.0":\n        blockers.extend(validate_four_zero_project_memory(\n            project_root=project_root,\n            project_id=str(manifest.get("project_id") or ""),\n            formal_until=int(project_state.get("formal_until", 0) or 0),\n            candidate_numbers=[chapter.number for chapter in chapters],\n        ))\n'''
    patch(path, marker, addition)


def patch_promotion_finalize() -> None:
    path = "scripts/novel_automation/promotion_finalize.py"
    patch(path,
          'from scripts.novel_quality_runtime.workflow_common import canonical_sha256, compute_metrics\n',
          'from scripts.novel_quality_runtime.workflow_common import canonical_sha256, compute_metrics\nfrom scripts.novel_automation.workflow_400_cycle import merge_working_memory, LONG_TERM_MEMORY_REF, BATCH_WORKING_MEMORY_REF\n')
    old = '''def _due_reviews(project_root: Path, *, project_id: str, number: int, stage_ref: str) -> dict[str, dict[str, Any]]:\n    expected: list[str] = []\n'''
    new = '''def _due_reviews(project_root: Path, *, project_id: str, number: int, stage_ref: str, runtime_version: str) -> dict[str, dict[str, Any]]:\n    if runtime_version == "4.0.0":\n        return {}\n    expected: list[str] = []\n'''
    patch(path, old, new)
    old = '''        number=number,\n        stage_ref=stage_ref,\n    )\n'''
    new = '''        number=number,\n        stage_ref=stage_ref,\n        runtime_version=runtime_version,\n    )\n'''
    patch(path, old, new)

    patch(path,
          'def _rebuild_index_and_continuity(project_root: Path, state: dict[str, Any]) -> None:\n',
          'def _rebuild_index_and_continuity(project_root: Path, state: dict[str, Any], *, runtime_version: str) -> None:\n')
    old = '''    source_ref, source_until, source_sha = _select_full_review(\n        project_root=project_root,\n        project_id=project_id,\n        formal_until=formal_until,\n        kind="SOURCE",\n        existing_ref=str(old_index.get("latest_source_review_ref") or "") or None,\n    )\n    index = {\n'''
    new = '''    if runtime_version == "4.0.0":\n        source_ref, source_until, source_sha = None, formal_until, None\n    else:\n        source_ref, source_until, source_sha = _select_full_review(\n            project_root=project_root,\n            project_id=project_id,\n            formal_until=formal_until,\n            kind="SOURCE",\n            existing_ref=str(old_index.get("latest_source_review_ref") or "") or None,\n        )\n    index = {\n'''
    patch(path, old, new)
    old = '''        "latest_source_review_ref": source_ref,\n        "latest_source_review_until": source_until,\n        "status": "CURRENT",\n    }\n'''
    new = '''        "latest_source_review_ref": source_ref,\n        "latest_source_review_until": source_until,\n        "source_review_model": "TEN_CHAPTER_CODEX_REVIEW" if runtime_version == "4.0.0" else "FULL_RANGE_SOURCE_REVIEW",\n        "status": "CURRENT",\n    }\n'''
    patch(path, old, new)
    old = '''    continuity_path = project_root / "工程元数据/CONTINUITY_STATE.json"\n    continuity = _read_json(continuity_path)\n    content_ref, content_until, content_sha = _select_full_review(\n        project_root=project_root,\n        project_id=project_id,\n        formal_until=formal_until,\n        kind="CONTENT",\n        existing_ref=str(continuity.get("last_full_range_review_ref") or "") or None,\n    )\n    content_review = _read_json(project_root / content_ref)\n'''
    new = '''    continuity_path = project_root / "工程元数据/CONTINUITY_STATE.json"\n    continuity = _read_json(continuity_path) if continuity_path.is_file() else {}\n    if runtime_version == "4.0.0":\n        content_ref, content_until, content_sha = None, formal_until, None\n        content_review = {}\n    else:\n        content_ref, content_until, content_sha = _select_full_review(\n            project_root=project_root,\n            project_id=project_id,\n            formal_until=formal_until,\n            kind="CONTENT",\n            existing_ref=str(continuity.get("last_full_range_review_ref") or "") or None,\n        )\n        content_review = _read_json(project_root / content_ref)\n'''
    patch(path, old, new)
    patch(path,
          '    continuity["last_full_range_review_ref"] = content_ref\n    continuity["last_full_range_review_until"] = content_until\n',
          '    continuity["last_full_range_review_ref"] = content_ref\n    continuity["last_full_range_review_until"] = content_until\n    continuity["content_review_model"] = "LONG_TERM_MEMORY_PLUS_TEN_CHAPTER_CODEX_REVIEW" if runtime_version == "4.0.0" else "FULL_RANGE_CONTENT_REVIEW"\n')
    # None is an intentional 4.0 marker and must not be hashed as a missing file.
    patch(path,
          '''        "content_review_sha256": content_sha,\n        "content_review_until": content_until,\n        "source_review_sha256": source_sha,\n''',
          '''        "content_review_sha256": content_sha,\n        "content_review_until": content_until,\n        "source_review_sha256": source_sha,\n''')
    # Merge the web-authored rich working memory only after all chapter ledgers exist.
    old = '''    _write_json(project_state_path, final_state)\n    _rebuild_index_and_continuity(project_root, final_state)\n'''
    new = '''    if runtime_version == "4.0.0":\n        long_path = project_root / LONG_TERM_MEMORY_REF\n        working_path = project_root / BATCH_WORKING_MEMORY_REF\n        if not long_path.is_file() or not working_path.is_file():\n            raise PromotionFinalizeError("PROMOTION_FOUR_ZERO_MEMORY_INPUT_MISSING")\n        long_term = _read_json(long_path)\n        working = _read_json(working_path)\n        merged = merge_working_memory(long_term, working, new_formal_until=after)\n        _write_json(long_path, merged)\n        _write_json(working_path, {\n            "schema_version": "1.0",\n            "project_id": str(final_state.get("project_id") or ""),\n            "base_formal_until": after,\n            "chapters": [],\n            "status": "READY_FOR_NEXT_QUALITY_CYCLE",\n        })\n        final_state["long_term_memory_ref"] = LONG_TERM_MEMORY_REF\n        final_state["batch_working_memory_ref"] = BATCH_WORKING_MEMORY_REF\n        final_state["long_term_memory_formal_until"] = after\n    _write_json(project_state_path, final_state)\n    _rebuild_index_and_continuity(project_root, final_state, runtime_version=runtime_version)\n'''
    patch(path, old, new)


def patch_chapter_pipeline_full_review_compat() -> None:
    path = "scripts/novel_quality_runtime/validate_chapter_pipeline.py"
    target = ROOT / path
    text = target.read_text(encoding="utf-8")
    marker = '    formal_until = int(state.get("formal_until", 0) or 0)\n'
    if '    four_zero = str(state.get("workflow_version") or "") == "4.0.0"\n' not in text:
        if marker not in text:
            raise RuntimeError("PATCH_CHAPTER_PIPELINE_FORMAL_ANCHOR_MISSING")
        text = text.replace(marker, marker + '    four_zero = str(state.get("workflow_version") or "") == "4.0.0"\n', 1)
    old = '''    content_ref = str(continuity.get("last_full_range_review_ref") or "")
    source_ref = str(index.get("latest_source_review_ref") or "")
    try:
        content_payload = validate_range_review(
            project=project,
            path=project / content_ref,
            project_id=str(state.get("project_id") or ""),
            expected_type="FULL_RANGE_CONTENT_CONTINUITY_REVIEW",
            expected_start=1,
            formal_until=formal_until,
        )
        source_payload = validate_range_review(
            project=project,
            path=project / source_ref,
            project_id=str(state.get("project_id") or ""),
            expected_type="FULL_RANGE_SOURCE_CONTAMINATION_REVIEW",
            expected_start=1,
            formal_until=formal_until,
        )
    except ReviewEvidenceError as exc:
        fail("FULL_RANGE_REVIEW_INVALID", str(exc))
    _, content_until = parse_range(content_payload["chapter_range"])
    _, source_until = parse_range(source_payload["chapter_range"])
    if inputs.get("content_review_sha256") != sha256_file(project / content_ref):
        fail("CONTINUITY_CONTENT_REVIEW_SHA_MISMATCH")
    if inputs.get("source_review_sha256") != sha256_file(project / source_ref):
        fail("CONTINUITY_SOURCE_REVIEW_SHA_MISMATCH")
    if continuity.get("last_full_range_review_until") is not None and continuity.get("last_full_range_review_until") != content_until:
        fail("CONTINUITY_CONTENT_REVIEW_COVERAGE_MISMATCH")
    if index.get("latest_source_review_until") is not None and index.get("latest_source_review_until") != source_until:
        fail("CONTINUITY_SOURCE_REVIEW_COVERAGE_MISMATCH")
'''
    new = '''    content_ref = str(continuity.get("last_full_range_review_ref") or "")
    source_ref = str(index.get("latest_source_review_ref") or "")
    if four_zero:
        content_until = formal_until
        source_until = formal_until
        if content_ref or source_ref:
            fail("FOUR_ZERO_LEGACY_FULL_RANGE_REVIEW_REF_FORBIDDEN")
        if continuity.get("content_review_model") != "LONG_TERM_MEMORY_PLUS_TEN_CHAPTER_CODEX_REVIEW":
            fail("FOUR_ZERO_CONTENT_REVIEW_MODEL_INVALID")
        if index.get("source_review_model") != "TEN_CHAPTER_CODEX_REVIEW":
            fail("FOUR_ZERO_SOURCE_REVIEW_MODEL_INVALID")
        if inputs.get("content_review_sha256") is not None or inputs.get("source_review_sha256") is not None:
            fail("FOUR_ZERO_LEGACY_FULL_RANGE_REVIEW_SHA_FORBIDDEN")
        if inputs.get("content_review_until") != formal_until or inputs.get("source_review_until") != formal_until:
            fail("FOUR_ZERO_REVIEW_COVERAGE_INPUT_MISMATCH")
        if continuity.get("last_full_range_review_until") != formal_until:
            fail("FOUR_ZERO_CONTENT_COVERAGE_MISMATCH")
        if index.get("latest_source_review_until") != formal_until:
            fail("FOUR_ZERO_SOURCE_COVERAGE_MISMATCH")
    else:
        try:
            content_payload = validate_range_review(
                project=project,
                path=project / content_ref,
                project_id=str(state.get("project_id") or ""),
                expected_type="FULL_RANGE_CONTENT_CONTINUITY_REVIEW",
                expected_start=1,
                formal_until=formal_until,
            )
            source_payload = validate_range_review(
                project=project,
                path=project / source_ref,
                project_id=str(state.get("project_id") or ""),
                expected_type="FULL_RANGE_SOURCE_CONTAMINATION_REVIEW",
                expected_start=1,
                formal_until=formal_until,
            )
        except ReviewEvidenceError as exc:
            fail("FULL_RANGE_REVIEW_INVALID", str(exc))
        _, content_until = parse_range(content_payload["chapter_range"])
        _, source_until = parse_range(source_payload["chapter_range"])
        if inputs.get("content_review_sha256") != sha256_file(project / content_ref):
            fail("CONTINUITY_CONTENT_REVIEW_SHA_MISMATCH")
        if inputs.get("source_review_sha256") != sha256_file(project / source_ref):
            fail("CONTINUITY_SOURCE_REVIEW_SHA_MISMATCH")
        if continuity.get("last_full_range_review_until") is not None and continuity.get("last_full_range_review_until") != content_until:
            fail("CONTINUITY_CONTENT_REVIEW_COVERAGE_MISMATCH")
        if index.get("latest_source_review_until") is not None and index.get("latest_source_review_until") != source_until:
            fail("CONTINUITY_SOURCE_REVIEW_COVERAGE_MISMATCH")
'''
    if old in text:
        text = text.replace(old, new, 1)
    elif "FOUR_ZERO_LEGACY_FULL_RANGE_REVIEW_REF_FORBIDDEN" not in text:
        raise RuntimeError("PATCH_CHAPTER_PIPELINE_FULL_REVIEW_BLOCK_MISSING")
    target.write_text(text, encoding="utf-8")


def patch_server_preflight() -> None:
    path = "scripts/novel_automation/server_preflight.py"
    target = ROOT / path
    text = target.read_text(encoding="utf-8")
    start = text.find('    command = values.get("NOVEL_ISOLATED_REVIEW_COMMAND", "").strip()')
    end_marker = '    return list(dict.fromkeys(reasons))\n'
    end = text.find(end_marker, start)
    if start < 0 or end < 0:
        raise RuntimeError("PATCH_SERVER_PREFLIGHT_MODEL_BLOCK_ANCHOR_MISSING")
    model_block = text[start:end]
    replacement = '''    # 4.0 ordinary machine checkpoints must not depend on Codex availability.\n    # Isolated-review command, executable, calibration, breaker and timeout are checked\n    # by the isolated-review runtime itself only when a ten-chapter review is actually due.\n'''
    text = text[:start] + replacement + text[end:]
    target.write_text(text, encoding="utf-8")


def patch_long_batch_test() -> None:
    path = "scripts/novel_quality_runtime/test_long_batch_execution_policy.py"
    target = ROOT / path
    text = target.read_text(encoding="utf-8")
    text = text.replace('changed["long_task"]["default_batch_size"] = 10\n    expect_blocked(changed, "BATCH_SIZE_MUST_BE_5")', 'changed["long_task"]["default_batch_size"] = 10\n    expect_blocked(changed, "BATCH_SIZE_MUST_BE_5")')
    # Replace any obsolete small-review negative test if present.
    text = text.replace('"SMALL_REVIEW_MUST_BE_5"', '"MACHINE_CHECKPOINT_MUST_BE_5"')
    target.write_text(text, encoding="utf-8")


def patch_dedicated_test() -> None:
    path = "tests/novel_automation/test_workflow_400_dual_endpoint.py"
    target = ROOT / path
    text = target.read_text(encoding="utf-8")
    text = text.replace('"open_tasks":[],"foreshadowing":[]', '"open_tasks":[],"open_debts":[],"foreshadowing":[]')
    target.write_text(text, encoding="utf-8")


def add_server_design_note() -> None:
    path = ROOT / "server-integration/四点零零服务器改造说明.md"
    path.write_text('''# 四点零零服务器改造说明\n\n本文件是服务器部署前的仓库权威说明。正式服务器不得自行发明不同流程。\n\n## 一、运行原则\n\n服务器继续使用独立控制面和每本小说独立工作树，不得直接清理、重置或切换人工长期仓库。\n\n普通运行只依赖代码仓库、确定性程序和项目文件。服务器智能审稿器是否可用，不得阻塞第三章开篇机器检查和每五章机器检查。\n\n只有候选范围到达十章质量边界、并且所有机器检查全部通过时，才检查智能审稿器命令、版本、校准和熔断状态并调用一次。\n\n## 二、服务器必须部署的四点零零能力\n\n- 识别第三章开篇机器检查点；\n- 识别每五章机器检查点；\n- 五章检查通过后只在生产分支写检查结果，不推进主分支，不正式入库；\n- 识别每十章质量边界；\n- 十章边界先跑全部机器检查，再调用一次智能审稿器；\n- 智能审核通过后才允许十章整体正式入库；\n- 正式入库时把批次工作记忆合并为长期记忆；\n- 正式入库前完整模拟最终步骤，预检通过后不得再出现新的隐藏前置材料；\n- 四点零零不再要求独立的全范围来源审查文件和全范围内容审查文件；对应职责由十章智能强审和长期记忆承担；\n- 旧版本项目仍走旧兼容路径，除非有明确迁移回执；\n- 一本小说失败不得修改其他小说分支；\n- 未知流程错误进入流程维护状态，不得自动修改程序或重复消耗智能审核额度。\n\n## 三、部署顺序\n\n先在服务器建立独立测试控制面，从四点零零维护分支读取程序并进行只读和测试项目验证。未通过前，现行正式服务器控制面继续使用主分支旧版本。\n\n仓库和服务器测试全部通过后，才允许主分支切换到四点零零，并按单项目明确迁移。\n\n小夫项目是第一个计划迁移的真实项目，但必须在测试小说通过以后执行。迁移不得重写前三章。\n''', encoding='utf-8')


def main() -> None:
    patch_memory_runtime()
    patch_quality_memory_gate()
    patch_promotion_finalize()
    patch_chapter_pipeline_full_review_compat()
    patch_server_preflight()
    patch_long_batch_test()
    patch_dedicated_test()
    add_server_design_note()
    print("WORKFLOW_4_0_0_HARDENING_APPLIED")


if __name__ == "__main__":
    main()
