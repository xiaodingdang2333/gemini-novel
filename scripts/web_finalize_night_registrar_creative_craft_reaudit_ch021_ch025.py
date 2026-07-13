#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Finalize the Web ChatGPT Creative Craft re-audit for Night Registrar CH021-CH025."""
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


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def blob_sha(path: Path) -> str:
    return subprocess.check_output(["git", "hash-object", str(path)], cwd=ROOT, text=True).strip()


DATA: dict[str, dict[str, Any]] = {
    "CH021": {
        "architecture": {
            "chapter_function": "PAYOFF+CLIMAX：把CH020取得的父任务引用推进为合法源端审计，拆开旧来源签名、当前唤醒请求和执行账户，并把问题转为现行责任接收缺口。",
            "promise_delivery": "确认旧路线索引由市级兼容层远程重放，07只对历史见证来源高度相关，本夜唤醒由未闭合见证重试队列生成；未知幕后与恶意均未被虚构。",
            "causal_progress": "三色证据页分责 -> 锁定旧程序包与07来源 -> 查明UNRESOLVED重试队列 -> 核只读执行账户 -> 发现旧来源闭合回执缺失 -> 父任务转为等待责任接收 -> 保存最小事实集预申请。"
        },
        "character_relationship": {
            "character_pressure": "祁妄的旧签名会让林照夜面对把历史来源责任与当前行为合并追责的诱惑，林照夜也可能为替他洗清而接下过宽责任。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "双方已进入限定专业事实合作，但07仍可能被误写成当前操作者。",
                "pressure_or_interaction": "祁妄只确认会改变本案判断的签名作用域；林照夜既不把不知道当免责，也不把签过改写成当前操控，并明确不会为证明他无责而接过整个旧系统。",
                "after": "合作从限定事实签名推进为彼此不替对方承担虚假整体责任，关系成本增加但未转成浪漫信任。"
            },
            "agency_evidence": "林照夜主动拆分三类责任、限制审计范围、拒绝恶意推定，并删除自动带出的全部历史关联记录后才保存预申请草稿。"
        },
        "prose_emotion": {
            "emotional_start": "三趟车案卷刚封存后的疲惫与源端倒计时压力。",
            "emotional_turn": "白色页面显示缺失的不是列车到站而是旧来源责任闭合，祁妄承认自己保留见证也留下空位；父任务随后从等待见证转成等待责任接收。",
            "scene_texture": "17号窗口只读区、蓝灰白文件夹、独立屏幕、访问倒计时、冻结校验值、访客台边缘与只保存不确认的预申请。"
        },
        "continuity": {
            "inherited_facts_checked": ["CH020父任务引用与三车分片结论", "AUD-LJ-07仅为旧来源签名", "M04/M11无当前槽位分配能力", "交通与担保后果未恢复"],
            "state_change": "兼容层远程重放成立；当前唤醒来自未闭合见证自动重试；旧来源责任闭合缺失；TAI-LJ-2026-1021预申请保存。",
            "open_debt": ["历史闭合责任主体", "07规则校正能力来源", "临时受理边界是否获批", "白页事故完整责任链"]
        },
        "findings": [{
            "code": "THREE_FOLDER_PROCEDURAL_REPRISE",
            "risk": "MEDIUM",
            "disposition": "FIVE_CHAPTER_AUDIT",
            "evidence": "继续使用三色文件夹和字段拆分，存在承接CH020表格化节奏的风险；但本章变量已从三车观察切换为来源、唤醒、执行三种责任主体。",
            "action": "在CH021—CH025窗口核三色结构是否被人物承认、缺失回执、责任接收与现实资格后果转化为叙事推进。"
        }]
    },
    "CH022": {
        "architecture": {
            "chapter_function": "PAYOFF+CLOSE：完成临时资格责任边界审核、三趟车案卷改类与ARC002闭环，并由同住标签产生下一阶段独立签字冲突。",
            "promise_delivery": "历史证据链保留与历史行为责任继任被拆开；身份复制指控被撤销但交通镜像限制和司机真实复核保留，纠错没有被写成全量洗白。",
            "causal_progress": "居家限时接入 -> 展开旧接口默认条款来源 -> 07签名触发责任层拆分 -> 三车独立意见改类 -> 配置最小资格边界 -> 接受失效与无结果 -> 资格生效 -> 同住利益冲突触发独立签字。"
        },
        "character_relationship": {
            "character_pressure": "共同居住既是祁妄合法留在602的现实依据，也会让林照夜的新受理资格产生利益冲突。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "两人已拒绝互相背整体历史责任，但现实同住尚未与公权受理边界正面冲突。",
                "pressure_or_interaction": "祁妄使用独立终端、只提交来源说明且不构成共同申请；林照夜不追问无关旧职级，也不为保住权限删除真实同住标签。",
                "after": "同住从便利性现实依据转成需要独立复核的制度成本，关系推进表现为更高透明度而非亲密确认。"
            },
            "agency_evidence": "林照夜逐项追溯默认条款、拒绝自动推送、坚持三车分别签字并接受资格可能失效，主动换取可追责的最小边界。"
        },
        "prose_emotion": {
            "emotional_start": "凌晨下班后被限时会议叫醒的身体疲惫和私人空间被制度侵入。",
            "emotional_turn": "错误的身份复制指控被正式撤下却未恢复交通服务；资格刚生效，系统立即把同住人改列为必须回避的利益关联对象。",
            "scene_texture": "未吹干的头发、客厅餐桌、两台独立终端、默认勾选框、三份独立意见、交通复核红字撤下与黄色利益冲突提示。"
        },
        "continuity": {
            "inherited_facts_checked": ["TAI预申请最小事实集", "07不等于当前唤醒者", "三车独立责任不能合并", "交通镜像限制与吴建成真实复核仍在"],
            "state_change": "三车案卷改类为历史路线索引重放结算污染；单案临时资格生效；历史责任继任与自动推送关闭；涉及祁妄需独立签字。",
            "open_debt": ["独立签字人", "祁妄同住标签延续方式", "07校正级别", "兼容层选择该路线的原因"]
        },
        "findings": [{
            "code": "BOUNDARY_REVIEW_MEETING_MINUTES_RISK",
            "risk": "MEDIUM",
            "disposition": "FIVE_CHAPTER_AUDIT",
            "evidence": "整章以远程审核推进且规则条款密集，存在会议纪要感；但起床疲劳、客厅双席位、交通限制保留和同住冲突持续产生私人及现实后果。",
            "action": "核窗口中条款是否都改变权利、责任或关系状态，并确认章尾冲突来自既有同住标签而非随机新案。"
        }]
    },
    "CH023": {
        "architecture": {
            "chapter_function": "AFTERMATH+RELATION+CONSEQUENCE：把交通镜像限制和同住利益冲突落成到岗延迟、有限事实签名与第三签字空缺。",
            "promise_delivery": "限制从页面状态变成步行、迟到和夜窗关闭十二分钟；统一上级签字会吞掉有限责任的缺陷通过不生效测试单被现场证明。",
            "causal_progress": "受限步行到岗 -> 记录窗口延迟 -> 拆三类签字 -> 周岑签居住事实 -> 顾见微签医学连续性 -> 祁妄拒绝完整资料 -> 测试并撤销统一责任人 -> 建责任目录 -> 接受缺签不办 -> 徐景山预约。"
        },
        "character_relationship": {
            "character_pressure": "最快办法仍是林照夜或上级替祁妄整体担保，但这会重演单人责任捷径并扩大资料暴露。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "同住关系已触发利益冲突，两人仍可能为维持现实便利回到单人担保。",
                "pressure_or_interaction": "祁妄拒绝完整医疗资料并接受等待第三人；林照夜不替他决定延续标签，也明确缺签就不办。",
                "after": "双方形成共同拒绝单人担保捷径的新关系状态，空白签字框成为真实协作成本。"
            },
            "agency_evidence": "林照夜把抽象限制记录为运营后果，拆分三类责任，制作不生效测试单保全统一责任吞并证据，并选择等待而非越权。"
        },
        "prose_emotion": {
            "emotional_start": "同路却无法使用交通服务的疲惫、迟到羞耻与窗口运行压力。",
            "emotional_turn": "祁妄主动接受四十八小时待复核，不再把她的单人担保当出口；空白签字框不再被解释为拒绝配合。",
            "scene_texture": "小区门口打车页、步行距离、十二分钟空窗、员工与访客不同入口、医院脱敏结论、折叠椅和正常公务预约单。"
        },
        "continuity": {
            "inherited_facts_checked": ["交通镜像限制未撤销", "同住标签为现实居住依据", "涉及祁妄必须独立签字", "祁妄无新增权限"],
            "state_change": "交通限制产生可审计运营延迟；责任目录建立；同住标签待独立复核但现实居住保留；徐景山预约第三签字。",
            "open_debt": ["徐景山是否签署", "72小时资格运行条件", "同住标签最终边界", "交通限制降级材料"]
        },
        "findings": [{
            "code": "RESPONSIBILITY_DIRECTORY_REPRISE",
            "risk": "MEDIUM",
            "disposition": "FIVE_CHAPTER_AUDIT",
            "evidence": "再次拆分谁能证明什么、谁能决定什么，存在责任目录重复；本章新增实质是交通后果、资料拒绝权、统一责任吞并测试和关系后态。",
            "action": "确认窗口不只重复分责语言，而是形成缺签可等待、资料可拒绝和关系不再单人担保的状态变化。"
        }]
    },
    "CH024": {
        "architecture": {
            "chapter_function": "PIVOT+VOLUME CLOSE+NEXT ARC INCITING：让徐景山以有尊严的制度对手提出公共风险问题，共同形成可失败的72小时单领域试运行，并由急诊电话进入医疗ARC。",
            "promise_delivery": "林照夜明确承认证据支持时可以限制具体权限；徐景山也没有用职位否认三车证据，双方把开放与冻结争议写成期限、领域、复核、申诉和暂停条件。",
            "causal_progress": "核第三席作用域 -> 徐景山承认既有结论 -> 城市权限图呈现风险 -> 争论整体冻结与分项限制 -> 林照夜承认愿意合法限制 -> 共写72小时试运行 -> 分别签字 -> 顾见微以真实急诊需求来电。"
        },
        "character_relationship": {
            "character_pressure": "林照夜若为祁妄回避限制立场会失去受理责任可信度，祁妄若插话求情也会让制度争论变成私人偏袒。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "两人已拒绝单人担保，但尚未面对林照夜可能亲手限制失籍者的立场。",
                "pressure_or_interaction": "林照夜不看祁妄便回答愿意在证据支持时限制；祁妄不替她缓和，只阻止徐景山借旧编号替她作答。",
                "after": "合作能够容纳对彼此不利但真实的制度判断，关系基础从互相保护推进到承受独立立场。"
            },
            "agency_evidence": "林照夜把灾难假设拆回具体权限，拒绝虚假效率数字，主动接受期限和失败条件，同时将自身防扩权条款写入签字正文。"
        },
        "prose_emotion": {
            "emotional_start": "第三把折叠椅带来的审查压力和公共风险尺度。",
            "emotional_turn": "林照夜说出愿意依法限制失籍者，祁妄没有求例外；制度分歧被压进可撤销试运行后，急诊电话立即把抽象风险翻成正在流血的人。",
            "scene_texture": "普通访客登记、浅色衬衫、城市权限图、三车目录、折叠椅前移、逐项写入的责任表、急诊推床和血压呼喊。"
        },
        "continuity": {
            "inherited_facts_checked": ["责任目录第三席空缺", "徐景山整体冻结立场", "祁妄无新增权限", "CH017跨节点风险与现实列车后果"],
            "state_change": "徐景山正式成为制度对手；TAI资格进入72小时单领域试运行；同住事实延续无新增权限；VOL01闭合并进入医院识别冲突。",
            "open_debt": ["医疗首案能否在单领域闭合", "徐景山暂停条件是否触发", "祁妄旧冻结条款关联", "07完整身份"]
        },
        "findings": [{
            "code": "IDEOLOGICAL_DEBATE_TRANSCRIPT_RISK",
            "risk": "MEDIUM",
            "disposition": "FIVE_CHAPTER_AUDIT",
            "evidence": "中段连续讨论整体冻结与分项限制，存在观点辩论化；但权限图、三车责任结果、签字正文和急诊电话均让观点改变现实许可。",
            "action": "核徐景山是否保持事实承认与风险尊严、双方是否都付出约束，且急诊入口是否由试运行条件自然触发。"
        }]
    },
    "CH025": {
        "architecture": {
            "chapter_function": "INCITING+CASE：用首名出血患者建立一次院内治疗事件连续性锚点，不恢复完整身份，并把下一案推进为跨班次重复空白。",
            "promise_delivery": "临床排序归顾见微，林照夜只解决床旁、样本和设备结果的当前连续性；急救不因患者拒绝长期身份调用而停止。",
            "causal_progress": "三床临床排序 -> 选择出血患者 -> 识别腕带/监护/样本断裂 -> 删除完整医疗权限包 -> 三岗位有限签字 -> 患者选择资料范围 -> 设90分钟锚点与撤签失败条件 -> 结果归回床旁 -> 七号床交出五张回执。"
        },
        "character_relationship": {
            "character_pressure": "新试运行首案容易让林照夜借成功扩大个人医疗担保，也容易让祁妄以旧知识或关系进入专业席位。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "林照夜与祁妄已能承受独立制度立场，但医疗场景仍可能召回救援捷径。",
                "pressure_or_interaction": "祁妄主动退到普通访客位，不要求进入医疗协查；林照夜按顾见微临床顺序行动，也不把成功折算为个人能力或关系信任。",
                "after": "关系保持边界稳定，祁妄缺席专业决定本身成为成熟协作的一部分，没有用危险场面制造亲密跃迁。"
            },
            "agency_evidence": "林照夜删除完整医疗权限，只建当前事件锚点；拆分床旁、采样、检验岗位责任，保留患者拒绝，并接受任何原始确认撤销即停止追加。"
        },
        "prose_emotion": {
            "emotional_start": "急诊背景噪声、出血患者和三张床同时等待形成的现实紧迫。",
            "emotional_turn": "系统没有认出章禾的过去，只把已经产生的检验结果还回三号床；患者随后担心这张单会不会变成欠下的新身份。",
            "scene_texture": "三格床旁画面、腕带、监护会话、封签试管、固定交接窗口、护理换带规则、90分钟倒计时和折旧的五张纸回执。"
        },
        "continuity": {
            "inherited_facts_checked": ["72小时单领域试运行", "徐景山仅独立复核不签医疗事实", "顾见微决定临床紧迫性", "祁妄无交通及医疗权限"],
            "state_change": "章禾当前治疗事件连续性建立；完整医疗身份仍未核验；三类医院岗位有限签字成立；另两名患者待处理；七号床出现五次无名急诊历史。",
            "open_debt": ["七号床五次事件是否同一人", "跨班次岗位责任", "十一号床院感边界", "90分钟锚点到期后续"]
        },
        "findings": [{
            "code": "MEDICAL_WORKFLOW_LIST_RISK",
            "risk": "MEDIUM",
            "disposition": "FIVE_CHAPTER_AUDIT",
            "evidence": "腕带、监护、样本、岗位签字与范围字段较密，存在医疗流程说明感；但出血顺序、患者拒绝、换带动作和结果回床构成连续现场因果。",
            "action": "核医学内容是否只处理架空记录机制、未虚构具体诊疗结论，并确认首案完成后没有批量处理三人。"
        }]
    }
}


