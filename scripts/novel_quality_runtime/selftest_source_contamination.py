#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Focused regression checks for the source-contamination firewall.

The high-risk fixture deliberately models the collision class behind a recent
platform similarity incident: a distinctive child name plus a military-compound
identity/adoption opening chain and a space-style mechanism.  The test contains
only synthetic summaries, never source prose from that incident.
"""
from __future__ import annotations

import json
import tempfile
from copy import deepcopy
from pathlib import Path

from common import blob_set_id, git_blob_sha
from source_contamination import baseline_context, load_source_contamination_layout, validate_range


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def source_record() -> dict:
    return {
        "source_id": "SOURCE_COMPOUND_CHILD",
        "record_role": "USED_CREATIVE_SOURCE",
        "title": "样本：大院里的空间幼崽",
        "author": "样本作者",
        "source_public_ref": "fixture://source-compound-child",
        "protected_proper_names": [
            {"value": "姜红红", "role": "烈属幼童", "distinctiveness": "HIGH"},
        ],
        "protected_relationship_anchors": [
            {
                "id": "REL_MILITARY_ADOPTION",
                "summary": "烈士遗孤被军人家庭以责任关系带入大院。",
                "semantic_tags": ["烈士遗孤", "军人收养"],
                "distinctiveness": "HIGH",
            },
        ],
        "protected_opening_event_anchors": [
            {
                "id": "OPEN_CHILD_IDENTITY_REPLACED",
                "summary": "幼童发现身份被顶替并主动追查。",
                "semantic_tags": ["六岁遗孤", "身份顶替"],
                "distinctiveness": "HIGH",
            },
            {
                "id": "OPEN_COMPOUND_RETURN",
                "summary": "军区大院成为孩子的新生活入口。",
                "semantic_tags": ["军区大院", "带回抚养"],
                "distinctiveness": "HIGH",
            },
            {
                "id": "OPEN_KINSHIP_VERIFICATION",
                "summary": "通过追查与核验确认孩子的真实身份。",
                "semantic_tags": ["认亲追查", "身份核验"],
                "distinctiveness": "HIGH",
            },
        ],
        "protected_mechanism_tags": ["随身空间", "成长奖励"],
        "allowed_functional_takeaways": ["开篇让主角面对可见且可行动的危机"],
        "excluded_surface": ["专名、烈属收养关系、军区大院身份链、空间奖励机制"],
        "source_content_ref": "authorized-samples/source.txt",
        "source_content_access_basis": "USER_AUTHORIZED_MATERIAL",
    }


def independent_surface() -> dict:
    return {
        "proper_names": ["林岚", "陈启明", "旧档案室"],
        "relationship_anchors": [
            {
                "id": "PROJECT_REL_ARCHIVE_PARTNERS",
                "summary": "两名档案员因各自的失职记录被迫有限合作。",
                "semantic_tags": ["档案同事", "有限合作"],
                "distinctiveness": "HIGH",
            },
        ],
        "opening_event_anchors": [
            {
                "id": "PROJECT_OPEN_MISSING_REGISTER",
                "summary": "主角发现户籍登记册被人调换。",
                "semantic_tags": ["户籍登记", "册页调换"],
                "distinctiveness": "HIGH",
            },
        ],
        "mechanism_tags": ["纸质档案推理"],
    }


def review(source_id: str, *, range_review: bool) -> dict:
    payload = {
        "source_id": source_id,
        "acknowledged_proper_name_overlap": [],
        "acknowledged_relationship_anchor_ids": [],
        "acknowledged_opening_event_anchor_ids": [],
        "acknowledged_mechanism_tags": [],
        "comparison_evidence": {
            "names": "项目采用独立的人名与机构名。",
            "relationship": "项目核心关系是同事协作，不存在烈属收养责任链。",
            "opening_chain": "项目从档案调换展开，不含幼童身份与大院安置链。",
            "mechanism": "项目以纸质档案推理推进，不使用空间或奖励机制。",
            "independent_difference": "冲突的赢法是核验档案责任，非认亲或成长外挂。",
        },
        "verdict": "PASS",
    }
    if range_review:
        payload["current_range_evidence"] = {
            "observed_current_range": "本章写林岚在雨夜核对一张被调换的登记页。",
            "event_chain": "发现调换页后先保全证据，再承担迟到后果。",
            "relationship": "陈启明只提供有限协作，不承担监护或收养义务。",
            "mechanism": "档案页码和印章成为推理约束。",
            "independent_difference": "当前章节没有幼童身份、大院安置、认亲核验或空间回报。",
        }
    return payload


def baseline(surface: dict) -> dict:
    return {
        "schema_version": "1.0",
        "gate": "SOURCE_CONTAMINATION_BASELINE_V1",
        "status": "ACTIVE",
        "project_id": "fixture-source-firewall",
        "project_title": "独立档案项目",
        "source_scope": {
            "market_kb_snapshot_id": "FIXTURE-KB-001",
            "market_sample_set_id": "FIXTURE-SAMPLE-SET-001",
            "writer_context_policy": "FUNCTIONAL_SYNTHESIS_ONLY_PROTECTED_SURFACE_EXCLUDED",
            "collision_discovery": {
                "status": "PASS",
                "search_terms": ["大院幼童身份冲突", "军人收养空间"],
                "metadata_source_refs": ["fixture://collision-search"],
                "watchlist_status": "NO_HIGH_RISK_SOURCE_FOUND",
            },
        },
        "source_records": [source_record()],
        "project_surface": surface,
        "source_reviews": [review("SOURCE_COMPOUND_CHILD", range_review=False)],
    }


def prepare_project(root: Path) -> tuple[Path, Path]:
    project = root / "novels" / "fixture"
    formal = project / "正文"
    formal.mkdir(parents=True)
    chapter = formal / "第001章_雨夜登记.md"
    chapter.write_text(
        "# 第001章 雨夜登记\n\n"
        "冷雨压住旧楼的窗缝，林岚把被调换的登记页按在掌心。她没有追着人跑，先将页码与印章逐项记下，再去找值班室登记。\n",
        encoding="utf-8",
    )
    write_json(project / "工程元数据" / "PROJECT_LAYOUT.json", {
        "formal_dir": "正文",
        "quality_gate_registry_path": "工程元数据/QUALITY_GATE_REGISTRY.json",
        "chapter_filename_patterns": ["^第(?P<num>\\d{1,4})章.*\\.md$"],
        "chapter_title_detection": {"remove_first_nonblank_line_when_matches": ["^#\\s*第?\\s*\\d+\\s*章"]},
    })
    write_json(project / "00_PROJECT.json", {"title": "独立档案项目", "main_character": "林岚"})
    (root / "authorized-samples").mkdir(parents=True)
    (root / "authorized-samples" / "source.txt").write_text(
        "冷雨持续敲在窗玻璃上，林岚把已经湿透的记录纸压在掌心，决定先去找失主。\n",
        encoding="utf-8",
    )
    return project, chapter


def write_range_receipt(root: Path, project: Path) -> None:
    layout = load_source_contamination_layout(project)
    baseline_path = project / "工程元数据" / "SOURCE_CONTAMINATION_BASELINE.json"
    chapter = sorted((project / str(layout["formal_dir"])).glob("*.md"))[0]
    rows = [{"chapter": "CH001", "blob_sha": git_blob_sha(chapter, root)}]
    review_path = project / "audits" / "SOURCE_CONTAMINATION_CH001_CH001.json"
    payload = {
        "schema_version": "1.0",
        "gate": "SOURCE_CONTAMINATION_RANGE_REVIEW_V1",
        "project": project.name,
        "baseline_ref": "工程元数据/SOURCE_CONTAMINATION_BASELINE.json",
        "baseline_blob_sha": git_blob_sha(baseline_path, root),
        "from_chapter": 1,
        "to_chapter": 1,
        "chapter_blob_set": rows,
        "source_reviews": [review("SOURCE_COMPOUND_CHILD", range_review=True)],
        "result": "PASS",
        "evidence_complete": True,
    }
    write_json(review_path, payload)
    write_json(project / "工程元数据" / "SOURCE_CONTAMINATION_AUDIT_REGISTRY.json", {
        "schema_version": "1.0",
        "gate": "SOURCE_CONTAMINATION_AUDIT_REGISTRY_V1",
        "baseline_ref": "工程元数据/SOURCE_CONTAMINATION_BASELINE.json",
        "baseline_blob_sha": git_blob_sha(baseline_path, root),
        "range_reviews": [{
            "from_chapter": 1,
            "to_chapter": 1,
            "review_ref": "audits/SOURCE_CONTAMINATION_CH001_CH001.json",
            "chapter_blob_set": rows,
            "result": "PASS",
        }],
    })


def save_baseline(project: Path, surface: dict) -> None:
    write_json(project / "工程元数据" / "SOURCE_CONTAMINATION_BASELINE.json", baseline(surface))


def main() -> None:
    cases: list[dict[str, object]] = []
    with tempfile.TemporaryDirectory(prefix="source-contamination-") as directory:
        root = Path(directory)
        project, chapter = prepare_project(root)
        save_baseline(project, independent_surface())
        write_range_receipt(root, project)

        clean_baseline = baseline_context(project, root)
        clean_range = validate_range(project, root, 1, 1)
        cases.append({"name": "independent_project_passes", "passed": clean_baseline["result"] == "PASS" and clean_range["result"] == "PASS"})

        missing_collision_baseline = baseline(independent_surface())
        del missing_collision_baseline["source_scope"]["collision_discovery"]
        write_json(project / "工程元数据" / "SOURCE_CONTAMINATION_BASELINE.json", missing_collision_baseline)
        missing_collision = baseline_context(project, root)
        cases.append({
            "name": "missing_external_collision_discovery_fails",
            "passed": missing_collision["result"] == "FAIL" and "COLLISION_DISCOVERY_MISSING" in missing_collision["blockers"],
        })

        missing_watchlist_baseline = baseline(independent_surface())
        missing_watchlist_baseline["source_scope"]["collision_discovery"]["watchlist_status"] = "WATCHLIST_ADDED"
        write_json(project / "工程元数据" / "SOURCE_CONTAMINATION_BASELINE.json", missing_watchlist_baseline)
        missing_watchlist = baseline_context(project, root)
        cases.append({
            "name": "declared_external_watchlist_requires_a_record",
            "passed": missing_watchlist["result"] == "FAIL" and "COLLISION_DISCOVERY_WATCHLIST_RECORD_MISSING" in missing_watchlist["blockers"],
        })

        watchlist_baseline = baseline(independent_surface())
        external = deepcopy(source_record())
        external["source_id"] = "EXTERNAL_COLLISION_WATCHLIST_FIXTURE"
        external["record_role"] = "EXTERNAL_COLLISION_WATCHLIST"
        external["title"] = "外部撞题对照书"
        external["author"] = "外部作者"
        external["source_public_ref"] = "fixture://external-collision-watchlist"
        watchlist_baseline["source_records"].append(external)
        watchlist_baseline["source_reviews"].append(review("EXTERNAL_COLLISION_WATCHLIST_FIXTURE", range_review=False))
        watchlist_baseline["source_scope"]["collision_discovery"]["watchlist_status"] = "WATCHLIST_ADDED"
        write_json(project / "工程元数据" / "SOURCE_CONTAMINATION_BASELINE.json", watchlist_baseline)
        valid_watchlist = baseline_context(project, root)
        cases.append({"name": "external_watchlist_is_compared_and_can_pass", "passed": valid_watchlist["result"] == "PASS"})
        save_baseline(project, independent_surface())
        write_range_receipt(root, project)

        legacy = root / "novels" / "legacy-fixture"
        legacy_formal = legacy / "formal"
        legacy_formal.mkdir(parents=True)
        (legacy_formal / "CH001_雨夜登记.md").write_text(
            "# 第一章 雨夜登记\n\n林岚先核对档案页，再走进值班室。\n",
            encoding="utf-8",
        )
        save_baseline(legacy, independent_surface())
        write_range_receipt(root, legacy)
        legacy_baseline = baseline_context(legacy, root)
        legacy_range = validate_range(legacy, root, 1, 1)
        cases.append({
            "name": "legacy_formal_layout_supports_source_audit_only",
            "passed": legacy_baseline["result"] == "PASS" and legacy_range["result"] == "PASS" and legacy_range["layout_mode"] == "LEGACY_READ_ONLY_ADAPTER",
        })

        chapter.write_text(
            "# 第001章 姜红红的雨夜\n\n"
            "林岚仍在核对调换的登记页。\n",
            encoding="utf-8",
        )
        write_range_receipt(root, project)
        name_reuse = validate_range(project, root, 1, 1)
        cases.append({
            "name": "protected_name_in_title_fails",
            "passed": name_reuse["result"] == "FAIL" and "SOURCE_PROTECTED_NAME_FOUND_IN_FORMAL_TEXT" in name_reuse["blocking_reasons"],
        })

        chapter.write_text(
            "# 第001章 雨夜登记\n\n林岚重新核对一张登记页。\n",
            encoding="utf-8",
        )
        copied_surface = deepcopy(independent_surface())
        copied_surface["relationship_anchors"] = deepcopy(source_record()["protected_relationship_anchors"])
        copied_surface["opening_event_anchors"] = deepcopy(source_record()["protected_opening_event_anchors"])
        copied_surface["mechanism_tags"] = ["随身空间"]
        copied_baseline = baseline(copied_surface)
        copied_baseline["source_reviews"][0]["acknowledged_relationship_anchor_ids"] = ["REL_MILITARY_ADOPTION"]
        copied_baseline["source_reviews"][0]["acknowledged_opening_event_anchor_ids"] = [
            "OPEN_CHILD_IDENTITY_REPLACED", "OPEN_COMPOUND_RETURN", "OPEN_KINSHIP_VERIFICATION",
        ]
        copied_baseline["source_reviews"][0]["acknowledged_mechanism_tags"] = ["随身空间"]
        write_json(project / "工程元数据" / "SOURCE_CONTAMINATION_BASELINE.json", copied_baseline)
        event_chain = baseline_context(project, root)
        cases.append({
            "name": "same_relation_and_opening_chain_fails",
            "passed": event_chain["result"] == "FAIL" and any("SOURCE_RELATION_AND_OPENING_CHAIN_REUSE" in item for item in event_chain["blockers"]),
        })

        save_baseline(project, independent_surface())
        chapter.write_text(
            "# 第001章 雨夜登记\n\n"
            "冷雨持续敲在窗玻璃上，林岚把已经湿透的记录纸压在掌心，决定先去找失主。\n",
            encoding="utf-8",
        )
        write_range_receipt(root, project)
        direct_reuse = validate_range(project, root, 1, 1)
        cases.append({
            "name": "authorized_source_long_sentence_reuse_fails",
            "passed": direct_reuse["result"] == "FAIL" and "SOURCE_DIRECT_TEXT_REUSE" in direct_reuse["blocking_reasons"],
        })

        chapter.write_text(
            "# 第001章 雨夜登记\n\n"
            "林岚把调换的登记页夹进档案袋，决定等到天亮再找值班主任核验。\n",
            encoding="utf-8",
        )
        stale = validate_range(project, root, 1, 1)
        cases.append({
            "name": "body_change_invalidates_old_range_receipt",
            "passed": stale["result"] == "FAIL" and "SOURCE_CONTAMINATION_RANGE_REVIEW_STALE_BLOB_SET" in stale["blocking_reasons"],
        })

    failed = [str(case["name"]) for case in cases if not case["passed"]]
    print(json.dumps({"gate": "SOURCE_CONTAMINATION_SELFTEST_V1", "result": "PASS" if not failed else "FAIL", "cases": cases, "failed": failed}, ensure_ascii=False, indent=2))
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
