#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Finalize the Web ChatGPT Creative Craft re-audit for Night Registrar CH001-CH005."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
PROFILE_PATH = PROJECT / "工程元数据/CREATIVE_CRAFT_PROFILE.json"
AUDIT_REGISTRY_PATH = PROJECT / "工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json"
QUALITY_REGISTRY_PATH = PROJECT / "工程元数据/QUALITY_GATE_REGISTRY.json"
TASK_PATH = PROJECT / "工程元数据/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_20260713.json"
CURRENT_PATH = ROOT / "CURRENT.json"
CONTRACT_REF = "章节合同/CREATIVE_CRAFT_REAUDIT_CONTRACT_CH001_CH005_20260713.md"


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def blob_sha(path: Path) -> str:
    return subprocess.check_output(["git", "hash-object", str(path)], cwd=ROOT, text=True).strip()


def chapter_path(registry: dict[str, Any], chapter: str) -> Path:
    rel = registry["chapters"][chapter]["current_formal_path"]
    return PROJECT / rel


CONTRACT_TEXT = """# CH001—CH005 Creative Craft 复审合同补充

适用任务：`FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_20260713`
原始合同仍然有效；本文件只补齐 Creative Craft V1 的章节级字段。

## CH001

- reader_promise：让读者在真实政务窗口看到一个“系统里已死亡、现实却站在玻璃外”的申请人，并看到女主亲手选择可见责任后被共享地址制度锁住。
- emotional_start：林照夜夜班将结束时的疲惫、秩序感和对异常闯入者的职业警惕。
- emotional_turn：普通死亡注销记录与现场实体同时成立，随后“同住人”字段把抽象异常变成她本人家庭地址上的现实责任。
- relationship_beat：陌生人互不信任 -> 祁妄掌握旧系统信息但不能替她确认，林照夜比较风险后自行提交 -> 两人形成待核验共同责任，仍无私人信任。
- genre_delivery：户籍材料、人像采集、死亡注销、工作证确认和共享地址字段共同生成剧情后果。
- scene_texture：冷白顶灯、窗口玻璃、读卡器震动、打印机吐出黑灰回执、电子钟倒计时。
- anti_repeat_delta：全书首次夜窗开启与关系字段选择；冲突核心是“是否受理及承担哪种可见责任”，不是后续权限使用或跨机构连续性。

## CH002

- reader_promise：让读者获得“专业女主不全开权限”的判断爽点，并第一次看见祁妄的城市路线身份无法收束。
- emotional_start：林照夜发现同住关系无法撤销后的恼火与防御。
- emotional_turn：她从执着撤回转向先证明祁妄是合法申请人，同时建立信息披露边界并只提交临时基础身份。
- relationship_beat：关系字段造成被动绑定 -> 林照夜要求影响责任的信息必须提前披露，祁妄接受她的判断权 -> 形成有限合作规则，但信任仍为零。
- genre_delivery：撤回理由、七类分项权限、临时身份卡、签收记录和门禁双离场共同兑现城市身份治理题材。
- scene_texture：异常事项记录本、签字板、黑灰卡片、锁上的值班抽屉、东侧玻璃门与远端同时亮起的门禁灯。
- anti_repeat_delta：从CH001的关系选择转为合法撤回测试和最小身份受理；章尾异常由“不开放交通权限”的直接后果产生。

## CH003

- reader_promise：让读者看到第一次有明确代价的城市权限选择：救人成功，但担保人同步失去实名交通服务。
- emotional_start：林照夜坚持步行、拒绝因便利或祁妄需求贸然签交通担保。
- emotional_turn：地铁正常救援中的具体时间压力迫使她把路线、时限和用途压到最小后主动承担已知但不可量化的风险。
- relationship_beat：有限合作且彼此设防 -> 祁妄必须逐项接受路线边界，林照夜独立确认并承担后果 -> 事实责任增加，祁妄不能替她甩锅，仍未形成浪漫信任。
- genre_delivery：折行能力必须经真实交通节点登记才能收束；权限、路线和担保镜像限制共同参与因果。
- scene_texture：下沉连廊的影子迟滞、站务对讲、断电与停车程序、闸机节点逐个变绿、K13路径裂开。
- anti_repeat_delta：首次把窗口规则带入城市基础设施并兑现代价；与CH001—CH002的桌面办理不同，本章以真实路线和应急程序验证机制。

## CH004

- reader_promise：让读者看到CH003代价不会归零，并看到两人把“你不能替我删历史”落成新的合作边界和真实居住登记。
- emotional_start：林照夜面对母亲死亡日期关联时的压抑、愤怒，以及交通冻结后的身体疲惫。
- emotional_turn：她不追问全部秘密，而是重新定义当前责任相关历史的披露规则；到家后又拒绝伪造同住证据，改用普通物业登记建立真实事实。
- relationship_beat：祁妄仍以危险为由控制信息 -> 林照夜要求先披露风险及影响，由她决定是否知情；祁妄接受并对真实居住记录再次提示后果 -> 合作边界更清晰，制度同住仍不等于感情确认。
- genre_delivery：交通实名冻结改变出行方式，普通物业留宿登记与生活物证决定异常共享地址能否成立。
- scene_texture：地铁收拢警戒带、近五公里夜路、岔路口拖尾的影子、老小区机械门锁、燃气通知、塑封床垫和未拆牙刷。
- anti_repeat_delta：从高压权限选择切换到RECOVERY与现实生活证据；本章不再签新权限，而是处理既有责任的身体、路线和居住后果。

## CH005

- reader_promise：让读者理解医疗身份问题不是“医院看不见人”，而是腕带、血样与影像无法被负责任地认作同一患者，并看到女主把医疗担保压缩到最小诊断链。
- emotional_start：林照夜在极度疲惫和共享地址尚未闭合时，被合法转入的儿童急诊案件再次推入责任判断。
- emotional_turn：顾见微明确没有检查就无法安全诊断后，林照夜用现实陪同、采血和开单证据关闭历史自动合并，只为当前两项检查承担责任。
- relationship_beat：林照夜与祁妄的新披露规则接受首次检验，同时她与顾见微从专业冲突转为各自签署事实的协作起点。
- genre_delivery：腕带号、检验条码、CT临时号、120记录、监护关系、指定机构/时限/检查项目共同构成医疗识别权限。
- scene_texture：凌晨餐桌、留宿登记表、急诊电话背景里的血压口令、腕带照片、采血与CT时间戳、医院打印机重新启动。
- anti_repeat_delta：从交通路线唯一性切换到医疗记录归属；问题变量、第三方决策者和错误合并代价均不同，不是再次展示同一权限按钮。
"""

