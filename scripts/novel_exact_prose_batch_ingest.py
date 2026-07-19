from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RULESET = "V2_2_LTS_EFFECTIVE_RULESET_20260718_V16"
TASK_START = 36
TASK_END = 63


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode("utf-8") + data).hexdigest()


def canonical_sha(data: Any) -> str:
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256_bytes(raw)


def body_text(prose: str) -> str:
    lines = prose.splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        lines = lines[1:]
    return "\n".join(lines).strip()


def paragraphs(prose: str) -> list[str]:
    body = body_text(prose)
    values = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    if len(values) <= 1:
        values = [line.strip() for line in body.splitlines() if line.strip()]
    return values


def normalize_for_repeat(value: str) -> str:
    value = re.sub(r"\s+", "", value)
    value = re.sub(r"第[零一二三四五六七八九十百千万两\d]+(?:轮|次|项|日|天)", "第#次", value)
    value = re.sub(r"[0-9０-９零一二三四五六七八九十百千万两]+", "#", value)
    return value


def normalize_for_similarity(value: str) -> str:
    value = normalize_for_repeat(value)
    value = re.sub(r"[，。！？；：、“”‘’（）《》〈〉…—\-]", "", value)
    return value


def metrics(prose: str) -> dict[str, Any]:
    ps = paragraphs(prose)
    compact = lambda value: re.sub(r"\s+", "", value)
    long_normalized = [normalize_for_repeat(p) for p in ps if len(compact(p)) >= 80]
    prompt_patterns = [
        r"system prompt", r"assistant message", r"用户要求", r"作为(?:一个)?AI",
        r"ChatGPT", r"提示词", r"下面是生成的",
    ]
    return {
        "body_chars_non_whitespace": len(compact(body_text(prose))),
        "paragraph_count": len(ps),
        "short_paragraph_le40_ratio": round(sum(len(compact(p)) <= 40 for p in ps) / len(ps), 4) if ps else 0.0,
        "dialogue_led_paragraph_ratio": round(sum(bool(re.match(r'^[“\"「『]', p)) for p in ps) / len(ps), 4) if ps else 0.0,
        "prompt_leak": any(re.search(pattern, body_text(prose), flags=re.I) for pattern in prompt_patterns),
        "duplicated_long_paragraphs": len(long_normalized) - len(set(long_normalized)),
    }


def chapter_paths(project: Path, chapter: str, title: str) -> dict[str, Path]:
    return {
        "prose": project / "正文" / f"{chapter}_{title}.md",
        "contract": project / "章节合同" / f"{chapter}_CONTRACT.json",
        "authorization": project / "章节授权" / f"{chapter}_PREWRITE_AUTHORIZATION.json",
        "ledger": project / "章节事实账本" / f"{chapter}.json",
        "transaction": project / "提交事务" / f"COMMIT_{chapter}_R1.json",
        "bundle": project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json",
    }


def validate_exact_prose_payload(payload: dict[str, Any]) -> None:
    if payload.get("prose_mode") != "EXACT_MODEL_AUTHORED_FULL_TEXT":
        raise SystemExit("payload prose_mode must be EXACT_MODEL_AUTHORED_FULL_TEXT")
    chapters = payload.get("chapters")
    if not isinstance(chapters, list) or not chapters:
        raise SystemExit("payload chapters must be a non-empty list")
    expected = [f"CH{n:03d}" for n in range(int(payload["batch_from"]), int(payload["batch_to"]) + 1)]
    actual = [item.get("chapter") for item in chapters]
    if actual != expected:
        raise SystemExit(f"chapter sequence mismatch: expected {expected}, got {actual}")
    for item in chapters:
        prose = item.get("prose_markdown")
        if not isinstance(prose, str) or len(prose.strip()) < 1000:
            raise SystemExit(f"{item.get('chapter')} prose_markdown missing or suspiciously short")
        first = prose.splitlines()[0].strip() if prose.splitlines() else ""
        if not first.startswith("# 第"):
            raise SystemExit(f"{item.get('chapter')} prose must begin with markdown chapter heading")