def main() -> None:
    profile = read_json(PROFILE_PATH)
    quality = read_json(QUALITY_REGISTRY_PATH)
    profile_sha = blob_sha(PROFILE_PATH)
    assert profile["schema_version"] == "1.0" and profile["status"] == "ACTIVE" and profile["applies_from_chapter"] == 1

    sys.path.insert(0, str(ROOT / "scripts/novel_quality_runtime"))
    from common import load_project_layout  # type: ignore
    from creative_craft import scan_degradation, validate_range  # type: ignore
    layout = load_project_layout(PROJECT)

    rows: list[dict[str, str]] = []
    review_refs: list[str] = []
    open_codes: set[str] = set()
    for number in range(21, 26):
        chapter = f"CH{number:03d}"
        chapter_entry = quality["chapters"][chapter]
        formal = PROJECT / chapter_entry["current_formal_path"]
        formal_sha = blob_sha(formal)
        assert formal_sha == chapter_entry["current_blob_sha"], f"{chapter} blob drift: {formal_sha} != {chapter_entry['current_blob_sha']}"
        rows.append({"chapter": chapter, "blob_sha": formal_sha})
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
            "contract_ref": chapter_entry["contract_ref"],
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
        for finding in info["findings"]:
            if finding.get("risk") in {"MEDIUM", "LOW"} and finding.get("disposition") != "RESOLVED_NOW":
                open_codes.add(str(finding["code"]))
        chapter_entry["creative_craft_gate"] = {
            "profile_id": profile["profile_id"],
            "profile_blob_sha": profile_sha,
            "review_ref": review_ref,
            "result": "PASS",
            "blob_sha": formal_sha,
            "evidence_complete": True,
        }

    window_ref = "audits/CREATIVE_CRAFT_WINDOW_CH021_CH025_20260713.json"
    window = {
        "gate": "CREATIVE_CRAFT_FIVE_CHAPTER_AUDIT_V1",
        "type": "FIVE_CHAPTER",
        "project": PROJECT.name,
        "from_chapter": 21,
        "to_chapter": 25,
        "profile_id": profile["profile_id"],
        "profile_blob_sha": profile_sha,
        "chapter_blob_set": rows,
        "result": "PASS",
        "reader_promise_review": "CH021—CH022完成旧交通路线重放案的源端责任与现行接收闭环；CH023把资格与交通限制落到步行、迟到和空白签字；CH024用有尊严的制度对手建立可失败试运行；CH025立刻用一名正在出血的患者验证单领域、有限身份连续性。五章持续兑现规则反转、现实代价与责任重新分配。",
        "architecture_review": "窗口不是五次同型受理：源端审计、居家边界审核、现实余波、制度对抗、急诊现场依次换挡。CH021—CH024虽然程序密集，但每章改变不同层级的责任状态；CH025以床旁动作和患者选择完成ARC切换，避免连续会议结构。",
        "character_relationship_review": "林照夜与祁妄从不替对方承担整体历史责任，推进到不删除真实同住冲突、不使用单人担保捷径、能够承受林照夜愿依法限制失籍者的独立立场。CH025祁妄主动退出专业席位，关系增长体现为边界成熟，而非危险救援后的暧昧确认。",
        "prose_emotion_review": "CH021三色结构与CH022远程审核有说明风险，CH024亦有高密度观点对话；但倒计时、未吹干的头发、步行迟到、折叠椅、急诊噪声、出血、腕带与血样持续让规则落入身体和现实岗位。CH025明显改变语言载体与节奏，使前四章的制度讨论获得即时生命后果。",
        "anti_repeat_review": "上一十章明令停止继续叠加预注册互盲实验，本窗口已遵守：CH021直接审源端，CH022处理资格边界，CH023处理生活和关系后果，CH024建立制度对手，CH025进入医疗现场。虽反复使用有限签字，但签字对象从历史来源、资格条款、现实事实、制度暂停条件到治疗事件逐层变化，未形成同一套流程重置。CH026以后应保留医院岗位与患者动作，避免每名患者都重复‘拆权限包—三人签字—限时锚点’的固定赢法。",
        "medium_low_risks_reviewed": sorted(open_codes),
        "risk_dispositions": {
            "THREE_FOLDER_PROCEDURAL_REPRISE": "CLOSED_FOR_CH021：三色文件夹承接旧形式但拆的是来源、唤醒、执行责任，并以祁妄承认留下空位及父任务等待接收形成情绪和决策转折；CH022后不再沿用三色结构。",
            "BOUNDARY_REVIEW_MEETING_MINUTES_RISK": "CLOSED_FOR_CH022：每项条款都改变资格、交通或独立签字状态，且居家疲惫与同住利益冲突把会议结果带回现实生活；不是无后果会议纪要。",
            "RESPONSIBILITY_DIRECTORY_REPRISE": "CLOSED_FOR_CH023：本章新增交通到岗延迟、资料拒绝权、统一责任吞并测试和缺签可等待，关系后态从单人担保转为共同拒绝捷径。",
            "IDEOLOGICAL_DEBATE_TRANSCRIPT_RISK": "CLOSED_FOR_CH024：徐景山承认既有证据并承担暂停责任，林照夜也承认合法限制和失败条件；争论写入可撤销试运行，随后由急诊电话验证，未停留在观点输赢。",
            "MEDICAL_WORKFLOW_LIST_RISK": "CLOSED_FOR_CH025_WITH_FORWARD_CONTROL：医疗内容只处理架空记录归属，不编造药理或诊疗结论；出血顺序、患者拒绝、换腕带和结果回床构成动作链。CH026以后不得机械复制同样的三签加限时锚点结构。"
        },
        "prose_changes": [],
        "conclusion": "CH021—CH025正式五章深审通过，当前正文无需强制改写；所有中低风险已在窗口层逐项处置并设置CH026以后前向限制。",
        "next_action": "FORMAL_REVIEW_CH026_CH030",
        "reviewed_at": "2026-07-13",
    }
    write_json(PROJECT / window_ref, window)

    audit_registry = read_json(AUDIT_REGISTRY_PATH)
    audit_registry["profile_blob_sha"] = profile_sha
    audit_registry["audits"] = [
        item for item in audit_registry.get("audits", [])
        if not (item.get("type") == "FIVE_CHAPTER" and item.get("from_chapter") == 21 and item.get("to_chapter") == 25)
    ]
    audit_registry["audits"].append({
        "type": "FIVE_CHAPTER",
        "from_chapter": 21,
        "to_chapter": 25,
        "review_ref": window_ref,
        "result": "PASS",
        "chapter_blob_set": rows,
        "medium_low_risks_reviewed": sorted(open_codes),
    })
    audit_registry["baseline"]["result"] = "IN_PROGRESS_CH001_CH025_PASS"
    audit_registry["progress"] = {
        "whole_book_diagnostic": "MACRO_COMPLETE_BATCH_READING_CONTINUES",
        "completed_batches": ["CH001-CH005", "CH006-CH010", "CH011-CH015", "CH016-CH020", "CH021-CH025"],
        "active_batch": "CH026-CH030",
        "reaudited_until": 25,
        "next_required_audit": "CREATIVE_CRAFT_FIVE_CHAPTER_CH026_CH030_AND_TEN_CHAPTER_CH021_CH030",
    }
    write_json(AUDIT_REGISTRY_PATH, audit_registry)

    quality["registry_status"] = "CREATIVE_CRAFT_REAUDIT_CH001_CH025_PASS_CH026_CH034_PENDING"
    quality["production_ready"] = False
    quality["creative_craft_reaudit"] = {
        "task_ref": "工程元数据/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_20260713.json",
        "profile_id": profile["profile_id"],
        "profile_blob_sha": profile_sha,
        "completed_until": 25,
        "active_batch": "CH026-CH030",
        "five_chapter_audit_ref": window_ref,
        "status": "IN_PROGRESS",
    }
    write_json(QUALITY_REGISTRY_PATH, quality)

    validation = validate_range(PROJECT, ROOT, 1, 25, require_scheduled_audits=True)
    validation_ref = "检查点/CREATIVE_CRAFT_RANGE_VALIDATION_CH001_CH025_20260713.json"
    write_json(PROJECT / validation_ref, validation)
    if validation["result"] != "PASS":
        raise SystemExit("Creative Craft CH001-CH025 validation failed: " + "; ".join(validation["blocking_reasons"]))

    task = read_json(TASK_PATH)
    task["progress"] = {
        "whole_book_diagnostic": "MACRO_COMPLETE_BATCH_READING_CONTINUES",
        "completed_batches": ["CH001-CH005", "CH006-CH010", "CH011-CH015", "CH016-CH020", "CH021-CH025"],
        "active_batch": "CH026-CH030",
        "reaudited_until": 25,
        "latest_window_audit_ref": window_ref,
        "latest_validation_ref": validation_ref,
        "next_action": "FORMAL_REVIEW_CH026_CH030",
    }
    write_json(TASK_PATH, task)

    handoff_ref = "handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH025_PASS_20260713.json"
    handoff = {
        "schema_version": "1.0",
        "handoff_id": "FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH025_PASS_20260713",
        "project": PROJECT.name,
        "execution_origin": "web_chatgpt",
        "execution_owner": "web_chatgpt",
        "status": "CH001_CH025_PASS",
        "formal_until": 34,
        "reaudited_until": 25,
        "prose_changed": False,
        "current_batch_blobs": rows,
        "profile_id": profile["profile_id"],
        "profile_blob_sha": profile_sha,
        "chapter_review_refs": review_refs,
        "five_chapter_audit_ref": window_ref,
        "range_validation_ref": validation_ref,
        "next_batch": "CH026-CH030",
        "next_action": "FORMAL_REVIEW_CH026_CH030",
        "session_rotation_required": False,
        "resume_entrypoint": "CURRENT.json",
        "created_at": "2026-07-13",
    }
    write_json(PROJECT / handoff_ref, handoff)

    current = read_json(CURRENT_PATH)
    novel = current["novels"]["night-registrar-001"]
    novel.update({
        "status": "FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH025_PASS_CH026_CH034_PENDING",
        "next_action": "FORMAL_REVIEW_CH026_CH030",
        "latest_handoff_ref": str((PROJECT / handoff_ref).relative_to(ROOT)),
        "creative_craft_profile_blob_sha": profile_sha,
        "reaudited_until": 25,
        "active_reaudit_batch": "CH026-CH030",
    })
    current_task = current.get("current_task", {})
    if current_task.get("project_id") == "night-registrar-001":
        current_task.update({
            "phase": "CH001_CH025_PASS_CH026_CH030_REVIEW_NEXT",
            "handoff_path": str((PROJECT / handoff_ref).relative_to(ROOT)),
            "creative_craft_profile_blob_sha": profile_sha,
            "active_batch": "CH026-CH030",
            "completed_batches": ["CH001-CH005", "CH006-CH010", "CH011-CH015", "CH016-CH020", "CH021-CH025"],
            "reaudited_until": 25,
            "next_action": "FORMAL_REVIEW_CH026_CH030",
        })
    current["updated_at"] = "2026-07-13"
    write_json(CURRENT_PATH, current)
    print("Creative Craft CH001-CH025 re-audit: PASS")


if __name__ == "__main__":
    main()
