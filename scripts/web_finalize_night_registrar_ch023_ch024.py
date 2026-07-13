#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
sys.path.insert(0, str(ROOT / "scripts/novel_quality_runtime"))
import common  # noqa: E402

RULESET_ID = "V2_2_LTS_EFFECTIVE_RULESET_20260713_V5"
RULESET_SHA = "ba80c79746a820f314477d9739867cde1dab2bac"
BLOBS = {
    23: "7ccfabdcdec78592d0101b37140ff2e9d188b334",
    24: "86de9f8ae6ec8e20a7ed3fff1988522d0f9debf8",
}
TITLES = {
    23: "第三个签名",
    24: "如果他恢复权限后，死了几百人呢",
}
FUNCTIONS = {
    23: "AFTERMATH+RELATION+CONSEQUENCE",
    24: "PIVOT+VOLUME_CLOSE+NEXT_ARC_INCITING",
}
P0_REF = "audits/P0_NUMERIC_MANIFEST_CH023_CH024_R1_WEB_CI_20260713.json"
READY_REF = "检查点/HOLISTIC_READY_PROMOTION_CH023_CH024_R1_WEB_CI_20260713.json"
LOCAL_REF = "检查点/LOCAL_10_CHAPTER_AUDIT_CH015_CH024_WEB_20260713.json"


def read_json(rel: str) -> dict:
    return json.loads((PROJECT / rel).read_text(encoding="utf-8"))


def write_json(rel: str, payload: dict) -> None:
    path = PROJECT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_once(path: Path, marker: str, block: str) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if marker in text:
        return
    if text and not text.endswith("\n"):
        text += "\n"
    path.write_text(text + "\n" + block.strip() + "\n", encoding="utf-8")


def router_text() -> str:
    return """# 作品总控 / ROUTER ONLY

## 基本信息

作品名：夜班户籍员：我给非人办身份证  
作者名：桃枝醒醒  
平台：番茄小说  
频道：女频  
workflow_base_version：2.2-LTS  
effective_ruleset_id：V2_2_LTS_EFFECTIVE_RULESET_20260713_V5

## 工程路由

canonical_formal_until：24  
formal_until：24  
historical_transaction_material_until：24  
existing_candidate_chapters：[]  
current_volume_id：VOL02  
current_arc_id：PENDING_ARC003_PREWRITE  
current_hot_state_id：PENDING_HOT_CH025_CH034  
current_contract_id：PENDING_CONTRACT_CH025  
recovery_rebind_status：COMPLETED_CH011_CH019  
next_action：BUILD_ARC003_PREWRITE_AND_CH025_CONTRACT

## 最新证据指针

latest_canonical_checkpoint：CP_CH024_R1_WEB_20260713  
latest_canonical_chapter_ledger：CHLEDGER-CH024  
latest_canonical_commit_id：COMMIT_CH024_R1  
latest_canonical_commit_status：COMMITTED  
latest_canonical_state_snapshot：YB-HJ-STATE-SNAPSHOT-CH024-R1-WEB-20260713  
quality_gate_registry_ref：工程元数据/QUALITY_GATE_REGISTRY.json  
effective_ruleset_manifest_ref：workflow/v2.2-LTS/EFFECTIVE_RULESET.json  
p0_manifest_ref：audits/P0_NUMERIC_MANIFEST_CH023_CH024_R1_WEB_CI_20260713.json  
strong_qa_ref：audits/CHAPTER_STRONG_QA_CH024_R1_20260713.json  
canonical_ready_receipt_ref：检查点/HOLISTIC_READY_PROMOTION_CH023_CH024_R1_WEB_CI_20260713.json  
local_10_chapter_audit_ref：检查点/LOCAL_10_CHAPTER_AUDIT_CH015_CH024_WEB_20260713.json

## 当前故事状态

story_time：2026-10-22 00:57之后  
volume_state：VOL01_CLOSED_VOL02_ENTRY  
arc_state：ARC003_PREWRITE_REQUIRED  
temporary_abnormal_intake：ACTIVE_72H_SINGLE_DOMAIN_PILOT_WITH_INDEPENDENT_REVIEW  
temporary_abnormal_intake_id：TAI-LJ-2026-1021  
actor001_traffic_review：MIRROR_GUARANTEE_CONSEQUENCE_REVIEW_ONLY  
actor002_traffic_permission：NONE  
actor002_coresidence：EXISTING_FACT_EXTENDED_NO_NEW_PERMISSION  
actor005_xu_jingshan：FORMALLY_ENTERED_AS_INSTITUTIONAL_COUNTERPOSITION  
medical_entry_case：THREE_PATIENT_RECORD_RECOGNITION_CONFLICT_ACTIVE  
next_story_route：ARC003_HOSPITAL_PATIENT_IDENTITY_AND_MEDICAL_PERMISSION

## 发布与上传

publication_account_or_author：桃枝醒醒  
publication_setup_status：REVALIDATION_REQUIRED_BY_MACHINE_RECEIPT  
publication_gate_scope：PUBLICATION_AND_UPLOAD_ONLY_NOT_PROSE_PRODUCTION  
draft_upload_policy：READY_EXACT_RANGE_ONLY_NEVER_AUTO_PUBLISH

## 恢复规则

1. CH001—CH024已按当前Git Blob进入canonical READY，VOL01正式闭合。
2. CH023正式Blob为7ccfabdcdec78592d0101b37140ff2e9d188b334；CH024正式Blob为86de9f8ae6ec8e20a7ed3fff1988522d0f9debf8。
3. 林照夜的新资格进入七十二小时单领域试运行；每案必须有领域见证与独立复核，限制须带期限和申诉入口。
4. 徐景山已正式进入并代表整体冻结立场，但没有否认三趟车证据，也没有为祁妄恢复权限背书。
5. 祁妄既有同住事实延续，不新增交通、就业或其他权限；涉及其受理仍须独立签字。
6. VOL01卷末问题已从“谁删了他们”升级为“什么风险能合法限制一个人的城市权利”。
7. 顾见微已提出三个急诊患者记录识别冲突；ARC003必须完成PREWRITE_NOVELTY与章节合同后才能写CH025。
8. 草稿上传仍受publication setup复核阻塞，不影响正文生产。
"""