REVIEW_DATA: dict[str, dict[str, Any]] = {
    "CH001": {
        "architecture": {
            "chapter_function": "PIVOT：夜窗开启、核心人物相遇，并由女主选择形成不可逆共享地址责任。",
            "promise_delivery": "书名承诺在真实17号窗口兑现；异常身份不是设定说明，而是立即改变林照夜家庭地址和受理资格。",
            "causal_progress": "现场实体与死亡注销冲突 -> 常规核验失败 -> 比较未知复核与可见共享责任 -> 林照夜自行提交同住字段 -> 地址核验锁定。",
        },
        "character_relationship": {
            "character_pressure": "祁妄知道旧系统但没有确认权，林照夜在信息不对称下仍坚持自己核验和选择。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "首次见面的陌生申请人与夜班窗口工作人员，互不信任。",
                "pressure_or_interaction": "祁妄只能说明当前字段，林照夜拒绝由他代选并比较责任边界。",
                "after": "形成待核验共同责任，但私人信任和浪漫关系均未建立。",
            },
            "agency_evidence": "她先调普通系统、人像和死亡依据，再主动比较两个不完美选项，最终由本人刷证确认。",
        },
        "prose_emotion": {
            "emotional_start": "夜班将结束时的疲惫、秩序感与职业警惕。",
            "emotional_turn": "死亡记录精确落到眼前真人，随后602地址出现在她手机上。",
            "scene_texture": "冷白顶灯、无指纹的玻璃、读卡器、摄像头噪点、打印回执和00:00电子钟共同承载压迫。",
        },
        "continuity": {
            "inherited_facts_checked": ["林照夜为完全人类窗口工作人员", "公众不知道异常体系", "祁妄普通系统死亡注销"],
            "state_change": "17号窗口临时受理资格激活；ACTOR001-ACTOR002待核验同住责任建立。",
            "open_debt": ["祁妄为何被删除", "为何只有林照夜能开启夜窗", "共享地址如何合法闭环"],
        },
        "findings": [
            {
                "code": "FORCED_CORESIDENCE_SURFACE_RISK",
                "risk": "LOW",
                "disposition": "RESOLVED_NOW",
                "evidence": "章尾同住表述始终被写成行政陷阱和女主明确拒绝的现实后果，没有亲密奖励、爱情确认或男主兜底。",
                "action": "保留正文；后续继续禁止用床位、浴室或生活误会偷渡恋爱。",
            }
        ],
    },
    "CH002": {
        "architecture": {
            "chapter_function": "ADVANCE：完成撤回路径测试、最小基础身份受理并把交通冲突推到现场。",
            "promise_delivery": "读者获得专业判断爽点：七类权限不等于七个奖励，女主只办理当前必需项。",
            "causal_progress": "四种撤回理由均需基础身份 -> 先建立披露边界 -> 只提交基础身份 -> 无交通权限离场 -> 同秒双离场记录。",
        },
        "character_relationship": {
            "character_pressure": "祁妄承认早知撤回条件，信息控制直接触发林照夜重设合作规则。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "被制度绑定但没有可执行合作规则。",
                "pressure_or_interaction": "林照夜要求所有影响按钮和责任的信息必须在确认前披露，由她判断相关性。",
                "after": "形成CURRENT_CASE_LIMITED合作边界，祁妄接受受理人的判断权。",
            },
            "agency_evidence": "她逐项测试撤回、拒绝全权限、留存业务截图、要求电子签收并设计离馆方案。",
        },
        "prose_emotion": {
            "emotional_start": "发现关系删不掉后的恼火与不信任。",
            "emotional_turn": "她停止和系统争论，转为先证明祁妄是申请人并建立可追责合作边界。",
            "scene_texture": "撤回页面、异常事项记录本、黑灰临时卡、签字板、锁抽屉和两扇同时亮起的门禁灯。",
        },
        "continuity": {
            "inherited_facts_checked": ["同住责任ACTIVE", "祁妄无基础身份", "林照夜不了解完整异常制度"],
            "state_change": "祁妄取得限时基础身份载体；047作为未知尾码被合法记录；双离场证据出现。",
            "open_debt": ["047含义", "祁妄为何熟悉旧审计链", "交通身份为何无法收束"],
        },
        "findings": [],
    },
    "CH003": {
        "architecture": {
            "chapter_function": "PIVOT：第一次权限PAYOFF、第一次镜像代价并将私人历史接入主线。",
            "promise_delivery": "交通权限改变折行稳定性而非提供万能瞬移；救人结果与担保人禁行同时落地。",
            "causal_progress": "步行节点冲突加重 -> 正常地铁救援提供具体缺口 -> 林照夜限定路线/时限/用途 -> K13多点结算 -> 交通复核展示2019精确时间。",
        },
        "character_relationship": {
            "character_pressure": "林照夜不能把祁妄的需要当成自己的义务，祁妄必须接受她设定的路线和风险询问。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "有限合作，林照夜拒绝交通担保。",
                "pressure_or_interaction": "生命救助压力下逐项确认路线、能力边界和已知结算风险。",
                "after": "共同承担事实增加；林照夜明确责任由自己选择，祁妄不能替她甩锅。",
            },
            "agency_evidence": "她先拒绝、确认普通救援持续，再压缩到十五分钟和指定节点后主动刷脸担保。",
        },
        "prose_emotion": {
            "emotional_start": "谨慎拒绝和对未知交通责任的戒备。",
            "emotional_turn": "对讲机报出K13视线受阻，抽象风险变成对具体儿童和时间的选择；结尾又被母亲死亡日期刺中。",
            "scene_texture": "影子慢半拍、下沉连廊、站务对讲、轨行区断电、节点绿线裂开和母亲哭声。",
        },
        "continuity": {
            "inherited_facts_checked": ["祁妄仅有基础身份", "交通权限未开", "共享地址04:00截止"],
            "state_change": "一次性交通权限消费；林照夜实名交通暂停复核；F006日期关联打开。",
            "open_debt": ["2019-09-17旧档案库火灾责任链", "多点结算与删籍关系", "林照夜交通复核"],
        },
        "findings": [
            {
                "code": "RANDOM_CIVILIAN_EMERGENCY_PERMISSION_DEMO_PATTERN",
                "risk": "MEDIUM",
                "disposition": "FIVE_CHAPTER_AUDIT",
                "evidence": "儿童进入轨行区具有随机险情表层，需要在五章窗口确认是否仅为一次性首个权限兑现，且正常救援、节点限制和真实代价足以避免英雄救人模板。",
                "action": "五章窗口核对CH004—CH005是否立即改用责任余波和合法关联案件，禁止后续重复同型随机救援。",
            }
        ],
    },
    "CH004": {
        "architecture": {
            "chapter_function": "RECOVERY：消化交通代价、升级信息披露边界并以真实居住事实接入下一案。",
            "promise_delivery": "代价持续改变出行和身体状态；制度同住通过普通物业记录落地而非甜宠桥段。",
            "causal_progress": "2019日期质询 -> 披露规则升级 -> 交通冻结迫使步行 -> 真实生活物证不足 -> 普通留宿登记形成事实 -> 关联地址医疗案合法转入。",
        },
        "character_relationship": {
            "character_pressure": "祁妄以危险为由替她过滤历史，林照夜拒绝被保护式剥夺判断权。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "祁妄只披露他认为影响当前按钮的信息。",
                "pressure_or_interaction": "林照夜要求当前责任相关历史也必须先说明风险和影响；双方又对真实居住记录进行双重确认。",
                "after": "合作边界升级为CURRENT_RESPONSIBILITY_HISTORY_BOUNDED，制度同住形成事实但不产生浪漫信任。",
            },
            "agency_evidence": "她主动修改规则、规划避开节点的步行路线、拒绝编造同住证据并使用普通物业登记。",
        },
        "prose_emotion": {
            "emotional_start": "母亲日期被触发后的压抑愤怒与通宵、步行造成的身体疲惫。",
            "emotional_turn": "她把无法立即得到的真相转化为可执行披露边界；到家后通过真实登记而非欺骗系统恢复控制感。",
            "scene_texture": "站务区收拢警戒带、夜路施工围挡、岔路口拖尾影子、老楼机械锁、燃气通知、塑封床垫和牙刷。",
        },
        "continuity": {
            "inherited_facts_checked": ["交通实名服务暂停", "一次性交通通行已消费", "共享地址核验仍ACTIVE", "2019日期已出现"],
            "state_change": "信息披露边界升级；602共同居住事实建立至80%；合法关联医疗申请转入。",
            "open_debt": ["持续联系节点缺失", "同住关系尚未撤回", "祁妄与旧审计链的完整关系"],
        },
        "findings": [
            {
                "code": "SHORT_PARAGRAPH_RHYTHM_REVIEW",
                "risk": "MEDIUM",
                "disposition": "FIVE_CHAPTER_AUDIT",
                "evidence": "确定性扫描短段落比例0.8065；需结合整章判断夜路对话和逐项物证核验是否形成碎片化阅读。",
                "action": "五章窗口检查场景连续性、段落功能和口语回合是否重复；只有真实破坏阅读时才合段。",
            }
        ],
    },
    "CH005": {
        "architecture": {
            "chapter_function": "ADVANCE：把第三方医疗案从转入信息推进到最小诊断识别担保提交。",
            "promise_delivery": "医疗身份不是治病能力，而是让腕带、血样和影像在限定范围内承担同一患者责任。",
            "causal_progress": "合法转入链 -> 三编号冲突 -> 顾见微说明临床需求 -> 林照夜收集现实连续证据 -> 关闭历史合并并限制机构/时限/项目 -> 主动提交担保。",
        },
        "character_relationship": {
            "character_pressure": "祁妄的新披露义务在真实风险判断中接受检验；顾见微要求行政判断给出可执行时限。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "林照夜与祁妄刚建立新边界；与顾见微互不熟悉且专业立场摩擦。",
                "pressure_or_interaction": "祁妄主动说明历史匹配和双类别限制风险；顾见微提供临床连续性证据而非要求盲目开权限。",
                "after": "新披露边界首次有效执行；林照夜与顾见微形成分工清楚的专业协作起点。",
            },
            "agency_evidence": "她限定医院、十二小时和两项检查，主动关闭历史自动合并，并在确认不开权限的临床后果后本人刷脸。",
        },
        "prose_emotion": {
            "emotional_start": "通宵疲惫、同住核验未闭合时又被新责任推入判断。",
            "emotional_turn": "顾见微明确腹腔问题不能靠猜，林照夜把行政抽象转化为‘这管血和这张片子是否属于床上的孩子’。",
            "scene_texture": "凌晨餐桌、留宿登记表、急诊电话口令、腕带照片、三组时间戳与医院打印机启动声。",
        },
        "continuity": {
            "inherited_facts_checked": ["关联地址受理链已建立", "共享地址核验80%", "林照夜交通复核ACTIVE", "信息边界已升级"],
            "state_change": "CASE-MED-001最小医疗识别担保提交；顾见微进入专业协作链。",
            "open_debt": ["CT节点是否完成", "错误合并镜像代价", "患儿历史核心身份冲突来源"],
        },
        "findings": [
            {
                "code": "SHORT_PARAGRAPH_RHYTHM_REVIEW",
                "risk": "MEDIUM",
                "disposition": "FIVE_CHAPTER_AUDIT",
                "evidence": "确定性扫描短段落比例0.8496；需判断短句是否服务急诊信息分层，还是把规则拆成连续结论句。",
                "action": "五章窗口复核短句承载的临床/责任变化和场景连续性。",
            },
            {
                "code": "PROCEDURAL_RHYTHM_REPETITION_REVIEW",
                "risk": "LOW",
                "disposition": "FIVE_CHAPTER_AUDIT",
                "evidence": "本章再次出现限定范围、阅读责任、主动确认的流程，需要确认与CH003的交通担保在问题变量和参与者上有实质差异。",
                "action": "窗口审计对照交通路线唯一性与医疗记录归属，确认不是同一按钮结构换皮。",
            },
        ],
    },
}


