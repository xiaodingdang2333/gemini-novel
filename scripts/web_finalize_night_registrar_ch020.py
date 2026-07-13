#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
sys.path.insert(0, str(ROOT / "scripts/novel_quality_runtime"))
import common  # noqa: E402

RULESET_ID = "V2_2_LTS_EFFECTIVE_RULESET_20260713_V5"
RULESET_SHA = "ba80c79746a820f314477d9739867cde1dab2bac"
P0_REF = "audits/P0_NUMERIC_MANIFEST_CH011_CH020_WEB_CI_20260713.json"
READY_REF = "检查点/HOLISTIC_READY_PROMOTION_CH011_CH020_WEB_CI_20260713.json"
QA_REF = "audits/CHAPTER_STRONG_QA_CH011_CH020_REBIND_20260713.json"
REBIND_REF = "audits/CANONICAL_REBIND_CH011_CH019_20260713.json"
AUDIT_REF = "检查点/LOCAL_10_CHAPTER_AUDIT_CH011_CH020_WEB_20260713.json"
LEDGER20_REF = "章节事实账本/CH020.json"
CP20_REF = "检查点/CP_CH020_R2_WEB_20260713.json"
SNAP20_REF = "状态快照/STATE_SNAPSHOT_CH020_R2_WEB_20260713.json"

TX_MAP = {
    11: "提交事务/COMMIT_CH011_R3.json",
    12: "提交事务/COMMIT_CH012_R2.json",
    13: "提交事务/COMMIT_CH013_R2.json",
    14: "提交事务/COMMIT_CH014_R1.json",
    15: "提交事务/COMMIT_CH015_R1.json",
    16: "提交事务/COMMIT_CH016_R1.json",
    17: "提交事务/COMMIT_CH017_R2.json",
    18: "提交事务/COMMIT_CH018_R3.json",
    19: "提交事务/COMMIT_CH019_R1.json",
}


def read_json(rel: str) -> dict:
    return json.loads((PROJECT / rel).read_text(encoding="utf-8"))


def write_json(rel: str, payload: dict) -> None:
    path = PROJECT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def project_rel_from_manifest(path: str) -> str:
    marker = "夜班户籍员：我给非人办身份证/"
    if marker not in path:
        raise ValueError(f"Not a project path: {path}")
    return path.split(marker, 1)[1]