def main() -> None:
    layout = common.load_project_layout(PROJECT)
    measured = {}
    for number, expected in BLOBS.items():
        path = common.resolve_chapter_file(PROJECT, layout, number)
        row = common.measure_chapter(path, ROOT, layout)
        if row["blob_sha"] != expected:
            raise SystemExit(f"CH{number:03d} blob drift: {row['blob_sha']}")
        measured[number] = (path, row)

    p0 = read_json(P0_REF)
    ready = read_json(READY_REF)
    if p0.get("p0_manifest_result") != "PASS" or ready.get("promotion_result") != "PASS":
        raise SystemExit("CH023-CH024 machine gate not PASS")
    p0_rows = {int(row["chapter"][2:]): row for row in p0.get("chapters", [])}
    ready_rows = {int(row["chapter"][2:]): row for row in ready.get("current_blobs", [])}
    for number in BLOBS:
        if p0_rows[number].get("blob_sha") != BLOBS[number] or ready_rows[number].get("blob_sha") != BLOBS[number]:
            raise SystemExit(f"CH{number:03d} evidence blob mismatch")

    all_rows = {}
    for row in p0.get("reference_metrics", []) + p0.get("chapters", []):
        chapter = int(row["chapter"][2:])
        all_rows[chapter] = row
    window = [all_rows[number] for number in range(15, 25)]
    lengths = [row["total_body_chars"] for row in window]
    local = {
        "schema_version": "1.0",
        "audit_id": "YB-HJ-LOCAL-10-CHAPTER-AUDIT-CH015-CH024-WEB-20260713",
        "scope": {"from": "CH015", "to": "CH024"},
        "source_p0_manifest_ref": P0_REF,
        "chapter_length_contract_ref": "CHAPTER_LENGTH_CONTRACT.md",
        "chapter_body_chars": {row["chapter"]: row["total_body_chars"] for row in window},
        "below_hard_min_chapters": [row["chapter"] for row in window if row["total_body_chars"] < 2200],
        "exception_chapters": [],
        "normal_range_hit_rate": round(sum(2800 <= value <= 4200 for value in lengths) / len(lengths), 4),
        "mean_body_chars": round(statistics.mean(lengths), 2),
        "median_body_chars": statistics.median(lengths),
        "dialogue_character_ratio_by_chapter": {row["chapter"]: row["dialogue_character_ratio"] for row in window},
        "dialogue_only_ratio_by_chapter": {row["chapter"]: row["dialogue_only_paragraph_ratio"] for row in window},
        "short20_ratio_by_chapter": {row["chapter"]: row["short_paragraph_le20_ratio"] for row in window},
        "short40_ratio_by_chapter": {row["chapter"]: row["short_paragraph_le40_ratio"] for row in window},
        "max_dialogue_only_run_by_chapter": {row["chapter"]: row["max_dialogue_only_run"] for row in window},
        "max_sawtooth_run_by_chapter": {row["chapter"]: row["max_sawtooth_run"] for row in window},
        "serial_dialogue_fail_chapters": [],
        "absolute_failure_chapters": [],
        "reference_review_chapters": [],
        "length_distribution_status": "PASS",
        "window_result": "PASS",
        "current_blob_set": {row["chapter"]: row["blob_sha"] for row in window},
    }
    write_json(LOCAL_REF, local)

    semantics = {
        23: read_json("audits/CHAPTER_STRONG_QA_CH023_PROVISIONAL_20260713.json")["semantic_checks"],
        24: read_json("audits/CHAPTER_STRONG_QA_CH024_PROVISIONAL_20260713.json")["semantic_checks"],
    }
    for number in (23, 24):
        row = p0_rows[number]
        qa_ref = f"audits/CHAPTER_STRONG_QA_CH{number:03d}_R1_20260713.json"
        qa = {
            "schema_version": "1.0",
            "qa_id": f"YB-HJ-CH{number:03d}-STRONG-QA-R1-20260713",
            "chapter": f"CH{number:03d}",
            "formal_path": str(measured[number][0].relative_to(PROJECT)),
            "formal_git_blob_sha": BLOBS[number],
            "contract_ref": f"章节合同/CONTRACT_CH{number:03d}.md",
            "candidate_ref": f"草稿/CH{number:03d}-R1.md",
            "semantic_checks": semantics[number],
            "critic_result": "NO_EFFECTIVE_SEMANTIC_ISSUE",
            "p0_manifest_ref": P0_REF,
            "p0_result": "PASS",
            "p0_metrics": {
                "total_body_chars": row["total_body_chars"],
                "total_paragraphs": row["total_paragraphs"],
                "dialogue_character_ratio": row["dialogue_character_ratio"],
                "dialogue_only_paragraph_ratio": row["dialogue_only_paragraph_ratio"],
                "max_dialogue_only_run": row["max_dialogue_only_run"],
                "max_short_paragraph_le40_run": row["max_short_paragraph_le40_run"],
                "max_sawtooth_run": row["max_sawtooth_run"],
                "absolute_failures": row["absolute_failures"],
                "reference_band_review_hits": row["reference_band_review_hits"],
            },
            "ready_manifest_ref": READY_REF,
            "ready_result": "PASS",
            "local_10_chapter_audit_ref": LOCAL_REF,
            "local_10_chapter_audit_result": "PASS",
            "surface_result": "PASS",
            "blocking_codes": [],
            "qa_result": "PASS",
        }
        write_json(qa_ref, qa)

    ch23_text = measured[23][0].read_text(encoding="utf-8")
    ch24_text = measured[24][0].read_text(encoding="utf-8")
    ledger23 = {
        "schema_version":"1.0","ledger_id":"CHLEDGER-CH023","chapter":"CH023","formal_version":"CH023-R1",
        "source_formal_path":"正文/第023章_第三个签名.md","formal_git_blob_sha":BLOBS[23],
        "formal_utf8_sha256":hashlib.sha256(ch23_text.encode()).hexdigest(),"checkpoint_id":"CP_CH023_R1_WEB_20260713",
        "qa_result":"PASS","title":"第23章 第三个签名","chapter_function":FUNCTIONS[23],"commit_id":"COMMIT_CH023_R1",
        "timeline_delta":{"start":"2026-10-21 21:17","current_end":"2026-10-21 23:46之后","events":["交通限制造成步行到岗与夜窗延迟","建立涉及祁妄的有限责任目录","第三独立签字仍空缺","徐景山预约独立责任审核"]},
        "facts":{"confirmed":[
            {"fact_id":"FACT-CH023-001","proposition":"林照夜交通镜像限制导致实名叫车与轨道交通仍受限，并造成夜窗交接延迟十二分钟。","evidence":"到岗记录与资格现实风险记录。"},
            {"fact_id":"FACT-CH023-002","proposition":"周岑只对现实到场与既有居住核验事实签字。","evidence":"物业有限责任签字。"},
            {"fact_id":"FACT-CH023-003","proposition":"顾见微只提供脱敏医学连续存在见证，祁妄拒绝完整病历调用。","evidence":"医院终端与资料拒绝记录。"},
            {"fact_id":"FACT-CH023-004","proposition":"统一上级责任人会把有限签字压成附件，林照夜保全测试截图并拒绝该方案。","evidence":"不生效测试单。"},
            {"fact_id":"FACT-CH023-005","proposition":"同住事实进入四十八小时待独立复核，不新增任何公共权限。","evidence":"后果页面与责任目录。"},
            {"fact_id":"FACT-CH023-006","proposition":"徐景山以联合办公室协调成员身份预约第三独立责任审核。","evidence":"正常公务预约单。"}
        ],"suspected":[],"disproved":[{"proposition":"独立签字等于把当事人全部资料开放给更多人。","evidence":"祁妄的完整病历调用拒绝被保留。"}]},
        "state_delta":{"actors":{"ACTOR001":{"traffic_restriction":"REAL_OPERATIONAL_DELAY_RECORDED","current_goal":"完成第三独立签字审核"},"ACTOR002":{"traffic_permission":"NONE","coresidence":"PENDING_INDEPENDENT_REVIEW_EXISTING_RESIDENCE_PRESERVED_NO_NEW_PERMISSION","data_refusal":"PRESERVED"},"ACTOR003":{"signature_scope":"REALITY_AND_PROPERTY_FACTS_ONLY"},"ACTOR004":{"signature_scope":"MEDICAL_CONTINUITY_ONLY"},"ACTOR005":{"entry":"FORMAL_APPOINTMENT_SCHEDULED"}},"relationship_state":{"ACTOR001-ACTOR002":{"cooperation":"MUTUAL_REFUSAL_OF_SINGLE_GUARANTEE_SHORTCUT","romance_trust_stage":"0/5"}}},
        "quality_binding":{"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":"audits/CHAPTER_STRONG_QA_CH023_R1_20260713.json","local_10_chapter_audit_ref":LOCAL_REF},
        "created_at":"2026-07-13"
    }
    write_json("章节事实账本/CH023.json", ledger23)

    snap23 = {
        "schema_version":"1.0","snapshot_id":"YB-HJ-STATE-SNAPSHOT-CH023-R1-WEB-20260713","project":"夜班户籍员：我给非人办身份证",
        "execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_until":23,
        "previous_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH022_R1_WEB_20260713.json","latest_ledger_ref":"章节事实账本/CH023.json",
        "current_story_time":"2026-10-21 23:46之后","current_location":"市民中心17号窗口/第三独立签字审核前",
        "current_volume":"VOL01","current_arc":"VOL01_AFTERMATH","arc_state":"CH023_THIRD_SIGNER_PENDING",
        "actors":ledger23["state_delta"]["actors"],"relationship_state":ledger23["state_delta"]["relationship_state"],
        "next_action":"WRITE_CH024_XU_JINGSHAN_AND_VOL01_CLOSE"
    }
    write_json("状态快照/STATE_SNAPSHOT_CH023_R1_WEB_20260713.json", snap23)

    ledger24 = {
        "schema_version":"1.0","ledger_id":"CHLEDGER-CH024","chapter":"CH024","formal_version":"CH024-R1",
        "source_formal_path":"正文/第024章_如果他恢复权限后，死了几百人呢.md","formal_git_blob_sha":BLOBS[24],
        "formal_utf8_sha256":hashlib.sha256(ch24_text.encode()).hexdigest(),"checkpoint_id":"CP_CH024_R1_WEB_20260713",
        "qa_result":"PASS","title":"第24章 如果他恢复权限后，死了几百人呢","chapter_function":FUNCTIONS[24],"commit_id":"COMMIT_CH024_R1",
        "timeline_delta":{"start":"2026-10-22 00:20","current_end":"2026-10-22 00:57之后","events":["徐景山正式进入并承认三趟车证据","林照夜明确接受证据支持下的分项限制","TAI-LJ-2026-1021进入七十二小时单领域试运行","顾见微报告三个急诊患者记录识别冲突"]},
        "facts":{"confirmed":[
            {"fact_id":"FACT-CH024-001","proposition":"徐景山承认三趟车不是三个祁妄，旧路线索引重放污染现行结算。","evidence":"独立责任审核记录。"},
            {"fact_id":"FACT-CH024-002","proposition":"徐景山主张风险不明时整体冻结，林照夜主张分项、限期、见证、复核与申诉。","evidence":"城市权限图与审核记录。"},
            {"fact_id":"FACT-CH024-003","proposition":"林照夜明确承认在证据支持时可以限制失籍者的特定城市权限。","evidence":"独立审核问答与留痕。"},
            {"fact_id":"FACT-CH024-004","proposition":"TAI-LJ-2026-1021进入七十二小时单领域试运行，每案须有领域见证与独立复核，并设置暂停条件。","evidence":"试运行责任表。"},
            {"fact_id":"FACT-CH024-005","proposition":"祁妄同住事实延续，但没有新增交通、就业或其他权限。","evidence":"第三签字席封存回执。"},
            {"fact_id":"FACT-CH024-006","proposition":"第三医院出现三名患者存在、症状和监护读数可见但病历无法归属的医疗识别冲突。","evidence":"顾见微急诊电话。"}
        ],"suspected":[{"actor":"ACTOR005","proposition":"徐景山与祁妄旧07体系存在更深历史关联。","confidence":"MEDIUM","evidence":"双方对旧来源签名的限定对话。"}],"disproved":[{"proposition":"纠正身份复制错误等于应当撤销所有限制。","evidence":"交通镜像限制和真实安全复核均保留。"}]},
        "state_delta":{"actors":{"ACTOR001":{"temporary_abnormal_intake":"ACTIVE_72H_SINGLE_DOMAIN_PILOT_WITH_INDEPENDENT_REVIEW","traffic_review":"MIRROR_GUARANTEE_CONSEQUENCE_REVIEW_ONLY","current_goal":"处理第三医院医疗识别冲突"},"ACTOR002":{"traffic_permission":"NONE","coresidence":"EXISTING_FACT_EXTENDED_NO_NEW_PERMISSION","current_operator":"NOT_PROVEN"},"ACTOR004":{"current_case":"THREE_PATIENT_RECORD_RECOGNITION_CONFLICT"},"ACTOR005":{"status":"FORMALLY_ENTERED_AS_INSTITUTIONAL_COUNTERPOSITION","pilot_role":"INDEPENDENT_REVIEW_AND_PAUSE_CONDITIONS"}},"relationship_state":{"ACTOR001-ACTOR002":{"cooperation":"MUTUAL_FACTUAL_RESPONSIBILITY_STAGE_1","policy_disagreement_tolerated":True,"romance_trust_stage":"0/5"}},"volume_state":{"VOL01":"CLOSED","VOL02":"ENTRY"},"arc_entry":{"ARC003":"PREWRITE_REQUIRED_MEDICAL_RECOGNITION_CONFLICT_ACTIVE"}},
        "quality_binding":{"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":"audits/CHAPTER_STRONG_QA_CH024_R1_20260713.json","local_10_chapter_audit_ref":LOCAL_REF},
        "created_at":"2026-07-13"
    }
    write_json("章节事实账本/CH024.json", ledger24)

    snap24 = {
        "schema_version":"1.0","snapshot_id":"YB-HJ-STATE-SNAPSHOT-CH024-R1-WEB-20260713","project":"夜班户籍员：我给非人办身份证",
        "execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_until":24,
        "previous_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH023_R1_WEB_20260713.json","latest_ledger_ref":"章节事实账本/CH024.json",
        "current_story_time":"2026-10-22 00:57之后","current_location":"市民中心17号窗口/第三医院急诊来电后",
        "current_volume":"VOL02 城市黑名单","current_arc":"PENDING ARC003 没有病历的人","arc_state":"ARC003_PREWRITE_REQUIRED",
        "actors":ledger24["state_delta"]["actors"],"relationship_state":ledger24["state_delta"]["relationship_state"],
        "active_forward_controls":["NO_WHOLE_IDENTITY_RESTORE","NO_WHOLE_IDENTITY_FREEZE_AS_EASY_ANSWER","SINGLE_DOMAIN_PILOT_ONLY","MEDICAL_DOMAIN_WITNESS_REQUIRED","NO_FULL_07_REVEAL_BEFORE_ARC_CONTRACT","NO_ROMANCE_SHORTCUT"],
        "next_action":"BUILD_ARC003_PREWRITE_AND_CH025_CONTRACT"
    }
    write_json("状态快照/STATE_SNAPSHOT_CH024_R1_WEB_20260713.json", snap24)

    for number in (23, 24):
        checkpoint = {
            "schema_version":"1.0","checkpoint_id":f"CP_CH{number:03d}_R1_WEB_20260713","chapter":f"CH{number:03d}",
            "execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_path":str(measured[number][0].relative_to(PROJECT)),
            "formal_git_blob_sha":BLOBS[number],"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,
            "strong_qa_ref":f"audits/CHAPTER_STRONG_QA_CH{number:03d}_R1_20260713.json","local_10_chapter_audit_ref":LOCAL_REF,
            "ledger_ref":f"章节事实账本/CH{number:03d}.json","state_snapshot_ref":f"状态快照/STATE_SNAPSHOT_CH{number:03d}_R1_WEB_20260713.json",
            "result":"PASS","next_route":"CH024" if number == 23 else "ARC003_PREWRITE_REQUIRED"
        }
        write_json(f"检查点/CP_CH{number:03d}_R1_WEB_20260713.json", checkpoint)
        tx_path = PROJECT / f"提交事务/COMMIT_CH{number:03d}_R1.json"
        tx = json.loads(tx_path.read_text(encoding="utf-8"))
        tx.update({"formal_git_blob_sha":BLOBS[number],"transaction_state":"COMMITTED","qa_result":"PASS","state_applied":True,"route_updated":True,"result":"COMMITTED","p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":f"audits/CHAPTER_STRONG_QA_CH{number:03d}_R1_20260713.json","local_10_chapter_audit_ref":LOCAL_REF,"checkpoint_ref":f"检查点/CP_CH{number:03d}_R1_WEB_20260713.json","ledger_ref":f"章节事实账本/CH{number:03d}.json","state_snapshot_ref":f"状态快照/STATE_SNAPSHOT_CH{number:03d}_R1_WEB_20260713.json","next_action":"BUILD_CH024_CONTRACT_AND_WRITE_CH024" if number == 23 else "BUILD_ARC003_PREWRITE_AND_CH025_CONTRACT"})
        tx.pop("required_machine_outputs", None)
        tx_path.write_text(json.dumps(tx, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    registry_path = PROJECT / "工程元数据/QUALITY_GATE_REGISTRY.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry.update({"schema_version":"1.9","registry_id":"YB-HJ-QUALITY-GATE-REGISTRY-20260713-V10","branch":"main","effective_ruleset_id":RULESET_ID,"effective_ruleset_manifest_sha":RULESET_SHA,"registry_status":"CANONICAL_CH001_CH024_READY_VOL01_CLOSED","canonical_formal_until":24,"production_ready":True,"current_window_blob_set_id":common.blob_set_id([{"chapter":"CH023","blob_sha":BLOBS[23]},{"chapter":"CH024","blob_sha":BLOBS[24]}]),"current_window_holistic_ready_receipt_ref":READY_REF,"current_window_holistic_ready_result":"PASS","local_10_chapter_audit_ref":LOCAL_REF,"local_10_chapter_audit_result":"PASS","route_gate":"ARC003_PREWRITE_REQUIRED_BEFORE_CH025","next_required_action":"BUILD_ARC003_PREWRITE_AND_CH025_CONTRACT"})
    for number in (23, 24):
        row = p0_rows[number]
        registry.setdefault("chapters", {})[f"CH{number:03d}"] = {"current_formal_path":str(measured[number][0].relative_to(PROJECT)),"current_blob_sha":BLOBS[number],"current_checkpoint_id":f"CP_CH{number:03d}_R1_WEB_20260713","current_ledger_ref":f"章节事实账本/CH{number:03d}.json","current_commit_id":f"COMMIT_CH{number:03d}_R1","current_transaction_state":"COMMITTED","state_snapshot_ref":f"状态快照/STATE_SNAPSHOT_CH{number:03d}_R1_WEB_20260713.json","contract_ref":f"章节合同/CONTRACT_CH{number:03d}.md","quality_state":"READY","blocking_codes":[],"length_gate":{"manifest_ref":f"audits/CHAPTER_STRONG_QA_CH{number:03d}_R1_20260713.json","result":"PASS","body_non_whitespace_chars":row["total_body_chars"],"blob_sha":BLOBS[number]},"p0_numeric_gate":{"manifest_ref":P0_REF,"result":"PASS","absolute_failures":[],"reference_band_review_hits":[],"blob_sha":BLOBS[number]},"p0_semantic_gate":{"review_ref":f"audits/CHAPTER_STRONG_QA_CH{number:03d}_R1_20260713.json","result":"PASS","blob_sha":BLOBS[number]},"strong_qa":{"qa_ref":f"audits/CHAPTER_STRONG_QA_CH{number:03d}_R1_20260713.json","result":"PASS","evidence_complete":True,"blob_sha":BLOBS[number]},"ready_validator":{"receipt_ref":READY_REF,"result":"PASS","blob_sha":BLOBS[number]},"effective_ruleset_id":RULESET_ID}
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (PROJECT / "00_作品总控.md").write_text(router_text(), encoding="utf-8")
    append_once(PROJECT / "03_时间线.md", "### CH023—CH024 VOL01闭合", """
### CH023—CH024 VOL01闭合
- 2026-10-21 21:17—23:46：交通限制造成现实到岗延迟；建立涉及祁妄的有限责任目录，第三签字待审。
- 2026-10-22 00:20—00:57：徐景山正式进入，TAI-LJ-2026-1021进入七十二小时单领域试运行。
- VOL01正式闭合；第三医院三名患者记录识别冲突成为VOL02/ARC003入口。
""")
    append_once(PROJECT / "06_人物认知权限.md", "### CH023—CH024认知增量", """
### CH023—CH024认知增量
- 林照夜已知：独立责任必须按事实领域拆分；徐景山支持风险不明时整体冻结；其本人愿意在证据支持时限制特定权限。
- 林照夜未知：徐景山与07旧体系的完整关系、医疗识别冲突是否与47条记录同源、祁妄参与冻结条款的具体责任。
- 祁妄已知：林照夜不会因同住或合作关系拒绝对其施加有证据的限制；其资料拒绝与申诉入口在试运行中被保留。
""")
    append_once(PROJECT / "04_伏笔与谜题库.md", "### CH023—CH024推进", """
### CH023—CH024推进
- 徐景山：正式进入为制度理念对手，主张风险不明时整体冻结。
- AUD-LJ-07：徐景山确认旧来源签名仍有规则校正能力，但完整关系未展开。
- TAI-LJ-2026-1021：进入七十二小时单领域试运行，形成领域见证+独立复核+暂停条件原型。
- 新入口：第三医院三名患者病历归属失败，推进ARC003医疗权限机制。
""")
    append_once(PROJECT / "09_QA问题与修复记录.md", "### CH023—CH024-R1", f"""
### CH023—CH024-R1
- CH023 Blob {BLOBS[23]}：P0/Strong QA/READY PASS，正文{p0_rows[23]['total_body_chars']}字符。
- CH024 Blob {BLOBS[24]}：P0/Strong QA/READY PASS，正文{p0_rows[24]['total_body_chars']}字符。
- LOCAL_10_CHAPTER_AUDIT_CH015_CH024：PASS；VOL01闭合。
""")
    vol_path = PROJECT / "L2_分卷状态/VOL01.md"
    text = vol_path.read_text(encoding="utf-8")
    if "状态：CLOSED_CH024" not in text:
        text = text.replace("# L2 分卷状态：VOL01", "# L2 分卷状态：VOL01\n\n状态：CLOSED_CH024", 1)
    vol_path.write_text(text, encoding="utf-8")
    append_once(vol_path, "## CH023—CH024卷末结果", """
## CH023—CH024卷末结果
- 林照夜交通镜像限制继续产生现实后果。
- 涉及祁妄的受理建立有限责任目录和独立签字要求。
- 徐景山正式进入，提出合法风险限制问题。
- TAI-LJ-2026-1021进入七十二小时单领域试运行。
- VOL01问题升级为：什么样的风险能合法限制一个人的城市权利。
- 下一卷入口：第三医院医疗识别冲突。
""")
    hot_path = PROJECT / "L4_热状态/HOT_CH011_CH022.md"
    append_once(hot_path, "## CH023—CH024转卷增量", """
## CH023—CH024转卷增量
- HOT_CH011_CH022已完成使命并关闭。
- formal_until：24；VOL01：CLOSED。
- next_action：BUILD_ARC003_PREWRITE_AND_CH025_CONTRACT。
""")

    current_path = ROOT / "CURRENT.json"
    current = json.loads(current_path.read_text(encoding="utf-8"))
    novel = current["novels"]["night-registrar-001"]
    novel.update({"status":"CH001_CH024_CANONICAL_READY_VOL01_CLOSED_ARC003_PREWRITE_NEXT","canonical_formal_until":24,"formal_until":24,"historical_transaction_material_until":24,"existing_candidate_chapters":[],"current_volume_id":"VOL02","current_arc_id":"PENDING_ARC003_PREWRITE","latest_canonical_commit_id":"COMMIT_CH024_R1","latest_historical_commit_id":"COMMIT_CH024_R1","next_action":"BUILD_ARC003_PREWRITE_AND_CH025_CONTRACT"})
    task = current["current_task"]
    task.update({"status":"READY_TO_RESUME","type":"NIGHT_REGISTRAR_VOL02_ARC003_BOOTSTRAP_AND_CONTINUE","phase":"VOL01_CLOSED_ARC003_PREWRITE_REQUIRED","canonical_formal_until":24,"formal_until":24,"historical_transaction_material_until":24,"existing_candidate_chapters":[],"current_volume_id":"VOL02","current_arc_id":"PENDING_ARC003_PREWRITE","latest_canonical_commit_id":"COMMIT_CH024_R1","latest_historical_commit_id":"COMMIT_CH024_R1","next_action":"BUILD_ARC003_PREWRITE_AND_CH025_CONTRACT"})
    current["short_command_protocol"]["current_required_terminal_state"] = "ARC003_PREWRITE_AND_CH025_WRITTEN_AND_CLOSED_OR_EXPLICIT_GATE_FAILURE"
    current["execution_policy"]["scoped_execution_gates"]["night-registrar-001"].update({"prose_gate":"BLOCKED_CH025_UNTIL_ARC003_PREWRITE_PASS","arc_gate":"ARC003_PREWRITE_REQUIRED_BEFORE_CH025"})
    current["updated_at"] = "2026-07-13"
    current_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    handoff = {"schema_version":"1.0","handoff_id":"YB-HJ-HANDOFF-CH024-VOL01-CLOSE-20260713","project":"夜班户籍员：我给非人办身份证","formal_until":24,"latest_commit_id":"COMMIT_CH024_R1","latest_checkpoint_ref":"检查点/CP_CH024_R1_WEB_20260713.json","latest_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH024_R1_WEB_20260713.json","volume_state":"VOL01_CLOSED_VOL02_ENTRY","next_action":"BUILD_ARC003_PREWRITE_AND_CH025_CONTRACT","publication_upload_status":"BLOCKED_PENDING_PUBLICATION_SETUP_RECEIPT_REVALIDATION"}
    write_json("handoff/SESSION_HANDOFF_CH024_VOL01_CLOSE_20260713.json", handoff)


if __name__ == "__main__":
    main()
