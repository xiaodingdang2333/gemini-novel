#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
sys.path.insert(0, str(ROOT / "scripts/novel_quality_runtime"))
import common  # noqa: E402

BLOB = "fca428bccc37a8ae7342d4155d53d72339783f32"
RULESET_ID = "V2_2_LTS_EFFECTIVE_RULESET_20260713_V5"
RULESET_SHA = "ba80c79746a820f314477d9739867cde1dab2bac"
P0_REF = "audits/P0_NUMERIC_MANIFEST_CH022_R1_WEB_CI_20260713.json"
READY_REF = "检查点/HOLISTIC_READY_PROMOTION_CH022_R1_WEB_CI_20260713.json"
QA_REF = "audits/CHAPTER_STRONG_QA_CH022_R1_20260713.json"

def read_json(rel):
    return json.loads((PROJECT / rel).read_text(encoding="utf-8"))

def append_once(path, marker, block):
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if marker in text:
        return
    if text and not text.endswith("\n"):
        text += "\n"
    path.write_text(text + "\n" + block.strip() + "\n", encoding="utf-8")

def main():
    layout = common.load_project_layout(PROJECT)
    measured = common.measure_chapter(common.resolve_chapter_file(PROJECT, layout, 22), ROOT, layout)
    if measured["blob_sha"] != BLOB:
        raise SystemExit(f"CH022 blob drift: {measured['blob_sha']}")
    p0, ready, qa, tx = read_json(P0_REF), read_json(READY_REF), read_json(QA_REF), read_json("提交事务/COMMIT_CH022_R1.json")
    if p0.get("p0_manifest_result") != "PASS" or ready.get("promotion_result") != "PASS":
        raise SystemExit("machine gates not PASS")
    if qa.get("qa_result") != "PASS" or qa.get("formal_git_blob_sha") != BLOB:
        raise SystemExit("strong QA not bound")
    if tx.get("transaction_state") != "COMMITTED" or tx.get("formal_git_blob_sha") != BLOB:
        raise SystemExit("transaction not committed")
    target = next(row for row in p0["chapters"] if row["chapter"] == "CH022")

    registry_path = PROJECT / "工程元数据/QUALITY_GATE_REGISTRY.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry.update({
        "schema_version":"1.8",
        "registry_id":"YB-HJ-QUALITY-GATE-REGISTRY-20260713-V9",
        "branch":"main",
        "effective_ruleset_id":RULESET_ID,
        "effective_ruleset_manifest_ref":"workflow/v2.2-LTS/EFFECTIVE_RULESET.json",
        "effective_ruleset_manifest_sha":RULESET_SHA,
        "registry_status":"CANONICAL_CH001_CH022_READY",
        "canonical_formal_until":22,
        "production_ready":True,
        "current_window_blob_set_id":common.blob_set_id([{"chapter":"CH022","blob_sha":BLOB}]),
        "current_window_holistic_ready_receipt_ref":READY_REF,
        "current_window_holistic_ready_result":"PASS",
        "route_gate":"CH023_PRODUCTION_ALLOWED_AFTER_ARC002_CLOSE",
        "next_required_action":"BUILD_CH023_CONTRACT_AND_WRITE_CH023",
    })
    registry.setdefault("chapters", {})["CH022"] = {
        "current_formal_path":"正文/第022章_她只接三趟车，系统却先查了她家.md",
        "current_blob_sha":BLOB,
        "current_checkpoint_id":"CP_CH022_R1_WEB_20260713",
        "current_ledger_ref":"章节事实账本/CH022.json",
        "current_commit_id":"COMMIT_CH022_R1",
        "current_transaction_state":"COMMITTED",
        "state_snapshot_ref":"状态快照/STATE_SNAPSHOT_CH022_R1_WEB_20260713.json",
        "contract_ref":"章节合同/CONTRACT_CH022.md",
        "quality_state":"READY",
        "blocking_codes":[],
        "length_gate":{"manifest_ref":QA_REF,"result":"PASS","body_non_whitespace_chars":target["total_body_chars"],"blob_sha":BLOB},
        "p0_numeric_gate":{"manifest_ref":P0_REF,"result":"PASS","absolute_failures":[],"reference_band_review_hits":[],"blob_sha":BLOB},
        "p0_semantic_gate":{"review_ref":QA_REF,"result":"PASS","blob_sha":BLOB},
        "surface_gate":{"manifest_ref":QA_REF,"result":"PASS","blob_sha":BLOB},
        "strong_qa":{"qa_ref":QA_REF,"result":"PASS","evidence_complete":True,"blob_sha":BLOB},
        "ready_validator":{"receipt_ref":READY_REF,"result":"PASS","blob_sha":BLOB},
        "effective_ruleset_id":RULESET_ID,
        "effective_ruleset_manifest_sha":RULESET_SHA,
    }
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    arc_path = PROJECT / "L3_ARC状态/ARC002.md"
    text = arc_path.read_text(encoding="utf-8")
    text = re.sub(r"status：[^\n]+", "status：CLOSED_CH022_PAYOFF_COMPLETE", text, count=1)
    text = re.sub(r"## 当前下一动作\n\n[^\n]+", "## 当前下一动作\n\nARC002_CLOSED_HANDOFF_TO_CH023_VOL01_AFTERMATH", text, count=1)
    arc_path.write_text(text, encoding="utf-8")
    append_once(arc_path, "## RUNTIME UPDATE CH022", """
## RUNTIME UPDATE CH022
- THREE_LAST_TRAINS_CASE：CLOSED_RECLASSIFIED_AS_REMOTE_ROUTE_REPLAY_SETTLEMENT_POLLUTION。
- IDENTITY_COPY_ALLEGATION：DISPROVED_FOR_CURRENT_CASE。
- ACTOR001_TEMP_ABNORMAL_INTAKE_FILING：ACTIVE_SINGLE_CASE_MINIMUM_FACT_SET，编号TAI-LJ-2026-1021。
- HISTORICAL_RESPONSIBILITY_INHERITANCE：DENIED；SAME_SOURCE_AUTO_PUSH：DISABLED。
- ACTOR002_07_LINK：HIGH_ASSOCIATION_PLUS_RULE_SPLIT_CALIBRATION_CAPABILITY；完整旧职级与冻结责任仍未知。
- ACTOR001_ACTOR002_CONFLICT：CORESIDENCE_INTEREST_CONFLICT_REQUIRES_INDEPENDENT_SIGNATURE。
- ARC002：CLOSED；CH023进入VOL01制度余波。
""")

    hot_path = PROJECT / "L4_热状态/HOT_CH011_CH022.md"
    text = hot_path.read_text(encoding="utf-8")
    text = re.sub(r"current_contract_ref：[^\n]+", "current_contract_ref：CONTRACT_CH022", text, count=1)
    text = re.sub(r"status：[^\n]+", "status：CLOSED_CH022", text, count=1)
    hot_path.write_text(text, encoding="utf-8")
    append_once(hot_path, "## CH022运行增量", """
## CH022运行增量
- formal_until：22。
- story_time：2026-10-21 10:13之后。
- ARC002：CLOSED。
- 身份复制指控：本案已排除，改列旧路线索引远程重放造成的结算污染。
- TAI-LJ-2026-1021：单案临时异常受理资格已生效；不继承历史行为责任，不自动推送同源对象。
- 林照夜交通担保镜像限制仍在；祁妄无新交通权限。
- 同住标签触发利益关联复核，后续涉及祁妄必须增加独立责任签字。
- next_action：BUILD_CH023_CONTRACT_AND_WRITE_CH023。
""")

    append_once(PROJECT / "03_时间线.md", "### CH022 责任边界审核与ARC002闭合", """
### CH022 责任边界审核与ARC002闭合
- 2026-10-21 09:12—10:13：TAI-LJ-2026-1021完成最小事实集责任边界审核。
- 三趟车独立责任意见排除本案身份复制，案件改列为旧路线索引远程重放造成的现行结算污染。
- 单案临时异常受理资格生效，不继承历史行为责任，不开启同源自动推送。
- 同住核验标签触发利益关联复核，涉及祁妄的后续受理必须增加独立责任签字。
""")
    append_once(PROJECT / "06_人物认知权限.md", "### CH022认知增量", """
### CH022认知增量
- 林照夜已知：来源证据保留、历史行为责任继任与同源自动推送可拆开审核；07签名能触发责任规则拆分；她取得的是单案临时资格。
- 林照夜未知：07为何拥有高于普通来源说明人的校正级别、当前是否有人主动利用重试机制、二〇一九年身份受理端为何未签闭合。
- 祁妄已知：同住标签使自己成为林照夜当前利益关联对象，后续受理必须有第三方独立签字。
""")
    append_once(PROJECT / "04_伏笔与谜题库.md", "### CH022推进", """
### CH022推进
- MAIN-001/旧路线索引：身份复制指控在本案被排除，远程兼容重放与结算污染成为正式分类。
- AUD-LJ-07：新增“可触发旧责任规则拆分”的校正能力疑点；完整旧职级仍未揭晓。
- 临时异常受理资格：TAI-LJ-2026-1021生效，但限定为单案最小事实集。
- 同住标签：从现实居住依据推进为受理利益关联冲突，CH023需解决独立签字与资格延续。
""")
    append_once(PROJECT / "09_QA问题与修复记录.md", "### CH022-R1", f"""
### CH022-R1
- 当前正式Blob：{BLOB}。
- 章节功能：PAYOFF+CLOSE，完成ARC002闭环并建立CH023制度余波入口。
- 当前Blob机器P0、Strong QA、READY均PASS；事务COMMIT_CH022_R1闭合。
- 正文非空白字符：{target["total_body_chars"]}；段落：{target["total_paragraphs"]}；对白字符占比：{target["dialogue_character_ratio"]}。
""")
    append_once(PROJECT / "L2_分卷状态/VOL01.md", "## CH022运行闭合", """
## CH022运行闭合
- ARC002《三趟末班地铁》于CH022闭合。
- TAI-LJ-2026-1021单案临时异常受理资格已生效。
- CH023—CH024进入资格、交通限制、同住利益冲突与VOL02入口条件的制度余波。
""")

if __name__ == "__main__":
    main()