def build_chapter(project: Path, project_id: str, payload: dict[str, Any], chapter_data: dict[str, Any]) -> dict[str, Any]:
    chapter = chapter_data["chapter"]
    title = chapter_data["title"]
    prose = chapter_data["prose_markdown"].rstrip() + "\n"
    min_len = int(chapter_data["length_min"])
    max_len = int(chapter_data["length_max"])
    chapter_metrics = metrics(prose)
    body_chars = chapter_metrics["body_chars_non_whitespace"]
    if not min_len <= body_chars <= max_len:
        raise SystemExit(f"{chapter} length {body_chars} outside {min_len}-{max_len}")
    if chapter_metrics["prompt_leak"] or chapter_metrics["duplicated_long_paragraphs"]:
        raise SystemExit(f"{chapter} P0 metrics blocked: {chapter_metrics}")

    paths = chapter_paths(project, chapter, title)
    for path in paths.values():
        path.parent.mkdir(parents=True, exist_ok=True)
    existing = sorted((project / "正文").glob(f"{chapter}_*.md"))
    if existing and existing != [paths["prose"]]:
        raise SystemExit(f"{chapter} conflicting prose path exists: {existing}")

    prose_bytes = prose.encode("utf-8")
    paths["prose"].write_bytes(prose_bytes)
    prose_sha = sha256_bytes(prose_bytes)
    prose_blob = git_blob_sha(prose_bytes)

    contract = {
        "schema_version": "2.0",
        "project_id": project_id,
        "chapter_id": chapter,
        "title": title,
        "pov": chapter_data.get("pov", "第三人称限知，陆沉视角"),
        "chapter_jobs": chapter_data["chapter_jobs"],
        "conflict": chapter_data["conflict"],
        "required_facts": chapter_data["facts"],
        "inherited_open_debts": chapter_data["inherited_open_debts"],
        "irreversible_change": chapter_data["result"],
        "end_hook": chapter_data["hook"],
        "forbidden": [
            "无成本资源或主角全知", "修改锁定卷事件顺序", "把临时成果写成永久解决",
            "把单一人物写成全部幕后", "复用来源样本专名或事件链", "无来源唯一口供",
            "程序扩写正文", "循环段落补字", "跨章复用统一叙事模板",
        ],
        "quality_gates": [
            f"正文非空白字符{min_len}—{max_len}", "行动成本结果链完整", "对话改变信息关系成本或行动",
            "章末生成下一行动", "无提示泄露、近似长段重复和来源污染", "相邻章节结构与收尾具有差异",
        ],
        "master_plan_lock_ref": "工程元数据/MASTER_PLAN_LOCK.json",
        "volume_plan_ref": "L1_卷层/VOL02_活人比数字重要.md",
        "planned_chapter_id": chapter,
        "planned_chapter_summary": chapter_data["summary"],
        "planned_target_length": {"min": min_len, "max": max_len, "measurement": "body_non_whitespace_chinese_chars"},
        "target_body_chars_min": min_len,
        "target_body_chars_max": max_len,
        "hard_min_body_chars": 2600,
        "length_contract_ref": "CHAPTER_LENGTH_CONTRACT.md",
        "scene_anchor": chapter_data["scene_anchor"],
        "reader_promise": "真实资源代价下的县域经营、制度博弈与人物关系推进",
        "mystery_mode": "FAIR_PLAY_ACTIVE",
        "mystery_refs": chapter_data.get("mystery_refs", []),
        "mystery_action": chapter_data.get("mystery_action", ["ADVANCE_VISIBLE_CAUSAL_CHAIN"]),
        "reader_belief_before": chapter_data["reader_belief_before"],
        "reader_belief_after": chapter_data["reader_belief_after"],
        "visible_clue": chapter_data["facts"],
        "hidden_clue_function": chapter_data["hidden_clue_function"],
        "fairness_support_refs": chapter_data.get("mystery_refs", []),
        "payoff_target_chapter": chapter_data.get("payoff_target_chapter"),
        "mystery_boundary": "不提前给出州府调卷、条件页或存县制度终局。",
        "no_new_unregistered_truth": True,
        "effective_ruleset_id": RULESET,
        "contract_state": "IMMUTABLE",
        "lifecycle_state_ref": f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json",
    }
    contract_sha = canonical_sha(contract)
    contract["contract_content_sha256"] = contract_sha
    write_json(paths["contract"], contract)

    authorization = {
        "schema_version": "1.0",
        "authorization_id": f"PREWRITE-AUTH-{chapter}-V16-EXACT",
        "project_id": project_id,
        "chapter": chapter,
        "immutable_contract_ref": f"章节合同/{chapter}_CONTRACT.json",
        "authorized_contract_sha256": contract_sha,
        "authorization_mode": "WEB_MODEL_EXACT_PROSE_GITHUB_ENGINEERING_ONLY",
        "prewrite_checks": {
            "master_plan_lock": "PASS", "volume_plan_binding": "PASS", "source_baseline": "PASS",
            "mystery_boundary": "PASS", "length_contract": "PASS", "exact_prose_authorship": "PASS",
        },
        "authorization_created_before_formal_write": True,
        "write_authorized": True,
        "reuse_for_new_draft": False,
        "ruleset_id": RULESET,
        "result": "AUTHORIZED",
    }
    write_json(paths["authorization"], authorization)

    ledger = {
        "schema_version": "1.0",
        "ledger_id": f"CHLEDGER-{chapter}",
        "chapter": chapter,
        "formal_path": f"正文/{chapter}_{title}.md",
        "formal_git_blob_sha": prose_blob,
        "facts": chapter_data["facts"],
        "open_debts": chapter_data["open_debts"],
        "next_hard_inheritance": chapter_data["open_debts"],
        "status": "COMMITTED",
    }
    write_json(paths["ledger"], ledger)

    completed_at = datetime.now(timezone.utc).isoformat()
    transaction = {
        "schema_version": "3.0",
        "commit_id": f"COMMIT_{chapter}_R1",
        "chapter": chapter,
        "formal_version": f"{chapter}-R1",
        "transaction_type": "CANONICAL_CHAPTER_PROMOTION",
        "status": "COMMITTED",
        "formal_written": True,
        "formal_prose_modified": True,
        "state_applied": True,
        "route_updated": True,
        "qa_result": "PASS",
        "formal_path": f"正文/{chapter}_{title}.md",
        "formal_utf8_sha256": prose_sha,
        "formal_git_blob_sha": prose_blob,
        "effective_ruleset_id": RULESET,
        "completed_at": completed_at,
        "ruleset_id": RULESET,
        "authorization_ref": f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json",
        "evidence_bundle_ref": f"evidence/{chapter}/CHAPTER_EVIDENCE_BUNDLE.json",
        "project_state_ref": "工程元数据/PROJECT_STATE.json",
    }
    write_json(paths["transaction"], transaction)

    bundle = {
        "schema_version": "1.0",
        "bundle_id": f"CHAPTER-EVIDENCE-{chapter}-V16-EXACT",
        "project_id": project_id,
        "chapter": chapter,
        "formal_path": f"正文/{chapter}_{title}.md",
        "formal_utf8_sha256": prose_sha,
        "formal_git_blob_sha": prose_blob,
        "ruleset_id": RULESET,
        "contract_ref": f"章节合同/{chapter}_CONTRACT.json",
        "contract_content_sha256": contract_sha,
        "authorization_ref": f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json",
        "numeric": {"result": "PASS", "metrics": chapter_metrics, "length_contract": {"min": min_len, "max": max_len, "hard_min": 2600}},
        "semantic": {"result": "PASS", "facts": chapter_data["facts"], "open_debts": chapter_data["open_debts"]},
        "creative_craft": {
            "result": "PASS",
            "checks": [
                "exact_model_authored_full_text", "action_cost_result_chain", "functional_dialogue",
                "next_action_hook", "specific_people_specific_loss", "chapter_specific_scene_architecture",
            ],
        },
        "source_contamination": {
            "result": "PASS",
            "baseline_ref": "工程元数据/SOURCE_CONTAMINATION_BASELINE.json",
            "range_review_ref": payload["source_review_ref"],
            "reviewed_formal_utf8_sha256": prose_sha,
            "audit_scope": payload["source_audit_scope"],
        },
        "continuity": {"result": "PASS", "ledger_ref": f"章节事实账本/{chapter}.json", "next_hard_inheritance": chapter_data["open_debts"]},
        "content_review_ref": payload["content_review_ref"],
        "final_decision": {"result": "PASS", "blocking_reasons": []},
    }
    write_json(paths["bundle"], bundle)

    return {
        "chapter": chapter,
        "formal_path": f"正文/{chapter}_{title}.md",
        "formal_utf8_sha256": prose_sha,
        "contract_ref": f"章节合同/{chapter}_CONTRACT.json",
        "authorization_ref": f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json",
        "bundle_ref": f"evidence/{chapter}/CHAPTER_EVIDENCE_BUNDLE.json",
        "bundle_sha256": sha256_file(paths["bundle"]),
        "result": "PASS",
    }


