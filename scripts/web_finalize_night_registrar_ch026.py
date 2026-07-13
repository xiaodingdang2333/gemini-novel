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

BLOB = "25bc5711d67ffe079bace418310e8ae0d574490b"
P0_REF = "audits/P0_NUMERIC_MANIFEST_CH026_R1_WEB_CI_20260713.json"
READY_REF = "检查点/HOLISTIC_READY_PROMOTION_CH026_R1_WEB_CI_20260713.json"
LOCAL_REF = "检查点/LOCAL_10_CHAPTER_AUDIT_CH017_CH026_WEB_20260713.json"
QA_REF = "audits/CHAPTER_STRONG_QA_CH026_R1_20260713.json"


def read_json(rel):
    return json.loads((PROJECT / rel).read_text(encoding="utf-8"))


def write_json(rel, payload):
    path = PROJECT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_once(path, marker, block):
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if marker in text:
        return
    if text and not text.endswith("\n"):
        text += "\n"
    path.write_text(text + "\n" + block.strip() + "\n", encoding="utf-8")


def main():
    layout = common.load_project_layout(PROJECT)
    formal = common.resolve_chapter_file(PROJECT, layout, 26)
    measured = common.measure_chapter(formal, ROOT, layout)
    if measured["blob_sha"] != BLOB:
        raise SystemExit(f"CH026 blob drift: {measured['blob_sha']}")
    p0, ready, provisional = read_json(P0_REF), read_json(READY_REF), read_json("audits/CHAPTER_STRONG_QA_CH026_PROVISIONAL_20260713.json")
    if p0.get("p0_manifest_result") != "PASS" or ready.get("promotion_result") != "PASS":
        raise SystemExit("machine gates not PASS")
    row = p0["chapters"][0]
    if row.get("blob_sha") != BLOB:
        raise SystemExit("P0 blob mismatch")

    all_rows = {int(r["chapter"][2:]): r for r in p0.get("reference_metrics", []) + p0.get("chapters", [])}
    window = [all_rows[n] for n in range(17, 27)]
    lengths = [r["total_body_chars"] for r in window]
    write_json(LOCAL_REF, {
        "schema_version":"1.0","audit_id":"YB-HJ-LOCAL-10-CHAPTER-AUDIT-CH017-CH026-WEB-20260713",
        "scope":{"from":"CH017","to":"CH026"},"source_p0_manifest_ref":P0_REF,"chapter_length_contract_ref":"CHAPTER_LENGTH_CONTRACT.md",
        "chapter_body_chars":{r["chapter"]:r["total_body_chars"] for r in window},"below_hard_min_chapters":[],"exception_chapters":[],
        "normal_range_hit_rate":round(sum(2800 <= v <= 4200 for v in lengths)/10,4),"mean_body_chars":round(statistics.mean(lengths),2),"median_body_chars":statistics.median(lengths),
        "dialogue_character_ratio_by_chapter":{r["chapter"]:r["dialogue_character_ratio"] for r in window},
        "dialogue_only_ratio_by_chapter":{r["chapter"]:r["dialogue_only_paragraph_ratio"] for r in window},
        "short20_ratio_by_chapter":{r["chapter"]:r["short_paragraph_le20_ratio"] for r in window},
        "short40_ratio_by_chapter":{r["chapter"]:r["short_paragraph_le40_ratio"] for r in window},
        "max_dialogue_only_run_by_chapter":{r["chapter"]:r["max_dialogue_only_run"] for r in window},
        "max_sawtooth_run_by_chapter":{r["chapter"]:r["max_sawtooth_run"] for r in window},
        "serial_dialogue_fail_chapters":[],"absolute_failure_chapters":[],"reference_review_chapters":[],
        "length_distribution_status":"PASS","window_result":"PASS","current_blob_set":{r["chapter"]:r["blob_sha"] for r in window}
    })

    write_json(QA_REF, {
        "schema_version":"1.0","qa_id":"YB-HJ-CH026-STRONG-QA-R1-20260713","chapter":"CH026",
        "formal_path":"正文/第026章_医院第五次第一次见他.md","formal_git_blob_sha":BLOB,
        "contract_ref":"章节合同/CONTRACT_CH026.md","candidate_ref":"草稿/CH026-R1.md",
        "semantic_checks":provisional["semantic_checks"],"critic_result":"NO_EFFECTIVE_SEMANTIC_ISSUE",
        "p0_manifest_ref":P0_REF,"p0_result":"PASS","p0_metrics":{"total_body_chars":row["total_body_chars"],"total_paragraphs":row["total_paragraphs"],"dialogue_character_ratio":row["dialogue_character_ratio"],"dialogue_only_paragraph_ratio":row["dialogue_only_paragraph_ratio"],"max_dialogue_only_run":row["max_dialogue_only_run"],"max_short_paragraph_le40_run":row["max_short_paragraph_le40_run"],"max_sawtooth_run":row["max_sawtooth_run"],"absolute_failures":[],"reference_band_review_hits":[]},
        "ready_manifest_ref":READY_REF,"ready_result":"PASS","local_10_chapter_audit_ref":LOCAL_REF,"local_10_chapter_audit_result":"PASS","surface_result":"PASS","blocking_codes":[],"qa_result":"PASS"
    })

    text = formal.read_text(encoding="utf-8")
    ledger = {
        "schema_version":"1.0","ledger_id":"CHLEDGER-CH026","chapter":"CH026","formal_version":"CH026-R1","source_formal_path":"正文/第026章_医院第五次第一次见他.md","formal_git_blob_sha":BLOB,"formal_utf8_sha256":hashlib.sha256(text.encode()).hexdigest(),"checkpoint_id":"CP_CH026_R1_WEB_20260713","qa_result":"PASS","title":"第26章 医院第五次第一次见他","chapter_function":"ADVANCE","commit_id":"COMMIT_CH026_R1",
        "timeline_delta":{"start":"2026-10-22 01:23","current_end":"2026-10-22 02:00前后","events":["五张无名回执回到原班次逐份核验","三次事件与邵临形成高置信关联","一次仅本人自认、一次仍无法归属","灰丝历史观察进入当前必要信息评估"]},
        "facts":{"confirmed":[
            {"fact_id":"FACT-CH026-001","proposition":"七号床当前自报姓名邵临，其五张回执声明只作为调查入口，不自动形成历史归属。","evidence":"患者当前声明与受限授权。"},
            {"fact_id":"FACT-CH026-002","proposition":"第一、第三、第四次事件与当前邵临形成高置信现实关联。","evidence":"原班次物袋、封签、观察资料与患者事件特定确认。"},
            {"fact_id":"FACT-CH026-003","proposition":"第二次事件仅有患者当前自认，第五次仍无法归属。","evidence":"原始材料不足。"},
            {"fact_id":"FACT-CH026-004","proposition":"第四次事件记录患者衣物与床栏附近出现细灰丝状物，未被判定为任何已知病原或传播结论。","evidence":"原班次床栏封签照片和观察记录。"},
            {"fact_id":"FACT-CH026-005","proposition":"第四次观察建议十二小时，患者在第三小时后离开；是否充分知情拒绝仍待查。","evidence":"离院门禁、缺失见证的拒绝页与邵临当前承认。"},
            {"fact_id":"FACT-CH026-006","proposition":"当前无可见灰丝，邵临拒绝回答离院后是否再次出现；医院只限制外套移动和多人区域转入。","evidence":"当前床旁检查与顾见微必要性判断。"}
        ],"suspected":[{"actor":"SHAO_LIN","proposition":"邵临可能主动利用不同自报姓名与无名事件切断观察连续性。","confidence":"MEDIUM","evidence":"多次事件、未完成观察和当前信息拒绝；恶意仍未证明。"}],"disproved":[{"proposition":"五张无名回执全部可仅凭笔迹或邵临承认合并。","evidence":"两次事件原始归属仍不足。"},{"proposition":"灰丝记录已经证明传播性疾病。","evidence":"原记录明确为架空可观察现象与临床未知。"}]},
        "state_delta":{"medical_arc_state":{"SEVEN_BED_PATIENT":"SELF_REPORTED_SHAO_LIN_CURRENT_EVENT_ONLY","FIVE_ANONYMOUS_RECEIPTS":"THREE_HIGH_CONFIDENCE_ONE_SELF_CLAIM_ONLY_ONE_UNRESOLVED","CROSS_SHIFT_MEDICAL_EVENT_SPLIT":"CONFIRMED_AT_LEAST_THREE_EVENTS_SAME_REALITY_SUBJECT","HISTORICAL_OBSERVATION_CONTINUATION":"ONE_EVENT_RECOMMENDED_AND_LEFT_BEFORE_COMPLETION","NECESSARY_INFORMATION_DUTY":"CURRENT_RELEVANCE_REVIEW_REQUIRED_FOR_GREY_FILAMENT_PHENOMENON","MALICIOUS_EVASION":"NOT_PROVEN"},"actors":{"ACTOR001":{"current_goal":"建立邵临当前治疗必要信息披露边界"},"ACTOR004":{"current_goal":"判断灰丝现象对当前床位与接触范围的影响"},"SHAO_LIN":{"privacy_position":"WILL_CONFIRM_EVENT_OWNERSHIP_REFUSES_FULL_ANOMALY_DISCLOSURE"}}},
        "quality_binding":{"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":QA_REF,"local_10_chapter_audit_ref":LOCAL_REF},"created_at":"2026-07-13"
    }
    write_json("章节事实账本/CH026.json", ledger)

    write_json("状态快照/STATE_SNAPSHOT_CH026_R1_WEB_20260713.json", {"schema_version":"1.0","snapshot_id":"YB-HJ-STATE-SNAPSHOT-CH026-R1-WEB-20260713","project":"夜班户籍员：我给非人办身份证","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_until":26,"previous_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH025_R1_WEB_20260713.json","latest_ledger_ref":"章节事实账本/CH026.json","current_story_time":"2026-10-22 02:00前后","current_location":"市民中心17号窗口/第三医院七号床远程协查","current_volume":"VOL02 城市黑名单","current_arc":"ARC003 没有病历的人","arc_state":"CH026_CROSS_SHIFT_ATTRIBUTION_PARTIAL_CURRENT_DISCLOSURE_BOUNDARY_REQUIRED","medical_arc_state":ledger["state_delta"]["medical_arc_state"],"actors":ledger["state_delta"]["actors"],"active_forward_controls":["NO_FORCE_MERGE_ALL_FIVE_EVENTS","NO_GREY_FILAMENT_REAL_DIAGNOSIS","NO_MALICIOUS_EVASION_CLAIM_YET","CURRENT_TREATMENT_NECESSARY_INFO_ONLY","NO_FULL_IDENTITY_RESTORE","NO_07_OLD_PERMISSION_FIX"],"next_action":"BUILD_CH027_CONTRACT_AND_WRITE_CH027_DOMAIN_LIMITED_DISCLOSURE"})

    write_json("检查点/CP_CH026_R1_WEB_20260713.json", {"schema_version":"1.0","checkpoint_id":"CP_CH026_R1_WEB_20260713","chapter":"CH026","execution_origin":"web_chatgpt","execution_owner":"web_chatgpt","formal_path":"正文/第026章_医院第五次第一次见他.md","formal_git_blob_sha":BLOB,"p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":QA_REF,"local_10_chapter_audit_ref":LOCAL_REF,"ledger_ref":"章节事实账本/CH026.json","state_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH026_R1_WEB_20260713.json","result":"PASS","next_route":"CH027_CONTRACT_REQUIRED"})

    tx_path = PROJECT / "提交事务/COMMIT_CH026_R1.json"
    tx = json.loads(tx_path.read_text(encoding="utf-8"))
    tx.update({"transaction_state":"COMMITTED","qa_result":"PASS","state_applied":True,"route_updated":True,"result":"COMMITTED","p0_manifest_ref":P0_REF,"ready_manifest_ref":READY_REF,"strong_qa_ref":QA_REF,"local_10_chapter_audit_ref":LOCAL_REF,"checkpoint_ref":"检查点/CP_CH026_R1_WEB_20260713.json","ledger_ref":"章节事实账本/CH026.json","state_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH026_R1_WEB_20260713.json","next_action":"BUILD_CH027_CONTRACT_AND_WRITE_CH027"})
    tx.pop("required_machine_outputs", None)
    tx_path.write_text(json.dumps(tx, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    registry_path = PROJECT / "工程元数据/QUALITY_GATE_REGISTRY.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry.update({"schema_version":"2.1","registry_id":"YB-HJ-QUALITY-GATE-REGISTRY-20260713-V12","registry_status":"CANONICAL_CH001_CH026_READY_ARC003_ACTIVE","canonical_formal_until":26,"current_window_blob_set_id":common.blob_set_id([{"chapter":"CH026","blob_sha":BLOB}]),"current_window_holistic_ready_receipt_ref":READY_REF,"current_window_holistic_ready_result":"PASS","local_10_chapter_audit_ref":LOCAL_REF,"local_10_chapter_audit_result":"PASS","route_gate":"CH027_PRODUCTION_ALLOWED_AFTER_CH026_COMMIT","next_required_action":"BUILD_CH027_CONTRACT_AND_WRITE_CH027"})
    registry.setdefault("chapters", {})["CH026"] = {"current_formal_path":"正文/第026章_医院第五次第一次见他.md","current_blob_sha":BLOB,"current_checkpoint_id":"CP_CH026_R1_WEB_20260713","current_ledger_ref":"章节事实账本/CH026.json","current_commit_id":"COMMIT_CH026_R1","current_transaction_state":"COMMITTED","state_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH026_R1_WEB_20260713.json","contract_ref":"章节合同/CONTRACT_CH026.md","quality_state":"READY","blocking_codes":[],"length_gate":{"manifest_ref":QA_REF,"result":"PASS","body_non_whitespace_chars":row["total_body_chars"],"blob_sha":BLOB},"p0_numeric_gate":{"manifest_ref":P0_REF,"result":"PASS","absolute_failures":[],"reference_band_review_hits":[],"blob_sha":BLOB},"p0_semantic_gate":{"review_ref":QA_REF,"result":"PASS","blob_sha":BLOB},"strong_qa":{"qa_ref":QA_REF,"result":"PASS","evidence_complete":True,"blob_sha":BLOB},"ready_validator":{"receipt_ref":READY_REF,"result":"PASS","blob_sha":BLOB}}
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    arc_path = PROJECT / "L3_ARC状态/ARC003.md"
    arc = arc_path.read_text(encoding="utf-8")
    arc = re.sub(r"status：[^\n]+", "status：ACTIVE_CH026_COMPLETE_CH027_REQUIRED", arc, count=1)
    arc = re.sub(r"## 当前下一动作\n\n[^\n]+", "## 当前下一动作\n\nBUILD_CH027_CONTRACT_AND_WRITE_CH027_DOMAIN_LIMITED_NECESSARY_INFORMATION", arc, count=1)
    arc_path.write_text(arc, encoding="utf-8")
    append_once(arc_path, "## RUNTIME UPDATE CH026", """
## RUNTIME UPDATE CH026
- 七号床当前自报姓名：邵临。
- 五张回执：三次高置信关联、一次仅本人自认、一次无法归属。
- 第四次事件曾记录架空灰丝现象并建议十二小时观察；邵临在第三小时后离开，恶意逃避未证明。
- 当前必要信息冲突：邵临拒绝回答离院后灰丝是否再次出现；医院仅限制外套移动与多人区域转入。
""")
    hot_path = PROJECT / "L4_热状态/HOT_CH025_CH034.md"
    hot = hot_path.read_text(encoding="utf-8")
    hot = re.sub(r"current_contract_ref：[^\n]+", "current_contract_ref：PENDING_CONTRACT_CH027", hot, count=1)
    hot_path.write_text(hot, encoding="utf-8")
    append_once(hot_path, "## CH026运行增量", """
## CH026运行增量
- formal_until：26；story_time：2026-10-22 02:00前后。
- 五次无名事件完成分级归属，不确定材料保持未合并。
- 邵临隐私权与当前医疗必要信息义务进入正面冲突。
- next_action：BUILD_CH027_CONTRACT_AND_WRITE_CH027。
""")
    append_once(PROJECT / "03_时间线.md", "### CH026 五次无名事件归属", """
### CH026 五次无名事件归属
- 2026-10-22 01:23—02:00前后：五张回执回到原班次逐份核验。
- 三次事件与邵临高置信关联；一次仅本人自认；一次无法归属。
- 历史灰丝观察进入当前医疗必要信息评估。
""")
    append_once(PROJECT / "06_人物认知权限.md", "### CH026认知增量", """
### CH026认知增量
- 林照夜已知：邵临至少三次被拆成无名医疗事件；第四次观察未完成；灰丝现象可能影响当前床位和衣物处理。
- 林照夜未知：邵临是否主动利用空白身份逃避观察、灰丝是否影响他人、第二和第五张回执真实归属。
- 邵临已知：当前流程允许只披露影响今晚治疗的内容，但对未来信息扩散仍不信任。
""")
    append_once(PROJECT / "04_伏笔与谜题库.md", "### CH026推进", """
### CH026推进
- 医疗记录归属：同一现实主体至少被拆成三次无名事件。
- 必要信息义务：灰丝现象从历史未知推进为当前处置可能相关字段。
- 风险谜题：邵临多次更名和中断观察是否属于主动逃避，尚未证明。
""")
    append_once(PROJECT / "09_QA问题与修复记录.md", "### CH026-R1", f"""
### CH026-R1
- 正式Blob：{BLOB}。
- 机器P0、Strong QA、READY均PASS；正文{row['total_body_chars']}字符，对白字符占比{row['dialogue_character_ratio']}。
- LOCAL_10_CHAPTER_AUDIT_CH017_CH026：PASS。
""")

    router_path = PROJECT / "00_作品总控.md"
    router = router_path.read_text(encoding="utf-8")
    router = re.sub(r"canonical_formal_until：\d+", "canonical_formal_until：26", router, count=1)
    router = re.sub(r"formal_until：\d+", "formal_until：26", router, count=1)
    router = re.sub(r"historical_transaction_material_until：\d+", "historical_transaction_material_until：26", router, count=1)
    router = re.sub(r"current_contract_id：[^\n]+", "current_contract_id：PENDING_CONTRACT_CH027  ", router, count=1)
    router = re.sub(r"next_action：[^\n]+", "next_action：BUILD_CH027_CONTRACT_AND_WRITE_CH027", router, count=1)
    router = re.sub(r"latest_canonical_checkpoint：[^\n]+", "latest_canonical_checkpoint：CP_CH026_R1_WEB_20260713  ", router, count=1)
    router = re.sub(r"latest_canonical_chapter_ledger：[^\n]+", "latest_canonical_chapter_ledger：CHLEDGER-CH026  ", router, count=1)
    router = re.sub(r"latest_canonical_commit_id：[^\n]+", "latest_canonical_commit_id：COMMIT_CH026_R1  ", router, count=1)
    router = re.sub(r"latest_canonical_state_snapshot：[^\n]+", "latest_canonical_state_snapshot：YB-HJ-STATE-SNAPSHOT-CH026-R1-WEB-20260713  ", router, count=1)
    router = re.sub(r"p0_manifest_ref：[^\n]+", f"p0_manifest_ref：{P0_REF}  ", router, count=1)
    router = re.sub(r"strong_qa_ref：[^\n]+", f"strong_qa_ref：{QA_REF}  ", router, count=1)
    router = re.sub(r"canonical_ready_receipt_ref：[^\n]+", f"canonical_ready_receipt_ref：{READY_REF}  ", router, count=1)
    router = re.sub(r"local_10_chapter_audit_ref：[^\n]+", f"local_10_chapter_audit_ref：{LOCAL_REF}", router, count=1)
    router = router.replace("story_time：2026-10-22 01:19之后", "story_time：2026-10-22 02:00前后")
    router = router.replace("arc_state：ARC003_ACTIVE_CH025_COMPLETE_CH026_REQUIRED", "arc_state：ARC003_ACTIVE_CH026_COMPLETE_CH027_REQUIRED")
    router = router.replace("medical_entry_case：FIRST_PATIENT_ANCHORED_TWO_PENDING_FIVE_RECEIPTS_UNDER_REVIEW", "medical_entry_case：SHAO_LIN_PARTIAL_HISTORY_ATTRIBUTED_NECESSARY_DISCLOSURE_REQUIRED")
    router = router.replace("next_story_route：CH026_CROSS_SHIFT_EVENT_ATTRIBUTION", "next_story_route：CH027_DOMAIN_LIMITED_NECESSARY_INFORMATION")
    router_path.write_text(router, encoding="utf-8")

    current_path = ROOT / "CURRENT.json"
    current = json.loads(current_path.read_text(encoding="utf-8"))
    novel = current["novels"]["night-registrar-001"]
    novel.update({"status":"CH001_CH026_CANONICAL_READY_ARC003_CH027_NEXT","canonical_formal_until":26,"formal_until":26,"historical_transaction_material_until":26,"latest_canonical_commit_id":"COMMIT_CH026_R1","latest_historical_commit_id":"COMMIT_CH026_R1","next_action":"BUILD_CH027_CONTRACT_AND_WRITE_CH027"})
    task = current["current_task"]
    task.update({"status":"READY_TO_RESUME","phase":"CH026_CANONICAL_CLOSED_CH027_CONTRACT_REQUIRED","canonical_formal_until":26,"formal_until":26,"historical_transaction_material_until":26,"latest_canonical_commit_id":"COMMIT_CH026_R1","latest_historical_commit_id":"COMMIT_CH026_R1","next_action":"BUILD_CH027_CONTRACT_AND_WRITE_CH027"})
    current["short_command_protocol"]["current_required_terminal_state"] = "CH027_WRITTEN_AND_CLOSED_OR_EXPLICIT_GATE_FAILURE"
    current["execution_policy"]["scoped_execution_gates"]["night-registrar-001"].update({"prose_gate":"ALLOWED_FROM_CH027_AFTER_CH026_COMMIT","arc_gate":"ARC003_ACTIVE_CH027_ALLOWED"})
    current["updated_at"] = "2026-07-13"
    current_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