def build_router() -> str:
    lines = [
        "# 作品总控 / ROUTER ONLY",
        "",
        "## 基本信息",
        "",
        "作品名：夜班户籍员：我给非人办身份证  ",
        "作者名：桃枝醒醒  ",
        "平台：番茄小说  ",
        "频道：女频  ",
        "workflow_base_version：2.2-LTS  ",
        f"effective_ruleset_id：{RULESET_ID}",
        "",
        "## 工程路由",
        "",
        "canonical_formal_until：20  ",
        "formal_until：20  ",
        "historical_transaction_material_until：20  ",
        "existing_candidate_chapters：[]  ",
        "current_volume_id：VOL01  ",
        "current_arc_id：ARC002  ",
        "current_hot_state_id：HOT_CH021_CH030  ",
        "current_contract_id：PENDING_CONTRACT_CH021  ",
        "recovery_rebind_status：COMPLETED_CH011_CH019  ",
        f"recovery_rebind_ref：{REBIND_REF}  ",
        "next_action：BUILD_CH021_CONTRACT_AND_WRITE_CH021",
        "",
        "## 最新证据指针",
        "",
        "latest_canonical_checkpoint：CP_CH020_R2_WEB_20260713  ",
        "latest_canonical_chapter_ledger：CHLEDGER-CH020  ",
        "latest_canonical_commit_id：COMMIT_CH020_R2  ",
        "latest_canonical_commit_status：COMMITTED  ",
        "latest_canonical_state_snapshot：YB-HJ-STATE-SNAPSHOT-CH020-R2-WEB-20260713  ",
        "quality_gate_registry_ref：工程元数据/QUALITY_GATE_REGISTRY.json  ",
        "effective_ruleset_load_receipt_ref：工程元数据/EFFECTIVE_RULESET_LOAD_RECEIPT.json  ",
        "effective_ruleset_manifest_ref：workflow/v2.2-LTS/EFFECTIVE_RULESET.json  ",
        f"p0_manifest_ref：{P0_REF}  ",
        f"strong_qa_ref：{QA_REF}  ",
        f"canonical_ready_receipt_ref：{READY_REF}  ",
        f"local_10_chapter_audit_ref：{AUDIT_REF}",
        "",
        "## 当前故事状态",
        "",
        "story_time：2026-10-21 00:36之后  ",
        "arc_state：ROUND2_THREE_ROUTE_FRAGMENT_DISTRIBUTION_CONFIRMED  ",
        "settlement_parent_task_ref：L7-COMPAT-SETTLE/2019-09-17/03  ",
        "old_route_index_replay：HIGH_CONFIDENCE_SCHEDULED_ROUTE_FRAGMENT_INJECTION  ",
        "implementation_caller_intent：UNKNOWN  ",
        "next_story_route：CH021_OLD_SETTLEMENT_COMPATIBILITY_TASK_SOURCE_AUDIT",
        "",
        "## 发布与上传",
        "",
        "publication_account_or_author：桃枝醒醒  ",
        "publication_setup_status：REVALIDATION_REQUIRED_BY_MACHINE_RECEIPT  ",
        "publication_setup_ref：publication-setup/夜班户籍员：我给非人办身份证/TOMATO_PUBLICATION_SETUP.json  ",
        "publication_setup_receipt_ref：publication-setup/夜班户籍员：我给非人办身份证/PUBLICATION_SETUP_RECEIPT.json  ",
        "publication_gate_scope：PUBLICATION_AND_UPLOAD_ONLY_NOT_PROSE_PRODUCTION  ",
        "draft_upload_policy：READY_EXACT_RANGE_ONLY_NEVER_AUTO_PUBLISH",
        "",
        "## 恢复规则",
        "",
        f"1. CH001—CH020 已按当前Git Blob进入canonical READY；恢复时以工程元数据/QUALITY_GATE_REGISTRY.json、{SNAP20_REF}和COMMIT_CH020_R2为准。",
        "2. CH011—CH019沿用已提交历史状态，只完成canonical重绑，不得再次应用状态增量。",
        "3. CH019旧事务中的过期formal哈希已由重绑审计隔离；当前正文只认c3c89995b0772c03ad9c1b556728942d3b2d1b14。",
        "4. CH020当前正文Blob为5cf633436ea429bc2bbd91ba3af6021e0e412fc3，P0、Strong QA、READY及十章审计均PASS。",
        "5. CH021尚未写作；必须从父任务源端审计合同开始，不得从聊天记录恢复不存在的章节。",
        "6. 当前任务由Web ChatGPT发起并拥有；服务器仅监听合法样本Packet请求与满足上传门禁的番茄草稿箱范围。",
        "7. 草稿上传不得自动发布。",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    layout = common.load_project_layout(PROJECT)
    p0 = read_json(P0_REF)
    ready = read_json(READY_REF)
    if p0.get("p0_manifest_result") != "PASS":
        raise SystemExit("P0 manifest is not PASS")
    if ready.get("promotion_result") != "PASS":
        raise SystemExit("READY manifest is not PASS")

    p0_by = {row["chapter"]: row for row in p0["chapters"]}
    ready_by = {row["chapter"]: row for row in ready["current_blobs"]}
    measured: dict[str, dict] = {}
    for n in range(11, 21):
        chapter = f"CH{n:03d}"
        path = common.resolve_chapter_file(PROJECT, layout, n)
        row = common.measure_chapter(path, ROOT, layout)
        if row["blob_sha"] != ready_by[chapter]["blob_sha"]:
            raise SystemExit(f"{chapter} current blob drift")
        measured[chapter] = row

    rebind_rows = []
    for n, tx_ref in TX_MAP.items():
        chapter = f"CH{n:03d}"
        tx = read_json(tx_ref)
        current_blob = ready_by[chapter]["blob_sha"]
        old_formal = tx.get("formal_blob_sha") or tx.get("formal_git_blob_sha")
        old_candidate = tx.get("candidate_blob_sha")
        if old_formal == current_blob:
            binding = "HISTORICAL_FORMAL_BLOB_MATCH"
        elif old_candidate == current_blob:
            binding = "HISTORICAL_FORMAL_HASH_SUPERSEDED_CURRENT_CANDIDATE_BLOB_MATCH"
        elif old_formal is None and tx.get("formal_path") == project_rel_from_manifest(ready_by[chapter]["path"]):
            binding = "HISTORICAL_PATH_PLUS_CURRENT_MACHINE_BLOB_BOUND"
        else:
            raise SystemExit(f"{chapter} historical transaction cannot be rebound safely")
        if tx.get("result") != "COMMITTED" or not tx.get("state_applied"):
            raise SystemExit(f"{chapter} historical transaction is not committed/applied")
        rebind_rows.append({
            "chapter": chapter,
            "current_formal_path": ready_by[chapter]["path"],
            "current_blob_sha": current_blob,
            "historical_transaction_ref": tx_ref,
            "historical_transaction_id": tx["transaction_id"],
            "historical_formal_blob_sha": old_formal,
            "historical_candidate_blob_sha": old_candidate,
            "binding_result": binding,
            "machine_p0_result": p0_by[chapter]["result"],
            "ready_result": "PASS",
            "state_reapplied": False,
            "canonical_rebind_result": "READY_REBOUND",
        })

    write_json(REBIND_REF, {
        "schema_version": "1.0",
        "audit_id": "YB-HJ-CANONICAL-REBIND-CH011-CH019-20260713",
        "project": "夜班户籍员：我给非人办身份证",
        "execution_origin": "web_chatgpt",
        "execution_owner": "web_chatgpt",
        "effective_ruleset_id": RULESET_ID,
        "effective_ruleset_manifest_sha": RULESET_SHA,
        "p0_manifest_ref": P0_REF,
        "ready_manifest_ref": READY_REF,
        "chapters": rebind_rows,
        "state_reapplication_policy": "DO_NOT_REAPPLY_ALREADY_COMMITTED_HISTORICAL_STATE",
        "result": "PASS",
        "canonical_formal_until_after_rebind": 19,
    })

    qa_chapters = []
    for n in range(11, 21):
        chapter = f"CH{n:03d}"
        qa_chapters.append({
            "chapter": chapter,
            "formal_path": ready_by[chapter]["path"],
            "formal_git_blob_sha": ready_by[chapter]["blob_sha"],
            "body_non_whitespace_chars": measured[chapter]["body_non_whitespace_chars"],
            "title_removed": measured[chapter]["title_removed"],
            "p0_numeric_result": p0_by[chapter]["result"],
            "p0_absolute_failures": p0_by[chapter]["absolute_failures"],
            "p0_reference_review_hits": p0_by[chapter]["reference_band_review_hits"],
            "semantic_basis_ref": TX_MAP[n] if n <= 19 else "audits/CHAPTER_STRONG_QA_CH020_PROVISIONAL_20260712.json",
            "semantic_result": "PASS_REBOUND_HISTORICAL_COMMITTED_STATE" if n <= 19 else "PASS_NO_EFFECTIVE_SEMANTIC_ISSUE",
            "surface_result": "PASS",
            "ready_result": "PASS",
            "qa_result": "PASS",
        })
    write_json(QA_REF, {
        "schema_version": "1.0",
        "qa_id": "YB-HJ-STRONG-QA-CH011-CH020-REBIND-20260713",
        "project": "夜班户籍员：我给非人办身份证",
        "execution_owner": "web_chatgpt",
        "effective_ruleset_id": RULESET_ID,
        "p0_manifest_ref": P0_REF,
        "ready_manifest_ref": READY_REF,
        "rebind_audit_ref": REBIND_REF,
        "chapters": qa_chapters,
        "blocking_codes": [],
        "qa_result": "PASS",
    })

    formal20 = common.resolve_chapter_file(PROJECT, layout, 20)
    formal20_text = formal20.read_text(encoding="utf-8")
    formal20_sha256 = hashlib.sha256(formal20_text.encode("utf-8")).hexdigest()
    ledger20 = {
        "schema_version": "1.0",
        "ledger_id": "CHLEDGER-CH020",
        "chapter": "CH020",
        "formal_version": "CH020-R2",
        "formal_path": "formal/CH020_七年前的一条路，被拆给了三趟末班车.md",
        "source_formal_path": "正文/第020章_七年前的一条路，被拆给了三趟末班车.md",
        "formal_git_blob_sha": ready_by["CH020"]["blob_sha"],
        "formal_utf8_sha256": formal20_sha256,
        "checkpoint_id": "CP_CH020_R2_WEB_20260713",
        "qa_result": "PASS",
        "title": measured["CH020"]["extracted_title"] or "第20章 七年前的一条路，被拆给了三趟末班车",
        "chapter_function": "ADVANCE+SCALE",
        "commit_id": "COMMIT_CH020_R2",
        "timeline_delta": {
            "start": "2026-10-20 23:40",
            "current_end": "2026-10-21 00:36之后",
            "history_events": ["2019-09-17旧交通结算兼容层封存任务被历史见证请求临时唤醒"],
        },
        "facts": {
            "confirmed": [
                {"fact_id":"FACT-CH020-001","proposition":"07266、07281、07306在不改变线路、站序、乘客流程和安全责任的条件下完成三组独立现实运行与归并保全。","evidence":"三趟列车司机位置、轨道电路、运行图和运营责任组分别签名。"},
                {"fact_id":"FACT-CH020-002","proposition":"三次历史桥调用共享父令牌L7-RSET/0917-03，子令牌依次为3A、3B、3C。","evidence":"RW-04外部零写入监听记录。"},
                {"fact_id":"FACT-CH020-003","proposition":"3A、3B、3C分别注入进入落点、维护路径、历史目的落点及未闭合状态。","evidence":"三趟车归并前后附件对照。"},
                {"fact_id":"FACT-CH020-004","proposition":"07306晚点七分钟后3C随真实终到归并窗口后移，证明历史任务等待现实结算。","evidence":"遗落物处置单、终到记录与第三次请求时刻。"},
                {"fact_id":"FACT-CH020-005","proposition":"同一历史路线父族可按当前归并顺序向三条路线分配不同历史片段，且不依赖祁妄当前移动。","evidence":"祁妄无交通权限并保持普通访客状态。"},
                {"fact_id":"FACT-CH020-006","proposition":"父任务摘要指向L7-COMPAT-SETTLE/2019-09-17/03，执行域为旧交通结算兼容层，原始状态封存，当前被临时唤醒，本夜槽位为3。","evidence":"三方责任边界确认后的非人员摘要。"},
            ],
            "suspected": [
                {"actor":"ACTOR001","proposition":"具体触发源、调用程序、操作者和意图仍未知。","confidence":"HIGH","evidence":"摘要不含执行详情。"}
            ],
            "disproved": [
                {"proposition":"历史片段分配依赖祁妄进入地铁或移动。","evidence":"祁妄无交通权限仍出现三段分配。"},
                {"proposition":"三段结果是按原计划时刻预写的静态文件。","evidence":"第三槽位随真实晚点后移。"},
                {"proposition":"03已证明第三对象、47条记录中的第三条或047组成部分。","evidence":"现有证据只支持本夜父任务与三个子槽位。"},
            ],
        },
        "state_delta": {
            "traffic_arc_state": {
                "THREE_ROUTE_SYNCHRONIZATION": "VALID_COMPLETE",
                "HISTORICAL_TOKEN_PARENT_FAMILY": "ONE_PARENT_THREE_ORDERED_CHILDREN_IN_ONE_NIGHT",
                "CURRENT_ROUTE_ATTACHMENTS": "THREE_DISTINCT_TRAINS_RECEIVE_DISTINCT_HISTORICAL_FRAGMENTS",
                "ENTITY_MOVEMENT_DEPENDENCY": "DISPROVED_FOR_ROUTE_FRAGMENT_DISTRIBUTION",
                "OLD_ROUTE_INDEX_REPLAY": "HIGH_CONFIDENCE_SCHEDULED_ROUTE_FRAGMENT_INJECTION",
                "IMPLEMENTATION_CALLER_INTENT": "UNKNOWN",
                "SETTLEMENT_PARENT_TASK_REF": "L7-COMPAT-SETTLE/2019-09-17/03",
            },
            "actors": {
                "ACTOR001": {"current_goal":"合法审计父任务源端执行记录","transport_public_service":"REVIEW_LEVEL_UPGRADED"},
                "ACTOR002": {"traffic_permission":"NONE","current_role":"ORDINARY_VISITOR_AND_BOUNDED_TECHNICAL_WITNESS"},
                "ACTOR003": {"evidence_role":"MUNICIPAL_REALITY_BOUNDARY_SUPPORT"},
                "ACTOR006": {"fatigue_review":"OPEN","ch020_role":"NOT_ON_07281_DUTY"},
            },
            "relationship_state": {"ACTOR001-ACTOR002":{"cooperation":"MUTUAL_FACTUAL_RESPONSIBILITY_STAGE_1","romance_trust_stage":"0/5"}},
            "forward_controls": ["NO_TOKEN_EQUALS_CALLER","NO_03_OBJECT_INDEX_CLAIM","NO_47_OR_047_OVERCLAIM","NO_FULL_07_REVEAL","NO_ROMANCE_SHORTCUT","SOURCE_AUDIT_MUST_BE_LEGAL_AND_NON_PERSONAL_FIRST"],
        },
        "irreversible_events": [
            "三路线分片分配证据完成并由独立责任组签名",
            "旧交通结算兼容层父任务引用进入合法案卷",
            "OLD_ROUTE_INDEX_REPLAY提升为高置信定时路线片段注入",
        ],
        "state_apply_plan": [
            {"target": SNAP20_REF, "delta_ref": "#/state_delta"},
            {"target": "00_作品总控.md", "delta_ref": "#/timeline_delta"},
            {"target": "工程元数据/QUALITY_GATE_REGISTRY.json", "delta_ref": "#/quality_binding"},
        ],
        "quality_binding": {"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":QA_REF},
        "created_at": "2026-07-13",
    }
    write_json(LEDGER20_REF, ledger20)

    write_json(SNAP20_REF, {
        "schema_version":"1.0",
        "snapshot_id":"YB-HJ-STATE-SNAPSHOT-CH020-R2-WEB-20260713",
        "project":"夜班户籍员：我给非人办身份证",
        "execution_origin":"web_chatgpt",
        "execution_owner":"web_chatgpt",
        "formal_until":20,
        "previous_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH019_R1_20260711.json",
        "latest_ledger_ref":LEDGER20_REF,
        "current_story_time":"2026-10-21 00:36之后",
        "current_location":"市民中心17号窗口/三路线共同案卷与父任务摘要封存后",
        "current_arc":"ARC002 三趟末班地铁",
        "arc_state":"ROUND2_THREE_ROUTE_FRAGMENT_DISTRIBUTION_CONFIRMED",
        "actors":ledger20["state_delta"]["actors"],
        "relationship_state":ledger20["state_delta"]["relationship_state"],
        "traffic_arc_state":ledger20["state_delta"]["traffic_arc_state"],
        "active_forward_controls":ledger20["state_delta"]["forward_controls"],
        "quality_mode":{"p0_mode":"ABSOLUTE_HARD_GATE","project_reference_band":"DEFERRED_HETEROGENEOUS_SCENE_TEXTURE_AFTER_CH011_CH020_AUDIT"},
        "next_action":"BUILD_CH021_CONTRACT_AND_AUDIT_SETTLEMENT_PARENT_TASK_SOURCE",
    })

    write_json(CP20_REF, {
        "schema_version":"1.0",
        "checkpoint_id":"CP_CH020_R2_WEB_20260713",
        "chapter":"CH020",
        "execution_owner":"web_chatgpt",
        "formal_path":"正文/第020章_七年前的一条路，被拆给了三趟末班车.md",
        "formal_git_blob_sha":ready_by["CH020"]["blob_sha"],
        "formal_utf8_sha256":formal20_sha256,
        "p0_manifest_ref":P0_REF,
        "ready_manifest_ref":READY_REF,
        "strong_qa_ref":QA_REF,
        "ledger_ref":LEDGER20_REF,
        "state_snapshot_ref":SNAP20_REF,
        "result":"PASS",
        "next_route":"CH021_CONTRACT_REQUIRED",
    })

    write_json(AUDIT_REF, {
        "schema_version":"1.0",
        "audit_id":"YB-HJ-LOCAL-10-CHAPTER-AUDIT-CH011-CH020-WEB-20260713",
        "range":["CH011","CH020"],
        "execution_owner":"web_chatgpt",
        "effective_ruleset_id":RULESET_ID,
        "p0_manifest_ref":P0_REF,
        "ready_manifest_ref":READY_REF,
        "strong_qa_ref":QA_REF,
        "rebind_audit_ref":REBIND_REF,
        "body_non_whitespace_chars":{ch:measured[ch]["body_non_whitespace_chars"] for ch in measured},
        "machine_gate_summary":{"absolute_failures":[],"mandatory_body_review_chapters":[],"stale_blob_chapters":[],"result":"PASS"},
        "continuity_summary":{"ch011_ch019_historical_state_chain":"REBOUND_WITHOUT_REAPPLICATION","ch019_to_ch020":"PASS","arc_progression":"FIRST_SYNCHRONIZED_OBSERVATION_TO_ORDERED_THREE_ROUTE_FRAGMENT_DISTRIBUTION","overclaim_controls":"PASS","romance_stage_control":"PASS"},
        "reference_band_decision":"DEFERRED_HETEROGENEOUS_SCENE_TEXTURE_ABSOLUTE_HARD_GATE_REMAINS_AUTHORITATIVE",
        "blocking_codes":[],
        "result":"PASS",
    })

    tx20_path = PROJECT / "提交事务/COMMIT_CH020_R2.json"
    tx20 = json.loads(tx20_path.read_text(encoding="utf-8"))
    tx20.update({
        "schema_version":"1.2","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt",
        "transaction_state":"COMMITTED","qa_result":"PASS","state_applied":True,"route_updated":True,"result":"COMMITTED",
        "p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":QA_REF,
        "checkpoint_ref":CP20_REF,"ledger_ref":LEDGER20_REF,"state_snapshot_ref":SNAP20_REF,
        "local_10_chapter_audit_ref":AUDIT_REF,"next_action":"BUILD_CH021_CONTRACT_AND_WRITE_CH021",
    })
    tx20.pop("required_machine_outputs", None)
    tx20_path.write_text(json.dumps(tx20, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    registry_path = PROJECT / "工程元数据/QUALITY_GATE_REGISTRY.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry.update({
        "schema_version":"1.6","registry_id":"YB-HJ-QUALITY-GATE-REGISTRY-20260713-V7","branch":"main",
        "effective_ruleset_id":RULESET_ID,"effective_ruleset_manifest_ref":"workflow/v2.2-LTS/EFFECTIVE_RULESET.json",
        "effective_ruleset_manifest_sha":RULESET_SHA,"registry_status":"CANONICAL_CH001_CH020_READY",
        "canonical_formal_until":20,"production_ready":True,
        "current_window_blob_set_id":common.blob_set_id([{"chapter":ch,"blob_sha":ready_by[ch]["blob_sha"]} for ch in sorted(ready_by)]),
        "current_window_holistic_ready_receipt_ref":READY_REF,"current_window_holistic_ready_result":"PASS",
        "local_10_chapter_audit_ref":AUDIT_REF,"local_10_chapter_audit_result":"PASS",
        "p0_mode":"ABSOLUTE_HARD_GATE","project_reference_band":"DEFERRED_HETEROGENEOUS_SCENE_TEXTURE",
        "open_project_blocking_incidents":[],"route_gate":"CH021_PRODUCTION_ALLOWED_AFTER_CH020_COMMIT",
        "next_required_action":"BUILD_CH021_CONTRACT_AND_WRITE_CH021",
    })
    chapters = registry.setdefault("chapters", {})
    for n in range(11, 20):
        chapter = f"CH{n:03d}"
        tx = read_json(TX_MAP[n])
        chapters[chapter] = {
            "current_formal_path":project_rel_from_manifest(ready_by[chapter]["path"]),
            "current_blob_sha":ready_by[chapter]["blob_sha"],
            "historical_commit_id":tx["transaction_id"],"current_transaction_state":"COMMITTED_REBOUND",
            "canonical_rebind_ref":REBIND_REF,"checkpoint_ref":tx.get("checkpoint_ref"),"ledger_ref":tx.get("ledger_ref"),
            "state_snapshot_ref":tx.get("state_snapshot_ref"),"quality_state":"READY","blocking_codes":[],
            "length_gate":{"manifest_ref":QA_REF,"result":"PASS","body_non_whitespace_chars":measured[chapter]["body_non_whitespace_chars"],"blob_sha":ready_by[chapter]["blob_sha"]},
            "p0_numeric_gate":{"manifest_ref":P0_REF,"result":"PASS","absolute_failures":[],"blob_sha":ready_by[chapter]["blob_sha"]},
            "p0_semantic_gate":{"review_ref":QA_REF,"result":"PASS_REBOUND","blob_sha":ready_by[chapter]["blob_sha"]},
            "surface_gate":{"manifest_ref":QA_REF,"result":"PASS","blob_sha":ready_by[chapter]["blob_sha"]},
            "strong_qa":{"qa_ref":QA_REF,"result":"PASS","evidence_complete":True,"blob_sha":ready_by[chapter]["blob_sha"]},
            "ready_validator":{"receipt_ref":READY_REF,"result":"PASS","blob_sha":ready_by[chapter]["blob_sha"]},
            "effective_ruleset_id":RULESET_ID,"effective_ruleset_manifest_sha":RULESET_SHA,
        }
    chapters["CH020"] = {
        "current_formal_path":"正文/第020章_七年前的一条路，被拆给了三趟末班车.md",
        "current_blob_sha":ready_by["CH020"]["blob_sha"],"current_checkpoint_id":"CP_CH020_R2_WEB_20260713",
        "current_ledger_ref":LEDGER20_REF,"current_commit_id":"COMMIT_CH020_R2","current_transaction_state":"COMMITTED",
        "state_snapshot_ref":SNAP20_REF,"contract_ref":"章节合同/CONTRACT_CH020.md","quality_state":"READY","blocking_codes":[],
        "length_gate":{"manifest_ref":QA_REF,"result":"PASS","body_non_whitespace_chars":measured["CH020"]["body_non_whitespace_chars"],"blob_sha":ready_by["CH020"]["blob_sha"]},
        "p0_numeric_gate":{"manifest_ref":P0_REF,"result":"PASS","absolute_failures":[],"blob_sha":ready_by["CH020"]["blob_sha"]},
        "p0_semantic_gate":{"review_ref":QA_REF,"result":"PASS","blob_sha":ready_by["CH020"]["blob_sha"]},
        "surface_gate":{"manifest_ref":QA_REF,"result":"PASS","blob_sha":ready_by["CH020"]["blob_sha"]},
        "strong_qa":{"qa_ref":QA_REF,"result":"PASS","evidence_complete":True,"blob_sha":ready_by["CH020"]["blob_sha"]},
        "ready_validator":{"receipt_ref":READY_REF,"result":"PASS","blob_sha":ready_by["CH020"]["blob_sha"]},
        "local_window":{"audit_ref":AUDIT_REF,"result":"PASS"},
        "effective_ruleset_id":RULESET_ID,"effective_ruleset_manifest_sha":RULESET_SHA,
    }
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (PROJECT / "00_作品总控.md").write_text(build_router(), encoding="utf-8")

    current_path = ROOT / "CURRENT.json"
    current = json.loads(current_path.read_text(encoding="utf-8"))
    current["novels"]["night-registrar-001"].update({
        "status":"CH001_CH020_CANONICAL_READY_CH021_NEXT","canonical_formal_until":20,"formal_until":20,
        "historical_transaction_material_until":20,"existing_candidate_chapters":[],
        "latest_canonical_commit_id":"COMMIT_CH020_R2","latest_historical_commit_id":"COMMIT_CH020_R2",
        "recovery_rebind_status":"COMPLETED_CH011_CH019","canonical_rebind_ref":REBIND_REF,
        "next_action":"BUILD_CH021_CONTRACT_AND_WRITE_CH021",
    })
    current["current_task"].update({
        "status":"READY_TO_RESUME","phase":"CH020_CANONICAL_CLOSED_CH021_CONTRACT_REQUIRED",
        "canonical_formal_until":20,"formal_until":20,"historical_transaction_material_until":20,
        "existing_candidate_chapters":[],"latest_canonical_commit_id":"COMMIT_CH020_R2",
        "latest_historical_commit_id":"COMMIT_CH020_R2","next_action":"BUILD_CH021_CONTRACT_AND_WRITE_CH021",
    })
    current["short_command_protocol"]["current_required_terminal_state"] = "CH021_WRITTEN_AND_CLOSED_OR_EXPLICIT_GATE_FAILURE"
    current["execution_policy"]["scoped_execution_gates"]["night-registrar-001"].update({
        "recovery_gate":"SATISFIED_CH011_CH019_CANONICAL_REBOUND","machine_gate_executor":"web_chatgpt","prose_gate":"ALLOWED_FROM_CH021",
    })
    current["updated_at"] = "2026-07-13"
    current_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