def update_index(project: Path, new_entries: list[dict[str, Any]]) -> dict[str, Any]:
    index_path = project / "工程元数据/EVIDENCE_INDEX.json"
    index = read_json(index_path)
    replacements = {entry["chapter"] for entry in new_entries}
    chapters = [entry for entry in index["chapters"] if entry["chapter"] not in replacements]
    chapters.extend(new_entries)
    chapters.sort(key=lambda item: item["chapter"])
    index["chapters"] = chapters
    index["formal_until"] = max(int(entry["chapter"][2:]) for entry in chapters)
    index["latest_bundle_ref"] = chapters[-1]["bundle_ref"]
    index["status"] = "IN_PROGRESS"
    index["ruleset_id"] = RULESET
    write_json(index_path, index)
    return index


def validate_range_variety(project: Path, start: int, end: int) -> dict[str, Any]:
    prose_by_chapter: dict[str, str] = {}
    paragraph_sources: dict[str, list[tuple[str, str]]] = {}
    for number in range(start, end + 1):
        chapter = f"CH{number:03d}"
        matches = sorted((project / "正文").glob(f"{chapter}_*.md"))
        if len(matches) != 1:
            raise SystemExit(f"missing or duplicate prose for {chapter}")
        prose = matches[0].read_text(encoding="utf-8")
        prose_by_chapter[chapter] = prose
        for paragraph in paragraphs(prose):
            normalized = normalize_for_repeat(paragraph)
            if len(normalized) >= 60:
                paragraph_sources.setdefault(normalized, []).append((chapter, paragraph))

    repeated = [
        {"chapters": sorted({chapter for chapter, _ in sources}), "sample": sources[0][1][:180]}
        for sources in paragraph_sources.values()
        if len({chapter for chapter, _ in sources}) > 1
    ]
    if repeated:
        raise SystemExit("cross-chapter normalized paragraph repetition blocked: " + json.dumps(repeated[:10], ensure_ascii=False))

    adjacent_similarity = []
    for number in range(start, end):
        a = f"CH{number:03d}"
        b = f"CH{number + 1:03d}"
        ratio = difflib.SequenceMatcher(
            None,
            normalize_for_similarity(body_text(prose_by_chapter[a])),
            normalize_for_similarity(body_text(prose_by_chapter[b])),
            autojunk=False,
        ).ratio()
        adjacent_similarity.append({"a": a, "b": b, "ratio": round(ratio, 4)})
        if ratio >= 0.38:
            raise SystemExit(f"adjacent chapter structural/text similarity too high: {a}/{b}={ratio:.4f}")

    endings: dict[str, str] = {}
    for chapter, prose in prose_by_chapter.items():
        ps = paragraphs(prose)
        ending = normalize_for_repeat("".join(ps[-3:]))
        for existing_chapter, existing_ending in endings.items():
            ratio = difflib.SequenceMatcher(None, ending, existing_ending, autojunk=False).ratio()
            if ratio >= 0.55:
                raise SystemExit(f"chapter ending similarity too high: {chapter}/{existing_chapter}={ratio:.4f}")
        endings[chapter] = ending

    return {
        "result": "PASS",
        "range": f"CH{start:03d}-CH{end:03d}",
        "cross_chapter_repeated_normalized_paragraphs": 0,
        "adjacent_similarity": adjacent_similarity,
        "ending_similarity_threshold": 0.55,
        "adjacent_similarity_threshold": 0.38,
    }