def main() -> None:
    profile = read_json(PROFILE_PATH)
    assert profile["schema_version"] == "1.0"
    assert profile["status"] == "ACTIVE"
    assert profile["applies_from_chapter"] == 1
    assert profile["migration"]["mode"] == "LEGACY_ON_NEXT_TOUCH"
    assert profile["migration"]["baseline_policy"] == "REVIEW_BEFORE_PROMOTION"

    QUALITY_REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    quality = read_json(QUALITY_REGISTRY_PATH)
    profile_sha = blob_sha(PROFILE_PATH)

    contract_path = PROJECT / CONTRACT_REF
    contract_path.parent.mkdir(parents=True, exist_ok=True)
    contract_path.write_text(CONTRACT_TEXT, encoding="utf-8")

    chapter_rows: list[dict[str, str]] = []
    review_refs: list[str] = []
    all_open_codes: set[str] = set()

    # Import only after repository paths are known.
    import sys
    sys.path.insert(0, str(ROOT / "scripts/novel_quality_runtime"))
    from common import load_project_layout  # type: ignore
    from creative_craft import scan_degradation, validate_range  # type: ignore

    layout = load_project_layout(PROJECT)

    for number in range(1, 6):
        chapter = f"CH{number:03d}"
        formal = chapter_path(quality, chapter)
        formal_sha = blob_sha(formal)
        chapter_rows.append({"chapter": chapter, "blob_sha": formal_sha})

        scan = scan_degradation(PROJECT, ROOT, layout, number)
        scan_ref = f"audits/CREATIVE_CRAFT_DEGRADATION_{chapter}_R1_20260713.json"
        write_json(PROJECT / scan_ref, scan)

        review = REVIEW_DATA[chapter]
        findings = review["findings"]
        for finding in findings:
            if finding["risk"] in {"MEDIUM", "LOW"} and finding["disposition"] != "RESOLVED_NOW":
                all_open_codes.add(finding["code"])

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
                {"lens": "architecture", "result": "PASS", "evidence": review["architecture"]},
                {"lens": "character_relationship", "result": "PASS", "evidence": review["character_relationship"]},
                {"lens": "prose_emotion", "result": "PASS", "evidence": review["prose_emotion"]},
                {"lens": "continuity", "result": "PASS", "evidence": review["continuity"]},
            ],
            "findings": findings,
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

    macro = {
        "gate": "CREATIVE_CRAFT_WHOLE_BOOK_MACRO_DIAGNOSTIC_V1",
        "project": PROJECT.name,
        "scope": {"from_chapter": 1, "to_chapter": 34},
        "result": "PASS_WITH_BATCH_CONTROLS",
        "prose_changed": False,
        "sources": [
            "全书总纲.md",
            "ARC审计/PLOT_NOVELTY_REVIEW_ARC001_PREWRITE.md",
            "ARC审计/PLOT_NOVELTY_REVIEW_ARC002_PREWRITE.md",
            "ARC审计/PLOT_NOVELTY_REVIEW_ARC003_PREWRITE.md",
            "状态快照/STATE_SNAPSHOT_CH010_R1_20260711.json",
            "状态快照/STATE_SNAPSHOT_CH022_R1_WEB_20260713.json",
            "状态快照/STATE_SNAPSHOT_CH034_R1_WEB_20260713.json",
            "audits/CREATIVE_CRAFT_BASELINE_CH001_CH034_20260713.json",
        ],
        "confirmed_strengths": [
            "三段ARC分别围绕身份受理、交通记录分层和医疗连续性形成不同核心问题与赢法。",
            "林照夜的主动性主要来自核验证据、限定责任、拒绝批量猜测和承担已知代价。",
            "林照夜与祁妄的关系由信息边界和共同事实责任推进，至CH034仍未用同住标签替代爱情判断。",
        ],
        "tracked_risks": [
            {"code": "UNIT_CASE_ASSEMBLY_LINE", "risk": "HIGH", "control": "逐批检查冲突引擎、决策参与者和交付方式，不因既有ARC规划自动判定通过。"},
            {"code": "PERMISSION_BUTTONIZATION", "risk": "HIGH", "control": "每章必须让现实机构、物件、身体后果或第三方责任参与因果。"},
            {"code": "RANDOM_EMERGENCY_PERMISSION_DEMO_REUSE", "risk": "HIGH", "control": "CH003仅作为首次付费式权限兑现；后续同型随机救援即要求返修。"},
            {"code": "UNIVERSAL_GUARANTOR_INFLATION", "risk": "HIGH", "control": "检查是否逐步引入多岗位见证与分项责任，禁止林照夜成为所有事实唯一担保人。"},
            {"code": "SHORT_PARAGRAPH_RHYTHM_ACCUMULATION", "risk": "MEDIUM", "control": "CH004—CH011及CH029逐章阅读，不以比例单独决定改写。"},
        ],
        "batch_plan": ["CH001-CH005", "CH006-CH010", "CH011-CH015", "CH016-CH020", "CH021-CH025", "CH026-CH030", "CH031-CH034"],
        "next_batch": "CH006-CH010",
    }
    write_json(PROJECT / "audits/CREATIVE_CRAFT_WHOLE_BOOK_MACRO_DIAGNOSTIC_CH001_CH034_20260713.json", macro)

    window_ref = "audits/CREATIVE_CRAFT_WINDOW_CH001_CH005_20260713.json"
    window = {
        "gate": "CREATIVE_CRAFT_FIVE_CHAPTER_AUDIT_V1",
        "type": "FIVE_CHAPTER",
        "project": PROJECT.name,
        "from_chapter": 1,
        "to_chapter": 5,
        "profile_id": profile["profile_id"],
        "profile_blob_sha": profile_sha,
        "chapter_blob_set": chapter_rows,
        "result": "PASS",
        "review_dimensions": {
            "reader_promise": "CH001建立夜窗和责任陷阱，CH002建立最小授权，CH003兑现有成本的交通权限，CH004处理余波和真实居住，CH005切入医疗记录归属；五章均有独立交付。",
            "architecture": "选择、后果、恢复与新案转入构成连续因果，没有单元归零。",
            "character_relationship": "关系从陌生到有限披露规则，再到当前责任历史边界；没有把同住或救援写成恋爱确认。",
            "prose_emotion": "CH004与CH005短段落比例高，但短段分别服务夜路口语节拍、逐项物证核验和急诊信息分层，场景位置与身体压力持续存在，未形成无锚点结论句堆积。",
            "anti_repeat": "CH003交通路线唯一性与CH005医疗记录归属在问题变量、错误代价、第三方参与者和现实证据上均不同。",
        },
        "medium_low_risks_reviewed": sorted(all_open_codes),
        "risk_dispositions": {
            "RANDOM_CIVILIAN_EMERGENCY_PERMISSION_DEMO_PATTERN": "CLOSED_FOR_CH001_CH005：CH003是开篇唯一一次随机生命险情权限PAYOFF，正常救援持续、权限范围受限且镜像代价落地；CH004立即转入责任余波，CH005来自既有地址链的合法案件。后续禁止重复。",
            "SHORT_PARAGRAPH_RHYTHM_REVIEW": "CLOSED_FOR_CH004_CH005：结合逐段阅读未发现碎片化、信息丢失或连续金句化；保留正文，继续在CH006—CH010观察累积效应。",
            "PROCEDURAL_RHYTHM_REPETITION_REVIEW": "CLOSED_FOR_CH005：医疗记录归属与交通路线结算是不同冲突引擎，并由顾见微和医院证据链参与，不属于按钮换皮。",
        },
        "prose_changes": [],
        "conclusion": "CH001—CH005正式复审通过，原正文无需强制改写；所有PASS绑定当前正式blob。",
        "next_action": "REVIEW_CH006_CH010_AND_COMPLETE_TEN_CHAPTER_AUDIT",
        "reviewed_at": "2026-07-13",
    }
    write_json(PROJECT / window_ref, window)

    audit_registry = read_json(AUDIT_REGISTRY_PATH)
    audit_registry["schema_version"] = "1.0"
    audit_registry["profile_id"] = profile["profile_id"]
    audit_registry["profile_blob_sha"] = profile_sha
    audit_registry["status"] = "FULL_REAUDIT_IN_PROGRESS"
    audit_registry["audits"] = [
        item
        for item in audit_registry.get("audits", [])
        if not (item.get("type") == "FIVE_CHAPTER" and item.get("from_chapter") == 1 and item.get("to_chapter") == 5)
    ]
    audit_registry["audits"].append({
        "type": "FIVE_CHAPTER",
        "from_chapter": 1,
        "to_chapter": 5,
        "review_ref": window_ref,
        "result": "PASS",
        "chapter_blob_set": chapter_rows,
        "medium_low_risks_reviewed": sorted(all_open_codes),
    })
    audit_registry["baseline"]["result"] = "IN_PROGRESS_CH001_CH005_PASS"
    audit_registry["progress"] = {
        "whole_book_diagnostic": "MACRO_COMPLETE_BATCH_READING_CONTINUES",
        "completed_batches": ["CH001-CH005"],
        "active_batch": "CH006-CH010",
        "reaudited_until": 5,
        "next_required_audit": "CREATIVE_CRAFT_TEN_CHAPTER_CH001_CH010",
    }
    write_json(AUDIT_REGISTRY_PATH, audit_registry)

    quality["registry_status"] = "CREATIVE_CRAFT_REAUDIT_CH001_CH005_PASS_CH006_CH034_PENDING"
    quality["production_ready"] = False
    quality["creative_craft_reaudit"] = {
        "task_ref": "工程元数据/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_20260713.json",
        "profile_id": profile["profile_id"],
        "profile_blob_sha": profile_sha,
        "completed_until": 5,
        "active_batch": "CH006-CH010",
        "window_audit_ref": window_ref,
        "status": "IN_PROGRESS",
    }
    write_json(QUALITY_REGISTRY_PATH, quality)

    validation = validate_range(PROJECT, ROOT, 1, 5, require_scheduled_audits=True)
    validation_ref = "检查点/CREATIVE_CRAFT_RANGE_VALIDATION_CH001_CH005_20260713.json"
    write_json(PROJECT / validation_ref, validation)
    if validation["result"] != "PASS":
        raise SystemExit("Creative Craft CH001-CH005 validation failed: " + "; ".join(validation["blocking_reasons"]))

    task = read_json(TASK_PATH)
    task["progress"] = {
        "whole_book_diagnostic": "MACRO_COMPLETE_BATCH_READING_CONTINUES",
        "completed_batches": ["CH001-CH005"],
        "active_batch": "CH006-CH010",
        "reaudited_until": 5,
        "latest_window_audit_ref": window_ref,
        "latest_validation_ref": validation_ref,
        "next_action": "FORMAL_REVIEW_CH006_CH010_AND_COMPLETE_TEN_CHAPTER_AUDIT",
    }
    write_json(TASK_PATH, task)

    handoff_ref = "handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH005_PASS_20260713.json"
    handoff = {
        "schema_version": "1.0",
        "handoff_id": "FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH005_PASS_20260713",
        "project": PROJECT.name,
        "execution_origin": "web_chatgpt",
        "execution_owner": "web_chatgpt",
        "status": "CH001_CH005_PASS",
        "formal_until": 34,
        "reaudited_until": 5,
        "prose_changed": False,
        "current_formal_blobs": chapter_rows,
        "profile_id": profile["profile_id"],
        "profile_blob_sha": profile_sha,
        "contract_ref": CONTRACT_REF,
        "chapter_review_refs": review_refs,
        "window_audit_ref": window_ref,
        "range_validation_ref": validation_ref,
        "macro_diagnostic_ref": "audits/CREATIVE_CRAFT_WHOLE_BOOK_MACRO_DIAGNOSTIC_CH001_CH034_20260713.json",
        "next_batch": "CH006-CH010",
        "next_action": "FORMAL_REVIEW_CH006_CH010_AND_COMPLETE_TEN_CHAPTER_AUDIT",
        "session_rotation_required": False,
        "created_at": "2026-07-13",
    }
    write_json(PROJECT / handoff_ref, handoff)

    current = read_json(CURRENT_PATH)
    novel = current["novels"]["night-registrar-001"]
    novel.update({
        "status": "FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH005_PASS_CH006_CH034_PENDING",
        "next_action": "FORMAL_REVIEW_CH006_CH010_AND_COMPLETE_TEN_CHAPTER_AUDIT",
        "latest_handoff_ref": str((PROJECT / handoff_ref).relative_to(ROOT)),
        "creative_craft_profile_blob_sha": profile_sha,
        "reaudited_until": 5,
        "active_reaudit_batch": "CH006-CH010",
    })
    current_task = current["current_task"]
    current_task.update({
        "status": "IN_PROGRESS",
        "phase": "CH001_CH005_PASS_CH006_CH010_REVIEW_NEXT",
        "handoff_path": str((PROJECT / handoff_ref).relative_to(ROOT)),
        "creative_craft_profile_blob_sha": profile_sha,
        "whole_book_diagnostic_status": "MACRO_COMPLETE_BATCH_READING_CONTINUES",
        "active_batch": "CH006-CH010",
        "completed_batches": ["CH001-CH005"],
        "reaudited_until": 5,
        "next_action": "FORMAL_REVIEW_CH006_CH010_AND_COMPLETE_TEN_CHAPTER_AUDIT",
    })
    current["updated_at"] = "2026-07-13"
    write_json(CURRENT_PATH, current)

    print("Creative Craft CH001-CH005 re-audit: PASS")


if __name__ == "__main__":
    main()
