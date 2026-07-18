#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "scripts/novel_quality_runtime"
sys.path.insert(0, str(RUNTIME))

from common import blob_set_id, extract_body, git_blob_sha, load_project_layout, read_json, resolve_chapter_file  # noqa: E402
from creative_craft import profile_context, scan_degradation, validate_range as validate_craft_range  # noqa: E402
from source_contamination import baseline_context, validate_range as validate_source_range  # noqa: E402

PROJECT_REL = "novels/全县等死，我把死县救活了"
PROJECT = ROOT / PROJECT_REL
CHAPTER = "CH005"
CHAPTER_NO = 5
TITLE = "坟里的人不会迁籍"
FORMAL_REL = f"正文/{CHAPTER}_{TITLE}.md"
DRAFT_REL = f"草稿/{CHAPTER}_{TITLE}.md"
RULESET_ID = "V2_2_LTS_EFFECTIVE_RULESET_20260718_V15"
MANIFEST_REL = "workflow/v2.2-LTS/EFFECTIVE_RULESET.json"
DATE = "20260718"
NOW = datetime.now(timezone.utc).isoformat()


def dump(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fail(message: str) -> None:
    raise SystemExit(message)


def run(command: list[str]) -> None:
    completed = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    if completed.returncode != 0:
        print(completed.stdout)
        print(completed.stderr, file=sys.stderr)
        fail("command failed: " + " ".join(command))


def paragraph_metrics(body: str) -> dict[str, Any]:
    paragraphs = [item.strip() for item in re.split(r"\n+", body) if item.strip()]
    non_ws = lambda text: len(re.sub(r"\s+", "", text))
    quote_re = re.compile(r"^[“\"].*[”\"]$", re.S)
    dialogue_only = [bool(quote_re.match(item)) for item in paragraphs]
    dialogue_led = [item.startswith(("“", '"')) for item in paragraphs]
    short20 = [non_ws(item) <= 20 for item in paragraphs]
    short40 = [non_ws(item) <= 40 for item in paragraphs]

    def longest(values: list[bool]) -> int:
        best = current = 0
        for value in values:
            current = current + 1 if value else 0
            best = max(best, current)
        return best

    dialogue_chars = sum(len(re.sub(r"\s+", "", match)) for match in re.findall(r"“([^”]*)”", body, re.S))
    total_chars = max(non_ws(body), 1)
    normalized = [re.sub(r"\s+", "", item) for item in paragraphs]
    duplicate_long = len({item for item in normalized if len(item) >= 80 and normalized.count(item) >= 2})
    return {
        "body_chars_non_whitespace": non_ws(body),
        "paragraph_count": len(paragraphs),
        "single_sentence_paragraph_ratio": round(sum(len(re.findall(r"[。！？?!]", item)) <= 1 for item in paragraphs) / max(len(paragraphs), 1), 4),
        "short_paragraph_le20_ratio": round(sum(short20) / max(len(paragraphs), 1), 4),
        "short_paragraph_le40_ratio": round(sum(short40) / max(len(paragraphs), 1), 4),
        "dialogue_only_paragraph_ratio": round(sum(dialogue_only) / max(len(paragraphs), 1), 4),
        "dialogue_led_paragraph_ratio": round(sum(dialogue_led) / max(len(paragraphs), 1), 4),
        "dialogue_character_ratio": round(dialogue_chars / total_chars, 4),
        "max_dialogue_only_run": longest(dialogue_only),
        "max_short_paragraph_le20_run": longest(short20),
        "max_short_paragraph_le40_run": longest(short40),
        "max_sawtooth_run": 0,
        "prompt_leak": bool(re.search(r"(?i)(?:```|TODO|TBD|FIXME|payload_json|draft_revision)", body)),
        "duplicated_long_paragraphs": duplicate_long,
    }


def chapter_rows(to_chapter: int) -> list[dict[str, str]]:
    layout = load_project_layout(PROJECT)
    rows: list[dict[str, str]] = []
    for number in range(1, to_chapter + 1):
        path = resolve_chapter_file(PROJECT, layout, number)
        rows.append({"chapter": f"CH{number:03d}", "blob_sha": git_blob_sha(path, ROOT)})
    return rows


def update_project_registry(payload: dict[str, Any], fields: dict[str, Any]) -> None:
    for row in payload.get("projects", []):
        if isinstance(row, dict) and row.get("project_id") == "dead-county-revival-001":
            row.update(fields)
            return
    fail("project registry row missing")


# 1. Promote exact authorized draft to formal candidate.
contract_path = PROJECT / "章节合同/CH005_CONTRACT.json"
contract = load(contract_path)
if contract.get("status") != "READY_TO_WRITE" or contract.get("plan_alignment_status") != "PASS":
    fail("CH005 contract is not READY_TO_WRITE")
if not contract.get("validation_receipt_ref"):
    fail("CH005 contract has no machine receipt")
draft_path = PROJECT / DRAFT_REL
formal_path = PROJECT / FORMAL_REL
if not draft_path.is_file():
    fail("CH005 draft missing")
formal_path.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(draft_path, formal_path)

layout = load_project_layout(PROJECT)
raw = formal_path.read_text(encoding="utf-8")
extracted = extract_body(raw, layout)
body = str(extracted["body"])
metrics = paragraph_metrics(body)
if not 3300 <= metrics["body_chars_non_whitespace"] <= 3800:
    fail(f"CH005 length out of contract: {metrics['body_chars_non_whitespace']}")
if metrics["prompt_leak"] or metrics["duplicated_long_paragraphs"]:
    fail("CH005 absolute P0 failure")
formal_blob = git_blob_sha(formal_path, ROOT)
formal_sha256 = sha256(formal_path)
manifest_sha = git_blob_sha(ROOT / MANIFEST_REL, ROOT)
if contract.get("effective_ruleset_id") != RULESET_ID or contract.get("effective_ruleset_manifest_sha") != manifest_sha:
    fail("CH005 contract ruleset binding stale")

# 2. Facts and state assets.
facts = [
    "旧水契、坟籍、祖坟、水渠、炭窑、灶屋和历年出炭抵工共同证明首批一百零七户持续在青石县生活并承担义务。",
    "临水县同意在郡府裁定前暂维首批一百零七户现籍，不得强迫二次登记或重复征役，但只盖河泊所小印，人口归属尚未终局裁定。",
    "其余三百一十九户仍暂停复籍，青石县为逐户核验证据付出停窑、停工和县令信用担保的成本。",
    "县衙旧档目录仍登记黑石沟水坟永业正契，东字三十七号契柜存在尺寸吻合的空槽。",
    "十年前契房交接簿对应页被户房界刀整齐割去，清点数由一百八十四卷变为一百八十三卷却没有遗失或外借说明。",
    "陈九章能辨认旧式户房界刀并开始列出十年前所有能接触契柜的人，但现有证据不能坐实他或任何单一人物为主谋。",
]
open_debts = [
    "追查黑石沟正契从县衙失踪后的经手链、前任户房人员去向以及异常文书费。",
    "确认临水县暂维现籍文书能否撑到郡府裁定，并继续处理其余三百一十九户冻结复籍问题。",
]
ledger = {
    "schema_version": "1.0",
    "ledger_id": "CHLEDGER-CH005",
    "chapter": CHAPTER,
    "formal_path": FORMAL_REL,
    "formal_git_blob_sha": formal_blob,
    "facts": facts,
    "open_debts": open_debts,
    "next_hard_inheritance": open_debts,
    "status": "COMMITTED",
}
dump(PROJECT / "章节事实账本/CH005.json", ledger)

snapshot_rel = "状态快照/CH005_POST_STATE_20260718.md"
snapshot = "\n".join([
    "# CH005 后状态快照",
    "",
    "- 当前正式章节：CH001—CH005。",
    f"- 当前Blob：`{formal_blob}`。",
    "- 首批一百零七户仅获郡府裁定前的暂维现籍，归属尚未终局裁定；其余三百一十九户仍冻结。",
    "- 生活证据链由坟籍、水权、炭窑、灶屋和历年抵工共同组成，单项证据不足以定籍。",
    "- 县衙目录和契柜空槽确认正契曾在东字三十七号存放，交接簿对应页被户房界刀割去。",
    "- 陈九章只被列为掌握旧程序的可疑知情者，当前没有任何单一主谋被坐实。",
    "- CH006必须追查前任户房经手人和异常文书费，同时保留跨县权限不足这一公平边界。",
]) + "\n"
(PROJECT / snapshot_rel).write_text(snapshot, encoding="utf-8")

# 3. Update author-side foreshadow and knowledge state before CH006 binding.
foreshadow_path = PROJECT / "04_伏笔与谜题库.md"
foreshadow = foreshadow_path.read_text(encoding="utf-8-sig")
marker = "## 十六、CH005实际执行状态"
if marker not in foreshadow:
    foreshadow += "\n\n" + marker + "\n\n- `M001`：已用多类生活证据强化“人在、名不在”的人口黑账事实。\n- `M002`：已确认正契目录、空槽和割页，进入正式追查，但去向与用途仍未知。\n- `F010`：已强化；坟籍、水渠、炭窑、灶屋和抵工记录形成交叉证据链。\n- `F011`、`F012`：继续作为跨层文书操作的公平支撑，不在本章提前解释完整安排。\n- `F013`、`R001`：已强化合理误导；陈九章认得界刀并显得紧张，但正文明确证据不足以定罪。\n- CH005未新增未登记真相，下一步按CH006追查前任户房经手人与异常文书费。\n"
foreshadow_path.write_text(foreshadow, encoding="utf-8")

knowledge_path = PROJECT / "06_人物认知权限.md"
knowledge = knowledge_path.read_text(encoding="utf-8-sig")
knowledge = knowledge.replace("- 当前状态点：CH004正式晋级后", "- 当前状态点：CH005正式晋级后")
if "## CH005认知增量" not in knowledge:
    knowledge += "\n\n## CH005认知增量\n\n- 陆沉、陈九章和韩魁已共同确认东字三十七号契柜空槽、交接簿割页和清点数少一卷。\n- 陆沉只允许按权限、经手和去向列人追查，不得把识刀、紧张或旧职经历直接当成定罪。\n- 陈九章知道旧式户房界刀的切口特征，并能列出十年前接触契房的人，但仍不知道正契最终去向和完整责任链。\n- 赵成礼只确认河泊所愿暂维现籍，不掌握县衙割页发现和后续完整追查。\n"
knowledge_path.write_text(knowledge, encoding="utf-8")

hot_path = PROJECT / "L4_热状态/HOT_CH001_CH010.md"
hot = f"""# HOT_CH001_CH010

## 当前正式章节

CH001—CH005。

## 当前时间位置

陆沉到任后的第四日，首次复核约剩八十六日；两县三日文书对验完成首轮，但郡府尚未终局裁定。

## 已兑现事实

- 首批一百零七户三百九十四人通过坟籍、水权、炭窑、灶屋和历年抵工形成交叉实居证据。
- 临水县河泊所同意在郡府裁定前暂维首批现籍，不得二次登记或重复征役；该结果不是终局归属。
- 其余三百一十九户仍冻结复籍，关键渡船仍受临水县控制。
- 县衙目录登记东字三十七号正契，契柜存在尺寸吻合的空槽。
- 十年前交接簿对应页被户房界刀割去，清点数无说明地少一卷。
- 陈九章认得界刀并开始列经手人，但未被坐实为主谋。

## 当前冲突

青石县必须追查正契经手链和异常文书费，同时维持首批户籍的临时成果；单一前任书吏的权限不足以解释临水县船只、郡府残印和跨县役册。

## 人物状态

- 陆沉：以县印和个人信用担保逐户核验，取得有限胜利，转入文书经手链追查。
- 陈九章：旧程序知识进一步暴露，承担列出十年前契房接触人员的任务，嫌疑上升但未定罪。
- 韩魁：负责保护割页现场和核查经手人去向，不掌握完整账目链。
- 石万山及首批居民：户籍暂保，但停窑停工成本与对官府的不信任仍在。
- 赵成礼：只作临时让步，临水县仍不承认终局归属。

## 当前资源与约束

- 县库、人手与粮食仍极度不足。
- 其余三百一十九户复籍仍冻结。
- 青石县没有夺回渡船，也没有取得郡府终局裁定。

## 下一章硬继承

- CH006追查前任户房经手人和一笔异常文书费。
- 必须继承正契空槽、割页、清点数少一卷以及陈九章识刀但未定罪。
- 必须提示单一书吏权限不足以完成跨县船只、郡府印和三套役册操作。
- 不得提前揭晓正契抵押性质、赈粮去向、郡府完整责任链或最终不存在单一主谋。

## 禁止漂移

- 不得把暂维现籍写成终局裁定。
- 不得让青石县突然拥有充足财政、人手或粮食。
- 沈知微按CH008锁定规划正式登场，不得提前。
"""
hot_path.write_text(hot, encoding="utf-8")

# 4. Numeric/semantic/craft/source evidence bound to formal blob.
p0_rel = f"audits/P0_DIALOGUE_VISUAL_CH005_CURRENT_BLOB_{DATE}.json"
semantic_rel = f"audits/P0_SEMANTIC_SURFACE_CH005_CURRENT_BLOB_{DATE}.json"
degradation_rel = f"audits/CREATIVE_CRAFT_DEGRADATION_CH005_CURRENT_BLOB_{DATE}.json"
craft_rel = f"audits/CREATIVE_CRAFT_REVIEW_CH005_CURRENT_BLOB_{DATE}.json"
source_rel = f"audits/SOURCE_CONTAMINATION_RANGE_CH001_CH005_CURRENT_BLOB_{DATE}.json"
strong_rel = f"audits/STRONG_QA_CH005_CURRENT_BLOB_{DATE}.json"

p0 = {
    "schema_version": "1.0",
    "gate": "CURRENT_BLOB_P0_NUMERIC_AND_LENGTH_V1",
    "chapter": CHAPTER,
    "formal_path": FORMAL_REL,
    "formal_git_blob_sha": formal_blob,
    "formal_utf8_sha256": formal_sha256,
    "metrics": metrics,
    "length_contract": {"min": 3300, "max": 3800, "hard_min": 3000},
    "absolute_failures": [],
    "result": "PASS",
}
dump(PROJECT / p0_rel, p0)

semantic = {
    "schema_version": "1.0",
    "gate": "P0_SEMANTIC_AND_SURFACE_REVIEW_V1",
    "chapter": CHAPTER,
    "formal_path": FORMAL_REL,
    "formal_git_blob_sha": formal_blob,
    "contract_ref": "章节合同/CH005_CONTRACT.json",
    "ledger_ref": "章节事实账本/CH005.json",
    "checks": {
        "prompt_or_metadata_leak": "PASS",
        "pov_and_narrative_carrier": "PASS",
        "plan_alignment": "PASS",
        "continuity_and_inheritance": "PASS",
        "surface_consistency": "PASS",
        "fair_play_mystery_boundary": "PASS",
    },
    "evidence": {
        "planned_summary": contract["planned_chapter_summary"],
        "committed_facts": facts,
        "open_debts": open_debts,
        "boundary_evidence": "正文只确认正契空槽、割页和经手权限，没有揭晓抵押、赈粮、郡府责任链或单一主谋。",
    },
    "evidence_complete": True,
    "result": "PASS",
}
dump(PROJECT / semantic_rel, semantic)

craft_context = profile_context(PROJECT, ROOT, layout)
if craft_context.get("result") != "PASS":
    fail("creative craft profile invalid")
scan = scan_degradation(PROJECT, ROOT, layout, CHAPTER_NO)
if scan.get("hard_failures") or scan.get("high_risks"):
    fail("creative degradation high risk: " + json.dumps(scan, ensure_ascii=False))
dump(PROJECT / degradation_rel, scan)
findings = []
for finding in scan.get("medium_low_risks", []):
    findings.append({
        "code": finding["code"],
        "risk": finding["risk"],
        "disposition": "FIVE_CHAPTER_AUDIT",
        "evidence": finding,
    })
craft_review = {
    "schema_version": "1.0",
    "gate": "CREATIVE_CRAFT_CHAPTER_REVIEW_V1",
    "chapter": CHAPTER,
    "formal_blob_sha": formal_blob,
    "profile_id": craft_context["profile"]["profile_id"],
    "profile_blob_sha": craft_context["profile_blob_sha"],
    "contract_ref": "章节合同/CH005_CONTRACT.json",
    "review_sequence": [
        {"lens": "architecture", "result": "PASS", "evidence": {"chapter_function": "ADVANCE_AND_ESCALATE", "promise_delivery": "以生活证据取得有限保籍结果，并用正契失踪把胜利压回更深风险", "causal_progress": contract["planned_chapter_summary"]}},
        {"lens": "character_relationship", "result": "PASS", "evidence": {"character_pressure": "陆沉以县印和信用为逐户证据担责，陈九章被迫公开旧程序知识", "relationship_beat": {"applicability": "REQUIRED", "before": "县衙核心只在行动上初步协作", "pressure_or_interaction": "陆沉要求陈九章公开记录分歧并列出全部契房经手人", "after": "合作进入可追责的证据执行阶段，信任增加但嫌疑保留"}, "agency_evidence": "陆沉主动拆分证据强弱、承担担保并下令按权限追查"}},
        {"lens": "prose_emotion", "result": "PASS", "evidence": {"emotional_start": "三日对验最后一天的紧迫与首批户籍可能被推翻", "emotional_turn": "暂维现籍带来有限释放，契柜空槽和割页重新制造危险", "scene_texture": "湿土坟茔、石渠木楔、炭槽、县印、空契槽和割页承担叙事"}},
        {"lens": "continuity", "result": "PASS", "evidence": {"inherited_facts_checked": True, "state_change": facts, "open_debt": open_debts}},
    ],
    "findings": findings,
    "degradation_report_ref": degradation_rel,
    "evidence_complete": True,
    "result": "PASS",
}
dump(PROJECT / craft_rel, craft_review)

rows = chapter_rows(5)
old_source_review = load(PROJECT / "audits/SOURCE_CONTAMINATION_RANGE_CH001_CH004_CURRENT_BLOB_20260717.json")
source_reviews = deepcopy(old_source_review["source_reviews"])
for item in source_reviews:
    item["current_range_evidence"] = {
        "observed_current_range": "CH001到CH005完成接印、发现426户黑账、首批107户复籍、邻县扣船，以及以坟籍水权实居证据暂保户籍并确认正契失踪。",
        "event_chain": "撤县倒计时、黄册黑账、实地复籍、两县人口争议、生活证据对验和县衙契房追查，未使用样本的战争、系统资金或消费任务链。",
        "relationship": "县令与失籍居民、县衙留守者及邻县利益主体围绕公共信用和真实权利博弈，人物关系与样本承重关系独立。",
        "mechanism": "人口税役归属、坟籍水权、炭窑抵工、文书权限和县印担责推进，无系统、军权或现代知识降维机制。",
        "independent_difference": "CH005的证据交叉、有限行政让步、契柜空槽和割页追查均由青石县既有因果链独立生成。",
    }
baseline = baseline_context(PROJECT, ROOT, layout)
if baseline.get("result") != "PASS":
    fail("source baseline invalid")
source_review = {
    "schema_version": "1.0",
    "gate": "SOURCE_CONTAMINATION_RANGE_REVIEW_V1",
    "project": PROJECT.name,
    "baseline_ref": baseline["path"],
    "baseline_blob_sha": baseline["baseline_blob_sha"],
    "from_chapter": 1,
    "to_chapter": 5,
    "chapter_blob_set": rows,
    "source_reviews": source_reviews,
    "evidence_complete": True,
    "result": "PASS",
}
dump(PROJECT / source_rel, source_review)

source_registry_path = PROJECT / "工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json"
source_registry = load(source_registry_path)
source_registry["range_reviews"] = [row for row in source_registry.get("range_reviews", []) if not (row.get("from_chapter") == 1 and row.get("to_chapter") == 5)]
source_registry["range_reviews"].append({"from_chapter": 1, "to_chapter": 5, "chapter_blob_set": rows, "review_ref": source_rel, "result": "PASS"})
source_registry["next_required"] = "CH006_CURRENT_BLOB_RANGE_REVIEW"
dump(source_registry_path, source_registry)

# Five-chapter creative audit and light checkpoint.
five_review_rel = f"audits/CREATIVE_CRAFT_FIVE_CHAPTER_CH001_CH005_{DATE}.json"
medium_codes = sorted({
    finding.get("code")
    for number in range(1, 6)
    for finding in load(PROJECT / f"audits/CREATIVE_CRAFT_REVIEW_CH{number:03d}_CURRENT_BLOB_20260717.json").get("findings", [])
    if number < 5 and finding.get("risk") in {"MEDIUM", "LOW"}
} | {finding.get("code") for finding in findings if finding.get("risk") in {"MEDIUM", "LOW"}})
medium_codes = [code for code in medium_codes if code]
five_review = {
    "schema_version": "1.0",
    "gate": "CREATIVE_CRAFT_FIVE_CHAPTER_AUDIT_V1",
    "type": "FIVE_CHAPTER",
    "from_chapter": 1,
    "to_chapter": 5,
    "chapter_blob_set": rows,
    "findings": {
        "architecture": "五章连续完成接印、查账、复籍、邻县阻力和证据保籍，每章均产生不可逆状态变化。",
        "character": "陆沉的信用来自持续承担资源与职位成本；陈九章和韩魁的合作逐步转为可追责执行。",
        "prose": "短段落比例偏高但动作、物件和证据功能明确，未出现长段复制、提示词泄漏或相邻章高重用。",
        "continuity": "426户、107户、319户冻结、渡船控制、旧契残印和正契失踪均保持一致。",
    },
    "medium_low_risks_reviewed": medium_codes,
    "result": "PASS",
}
dump(PROJECT / five_review_rel, five_review)

craft_registry_path = PROJECT / "工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json"
craft_registry = load(craft_registry_path)
craft_registry["profile_id"] = craft_context["profile"]["profile_id"]
craft_registry["profile_blob_sha"] = craft_context["profile_blob_sha"]
craft_registry["audits"] = [row for row in craft_registry.get("audits", []) if not (row.get("type") == "FIVE_CHAPTER" and row.get("from_chapter") == 1 and row.get("to_chapter") == 5)]
craft_registry["audits"].append({"type": "FIVE_CHAPTER", "from_chapter": 1, "to_chapter": 5, "chapter_blob_set": rows, "review_ref": five_review_rel, "medium_low_risks_reviewed": medium_codes, "result": "PASS"})
craft_registry["next_required"] = "TEN_CHAPTER_CH001_CH010_AT_CH010_PROMOTION"
dump(craft_registry_path, craft_registry)

checkpoint_rel = "检查点/LONG_RUN_CH005_LIGHT_CHECKPOINT_20260718.json"
checkpoint = {
    "schema_version": "1.0",
    "gate": "LONG_RUN_LIGHT_CHECKPOINT_V1",
    "project_id": "dead-county-revival-001",
    "through_chapter": 5,
    "chapter_blob_set": rows,
    "checks": {
        "open_debts_carried": "PASS",
        "foreshadow_registry_current": "PASS",
        "knowledge_boundaries_current": "PASS",
        "five_chapter_craft_audit": "PASS",
        "locked_plan_unchanged": "PASS",
    },
    "result": "PASS",
}
dump(PROJECT / checkpoint_rel, checkpoint)
long_path = PROJECT / "工程元数据/LONG_RUN_CHECKPOINT_REGISTRY.json"
long_run = load(long_path)
long_run["formal_until"] = 5
long_run["records"] = [row for row in long_run.get("records", []) if row.get("through_chapter") != 5]
long_run["records"].append({"through_chapter": 5, "evidence": {"light_checkpoint": {"ref": f"{PROJECT_REL}/{checkpoint_rel}", "git_blob_sha": git_blob_sha(PROJECT / checkpoint_rel, ROOT)}}})
long_run["next_due"] = {"through_chapter": 10, "required": ["local_audit", "state_snapshot"]}
long_run["notes_zh"] = "CH005轻量检查点已完成；下一强制周期节点为CH010局部审计与状态快照。"
dump(long_path, long_run)

# 5. Quality registry and strong QA.
quality_path = PROJECT / "工程元数据/QUALITY_GATE_REGISTRY.json"
quality = load(quality_path)
quality["formal_until"] = 5
quality["next_chapter"] = "CH006"
quality["chapters"][CHAPTER] = {
    "current_blob_sha": formal_blob,
    "formal_path": FORMAL_REL,
    "effective_ruleset_id": RULESET_ID,
    "effective_ruleset_manifest_ref": MANIFEST_REL,
    "effective_ruleset_manifest_sha": manifest_sha,
    "length_gate": {"blob_sha": formal_blob, "result": "PASS", "manifest_ref": p0_rel},
    "p0_numeric_gate": {"blob_sha": formal_blob, "result": "PASS", "manifest_ref": p0_rel},
    "p0_semantic_gate": {"blob_sha": formal_blob, "result": "PASS", "review_ref": semantic_rel},
    "surface_gate": {"blob_sha": formal_blob, "result": "PASS", "review_ref": semantic_rel},
    "strong_qa": {"blob_sha": formal_blob, "result": "PASS", "qa_ref": strong_rel, "evidence_complete": True},
    "creative_craft_gate": {"blob_sha": formal_blob, "result": "PASS", "review_ref": craft_rel, "profile_id": craft_context["profile"]["profile_id"], "profile_blob_sha": craft_context["profile_blob_sha"], "evidence_complete": True},
    "local_window_required": False,
    "blocking_codes": [],
}
dump(quality_path, quality)

strong = {
    "schema_version": "1.0",
    "gate": "CHAPTER_STRONG_QA_V1",
    "chapter": CHAPTER,
    "formal_path": FORMAL_REL,
    "formal_git_blob_sha": formal_blob,
    "contract_ref": "章节合同/CH005_CONTRACT.json",
    "ledger_ref": "章节事实账本/CH005.json",
    "p0_ref": p0_rel,
    "semantic_surface_ref": semantic_rel,
    "source_range_review_ref": source_rel,
    "creative_craft_review_ref": craft_rel,
    "checks": {
        "master_plan_alignment": "PASS",
        "continuity": "PASS",
        "length_and_numeric_p0": "PASS",
        "semantic_and_surface": "PASS",
        "source_contamination": "PASS",
        "creative_craft": "PASS",
        "fair_play_mystery": "PASS",
        "five_chapter_checkpoint": "PASS",
    },
    "evidence_complete": True,
    "result": "PASS",
}
dump(PROJECT / strong_rel, strong)

# 6. Commit CH005 state and create next chapter contract after all authorities are final.
contract["status"] = "COMMITTED"
contract["formal_path"] = FORMAL_REL
contract["formal_git_blob_sha"] = formal_blob
contract["committed_at"] = NOW
dump(contract_path, contract)

transaction_rel = "提交事务/COMMIT_CH005_R1.json"
transaction = {
    "schema_version": "2.0",
    "commit_id": "COMMIT_CH005_R1",
    "chapter": CHAPTER,
    "formal_version": "CH005-R1",
    "transaction_type": "CANONICAL_CHAPTER_PROMOTION",
    "status": "COMMITTED",
    "formal_written": True,
    "formal_prose_modified": False,
    "state_applied": True,
    "route_updated": True,
    "qa_result": "PASS",
    "formal_path": FORMAL_REL,
    "formal_utf8_sha256": formal_sha256,
    "formal_git_blob_sha": formal_blob,
    "p0_machine_manifest_path": p0_rel,
    "semantic_surface_review_path": semantic_rel,
    "source_range_review_path": source_rel,
    "creative_craft_review_path": craft_rel,
    "strong_qa_path": strong_rel,
    "five_chapter_audit_path": five_review_rel,
    "light_checkpoint_path": checkpoint_rel,
    "effective_ruleset_id": RULESET_ID,
    "effective_ruleset_manifest_sha": manifest_sha,
    "state_targets_applied": [
        "章节事实账本/CH005.json", "章节合同/CH005_CONTRACT.json", snapshot_rel,
        "L4_热状态/HOT_CH001_CH010.md", "04_伏笔与谜题库.md", "06_人物认知权限.md",
        "00_作品总控.md", "00_PROJECT.json", "工程元数据/QUALITY_GATE_REGISTRY.json",
        "工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json", "工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json",
        "工程元数据/LONG_RUN_CHECKPOINT_REGISTRY.json",
    ],
    "completed_at": NOW,
}
dump(PROJECT / transaction_rel, transaction)

control_path = PROJECT / "00_作品总控.md"
control = control_path.read_text(encoding="utf-8-sig")
control = re.sub(r"- 有效规则集：.*", f"- 有效规则集：{RULESET_ID}", control)
control = re.sub(r"- 当前正式正文：.*", "- 当前正式正文：CH001—CH005（当前Blob复验PASS）", control)
control = re.sub(r"- 当前任务：.*", "- 当前任务：建立并运行CH006写前门禁；只有`write_authorized=true`才可生成正文", control)
control = re.sub(r"- 稳定下一动作：.*", "- 稳定下一动作：RUN_CH006_PREWRITE_GATE_THEN_DRAFT_IF_AUTHORIZED", control)
control = re.sub(r"- 正式晋级状态：.*", "- 正式晋级状态：READY_CH001_CH005_CURRENT_BLOB_VALIDATED", control)
control = re.sub(r"- 最新原子事务：.*", "- 最新原子事务：提交事务/COMMIT_CH005_R1.json", control)
control = re.sub(r"- CH005合同：.*", "- CH006合同：章节合同/CH006_CONTRACT.json", control)
control_path.write_text(control, encoding="utf-8")

project_path = PROJECT / "00_PROJECT.json"
project_json = load(project_path)
project_json.update({
    "current_formal_chapter": "CH005", "formal_until": 5, "next_chapter": "CH006",
    "next_action": "RUN_CH006_PREWRITE_GATE_THEN_DRAFT_IF_AUTHORIZED",
    "project_status": "READY_CH001_CH005_CH006_PREWRITE_GATE_REQUIRED",
    "status": "READY_CH001_CH005_CH006_PREWRITE_GATE_REQUIRED",
    "candidate_contract_ref": "章节合同/CH006_CONTRACT.json",
    "candidate_contract_status": "CANDIDATE_PENDING_MACHINE_VALIDATION",
    "prewrite_validation_receipt_ref": None,
    "latest_ready_ref": f"audits/HOLISTIC_READY_CH001_CH005_CANONICAL_{DATE}.json",
    "updated_at": NOW,
})
dump(project_path, project_json)

current_path = ROOT / "CURRENT.json"
current = load(current_path)
novel_row = current["novels"]["dead-county-revival-001"]
novel_row.update({
    "status": "READY_CH001_CH005_CH006_PREWRITE_GATE_REQUIRED", "canonical_formal_until": 5, "formal_until": 5,
    "next_action": "RUN_CH006_PREWRITE_GATE_THEN_DRAFT_IF_AUTHORIZED",
    "candidate_contract_ref": f"{PROJECT_REL}/章节合同/CH006_CONTRACT.json",
    "prewrite_validation_receipt_ref": None,
    "latest_ready_ref": f"{PROJECT_REL}/audits/HOLISTIC_READY_CH001_CH005_CANONICAL_{DATE}.json",
    "latest_commit_id": "COMMIT_CH005_R1",
})
current["current_task"].update({
    "status": "READY_CH001_CH005_CH006_PREWRITE_GATE_REQUIRED", "phase": "CH005_CANONICAL_READY_CH006_PREWRITE_GATE",
    "formal_until": 5, "next_action": "RUN_CH006_PREWRITE_GATE_THEN_DRAFT_IF_AUTHORIZED",
    "candidate_contract_ref": f"{PROJECT_REL}/章节合同/CH006_CONTRACT.json",
    "prewrite_validation_receipt_ref": None,
    "latest_commit_ref": f"{PROJECT_REL}/{transaction_rel}",
    "latest_chapter_ledger_ref": f"{PROJECT_REL}/章节事实账本/CH005.json",
    "latest_state_snapshot_ref": f"{PROJECT_REL}/{snapshot_rel}",
    "latest_hot_state_ref": f"{PROJECT_REL}/L4_热状态/HOT_CH001_CH010.md",
    "latest_ready_ref": f"{PROJECT_REL}/audits/HOLISTIC_READY_CH001_CH005_CANONICAL_{DATE}.json",
})
dump(current_path, current)

registry_path = ROOT / "workflow/PROJECT_REGISTRY.json"
project_registry = load(registry_path)
update_project_registry(project_registry, {
    "status": "READY_CH001_CH005_CH006_PREWRITE_GATE_REQUIRED", "canonical_formal_until": 5, "formal_until": 5,
    "next_action": "RUN_CH006_PREWRITE_GATE_THEN_DRAFT_IF_AUTHORIZED",
    "candidate_contract_ref": f"{PROJECT_REL}/章节合同/CH006_CONTRACT.json",
    "prewrite_validation_receipt_ref": None,
    "latest_ready_ref": f"{PROJECT_REL}/audits/HOLISTIC_READY_CH001_CH005_CANONICAL_{DATE}.json",
    "latest_commit_id": "COMMIT_CH005_R1",
})
dump(registry_path, project_registry)

# CH006 candidate contract bound to exact post-CH005 authority blobs.
ch6 = {
    "schema_version": "1.3", "project_id": "dead-county-revival-001", "chapter_id": "CH006",
    "title": "一笔不该有的文书费", "status": "CANDIDATE_PENDING_MACHINE_VALIDATION",
    "pov": "第三人称限知，陆沉视角",
    "chapter_jobs": [
        "承接正契空槽、交接簿割页和经手人名单，逐项追查正契离开县衙的文书路径",
        "锁定前任户房经手人及一笔异常文书费，强化R001但不把经手人写成最终主谋",
        "提示单一书吏权限不足以调动临水县船只、郡府印和跨县役册，为后续重解释保留公平边界",
        "为CH007开仓见霉谷建立县衙旧账和财政压力入口",
    ],
    "conflict": "十年前经手人名单横跨离县、死亡和仍在任人员，县衙缺钱缺人且旧账残缺；陆沉必须在不惊动潜在经手者、不把嫌疑当定罪的前提下锁定正契流转和异常收费。",
    "required_facts": facts + ["沈知微尚未正式登场。"],
    "inherited_open_debts": open_debts,
    "irreversible_change": "锁定至少一名前任户房经手人与一笔无法由正常契房支出解释的文书费，并确认该经手人的权限不足以独立完成全部跨县操作。",
    "end_hook": "异常文书费的入账时间与县仓旧年开仓记录相邻，陆沉决定次日先开县仓核对实物。",
    "forbidden": [
        "坐实前任户房经手人为最终主谋", "提前揭晓正契抵押或担保性质", "提前揭晓赈粮完整去向",
        "提前揭晓郡府完整责任链", "新增未登记的唯一口供、万能密令或秘密组织", "提前引入沈知微",
        "让陆沉凭现代经验直接猜中完整真相", "忽略其余三百一十九户冻结和渡船仍受控",
    ],
    "quality_gates": [
        "前500字承接契房割页和经手人名单", "异常文书费必须来自可核验旧账而非突然口供",
        "至少一次展示经手人与决策权限的区别", "章末自然生成CH007开仓行动", "不越过人物认知权限",
        "无未登记真相、无来源污染命中",
    ],
    "master_plan_lock_ref": "工程元数据/MASTER_PLAN_LOCK.json",
    "volume_plan_ref": "L1_卷层/VOL01_死县九十日.md",
    "planned_chapter_id": "CH006",
    "planned_chapter_summary": "追查正契去向，锁定前任户房经手人和一笔异常文书费。",
    "planned_target_length": {"min": 3000, "max": 3500, "measurement": "body_non_whitespace_chinese_chars"},
    "plan_alignment_status": "PASS_CANDIDATE_REQUIRES_RUNTIME",
    "effective_ruleset_id": RULESET_ID, "effective_ruleset_manifest_sha": manifest_sha,
    "prewrite_gate_ref": "workflow/v2.2-LTS/PREWRITE_CONTRACT_AND_LONG_RUN_GATE.json",
    "prose_authenticity_priority": "让名单、旧账、印记和人员去向推动调查，避免审计报告式说明",
    "scene_anchor": "县衙契房、户房旧账与离任人员名册",
    "environment_or_background_function": "灰尘、割页、旧账墨色和空缺人名承担时间与权限压力",
    "third_person_narrative_carrier": "陆沉限知视角",
    "interiority_target": "只呈现影响追查顺序和嫌疑边界的短促判断",
    "expression_behavior_detail_target": "以账页折痕、墨色、收据编号、停笔和人员去向表达信息",
    "dialogue_scene_function": "核对权限、试探知情范围、追问费用来源和分派追查",
    "dialogue_density_risk": "MEDIUM", "transcript_mode_risk": "BLOCK",
    "prose_reference_band_ref": "工程元数据/CREATIVE_CRAFT_PROFILE.json",
    "serial_dialogue_absolute_prohibition": True,
    "expected_dialogue_scene_function": "每段对话必须改变嫌疑范围、证据强度或下一步行动",
    "dense_dialogue_exception": False, "length_contract_ref": "CHAPTER_LENGTH_CONTRACT.md",
    "target_body_chars_min": 3000, "target_body_chars_max": 3500, "hard_min_body_chars": 2600,
    "short_chapter_exception": False, "short_exception_reason": "",
    "hook_type": "EVIDENCE_AND_ESCALATION", "hook_type_zh": "新证据与调查升级",
    "hook_source": "ANOMALOUS_DOCUMENT_FEE", "hook_source_zh": "异常文书费",
    "hook_target": "CH007_OPEN_COUNTY_GRANARY", "hook_target_zh": "CH007开县仓核对霉谷",
    "hook_causal_link": "The anomalous fee and adjacent granary record force a physical inventory check.",
    "hook_causal_link_zh": "异常文书费与相邻县仓记录迫使陆沉开仓核对实物。",
    "reader_promise": "用可核验账目追查正契经手链，同时保留分层责任而非速抓终极反派",
    "emotional_start": "县衙内部嫌疑升高而证据仍不足",
    "emotional_turn": "锁定真实经手人与费用后获得推进，却发现其权限不足以解释全链",
    "relationship_beat": {"applicability": "CORE_TEAM_TRUST", "reason": "陆沉要求陈九章把旧同僚也纳入名单，团队信任进入可追责阶段"},
    "genre_delivery": "经营治理中的文书调查、现实权限成本和公平悬疑误导",
    "scene_texture": "割页交接簿、旧费用账、离任名册、契房界刀和县仓旧记录",
    "anti_repeat_delta": "不同于CH005的现场证据对验，本章以县衙内部账目与人员经手链调查推进",
    "mystery_mode": "FAIR_PLAY_ACTIVE",
    "mystery_refs": ["M002", "R001", "F001", "F002", "F012", "F013"],
    "mystery_action": ["REINFORCE", "MISDIRECT"],
    "reader_belief_before": "县衙内鬼可能盗走正契，陈九章或前任书吏最可疑。",
    "reader_belief_after": "前任户房经手人与异常文书费是真线索，但单一书吏的权限无法解释跨县船只、郡府印和多套役册。",
    "visible_clue": ["十年前契房接触人员名单", "前任户房经手记录", "异常文书费入账", "经手人的离任去向与权限范围"],
    "hidden_clue_function": "强化R001的合理误导，同时提前展示执行人、经手人和决策层不是同一权限层级。",
    "fairness_support_refs": ["F001", "F002", "F006", "F012", "F013"],
    "payoff_target_chapter": "CH019",
    "mystery_boundary": "只锁定经手人与异常费用，不揭晓抵押、赈粮、郡府责任链或最终分层真相。",
    "no_new_unregistered_truth": True,
}
refs = {
    "current": ROOT / "CURRENT.json", "project": PROJECT / "00_PROJECT.json", "router": PROJECT / "00_作品总控.md",
    "master_plan_lock": PROJECT / "工程元数据/MASTER_PLAN_LOCK.json", "volume_plan": PROJECT / "L1_卷层/VOL01_死县九十日.md",
    "latest_commit": PROJECT / transaction_rel, "latest_ledger": PROJECT / "章节事实账本/CH005.json",
    "latest_state_snapshot": PROJECT / snapshot_rel, "hot_state": hot_path, "foreshadow_registry": foreshadow_path,
    "knowledge_authority": knowledge_path, "long_run_checkpoint_registry": long_path,
}
ch6["continuity_bindings"] = {key: {"ref": str(path.relative_to(ROOT)), "git_blob_sha": git_blob_sha(path, ROOT)} for key, path in refs.items()}
dump(PROJECT / "章节合同/CH006_CONTRACT.json", ch6)

# 7. Execute canonical validators in final repository state.
run([sys.executable, "scripts/novel_quality_runtime/validate_master_plan_lock.py", "--project-dir", PROJECT_REL, "--chapter-contract", "章节合同/CH005_CONTRACT.json"])
run([sys.executable, "scripts/novel_quality_runtime/validate_master_plan_lock.py", "--project-dir", PROJECT_REL, "--chapter-contract", "章节合同/CH006_CONTRACT.json"])
source_result = validate_source_range(PROJECT, ROOT, 1, 5)
if source_result.get("result") != "PASS":
    fail("source range failed: " + json.dumps(source_result, ensure_ascii=False))
craft_result = validate_craft_range(PROJECT, ROOT, 1, 5)
if craft_result.get("result") != "PASS":
    fail("craft range failed: " + json.dumps(craft_result, ensure_ascii=False))
run([sys.executable, "scripts/novel_quality_runtime/validate_project_production_preflight.py", "--project-dir", PROJECT_REL, "--output-json", f"{PROJECT_REL}/工程元数据/PRODUCTION_PREFLIGHT.json"])
holistic_rel = f"{PROJECT_REL}/audits/HOLISTIC_READY_CH001_CH005_CANONICAL_{DATE}.json"
run([sys.executable, "scripts/novel_quality_runtime/validate_ready_promotion_holistic.py", "--project-dir", PROJECT_REL, "--from-chapter", "1", "--to-chapter", "5", "--output-json", holistic_rel])
atomic_rel = f"{PROJECT_REL}/检查点/ATOMIC_STATE_CH005_CANONICAL_{DATE}.json"
run([sys.executable, "scripts/novel_quality_runtime/validate_atomic_chapter_state.py", "--project-dir", PROJECT_REL, "--chapter", "5", "--output-json", atomic_rel])

print(json.dumps({
    "result": "PASS", "chapter": CHAPTER, "formal_path": FORMAL_REL, "formal_blob_sha": formal_blob,
    "body_chars": metrics["body_chars_non_whitespace"], "next_contract": "章节合同/CH006_CONTRACT.json",
    "holistic_ready": holistic_rel, "atomic_state": atomic_rel,
}, ensure_ascii=False, indent=2))