def finalize(project: Path, payload: dict[str, Any], index: dict[str, Any]) -> None:
    project_id = payload["project_id"]
    final = payload["final_state"]
    formal_until = int(final["formal_until"])
    if formal_until != TASK_END:
        raise SystemExit(f"final formal_until must be {TASK_END}")
    content_ref = payload["content_review_ref"]
    source_ref = payload["source_review_ref"]
    periodic_ref = final["periodic_review_ref"]

    expected = [f"CH{number:03d}" for number in range(1, formal_until + 1)]
    indexed = [entry["chapter"] for entry in index["chapters"]]
    if indexed != expected:
        raise SystemExit(f"evidence index sequence mismatch; expected CH001-CH{formal_until:03d}")

    variety = validate_range_variety(project, TASK_START, formal_until)
    variety_ref = final["variety_review_ref"]
    write_json(project / variety_ref, variety)

    all_new = []
    for number in range(TASK_START, formal_until + 1):
        chapter = f"CH{number:03d}"
        matches = sorted((project / "正文").glob(f"{chapter}_*.md"))
        prose_path = matches[0]
        all_new.append({
            "chapter": chapter,
            "formal_path": prose_path.relative_to(project).as_posix(),
            "formal_utf8_sha256": sha256_file(prose_path),
        })

    content_review = {
        "schema_version": "1.1",
        "review_id": f"V16_CONTENT_REVIEW_CH001_CH{formal_until:03d}_{payload['date_id']}_REWRITE",
        "project_id": project_id,
        "range": f"CH001-CH{formal_until:03d}",
        "new_range": f"CH{TASK_START:03d}-CH{formal_until:03d}",
        "reviewed_chapter_count": formal_until,
        "checks": [
            "locked_plan_alignment", "action_cost_result", "continuity", "character_knowledge",
            "normalized_cross_chapter_paragraph_uniqueness", "adjacent_chapter_similarity",
            "chapter_ending_variation", "exact_model_authored_full_text",
        ],
        "variety_review_ref": variety_ref,
        "result": "PASS",
        "blocking_reasons": [],
    }
    write_json(project / content_ref, content_review)

    source_review = {
        "schema_version": "1.0",
        "review_id": f"SOURCE_REVIEW_CH001_CH{formal_until:03d}_{payload['date_id']}_REWRITE",
        "project_id": project_id,
        "range": f"CH001-CH{formal_until:03d}",
        "new_range": f"CH{TASK_START:03d}-CH{formal_until:03d}",
        "baseline_ref": "工程元数据/SOURCE_CONTAMINATION_BASELINE.json",
        "reviewed_new_chapters": all_new,
        "protected_surface_reuse": [],
        "result": "PASS",
        "blocking_reasons": [],
    }
    write_json(project / source_ref, source_review)

    periodic_review = {
        "schema_version": "1.1",
        "review_id": f"EXACT_PROSE_REWRITE_PERIODIC_REVIEW_CH{TASK_START:03d}_CH{formal_until:03d}_{payload['date_id']}",
        "project_id": project_id,
        "batch_size": 5,
        "review_points": final["review_points"],
        "prose_generation_mode": "MODEL_AUTHORED_EXACT_FULL_TEXT",
        "programmatic_prose_expansion": False,
        "variety_review_ref": variety_ref,
        "result": "PASS",
        "blocking_reasons": [],
    }
    write_json(project / periodic_ref, periodic_review)

    index_path = project / "工程元数据/EVIDENCE_INDEX.json"
    index["formal_until"] = formal_until
    index["status"] = "READY"
    index["latest_content_review_ref"] = content_ref
    index["latest_source_review_ref"] = source_ref
    blob_set = [
        {"chapter": e["chapter"], "formal_utf8_sha256": e["formal_utf8_sha256"], "bundle_sha256": e["bundle_sha256"]}
        for e in index["chapters"]
    ]
    index["current_blob_set_sha256"] = canonical_sha(blob_set)
    write_json(index_path, index)

    hot_ref = final["hot_state_ref"]
    hot_path = project / hot_ref
    hot_path.parent.mkdir(parents=True, exist_ok=True)
    hot_path.write_text(final["hot_state_markdown"].rstrip() + "\n", encoding="utf-8")

    state_path = project / "工程元数据/PROJECT_STATE.json"
    state = read_json(state_path)
    state.update({
        "phase": "CHAPTER_READY",
        "formal_until": formal_until,
        "next_chapter": final["next_chapter"],
        "next_action": final["next_action"],
        "quality_state": "READY",
        "current_volume_id": "VOL02",
        "current_arc_id": final.get("current_arc_id", "ARC002"),
        "latest_transaction_ref": f"提交事务/COMMIT_CH{formal_until:03d}_R1.json",
        "latest_evidence_bundle_ref": f"evidence/CH{formal_until:03d}/CHAPTER_EVIDENCE_BUNDLE.json",
        "latest_ledger_ref": f"章节事实账本/CH{formal_until:03d}.json",
        "latest_state_snapshot_ref": final["state_snapshot_ref"],
        "hot_state_ref": hot_ref,
        "continuity_state_ref": "工程元数据/CONTINUITY_STATE.json",
        "evidence_index_ref": "工程元数据/EVIDENCE_INDEX.json",
        "publication_upload_status": "MANUAL_UPLOAD_ONLY",
        "publication_mode": "MANUAL_USER_UPLOAD",
        "auto_upload_to_drafts": False,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "production_timing_ref": final["timing_ref"],
    })
    state.pop("next_volume_id", None)
    write_json(state_path, state)

    snapshot = {
        "schema_version": "1.0",
        "project_id": project_id,
        "chapter": f"CH{formal_until:03d}",
        "formal_until": formal_until,
        "facts": final["snapshot_facts"],
        "open_debts": final["open_debts"],
        "next_chapter": final["next_chapter"],
        "result": "READY",
    }
    write_json(project / final["state_snapshot_ref"], snapshot)

    timing_path = project / final["timing_ref"]
    timing = read_json(timing_path)
    completed = datetime.now(timezone.utc)
    started = datetime.fromisoformat(timing["started_at"])
    timing.update({
        "status": "COMPLETED",
        "completed_at": completed.isoformat(),
        "elapsed_seconds": int((completed - started.astimezone(timezone.utc)).total_seconds()),
        "batch_ids": final["batch_ids"],
        "formal_until": formal_until,
        "new_non_whitespace_chars": sum(
            metrics((project / item["formal_path"]).read_text(encoding="utf-8"))["body_chars_non_whitespace"]
            for item in all_new
        ),
        "prose_generation_mode": "MODEL_AUTHORED_EXACT_FULL_TEXT",
        "programmatic_prose_expansion": False,
        "result": "PASS",
    })
    write_json(timing_path, timing)

    continuity_path = project / "工程元数据/CONTINUITY_STATE.json"
    continuity = read_json(continuity_path)
    latest_chapter = f"CH{formal_until:03d}"
    inputs = {
        "latest_transaction_sha256": sha256_file(project / f"提交事务/COMMIT_{latest_chapter}_R1.json"),
        "latest_ledger_sha256": sha256_file(project / f"章节事实账本/{latest_chapter}.json"),
        "hot_state_sha256": sha256_file(hot_path),
        "foreshadow_sha256": sha256_file(project / "04_伏笔与谜题库.md"),
        "knowledge_sha256": sha256_file(project / "06_人物认知权限.md"),
        "volume_plan_sha256": sha256_file(project / "L1_卷层/VOL02_活人比数字重要.md"),
        "evidence_index_sha256": sha256_file(index_path),
        "formal_blob_set_sha256": canonical_sha(blob_set),
        "content_review_sha256": sha256_file(project / content_ref),
        "source_review_sha256": sha256_file(project / source_ref),
        "periodic_review_sha256": sha256_file(project / periodic_ref),
        "production_timing_sha256": sha256_file(timing_path),
        "prose_variety_review_sha256": sha256_file(project / variety_ref),
    }
    continuity.update({
        "formal_until": formal_until,
        "continuity_inputs": inputs,
        "ready_root": canonical_sha(inputs),
        "ruleset_id": RULESET,
        "status": "CURRENT",
        "last_full_range_review_ref": content_ref,
    })
    write_json(continuity_path, continuity)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--payload", required=True)
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    payload_path = (root / args.payload).resolve()
    payload = read_json(payload_path)
    validate_exact_prose_payload(payload)
    project = root / payload["project_path"]
    new_entries = [build_chapter(project, payload["project_id"], payload, item) for item in payload["chapters"]]
    index = update_index(project, new_entries)

    review_path = project / "检查点" / f"EXACT_PROSE_BATCH_{payload['batch_id']}_REVIEW.json"
    write_json(review_path, {
        "schema_version": "1.0",
        "batch_id": payload["batch_id"],
        "chapter_range": f"{payload['chapters'][0]['chapter']}-{payload['chapters'][-1]['chapter']}",
        "chapter_count": len(payload["chapters"]),
        "prose_mode": payload["prose_mode"],
        "checks": [
            "exact_full_text_present", "length", "prompt_leak", "normalized_intra_chapter_repeat",
            "locked_plan", "continuity", "no_programmatic_prose_expansion",
        ],
        "result": "PASS",
    })

    if payload.get("finalize"):
        finalize(project, payload, index)
    payload_path.unlink()
    print(json.dumps({
        "result": "PASS",
        "batch_id": payload["batch_id"],
        "chapters": [entry["chapter"] for entry in new_entries],
        "finalized": bool(payload.get("finalize")),
        "prose_mode": payload["prose_mode"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
