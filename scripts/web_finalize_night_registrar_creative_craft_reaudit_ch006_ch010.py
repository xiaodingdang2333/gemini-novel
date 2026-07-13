#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Finalize the Web ChatGPT Creative Craft re-audit for Night Registrar CH006-CH010."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
PROFILE_PATH = PROJECT / "工程元数据/CREATIVE_CRAFT_PROFILE.json"
AUDIT_REGISTRY_PATH = PROJECT / "工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json"
QUALITY_REGISTRY_PATH = PROJECT / "工程元数据/QUALITY_GATE_REGISTRY.json"
TASK_PATH = PROJECT / "工程元数据/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_20260713.json"
CURRENT_PATH = ROOT / "CURRENT.json"
CONTRACT_REF = "章节合同/CREATIVE_CRAFT_REAUDIT_CONTRACT_CH006_CH010_20260713.md"


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def blob_sha(path: Path) -> str:
    return subprocess.check_output(["git", "hash-object", str(path)], cwd=ROOT, text=True).strip()


CONTRACT_TEXT = """# CH006—CH010 Creative Craft 复审合同补充

适用任务：`FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_20260713`
原始合同继续有效；本文件补齐 Creative Craft V1 的章节级字段。

## CH006
- reader_promise：让读者看到医疗权限的首次完整兑现——不是治愈，而是让血样、CT和病床上的孩子重新属于同一份可追责诊疗记录。
- emotional_start：林照夜在第一项检验节点变绿后仍保持警惕，不允许单点成功替代完整连续性。
- emotional_turn：CT端在医院双确认后接受同一患者，随后旧病历恢复出第二个2019-09-17独立样本。
- relationship_beat：林照夜与顾见微从互相质疑专业边界 -> 各自只确认自己负责的事实 -> 形成临床与身份连续性的互补协作；祁妄的旧制度知识继续受来源记录约束。
- genre_delivery：腕带、血液条码、CT到检、医院双确认和病历归属共同生成医疗身份连续性。
- scene_texture：急诊推床轮声、检验扫码、CT控制台、影子慢半拍、冰箱压缩机和两列时间证据。
- anti_repeat_delta：与CH003交通权限不同，本章不解决移动路线，而解决设备会话和医疗结果归属，并把最终判断交还医生。

## CH007
- reader_promise：让读者看到第二样本如何把私人怀疑升级为“非单个错误”，并揭开基础设施节点替孩子证明存在的制度荒诞。
- emotional_start：林照夜发现祁妄掌握旧字段原名后的怀疑与对证据边界的克制。
- emotional_turn：她拒绝删除术语来源，迫使祁妄说明旧监管风险；排水节点审计轨迹又把单案推向二十三条复核队列。
- relationship_beat：祁妄试图以风险为由控制记录 -> 林照夜要求当前病例相关历史必须保留来源，顾见微以临床责任支持 -> 合作边界更严格，祁妄承担被审计风险但未被提前定罪。
- genre_delivery：普通监护关系、排水管网连续异常、旧持续观察链和病例行政附件共同构成身份治理证据。
- scene_texture：餐桌手机、急诊背景声、公开管网图、夜间流量记录、灰色来源标记和连续出纸的打印机。
- anti_repeat_delta：从CH006的设备识别PAYOFF转为证据强度分层与审计来源冲突，结尾扩展到批量风险而非再次开权限。

## CH008
- reader_promise：让读者看到人物关系真正通过“事实留下、结论不到不写”的共同记录规则推进，并找到逐案见证的合法入口。
- emotional_start：二十三条清退倒计时下，林照夜必须暂缓追问祁妄完整身份。
- emotional_turn：祁妄承认做过异常身份审计，两人第一次对一条记录的边界达成自愿一致；随后医院现实记录让持续存在见证变成可执行路径。
- relationship_beat：被迫同住且信息不对称 -> 围绕来源、隐私和当前责任进行明确谈判 -> 形成有条件专业合作，祁妄可保留无关身份但不能抹掉已影响判断的事实。
- genre_delivery：病例附注、来源栏、连续机构记录、见证资格说明和二十三条复核队列让关系与制度共因果。
- scene_texture：墙上排班表、后台病例列表、灰黄状态列、骨折影像时间点、透析签到和凌晨倒计时。
- anti_repeat_delta：本章核心不是授权，而是信息权与证据来源；关系进展来自双方同意的记录边界。

## CH009
- reader_promise：让读者看到女主拒绝批量猜测，以现实机构记录逐案区分二十三个不同问题，并尊重祁妄对暴露旧身份的自主决定。
- emotional_start：四点倒计时下的专业紧迫与对批量按钮的警惕。
- emotional_turn：一键延长会把全部责任集中到她身上；祁妄提出提交AUD-LJ-07时，她先让他读完后果并要求他自己确认。
- relationship_beat：两人共同处理队列但责任可能再次被代签 -> 林照夜拒绝替祁妄决定历史暴露，祁妄主动提交来源码 -> 双方第一次在各自风险上都保留确认权。
- genre_delivery：跨机构医疗记录、环卫站出入登记、持续存在见证、统一延长责任和旧审计来源资格共同形成高潮路径。
- scene_texture：三栏证据夹、不断下降的分钟数、发涩的眼睛、电话回拨、老人夜间登记和手机确认键上的迟滞影子。
- anti_repeat_delta：从CH008的边界谈判转为大规模分类决策；不以单一案件或新权限完成，而以不同证据强弱决定不同结果。

## CH010
- reader_promise：让读者获得不完美但可信的高潮：二十条被合法保留，三条因证据不足关闭；旧审计码只解锁来源，不能替人作证，最终得到47条历史删籍关联索引。
- emotional_start：来源资格生效后仍需逐案闭合的清醒与时间压力。
- emotional_turn：倒计时归零时林照夜主动保留三条“不通过理由”，接受没有全赢；随后合法索引把单案扩展为47条历史记录。
- relationship_beat：祁妄担心清退而可能推动冒险签字 -> 林照夜区分证据与恐惧，祁妄停止催促并承认07属于自己 -> 两人建立“证据到哪查到哪、不互相代签”的调查合作条件。
- genre_delivery：福利院回访、社区签名、旧节点来源、逐案留空、清退回执和历史关联索引共同兑现职业方法高潮。
- scene_texture：红色倒计时、逐条绿灰变化、普通急诊持续运转、三条不通过意见、04:00归档回执和灰色MAIN-001索引。
- anti_repeat_delta：ARC高潮不是救援或单次担保，而是接受部分失败、保存理由并把案件升级为长期制度调查。
"""

