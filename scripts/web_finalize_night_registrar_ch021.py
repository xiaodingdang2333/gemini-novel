#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
sys.path.insert(0, str(ROOT / "scripts/novel_quality_runtime"))
import common  # noqa: E402

RULESET_ID = "V2_2_LTS_EFFECTIVE_RULESET_20260713_V5"
RULESET_SHA = "ba80c79746a820f314477d9739867cde1dab2bac"
FORMAL_BLOB = "817153069fc827c8cdcbeaaea5e33edbf8f2078b"
P0_REF = "audits/P0_NUMERIC_MANIFEST_CH021_R2_WEB_CI_20260713.json"
READY_REF = "检查点/HOLISTIC_READY_PROMOTION_CH021_R2_WEB_CI_20260713.json"
PROVISIONAL_QA_REF = "audits/CHAPTER_STRONG_QA_CH021_PROVISIONAL_20260713.json"
FINAL_QA_REF = "audits/CHAPTER_STRONG_QA_CH021_R1_20260713.json"
LEDGER_REF = "章节事实账本/CH021.json"
CHECKPOINT_REF = "检查点/CP_CH021_R1_WEB_20260713.json"
SNAPSHOT_REF = "状态快照/STATE_SNAPSHOT_CH021_R1_WEB_20260713.json"
TRANSACTION_REF = "提交事务/COMMIT_CH021_R1.json"


def read_json(rel: str) -> dict:
    return json.loads((PROJECT / rel).read_text(encoding="utf-8"))