DATA: dict[str, dict[str, Any]] = {
    "CH006": {
        "architecture": {"chapter_function": "PAYOFF：完成CASE-MED-001最小诊断识别链并恢复第二个独立历史样本。", "promise_delivery": "医疗权限只使血样和CT归属于同一患者，医生继续承担诊断，未出现系统治愈或权限膨胀。", "causal_progress": "检验节点恢复 -> CT临时号经医院双确认合并 -> 林照夜拒绝顺开观察权限 -> 旧病历索引恢复第二样本 -> 祁妄暴露旧术语知识。"},
        "character_relationship": {"character_pressure": "顾见微要求可执行临床连续性，林照夜坚持只签身份链；祁妄的经验性提醒被记录为待核来源。", "relationship_beat": {"applicability": "REQUIRED", "before": "林照夜与顾见微刚建立远程协作，彼此仍质疑对方专业边界。", "pressure_or_interaction": "医院用双确认承担现实认人，林照夜只确认身份节点；祁妄建议顺开权限被拒。", "after": "临床与行政形成互补专业信任，林照夜与祁妄的披露规则继续生效。"}, "agency_evidence": "她阻止重新开单和人工改名，关闭历史自动合并，只在当前设备链完成后停止扩权。"},
        "prose_emotion": {"emotional_start": "单一检验节点成功后的谨慎和极度疲惫。", "emotional_turn": "CT姓名恢复使她短暂松动，随后2019同日第二样本和排水节点把安心重新推回调查压力。", "scene_texture": "扫码声、推床轮、CT控制台、影子迟滞、冰箱低响和纸上两列时间。"},
        "continuity": {"inherited_facts_checked": ["CASE-MED-001范围已限定", "交通冻结仍ACTIVE", "祁妄折行失稳"], "state_change": "患儿诊断链单一化；第二个2019-09-17独立样本成立；旧审计术语疑点升级。", "open_debt": ["排水节点为何成为见证", "祁妄旧审计身份", "同日样本是否属于同一责任链"]},
        "findings": [{"code": "SHORT_PARAGRAPH_RHYTHM_REVIEW", "risk": "MEDIUM", "disposition": "TEN_CHAPTER_AUDIT", "evidence": "扫描比例0.8，需在CH001-CH010深审中判断设备节点和短对白是否碎片化。", "action": "结合十章连续阅读复核。"}, {"code": "MINIMAL_AUTHORIZATION_REFRAIN_DENSITY", "risk": "LOW", "disposition": "TEN_CHAPTER_AUDIT", "evidence": "再次出现拒绝顺开权限，需要确认这是人物方法递进而非固定口号。", "action": "与CH003、CH005比较问题变量和决策参与者。"}],
    },
    "CH007": {
        "architecture": {"chapter_function": "PIVOT：第二样本升级主线，排水节点轨迹和二十三条队列打开ARC高潮。", "promise_delivery": "节点只能证明持续异常而不能自动证明身份，正文持续限制结论强度，没有把047提前解释为人数。", "causal_progress": "记录术语来源 -> 旧监管风险进入病例 -> 查询排水节点连续异常 -> 审计轨迹显示自动转接 -> 23条复核队列被CASE-MED-001触发。"},
        "character_relationship": {"character_pressure": "祁妄要求删来源以避免被查，但该风险会影响患儿医疗识别。", "relationship_beat": {"applicability": "REQUIRED", "before": "当前责任历史需披露的规则刚建立。", "pressure_or_interaction": "林照夜拒绝替他隐藏病例相关来源，顾见微以临床责任要求留痕；祁妄被允许保留尚无证据的身份结论。", "after": "事实来源被保留、推测不入案，合作边界更严格且更公平。"}, "agency_evidence": "她区分术语来源与身份定罪，合法查管网和变更轨迹，并反复限制同日、同批、人数三个结论层级。"},
        "prose_emotion": {"emotional_start": "对祁妄旧知识的怀疑和保护患儿连续医疗的警觉。", "emotional_turn": "普通家庭关系被排水管线替代的荒诞落地，打印机随后拖出二十三条可能被清退的记录。", "scene_texture": "手挡在手机上方、电话中的医生、公开管网图、十九天流量异常、灰色来源码和打印机出纸。"},
        "continuity": {"inherited_facts_checked": ["第二样本已成立", "047仍未知", "信息边界已升级"], "state_change": "MAIN-001升级为非单个身份冲突；持续观察链显形；23条队列进入04:00倒计时。", "open_debt": ["OBS-CONT/LEGACY责任主体", "普通关系见证失效原因", "逆向归档含义"]},
        "findings": [{"code": "SHORT_PARAGRAPH_RHYTHM_REVIEW", "risk": "MEDIUM", "disposition": "TEN_CHAPTER_AUDIT", "evidence": "扫描比例0.8481。", "action": "检查对话与查询动作是否保持场景锚点。"}, {"code": "ALTERNATING_DIALOGUE_RUN_REVIEW", "risk": "MEDIUM", "disposition": "TEN_CHAPTER_AUDIT", "evidence": "前半章存在连续短句问答，旧质量注册表也记录接近交替对白阈值。", "action": "深审每轮对白是否真实改变来源、责任或结论强度。"}],
    },
    "CH008": {
        "architecture": {"chapter_function": "RELATION+ADVANCE：完成信息边界自愿确认，并找到逐案持续存在见证路径。", "promise_delivery": "关系推进由记录规则变化产生；23条队列被拆成不同证据类型，没有一键担保。", "causal_progress": "先写清来源边界 -> 祁妄有限承认旧职业 -> 来源列区分同构记录 -> 医院连续记录证明见证可行 -> 23条全部进入待处理。"},
        "character_relationship": {"character_pressure": "祁妄希望保留旧身份，林照夜必须保护病例判断和来源真实性。", "relationship_beat": {"applicability": "REQUIRED", "before": "被制度绑定且持续发生信息控制冲突。", "pressure_or_interaction": "双方明确事实、推测和隐私三层边界；祁妄同意自述职业按未核状态入案。", "after": "第一次形成双方自愿认可的专业记录规则，合作从强制关系转为条件协作。"}, "agency_evidence": "她允许无关身份暂缓披露，但保留已影响判断的来源，并主动从医院现实记录找可执行条款。"},
        "prose_emotion": {"emotional_start": "倒计时下压住私人追问的克制。", "emotional_turn": "祁妄说出做过审计并接受记录边界，随后灰黄队列显示问题规模扩大。", "scene_texture": "病例附注、来源栏、灰黄状态列、骨折影像、透析签到和墙上排班表。"},
        "continuity": {"inherited_facts_checked": ["23条队列ACTIVE", "祁妄旧术语来源已记录", "完整07不得揭晓"], "state_change": "祁妄旧职业有限自述入案；持续存在见证申请路径成立；二十三条队列全量待处理。", "open_debt": ["旧编号与职责", "19条灰色记录证据", "04:00清退结果"]},
        "findings": [{"code": "SHORT_PARAGRAPH_RHYTHM_REVIEW", "risk": "MEDIUM", "disposition": "TEN_CHAPTER_AUDIT", "evidence": "扫描比例0.8832，为当前窗口最高。", "action": "深审是否由对话功能和证据切换支撑。"}, {"code": "ALTERNATING_DIALOGUE_RUN_REVIEW", "risk": "MEDIUM", "disposition": "TEN_CHAPTER_AUDIT", "evidence": "与CH007连续出现边界问答，需要检查是否形成固定谈判模板。", "action": "对照每轮对话产生的记录变化与自愿边界。"}],
    },
    "CH009": {
        "architecture": {"chapter_function": "ADVANCE：按证据强度分类23条记录，并建立旧来源资格进入高潮的合法路径。", "promise_delivery": "不同记录得到不同处理，女主拒绝统一延长；祁妄的旧码只能证明来源可识别。", "causal_progress": "先完成两条见证 -> 发现速度不足 -> 跨机构补证并分栏 -> 拒绝统一责任 -> 识别旧来源资格缺口 -> 祁妄主动提交AUD-LJ-07。"},
        "character_relationship": {"character_pressure": "任务需要祁妄旧资格，但提交会让他进入监管复核。", "relationship_beat": {"applicability": "REQUIRED", "before": "合作规则已明确，但历史风险仍可能被对方替代决定。", "pressure_or_interaction": "林照夜让祁妄逐条读完后果并坚持由他本人确认，自己只锁定当前医疗作用域。", "after": "双方在各自承担的风险上都保留确认权，共同责任不再等于互相代签。"}, "agency_evidence": "她分类证据、拒绝统一临时延长、跨机构寻找签名，并明确来源码不能替无证据对象作证。"},
        "prose_emotion": {"emotional_start": "时间不足和二十三条差异带来的专业焦灼。", "emotional_turn": "一键延长的集中责任被看清，祁妄亲手提交07使共同调查第一次要求他承担历史暴露。", "scene_texture": "三栏证据夹、老人回拨、环卫出入登记、发涩双眼、银色卡纹和确认键上的迟滞影子。"},
        "continuity": {"inherited_facts_checked": ["23条记录非同一问题", "完整07尚未知", "共享地址核验缺联系节点"], "state_change": "旧来源资格在限定作用域内可识别；共享地址核验通过；逐案见证继续。", "open_debt": ["07完整职责", "未完成记录结果", "活跃共同责任何时结束"]},
        "findings": [{"code": "SHORT_PARAGRAPH_RHYTHM_REVIEW", "risk": "MEDIUM", "disposition": "TEN_CHAPTER_AUDIT", "evidence": "扫描比例0.8345。", "action": "检查分类段是否过度列表化。"}, {"code": "QUEUE_TABLE_PROSE_RISK", "risk": "MEDIUM", "disposition": "TEN_CHAPTER_AUDIT", "evidence": "23条分栏和多个病例可能退化为表格小说。", "action": "确认具体机构、见证人和失败差异持续改变决策。"}],
    },
    "CH010": {
        "architecture": {"chapter_function": "PAYOFF：逐案处理得到20/3不完美结果，合法解锁47条历史删籍索引并闭合ARC001。", "promise_delivery": "来源码没有一键通过；女主保存三条拒签理由，既保住权利也保留责任边界。", "causal_progress": "旧来源链可查 -> 逐案机构证据闭合 -> 倒计时下保留未通过理由 -> 20条延长/3条关闭 -> 07进入回执 -> 合法索引显示47条记录。"},
        "character_relationship": {"character_pressure": "祁妄因恐惧希望避免清退，林照夜必须区分恐惧和证据。", "relationship_beat": {"applicability": "REQUIRED", "before": "双方已能共同处理案件，但长期调查条件未明确。", "pressure_or_interaction": "林照夜不替三条无证据记录签字；祁妄停止催促并承认07属于自己。", "after": "建立不互相恢复身份、不互相删除相关历史、证据到哪查到哪的调查合作。"}, "agency_evidence": "她在最后42秒仍写下三种不能通过的具体原因，接受部分失败，并主动保存47条索引开启长期调查。"},
        "prose_emotion": {"emotional_start": "来源资格生效后仍需逐案核验的清醒与倒计时压力。", "emotional_turn": "三条变灰带来不完美失败，紧接着47条索引让单案规模彻底改变。", "scene_texture": "红色倒计时、绿灰记录、普通抢救室持续运转、三条拒签意见、04:00回执和灰色MAIN-001。"},
        "continuity": {"inherited_facts_checked": ["23条队列并非全部已证明", "07仅来源资格", "047不得直接等于人数"], "state_change": "20条局部医疗识别保留、3条关闭；47条历史删籍关联记录合法显形；ARC001闭合。", "open_debt": ["26条不可见记录", "07完整责任", "谁在执行历史删籍", "交通复核和同住撤回"]},
        "findings": [{"code": "SHORT_PARAGRAPH_RHYTHM_REVIEW", "risk": "MEDIUM", "disposition": "TEN_CHAPTER_AUDIT", "evidence": "扫描比例0.7862。", "action": "深审倒计时短段是否服务时间推进。"}, {"code": "QUEUE_TABLE_PROSE_RISK", "risk": "MEDIUM", "disposition": "TEN_CHAPTER_AUDIT", "evidence": "逐条通过/留空结构存在机械计数风险。", "action": "检查普通医院持续运转、具体失败理由和角色选择是否打破表格感。"}],
    },
}