def write_json(rel: str, payload: dict) -> None:
    path = PROJECT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_once(path: Path, marker: str, block: str) -> None:
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    if marker in current:
        return
    if current and not current.endswith("\n"):
        current += "\n"
    path.write_text(current + "\n" + block.strip() + "\n", encoding="utf-8")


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
        "canonical_formal_until：21  ",
        "formal_until：21  ",
        "historical_transaction_material_until：21  ",
        "existing_candidate_chapters：[]  ",
        "current_volume_id：VOL01  ",
        "current_arc_id：ARC002  ",
        "current_hot_state_id：HOT_CH011_CH022  ",
        "current_contract_id：PENDING_CONTRACT_CH022  ",
        "recovery_rebind_status：COMPLETED_CH011_CH019  ",
        "recovery_rebind_ref：audits/CANONICAL_REBIND_CH011_CH019_20260713.json  ",
        "next_action：BUILD_CH022_CONTRACT_AND_WRITE_CH022",
        "",
        "## 最新证据指针",
        "",
        "latest_canonical_checkpoint：CP_CH021_R1_WEB_20260713  ",
        "latest_canonical_chapter_ledger：CHLEDGER-CH021  ",
        "latest_canonical_commit_id：COMMIT_CH021_R1  ",
        "latest_canonical_commit_status：COMMITTED  ",
        "latest_canonical_state_snapshot：YB-HJ-STATE-SNAPSHOT-CH021-R1-WEB-20260713  ",
        "quality_gate_registry_ref：工程元数据/QUALITY_GATE_REGISTRY.json  ",
        "effective_ruleset_load_receipt_ref：工程元数据/EFFECTIVE_RULESET_LOAD_RECEIPT.json  ",
        "effective_ruleset_manifest_ref：workflow/v2.2-LTS/EFFECTIVE_RULESET.json  ",
        f"p0_manifest_ref：{P0_REF}  ",
        f"strong_qa_ref：{FINAL_QA_REF}  ",
        f"canonical_ready_receipt_ref：{READY_REF}  ",
        "local_10_chapter_audit_ref：检查点/LOCAL_10_CHAPTER_AUDIT_CH011_CH020_WEB_20260713.json",
        "",
        "## 当前故事状态",
        "",
        "story_time：2026-10-21 01:34之后  ",
        "arc_state：CH021_REMOTE_REPLAY_AND_07_SOURCE_ASSOCIATION_CONFIRMED  ",
        "old_route_index_replay：CONFIRMED_REMOTE_COMPATIBILITY_REPLAY  ",
        "actor002_07_link：HIGH_ASSOCIATION_WITH_OLD_ROUTE_WITNESS_SOURCE  ",
        "current_wake_request：HIST-WITNESS-RETRY/UNRESOLVED  ",
        "current_personal_credential：NONE  ",
        "historical_source_closure：MISSING  ",
        "temporary_abnormal_intake：PREAPPLICATION_SAVED_PENDING_BOUNDARY_REVIEW  ",
        "next_story_route：CH022_TEMP_ABNORMAL_INTAKE_BOUNDARY_REVIEW_AND_ARC_CLOSE",
        "",
        "## 发布与上传",
        "",
        "publication_account_or_author：桃枝醒醒  ",
        "publication_setup_status：REVALIDATION_REQUIRED_BY_MACHINE_RECEIPT  ",
        "publication_gate_scope：PUBLICATION_AND_UPLOAD_ONLY_NOT_PROSE_PRODUCTION  ",
        "draft_upload_policy：READY_EXACT_RANGE_ONLY_NEVER_AUTO_PUBLISH",
        "",
        "## 恢复规则",
        "",
        "1. CH001—CH021已按当前Git Blob进入canonical READY。",
        "2. CH021正式Blob为817153069fc827c8cdcbeaaea5e33edbf8f2078b；初版505aef38已因参考带对话占比复审被替代。",
        "3. CH021确认旧路线索引由市级交通结算兼容程序远程重放；07是旧来源签名，不等于本夜唤醒者或当前执行账户。",
        "4. 当前幕后操作者和意图仍未知，不得从自动重试队列推定真人责任。",
        "5. 临时异常受理资格只有预申请编号TAI-LJ-2026-1021，尚未获批。",
        "6. CH022必须审核最小事实集接收边界并闭合ARC002，不得自动继承四十七条历史记录。",
        "7. 当前任务由Web ChatGPT拥有；服务器只监听合法样本Packet与满足门禁的草稿箱上传。",
        "8. 草稿上传不得自动发布。",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    layout = common.load_project_layout(PROJECT)
    formal_path = common.resolve_chapter_file(PROJECT, layout, 21)
    measured = common.measure_chapter(formal_path, ROOT, layout)
    if measured["blob_sha"] != FORMAL_BLOB:
        raise SystemExit(f"CH021 blob drift: {measured['blob_sha']}")

    p0 = read_json(P0_REF)
    ready = read_json(READY_REF)
    provisional = read_json(PROVISIONAL_QA_REF)
    if p0.get("p0_manifest_result") != "PASS":
        raise SystemExit("CH021 P0 is not PASS")
    if ready.get("promotion_result") != "PASS":
        raise SystemExit("CH021 READY is not PASS")
    target = p0.get("chapters", [{}])[0]
    ready_blob = ready.get("current_blobs", [{}])[0].get("blob_sha")
    if target.get("blob_sha") != FORMAL_BLOB or ready_blob != FORMAL_BLOB:
        raise SystemExit("CH021 evidence is not bound to the expected blob")
    semantic_checks = provisional.get("semantic_checks", {})
    if not semantic_checks or any(value != "PASS" for value in semantic_checks.values()):
        raise SystemExit("CH021 semantic QA is incomplete")

    final_qa = {
        "schema_version": "1.0",
        "qa_id": "YB-HJ-CH021-STRONG-QA-R1-20260713",
        "chapter": "CH021",
        "formal_path": "正文/第021章_签名是他的，唤醒它的人不是.md",
        "formal_git_blob_sha": FORMAL_BLOB,
        "contract_ref": "章节合同/CONTRACT_CH021.md",
        "candidate_ref": "草稿/CH021-R1.md",
        "provisional_qa_ref": PROVISIONAL_QA_REF,
        "superseded_blob_sha": "505aef38ed21a7f94936b1c9d9d10bcbb464eace",
        "revision_record": {
            "first_result": "MANDATORY_BODY_REVIEW",
            "first_hit": "REFERENCE_DRIFT:dialogue_character_ratio",
            "repair": "Added two evidence-ordering narrative carriers without changing story facts.",
            "recalculation": "PASS",
        },
        "semantic_checks": semantic_checks,
        "p0_manifest_ref": P0_REF,
        "p0_result": "PASS",
        "p0_metrics": {
            "total_body_chars": target["total_body_chars"],
            "total_paragraphs": target["total_paragraphs"],
            "dialogue_character_ratio": target["dialogue_character_ratio"],
            "dialogue_only_paragraph_ratio": target["dialogue_only_paragraph_ratio"],
            "max_dialogue_only_run": target["max_dialogue_only_run"],
            "max_short_paragraph_le40_run": target["max_short_paragraph_le40_run"],
            "max_sawtooth_run": target["max_sawtooth_run"],
            "absolute_failures": target["absolute_failures"],
            "reference_band_review_hits": target["reference_band_review_hits"],
        },
        "ready_manifest_ref": READY_REF,
        "ready_result": "PASS",
        "surface_result": "PASS",
        "blocking_codes": [],
        "qa_result": "PASS",
    }
    write_json(FINAL_QA_REF, final_qa)

    formal_text = formal_path.read_text(encoding="utf-8")
    utf8_sha256 = hashlib.sha256(formal_text.encode("utf-8")).hexdigest()
    ledger = {
        "schema_version": "1.0",
        "ledger_id": "CHLEDGER-CH021",
        "chapter": "CH021",
        "formal_version": "CH021-R1",
        "formal_path": "formal/CH021_签名是他的，唤醒它的人不是.md",
        "source_formal_path": "正文/第021章_签名是他的，唤醒它的人不是.md",
        "formal_git_blob_sha": FORMAL_BLOB,
        "formal_utf8_sha256": utf8_sha256,
        "checkpoint_id": "CP_CH021_R1_WEB_20260713",
        "qa_result": "PASS",
        "title": "第21章 签名是他的，唤醒它的人不是",
        "chapter_function": "PAYOFF+CLIMAX",
        "commit_id": "COMMIT_CH021_R1",
        "timeline_delta": {
            "start": "2026-10-21 00:48",
            "current_end": "2026-10-21 01:34之后",
            "events": [
                "源端审计将任务来源、唤醒请求和执行账户分开固定",
                "确认2019旧路线索引由市级交通结算兼容程序远程重放",
                "保存临时异常受理资格预申请TAI-LJ-2026-1021",
            ],
        },
        "facts": {
            "confirmed": [
                {"fact_id":"FACT-CH021-001","proposition":"父任务来源包为L7-ROUTE-WITNESS/2019-09-17，来源签名AUD-LJ-07，作用域M04—M11未闭合维护路线。","evidence":"蓝色源端页面与校验值。"},
                {"fact_id":"FACT-CH021-002","proposition":"AUD-LJ-07是祁妄的旧来源签名，并随最后有效见证迁入城市结算兼容层。","evidence":"祁妄限定确认及CH015既有来源签名事实。"},
                {"fact_id":"FACT-CH021-003","proposition":"本夜唤醒请求由HIST-WITNESS-RETRY/UNRESOLVED队列生成，当前个人凭据与人工工单均为空。","evidence":"灰色唤醒请求页面。"},
                {"fact_id":"FACT-CH021-004","proposition":"三次请求在到达M04旧桥前已带分配槽位，M04只返回片段，不决定分配。","evidence":"RW-04零写入监听与请求链。"},
                {"fact_id":"FACT-CH021-005","proposition":"2019旧路线索引正在被市级交通结算兼容程序远程重放。","evidence":"请求生成位置、执行账户和三槽位链闭合。"},
                {"fact_id":"FACT-CH021-006","proposition":"执行账户compat-settle/route-witness-readonly是只读服务账户，不能修改闸机、控制列车或代替人员签字。","evidence":"白色执行账户权限页。"},
                {"fact_id":"FACT-CH021-007","proposition":"M04—M11路线退役已确认，但旧来源责任闭合回执缺失，默认动作是保持可重试。","evidence":"责任闭合回执索引。"},
                {"fact_id":"FACT-CH021-008","proposition":"临时异常受理资格预申请TAI-LJ-2026-1021只保存本案最小事实集，状态为待责任边界审核。","evidence":"预申请页面。"},
            ],
            "suspected": [
                {"actor":"ACTOR001","proposition":"兼容层错误保留规则可能被自然触发、被其他请求借用或被人利用；当前证据不能区分。","confidence":"MEDIUM","evidence":"源端记录不含当前人工操作者或意图。"},
                {"actor":"ACTOR002","proposition":"祁妄与旧路线见证来源高度关联，但其完整职级和历史冻结责任仍未知。","confidence":"HIGH","evidence":"07签名与作用域成立，超出范围资料未开放。"},
            ],
            "disproved": [
                {"proposition":"07来源签名等同本夜唤醒者。","evidence":"唤醒由无个人凭据的未闭合重试队列生成。"},
                {"proposition":"M04本地设备主动选择三趟车和片段。","evidence":"分配槽位在请求到达旧桥前已经生成。"},
                {"proposition":"林照夜已取得临时异常受理资格。","evidence":"当前仅保存预申请，状态待审核。"},
            ],
        },
        "state_delta": {
            "traffic_arc_state": {
                "OLD_ROUTE_INDEX_REPLAY": "CONFIRMED_REMOTE_COMPATIBILITY_REPLAY",
                "ACTOR002_07_LINK": "HIGH_ASSOCIATION_WITH_OLD_ROUTE_WITNESS_SOURCE",
                "CURRENT_WAKE_REQUEST": "HIST-WITNESS-RETRY/UNRESOLVED",
                "CURRENT_PERSONAL_CREDENTIAL": "NONE",
                "CURRENT_EXECUTION_ACCOUNT": "COMPAT_SETTLE_ROUTE_WITNESS_READONLY",
                "CURRENT_OPERATOR_INTENT": "UNKNOWN",
                "HISTORICAL_ROUTE_RETIREMENT": "CONFIRMED",
                "OLD_SOURCE_RESPONSIBILITY_CLOSURE": "MISSING_RETRY_ENABLED",
            },
            "actors": {
                "ACTOR001": {"current_goal":"审核最小事实集临时异常受理边界","temporary_abnormal_intake":"PREAPPLICATION_SAVED_PENDING_BOUNDARY_REVIEW","preapplication_id":"TAI-LJ-2026-1021"},
                "ACTOR002": {"traffic_permission":"NONE","old_source_link":"AUD-LJ-07_HIGH_ASSOCIATION","current_wake_operator":"NOT_PROVEN"},
                "ACTOR003": {"evidence_role":"MUNICIPAL_REALITY_BOUNDARY_SUPPORT"},
                "ACTOR006": {"fatigue_review":"OPEN"},
            },
            "relationship_state": {"ACTOR001-ACTOR002":{"cooperation":"MUTUAL_FACTUAL_RESPONSIBILITY_STAGE_1","romance_trust_stage":"0/5"}},
            "forward_controls": [
                "NO_SOURCE_SIGNATURE_EQUALS_CURRENT_OPERATOR",
                "NO_MALICIOUS_INTENT_CLAIM",
                "NO_FULL_07_OR_FREEZE_CLAUSE_REVEAL",
                "NO_47_OR_047_OVERCLAIM",
                "NO_AUTO_INTAKE_QUALIFICATION",
                "MINIMUM_FACT_SET_ONLY",
                "NO_ROMANCE_SHORTCUT",
            ],
        },
        "irreversible_events": [
            "旧路线索引远程兼容重放得到正式证据确认",
            "07与旧路线见证来源形成高关联但与本夜唤醒责任分离",
            "临时异常受理资格预申请TAI-LJ-2026-1021保存",
        ],
        "state_apply_plan": [
            {"target": SNAPSHOT_REF, "delta_ref": "#/state_delta"},
            {"target": "L3_ARC状态/ARC002.md", "delta_ref": "#/state_delta/traffic_arc_state"},
            {"target": "L4_热状态/HOT_CH011_CH022.md", "delta_ref": "#/state_delta"},
            {"target": "00_作品总控.md", "delta_ref": "#/timeline_delta"},
            {"target": "工程元数据/QUALITY_GATE_REGISTRY.json", "delta_ref": "#/quality_binding"},
        ],
        "quality_binding": {"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":FINAL_QA_REF},
        "created_at": "2026-07-13",
    }
    write_json(LEDGER_REF, ledger)

    snapshot = {
        "schema_version": "1.0",
        "snapshot_id": "YB-HJ-STATE-SNAPSHOT-CH021-R1-WEB-20260713",
        "project": "夜班户籍员：我给非人办身份证",
        "execution_origin": "web_chatgpt",
        "execution_owner": "web_chatgpt",
        "formal_until": 21,
        "previous_snapshot_ref": "状态快照/STATE_SNAPSHOT_CH020_R2_WEB_20260713.json",
        "latest_ledger_ref": LEDGER_REF,
        "current_story_time": "2026-10-21 01:34之后",
        "current_location": "市民中心17号窗口/源端审计完成与临时受理资格预申请保存后",
        "current_arc": "ARC002 三趟末班地铁",
        "arc_state": "CH021_REMOTE_REPLAY_AND_07_SOURCE_ASSOCIATION_CONFIRMED",
        "actors": ledger["state_delta"]["actors"],
        "relationship_state": ledger["state_delta"]["relationship_state"],
        "traffic_arc_state": ledger["state_delta"]["traffic_arc_state"],
        "active_forward_controls": ledger["state_delta"]["forward_controls"],
        "quality_mode": {"p0_mode":"ABSOLUTE_HARD_GATE","reference_band":"CH011_CH020"},
        "next_action": "BUILD_CH022_CONTRACT_AND_REVIEW_MINIMUM_FACT_INTAKE_BOUNDARY",
    }
    write_json(SNAPSHOT_REF, snapshot)

    checkpoint = {
        "schema_version": "1.0",
        "checkpoint_id": "CP_CH021_R1_WEB_20260713",
        "chapter": "CH021",
        "execution_origin": "web_chatgpt",
        "execution_owner": "web_chatgpt",
        "formal_path": "正文/第021章_签名是他的，唤醒它的人不是.md",
        "formal_git_blob_sha": FORMAL_BLOB,
        "formal_utf8_sha256": utf8_sha256,
        "p0_manifest_ref": P0_REF,
        "ready_manifest_ref": READY_REF,
        "strong_qa_ref": FINAL_QA_REF,
        "ledger_ref": LEDGER_REF,
        "state_snapshot_ref": SNAPSHOT_REF,
        "result": "PASS",
        "next_route": "CH022_CONTRACT_REQUIRED",
    }
    write_json(CHECKPOINT_REF, checkpoint)

    tx_path = PROJECT / TRANSACTION_REF
    tx = json.loads(tx_path.read_text(encoding="utf-8"))
    tx.update({
        "schema_version":"1.2",
        "formal_git_blob_sha":FORMAL_BLOB,
        "transaction_state":"COMMITTED",
        "qa_result":"PASS",
        "state_applied":True,
        "route_updated":True,
        "result":"COMMITTED",
        "p0_manifest_ref":P0_REF,
        "ready_manifest_ref":READY_REF,
        "strong_qa_ref":FINAL_QA_REF,
        "checkpoint_ref":CHECKPOINT_REF,
        "ledger_ref":LEDGER_REF,
        "state_snapshot_ref":SNAPSHOT_REF,
        "next_action":"BUILD_CH022_CONTRACT_AND_WRITE_CH022",
    })
    tx.pop("required_machine_outputs", None)
    tx_path.write_text(json.dumps(tx, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    registry_path = PROJECT / "工程元数据/QUALITY_GATE_REGISTRY.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry.update({
        "schema_version":"1.7",
        "registry_id":"YB-HJ-QUALITY-GATE-REGISTRY-20260713-V8",
        "branch":"main",
        "effective_ruleset_id":RULESET_ID,
        "effective_ruleset_manifest_ref":"workflow/v2.2-LTS/EFFECTIVE_RULESET.json",
        "effective_ruleset_manifest_sha":RULESET_SHA,
        "registry_status":"CANONICAL_CH001_CH021_READY",
        "canonical_formal_until":21,
        "production_ready":True,
        "current_window_blob_set_id":common.blob_set_id([{"chapter":"CH021","blob_sha":FORMAL_BLOB}]),
        "current_window_holistic_ready_receipt_ref":READY_REF,
        "current_window_holistic_ready_result":"PASS",
        "open_project_blocking_incidents":[],
        "route_gate":"CH022_PRODUCTION_ALLOWED_AFTER_CH021_COMMIT",
        "next_required_action":"BUILD_CH022_CONTRACT_AND_WRITE_CH022",
    })
    registry.setdefault("chapters", {})["CH021"] = {
        "current_formal_path":"正文/第021章_签名是他的，唤醒它的人不是.md",
        "current_blob_sha":FORMAL_BLOB,
        "superseded_blob_sha":"505aef38ed21a7f94936b1c9d9d10bcbb464eace",
        "current_checkpoint_id":"CP_CH021_R1_WEB_20260713",
        "current_ledger_ref":LEDGER_REF,
        "current_commit_id":"COMMIT_CH021_R1",
        "current_transaction_state":"COMMITTED",
        "state_snapshot_ref":SNAPSHOT_REF,
        "contract_ref":"章节合同/CONTRACT_CH021.md",
        "quality_state":"READY",
        "blocking_codes":[],
        "length_gate":{"manifest_ref":FINAL_QA_REF,"result":"PASS","body_non_whitespace_chars":target["total_body_chars"],"blob_sha":FORMAL_BLOB},
        "p0_numeric_gate":{"manifest_ref":P0_REF,"result":"PASS","absolute_failures":[],"reference_band_review_hits":[],"blob_sha":FORMAL_BLOB},
        "p0_semantic_gate":{"review_ref":FINAL_QA_REF,"result":"PASS","blob_sha":FORMAL_BLOB},
        "surface_gate":{"manifest_ref":FINAL_QA_REF,"result":"PASS","blob_sha":FORMAL_BLOB},
        "strong_qa":{"qa_ref":FINAL_QA_REF,"result":"PASS","evidence_complete":True,"blob_sha":FORMAL_BLOB},
        "ready_validator":{"receipt_ref":READY_REF,"result":"PASS","blob_sha":FORMAL_BLOB},
        "effective_ruleset_id":RULESET_ID,
        "effective_ruleset_manifest_sha":RULESET_SHA,
    }
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (PROJECT / "00_作品总控.md").write_text(build_router(), encoding="utf-8")

    arc_path = PROJECT / "L3_ARC状态/ARC002.md"
    arc_text = arc_path.read_text(encoding="utf-8")
    arc_text = re.sub(r"status：[^\n]+", "status：ACTIVE_CH021_PAYOFF_COMPLETE_CH022_CLOSE_REQUIRED", arc_text, count=1)
    arc_text = re.sub(r"## 当前下一动作\n\n[^\n]+", "## 当前下一动作\n\nBUILD_CH022_CONTRACT_AND_WRITE_CH022_PAYOFF_CLOSE", arc_text, count=1)
    arc_path.write_text(arc_text, encoding="utf-8")
    append_once(arc_path, "## RUNTIME UPDATE CH021", """
## RUNTIME UPDATE CH021

- OLD_ROUTE_INDEX_REPLAY：CONFIRMED_REMOTE_COMPATIBILITY_REPLAY。
- ACTOR002_07_LINK：HIGH_ASSOCIATION_WITH_OLD_ROUTE_WITNESS_SOURCE；不得等同当前唤醒者。
- CURRENT_WAKE_REQUEST：HIST-WITNESS-RETRY/UNRESOLVED；当前个人凭据、人工工单均为空。
- HISTORICAL_ROUTE_CLOSURE：旧来源责任闭合缺失，兼容层保持可重试。
- ACTOR001_TEMP_ABNORMAL_INTAKE_FILING：PREAPPLICATION_SAVED_PENDING_BOUNDARY_REVIEW，编号TAI-LJ-2026-1021。
- CH022必须以最小事实集审核临时受理边界，闭合身份复制指控，不得揭晓完整冻结责任。
""")

    hot_path = PROJECT / "L4_热状态/HOT_CH011_CH022.md"
    hot_text = hot_path.read_text(encoding="utf-8")
    hot_text = re.sub(r"current_contract_ref：[^\n]+", "current_contract_ref：PENDING_CONTRACT_CH022", hot_text, count=1)
    hot_path.write_text(hot_text, encoding="utf-8")
    append_once(hot_path, "## CH021运行增量", """
## CH021运行增量

- formal_until：21。
- story_time：2026-10-21 01:34之后。
- OLD_ROUTE_INDEX_REPLAY：CONFIRMED_REMOTE_COMPATIBILITY_REPLAY。
- 07：旧路线见证来源高关联；不等于本夜唤醒请求或执行账户。
- 临时异常受理资格：预申请已保存，待责任边界审核。
- next_action：BUILD_CH022_CONTRACT_AND_WRITE_CH022。
""")

    append_once(PROJECT / "03_时间线.md", "### CH021 源端审计", """
### CH021 源端审计

- 2026-10-21 00:48—01:34：任务来源、唤醒请求和执行账户分别取证。
- 2019旧路线索引远程兼容重放获得正式确认。
- TAI-LJ-2026-1021临时异常受理资格预申请保存，待白天责任边界审核。
""")
    append_once(PROJECT / "06_人物认知权限.md", "### CH021认知增量", """
### CH021认知增量

- 林照夜已知：AUD-LJ-07随M04—M11最后有效见证迁入兼容层；本夜唤醒来自无个人凭据的未闭合重试队列；执行账户是只读服务账户。
- 林照夜未知：当前是否有人故意利用重试机制、历史身份受理端为何未签闭合、祁妄完整旧职级与冻结条款责任。
- 祁妄已向当前案卷承认：07来源签名与路线保全相关，但不能单独完成身份责任闭合。
""")
    append_once(PROJECT / "04_伏笔与谜题库.md", "### CH021推进", """
### CH021推进

- MAIN-001/旧路线索引：从高置信定时片段注入推进为已确认远程兼容重放。
- AUD-LJ-07：与旧路线见证来源形成高关联；当前唤醒者仍未知。
- 新谜题：二〇一九年身份受理端闭合回执为何缺失；兼容层错误重试是否被主动利用。
- 下一回收：CH022审核最小事实接收边界并闭合ARC002身份复制指控。
""")
    append_once(PROJECT / "09_QA问题与修复记录.md", "### CH021-R1", """
### CH021-R1

- 初版Blob 505aef38触发REFERENCE_DRIFT:dialogue_character_ratio，未触发绝对硬失败。
- 修订后Blob 81715306增加证据顺序与责任分层叙事承载，不改变剧情事实。
- 修订版P0、Strong QA、READY均PASS；事务COMMIT_CH021_R1闭合。
""")

    current_path = ROOT / "CURRENT.json"
    current = json.loads(current_path.read_text(encoding="utf-8"))
    novel = current["novels"]["night-registrar-001"]
    novel.update({
        "status":"CH001_CH021_CANONICAL_READY_CH022_NEXT",
        "canonical_formal_until":21,
        "formal_until":21,
        "historical_transaction_material_until":21,
        "existing_candidate_chapters":[],
        "latest_canonical_commit_id":"COMMIT_CH021_R1",
        "latest_historical_commit_id":"COMMIT_CH021_R1",
        "next_action":"BUILD_CH022_CONTRACT_AND_WRITE_CH022",
    })
    task = current["current_task"]
    task.update({
        "status":"READY_TO_RESUME",
        "phase":"CH021_CANONICAL_CLOSED_CH022_CONTRACT_REQUIRED",
        "canonical_formal_until":21,
        "formal_until":21,
        "historical_transaction_material_until":21,
        "existing_candidate_chapters":[],
        "latest_canonical_commit_id":"COMMIT_CH021_R1",
        "latest_historical_commit_id":"COMMIT_CH021_R1",
        "next_action":"BUILD_CH022_CONTRACT_AND_WRITE_CH022",
    })
    current["short_command_protocol"]["current_required_terminal_state"] = "CH022_WRITTEN_AND_CLOSED_OR_EXPLICIT_GATE_FAILURE"
    current["execution_policy"]["scoped_execution_gates"]["night-registrar-001"].update({
        "prose_gate":"ALLOWED_FROM_CH022",
        "machine_gate_executor":"web_chatgpt",
        "arc_gate":"CH021_PAYOFF_COMPLETE_CH022_CLOSE_REQUIRED",
    })
    current["updated_at"] = "2026-07-13"
    current_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