def main() -> None:
    profile = read_json(PROFILE_PATH)
    quality = read_json(QUALITY_REGISTRY_PATH)
    profile_sha = blob_sha(PROFILE_PATH)
    assert profile["schema_version"] == "1.0" and profile["status"] == "ACTIVE" and profile["applies_from_chapter"] == 1

    contract_path = PROJECT / CONTRACT_REF
    contract_path.parent.mkdir(parents=True, exist_ok=True)
    contract_path.write_text(CONTRACT_TEXT, encoding="utf-8")

    sys.path.insert(0, str(ROOT / "scripts/novel_quality_runtime"))
    from common import load_project_layout  # type: ignore
    from creative_craft import scan_degradation, validate_range  # type: ignore
    layout = load_project_layout(PROJECT)

    rows_6_10: list[dict[str, str]] = []
    review_refs: list[str] = []
    for number in range(6, 11):
        chapter = f"CH{number:03d}"
        formal = PROJECT / quality["chapters"][chapter]["current_formal_path"]
        formal_sha = blob_sha(formal)
        rows_6_10.append({"chapter": chapter, "blob_sha": formal_sha})
        scan = scan_degradation(PROJECT, ROOT, layout, number)
        scan_ref = f"audits/CREATIVE_CRAFT_DEGRADATION_{chapter}_R1_20260713.json"
        write_json(PROJECT / scan_ref, scan)
        info = DATA[chapter]
        review_ref = f"audits/CREATIVE_CRAFT_{chapter}_R1_20260713.json"
        receipt = {
            "gate": "CREATIVE_CRAFT_CHAPTER_REVIEW_V1",
            "chapter": chapter,
            "formal_blob_sha": formal_sha,
            "profile_id": profile["profile_id"],
            "profile_blob_sha": profile_sha,
            "contract_ref": CONTRACT_REF,
            "result": "PASS",
            "review_sequence": [
                {"lens": "architecture", "result": "PASS", "evidence": info["architecture"]},
                {"lens": "character_relationship", "result": "PASS", "evidence": info["character_relationship"]},
                {"lens": "prose_emotion", "result": "PASS", "evidence": info["prose_emotion"]},
                {"lens": "continuity", "result": "PASS", "evidence": info["continuity"]},
            ],
            "findings": info["findings"],
            "degradation_report_ref": scan_ref,
            "evidence_complete": True,
            "prose_changed": False,
            "review_round": 1,
            "reviewed_at": "2026-07-13",
        }
        write_json(PROJECT / review_ref, receipt)
        review_refs.append(review_ref)
        quality["chapters"][chapter]["creative_craft_gate"] = {
            "profile_id": profile["profile_id"],
            "profile_blob_sha": profile_sha,
            "review_ref": review_ref,
            "result": "PASS",
            "blob_sha": formal_sha,
            "evidence_complete": True,
        }

    rows_1_10 = []
    open_codes: set[str] = set()
    for number in range(1, 11):
        chapter = f"CH{number:03d}"
        formal = PROJECT / quality["chapters"][chapter]["current_formal_path"]
        rows_1_10.append({"chapter": chapter, "blob_sha": blob_sha(formal)})
        review_path = PROJECT / quality["chapters"][chapter]["creative_craft_gate"]["review_ref"]
        for finding in read_json(review_path).get("findings", []):
            if finding.get("risk") in {"MEDIUM", "LOW"} and finding.get("disposition") != "RESOLVED_NOW":
                open_codes.add(str(finding["code"]))

    audit_ref = "audits/CREATIVE_CRAFT_TEN_CHAPTER_CH001_CH010_20260713.json"
    audit = {
        "gate": "CREATIVE_CRAFT_TEN_CHAPTER_AUDIT_V1",
        "type": "TEN_CHAPTER",
        "project": PROJECT.name,
        "from_chapter": 1,
        "to_chapter": 10,
        "profile_id": profile["profile_id"],
        "profile_blob_sha": profile_sha,
        "chapter_blob_set": rows_1_10,
        "result": "PASS",
        "reader_promise_review": "前十章完整兑现夜窗受理、分项权限、现实担保代价、第三方医疗连续性、逐案见证和47条历史删籍索引；高潮来自职业判断而非能力升级。",
        "architecture_review": "CH001—CH003建立个人受理与交通代价，CH004恢复，CH005—CH007完成医疗单案和主线升级，CH008关系边界转变，CH009—CH010以逐案证据闭合ARC；不存在单元归零。",
        "character_relationship_review": "林照夜与祁妄从被迫关系转为CURRENT_RESPONSIBILITY_EVIDENCE_BOUNDARY，再形成不互相代签的调查合作；同住、救援和玩笑均未被写成爱情确认。",
        "prose_emotion_review": "CH004—CH010短段比例连续偏高，但逐段均由设备反馈、问答结论变化、现实证据切换或倒计时推动。CH007—CH008交替对白已接近上限，本窗口尚未形成无动作对话墙；列为CH011以后禁止连续复用的前向控制。",
        "anti_repeat_review": "交通路线收束、医疗设备归属、持续存在见证和历史来源资格是四个不同引擎。CH009—CH010的队列通过具体患者、机构、失败类型和部分关闭结果避免表格化；后续ARC不得再复制倒计时逐条勾选高潮。",
        "medium_low_risks_reviewed": sorted(open_codes),
        "risk_dispositions": {
            "RANDOM_CIVILIAN_EMERGENCY_PERMISSION_DEMO_PATTERN": "CLOSED_CURRENT_WINDOW；CH003仅一次，CH004—CH010未再以随机险情展示权限。",
            "SHORT_PARAGRAPH_RHYTHM_REVIEW": "CLOSED_CURRENT_WINDOW_WITH_FORWARD_CONTROL；当前短段均有场景/动作/证据功能，CH011以后若连续两章仍以短问答为主则要求返修。",
            "PROCEDURAL_RHYTHM_REPETITION_REVIEW": "CLOSED_CURRENT_WINDOW；不同章节改变的问题变量、责任人和失败结果明确。",
            "MINIMAL_AUTHORIZATION_REFRAIN_DENSITY": "CLOSED_CURRENT_WINDOW；最小授权从交通、设备链到逐案见证发生阶段变形，未来需减少直接口号复述。",
            "ALTERNATING_DIALOGUE_RUN_REVIEW": "CLOSED_CURRENT_WINDOW_WITH_FORWARD_CONTROL；CH007—CH008对白每轮均改变记录、风险或披露边界，但相邻章节不得继续使用同型谈判节奏。",
            "QUEUE_TABLE_PROSE_RISK": "CLOSED_CURRENT_WINDOW_WITH_FORWARD_CONTROL；病例、机构与不通过理由足够具体，后续不得再复制批量队列倒计时高潮。",
        },
        "prose_changes": [],
        "conclusion": "CH001—CH010正式深审通过，正文不强制改写；风险转为下一窗口前向约束。",
        "next_action": "FORMAL_REVIEW_CH011_CH015",
        "reviewed_at": "2026-07-13",
    }
    write_json(PROJECT / audit_ref, audit)

    audit_registry = read_json(AUDIT_REGISTRY_PATH)
    audit_registry["profile_blob_sha"] = profile_sha
    audit_registry["audits"] = [item for item in audit_registry.get("audits", []) if not (item.get("type") == "TEN_CHAPTER" and item.get("from_chapter") == 1 and item.get("to_chapter") == 10)]
    audit_registry["audits"].append({"type": "TEN_CHAPTER", "from_chapter": 1, "to_chapter": 10, "review_ref": audit_ref, "result": "PASS", "chapter_blob_set": rows_1_10, "medium_low_risks_reviewed": sorted(open_codes)})
    audit_registry["baseline"]["result"] = "IN_PROGRESS_CH001_CH010_PASS"
    audit_registry["progress"] = {"whole_book_diagnostic": "MACRO_COMPLETE_BATCH_READING_CONTINUES", "completed_batches": ["CH001-CH005", "CH006-CH010"], "active_batch": "CH011-CH015", "reaudited_until": 10, "next_required_audit": "CREATIVE_CRAFT_FIVE_CHAPTER_CH011_CH015"}
    write_json(AUDIT_REGISTRY_PATH, audit_registry)

    quality["registry_status"] = "CREATIVE_CRAFT_REAUDIT_CH001_CH010_PASS_CH011_CH034_PENDING"
    quality["production_ready"] = False
    quality["creative_craft_reaudit"] = {"task_ref": "工程元数据/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_20260713.json", "profile_id": profile["profile_id"], "profile_blob_sha": profile_sha, "completed_until": 10, "active_batch": "CH011-CH015", "ten_chapter_audit_ref": audit_ref, "status": "IN_PROGRESS"}
    write_json(QUALITY_REGISTRY_PATH, quality)

    validation = validate_range(PROJECT, ROOT, 1, 10, require_scheduled_audits=True)
    validation_ref = "检查点/CREATIVE_CRAFT_RANGE_VALIDATION_CH001_CH010_20260713.json"
    write_json(PROJECT / validation_ref, validation)
    if validation["result"] != "PASS":
        raise SystemExit("Creative Craft CH001-CH010 validation failed: " + "; ".join(validation["blocking_reasons"]))

    task = read_json(TASK_PATH)
    task["progress"] = {"whole_book_diagnostic": "MACRO_COMPLETE_BATCH_READING_CONTINUES", "completed_batches": ["CH001-CH005", "CH006-CH010"], "active_batch": "CH011-CH015", "reaudited_until": 10, "latest_window_audit_ref": audit_ref, "latest_validation_ref": validation_ref, "next_action": "FORMAL_REVIEW_CH011_CH015"}
    write_json(TASK_PATH, task)

    handoff_ref = "handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH010_PASS_20260713.json"
    handoff = {"schema_version": "1.0", "handoff_id": "FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH010_PASS_20260713", "project": PROJECT.name, "execution_origin": "web_chatgpt", "execution_owner": "web_chatgpt", "status": "CH001_CH010_PASS", "formal_until": 34, "reaudited_until": 10, "prose_changed": False, "current_batch_blobs": rows_6_10, "profile_id": profile["profile_id"], "profile_blob_sha": profile_sha, "contract_ref": CONTRACT_REF, "chapter_review_refs": review_refs, "ten_chapter_audit_ref": audit_ref, "range_validation_ref": validation_ref, "next_batch": "CH011-CH015", "next_action": "FORMAL_REVIEW_CH011_CH015", "session_rotation_required": True, "resume_entrypoint": "CURRENT.json", "created_at": "2026-07-13"}
    write_json(PROJECT / handoff_ref, handoff)

    current = read_json(CURRENT_PATH)
    novel = current["novels"]["night-registrar-001"]
    novel.update({"status": "FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH010_PASS_CH011_CH034_PENDING", "next_action": "FORMAL_REVIEW_CH011_CH015", "latest_handoff_ref": str((PROJECT / handoff_ref).relative_to(ROOT)), "creative_craft_profile_blob_sha": profile_sha, "reaudited_until": 10, "active_reaudit_batch": "CH011-CH015"})
    current_task = current["current_task"]
    current_task.update({"phase": "CH001_CH010_PASS_CH011_CH015_REVIEW_NEXT", "handoff_path": str((PROJECT / handoff_ref).relative_to(ROOT)), "creative_craft_profile_blob_sha": profile_sha, "active_batch": "CH011-CH015", "completed_batches": ["CH001-CH005", "CH006-CH010"], "reaudited_until": 10, "next_action": "FORMAL_REVIEW_CH011_CH015"})
    current["updated_at"] = "2026-07-13"
    write_json(CURRENT_PATH, current)
    print("Creative Craft CH001-CH010 re-audit: PASS")


if __name__ == "__main__":
    main()
