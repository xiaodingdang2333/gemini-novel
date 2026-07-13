#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Finalize the Web ChatGPT Creative Craft re-audit for Night Registrar CH011-CH015."""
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
CONTRACT_REF = "章节合同/CREATIVE_CRAFT_REAUDIT_CONTRACT_CH011_CH015_20260713.md"


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def blob_sha(path: Path) -> str:
    return subprocess.check_output(["git", "hash-object", str(path)], cwd=ROOT, text=True).strip()


CONTRACT_TEXT = """# CH011—CH015 Creative Craft 复审合同补充

适用任务：`FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_20260713`
原始合同继续有效；本文件补齐 Creative Craft V1 的章节级字段。

## CH011
- reader_promise：让读者看到“系统给出的完整路线”如何被拆成实体进入、途中见证和最终结算三条不同责任链，并发现第一处没人承认的进站缺口。
- emotional_start：林照夜在交通服务仍被冻结、同住与担保责任仍未结束的疲惫状态下，面对连续三晚出现的多个祁妄。
- emotional_turn：原始闸机、人工通道和离线回补均找不到祁妄，完整路线第一次从确定事实变成需要追责的合并结论。
- relationship_beat：祁妄要求她相信自述 -> 林照夜只记录“本人陈述、待核”并要求旧经验注明来源 -> 两人的合作继续以可核事实而非私人信任推进。
- genre_delivery：地铁路线卡、闸机责任摘要、临时交通担保、候办区访客单和具名协查申请共同承载都市规则异闻。
- scene_texture：凌晨候办区、第二排椅子、黑色雨伞、出租与步行代价、横放A4纸和天亮前仍挂着的路线卡。
- anti_repeat_delta：与CH009—CH010的批量医疗队列不同，本章聚焦单一交通轨迹的来源拆分，没有倒计时、批量勾选或新权限兑现。

## CH012
- reader_promise：让读者看到有人确实从人工通道进站，却仍不能被轻率等同为祁妄；同时揭示一条完整路线由不同上游片段拼接而成。
- emotional_start：林照夜睡眠不足、交通受限，但进入现实站务责任现场后仍逐项排除最省事的解释。
- emotional_turn：巡乘员吴建成的三处具名目击被系统当成疲劳异常，随后空白终点处理单引出一个自称坐了七年末班车的老人。
- relationship_beat：林照夜先提醒祁妄不要因画面出现而擅自证明自己 -> 祁妄接受访客边界并只提供有限观察 -> 两人的协作成本从信息披露扩展到行动克制。
- genre_delivery：人工通道纸册、离线闸机回补、巡乘车厢图、来源片段编号和终点清车记录构成可追责的异常交通调查。
- scene_texture：磨白封边的交接册、旧灰黑卡、控制室、车厢图、巡乘员的怒气和空白了三天的处理栏。
- anti_repeat_delta：本章不再证明“系统缺少来源”这一抽象命题，而是让普通站务人员分别承担放行、交接、巡乘和清车责任，并以常守义开启新的证据变量。

## CH013
- reader_promise：让读者看到一个现实中已经离站的人，如何被电子行程持续判定“还在路上”，并证明历史路线关联并非祁妄独有。
- emotional_start：一张被咖啡杯压出圆印的空白处理单，把“没人处理”改写为“现实动作无处落字段”。
- emotional_turn：常守义当夜完成可追责的现实离站，电子行程却仍指向已停用的柳巷；林照夜由此获得对第三晚祁妄记录的同类来源结构。
- relationship_beat：祁妄不借旧术语抢答，林照夜也不以他的知识替代站务证据 -> 双方保持克制分工 -> 当前调查从个人辩解升级为可跨个案验证的共同事实。
- genre_delivery：纸票、员工通道、历史乘降点、旧月票夹、具名离站见证与仍未结束的电子行程共同兑现公共系统承载异闻的题材承诺。
- scene_texture：咖啡杯圆印、灰衣老人、旧帆布袋、褪色月票封套、末班站台、员工通道和停运后的站口。
- anti_repeat_delta：与CH011—CH012围绕祁妄的身份轨迹不同，本章以常守义的现实生活代价和旧目的节点验证机制，避免同一人物反复自证。

## CH014
- reader_promise：让读者获得一次严格的同秒反证：老城门节点关联祁妄时，现实中的祁妄正坐在市民中心并与具名巡查人员说话。
- emotional_start：安保室被反锁，林照夜面对“没有离场记录”仍拒绝把缺失当成正向证明。
- emotional_turn：独立消防时钟、工牌巡查点、同秒画面和周岑具名陈述闭合关键窗口，随后异常来源落到2019年已退役且无当前责任组的M04节点。
- relationship_beat：祁妄识别出M04用途但试图把旧审计权限留在过去 -> 林照夜划定“会影响当前责任的历史必须披露” -> 关系边界从口头来源记录推进到具体旧节点责任。
- genre_delivery：消防联动测试、候办区分段监控、退役设备索引、维护路线见证和交通复核状态变更共同构成程序化异闻反转。
- scene_texture：反锁的安保室、半张楼层图、应急灯、椅背上的深色外套、纸袋、旧节点编号和停在桌边的手指。
- anti_repeat_delta：本章从来源拆分转为同秒现实冲突和退役物理节点，核心证据由交通站务转为独立消防与安保责任，不重复前两章的人工通道调查。

## CH015
- reader_promise：让读者看到人物关系不是靠无条件信任推进，而是通过“相关性测试”和双方受限的书面同意，合法取得M04只读核验资格。
- emotional_start：17号窗口不开灯，祁妄试图避免旧来源重新挂回当前身份，林照夜必须决定查到哪里才不越界。
- emotional_turn：祁妄承认AUD-LJ-07/M04-R是自己的路线审查签名，并亲自签署最小作用域同意；随后物理封条完整却出现02:26逻辑唤醒。
- relationship_beat：祁妄想替林照夜删去可能伤害双方的旧来源 -> 林照夜以访问、安全和责任三栏限制披露范围 -> 两人形成双方都被约束、各自承担风险的现行合作。
- genre_delivery：退役封存单、旧来源签名、一次性作用域同意、维护安全组审批、物理封条与无工单逻辑唤醒共同推进异常治理。
- scene_texture：半拉百叶窗、桌面窄光、泛黄扫描件、红框退役条款、被压出折痕的同意书、地下维护间和早两秒的唤醒日志。
- anti_repeat_delta：本章不以新增异常对象或现场追逐制造高潮，而把信息权、风险与访问资格写成关系和案件的同一选择，并把下一章推向实体核验现场。
"""


DATA: dict[str, dict[str, Any]] = {
    "CH011": {
        "architecture": {
            "chapter_function": "SETUP+DIAGNOSIS：开启交通多实例案，把合并路线拆为进站、途中节点和结算三层责任。",
            "promise_delivery": "画面和结算均被保留，但完整路线不再被当成单一事实；女主没有靠私人目击或祁妄自述直接洗清责任。",
            "causal_progress": "三晚多实例通知 -> 核一次性权限已消费 -> 记录祁妄自述与旧经验来源 -> 拆分路线责任 -> 查原始进站摘要为空 -> 发出运营保全协查。"
        },
        "character_relationship": {
            "character_pressure": "祁妄希望自述被相信，林照夜既承担担保风险又必须避免把私人信任写成证据。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "双方已建立不互相代签、证据到哪查到哪的调查合作。",
                "pressure_or_interaction": "祁妄追问她是否相信自己；林照夜只记录待核自述，并把旧审计经验作为明确来源而非结论。",
                "after": "合作继续，但私人信任仍未替代交通责任；祁妄的知识只能在注明来源后进入判断。"
            },
            "agency_evidence": "林照夜主动拆分系统时间轴、查原始设备责任、限制结论强度并发起协查，而非接受身份复制标签。"
        },
        "prose_emotion": {
            "emotional_start": "交通冻结、睡眠不足和持续担保带来的疲惫与警觉。",
            "emotional_turn": "系统完整路线与原始进站空白并置，压迫感从“多个祁妄”转为“没有一扇门愿意负责”。",
            "scene_texture": "黑色雨伞、候办区第二排、凌晨页面、A4纸三条线、访客单和窗外未亮的天。"
        },
        "continuity": {
            "inherited_facts_checked": ["CH010后交通服务仍冻结", "祁妄次卧留宿单按72小时重登", "十五分钟交通权限一次性且已消费", "双方调查合作仍受来源边界约束"],
            "state_change": "交通多实例从身份复制优先转为路线责任来源缺口；第一晚临江东被确定为下一现场。",
            "open_debt": ["匿名实体是否进站", "三个途中节点为何持续关联祁妄", "历史路线关联来源", "第二、第三晚责任链"]
        },
        "findings": [
            {
                "code": "SHORT_PARAGRAPH_RHYTHM_REVIEW",
                "risk": "MEDIUM",
                "disposition": "FIVE_CHAPTER_AUDIT",
                "evidence": "退化扫描记录短段比例约0.7692，且前半章存在系统字段与短问答交替。",
                "action": "在CH011—CH015连续阅读中确认短段是否由证据切换、人物动作和悬念递进支撑。"
            }
        ]
    },
    "CH012": {
        "architecture": {
            "chapter_function": "INVESTIGATION+PIVOT：闭合第一晚实体进入候选，证明完整路线由不同来源片段合并，并引出常守义。",
            "promise_delivery": "有人进站、节点看见祁妄、系统完成结算被保留为三个不同强度的事实，没有被合并成一个省事结论。",
            "causal_progress": "核离线回补 -> 找到匿名人工放行 -> 验三处节点与两段来源 -> 保留吴建成具名目击 -> 发现空白终点滞留记录 -> 常守义进入调查。"
        },
        "character_relationship": {
            "character_pressure": "祁妄既是被复核对象又掌握旧系统知识，任何主动靠近异常画面都可能扩大双方责任。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "祁妄自述只能待核，行动边界尚未写入现场协查。",
                "pressure_or_interaction": "林照夜明确要求他不得折行或擅自证明自己；祁妄接受访客证范围，只在被询问时提供有限判断。",
                "after": "合作新增行动克制成本，林照夜不替他认人，祁妄也不越权进入线路。"
            },
            "agency_evidence": "她核班组和回补、让周荃只签敢负责的事实、拒绝替系统选错法，并保存吴建成具体位置。"
        },
        "prose_emotion": {
            "emotional_start": "三小时睡眠、四十六块八车费和过万步数形成现实代价。",
            "emotional_turn": "吴建成被系统判成疲劳异常的愤怒，转为终点空白记录中一个坐了七年末班车的老人。",
            "scene_texture": "运营控制室、磨白纸册、旧卡、车厢图、对讲交接、巡乘员发黑的脸和空白处理栏。"
        },
        "continuity": {
            "inherited_facts_checked": ["第一晚临江东进站责任缺口", "祁妄访客身份无乘车权限", "交通权限已消费", "第三晚同秒冲突尚未验证"],
            "state_change": "第一晚出现匿名男性实体进入候选；完整轨迹被证实至少由两个来源片段合并；常守义旧行程成为机制样本。",
            "open_debt": ["匿名男性与祁妄是否同一人", "吴建成三处目击如何成立", "常守义七年乘车说法", "历史路线来源为何拼接"]
        },
        "findings": [
            {
                "code": "PROCEDURAL_RHYTHM_REPETITION_REVIEW",
                "risk": "LOW",
                "disposition": "FIVE_CHAPTER_AUDIT",
                "evidence": "连续使用核日志、签责任、限制结论的调查方法，需确认不是对前章结构的机械复用。",
                "action": "对照本章新增的普通站务责任、匿名实体和巡乘记忆风险，判断问题变量是否充分变化。"
            }
        ]
    },
    "CH013": {
        "architecture": {
            "chapter_function": "MECHANISM SAMPLE+ADVANCE：用常守义闭合现实离站与电子行程冲突，并把历史路线来源扩展为跨个案机制。",
            "promise_delivery": "老人长期反复乘坐只按可核材料成立，不被夸写成七年每日连续；现实离站与电子状态被分别保全。",
            "causal_progress": "找回纸背离站事实 -> 核两个月与跨年度材料 -> 现场建立完整现实乘车链 -> 旧柳巷目的节点接管新行程 -> 四方签现实离站 -> 回查祁妄第三晚同秒冲突。"
        },
        "character_relationship": {
            "character_pressure": "常守义个案可能诱使祁妄用旧术语提前解释，也可能让林照夜借他的知识跳过现实证据。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "祁妄需在现场行动上克制，但信息边界仍受当前相关性测试。",
                "pressure_or_interaction": "祁妄不抢答老人机制，林照夜也不追问无关旧称，只用可核纸证和普通工作人员见证推进。",
                "after": "两人形成更稳定的分工：旧知识暂不替代现实责任，个人辩解转为跨案验证。"
            },
            "agency_evidence": "她限定证据年份与强度，拒绝强制结束旧行程，组织四方现实离站并主动把机制回扣第三晚。"
        },
        "prose_emotion": {
            "emotional_start": "纸背铅笔字把空白行政记录还原为普通值班员真实做过的事。",
            "emotional_turn": "常守义真正跨出站门却仍被系统判定在路上，随后他说“柳巷还没到”，把制度冲突落到个人生活。",
            "scene_texture": "咖啡杯圆印、员工通道、灰衣老人、旧帆布袋、褪色月票、末班车门和停运站口。"
        },
        "continuity": {
            "inherited_facts_checked": ["CH012终点空白记录", "常守义只具备有限重复见证", "祁妄第一晚历史来源片段", "第三晚市民中心访客单"],
            "state_change": "常守义现实离站被可追责保全；柳巷旧目的节点持续挂接新行程；第三晚启动市民中心同秒在场核验。",
            "open_debt": ["柳巷旧行程为何未闭合", "祁妄与常守义共享的来源结构", "第三晚02:26实体位置", "第二晚权限不足材料"]
        },
        "findings": [
            {
                "code": "CASE_WITHIN_CASE_SCOPE_RISK",
                "risk": "LOW",
                "disposition": "FIVE_CHAPTER_AUDIT",
                "evidence": "常守义占据完整章节，存在支线情感强于祁妄主案、造成主线偏移的潜在风险。",
                "action": "检查该案是否提供不可替代的机制证据并在章末明确回扣第三晚。"
            }
        ]
    },
    "CH014": {
        "architecture": {
            "chapter_function": "PROOF+RECLASSIFICATION：以独立同秒证据排除第三晚实体复制，并把异常来源定位到退役M04维护节点。",
            "promise_delivery": "不是用“没出门记录”或“没有交通权限”做反证，而是用同秒正向在场和独立责任组闭合关键窗口。",
            "causal_progress": "核四出口与分段监控 -> 用消防时钟校准同秒 -> 周岑具名近距陈述 -> 保全前后十二分钟 -> 展开老城门来源 -> 定位M04退役节点 -> 修改复核风险状态。"
        },
        "character_relationship": {
            "character_pressure": "M04用途进入当前案件后，祁妄继续保留旧审计历史会直接限制林照夜的风险判断。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "双方允许保留不影响当前决定的历史。",
                "pressure_or_interaction": "祁妄承认审过M04却以旧权限为由停住；林照夜明确M04如何见证路线已属当前责任相关历史。",
                "after": "披露边界从抽象规则收紧为具体节点：无关职级可保留，影响当前来源的历史必须进入下一步。"
            },
            "agency_evidence": "她拒绝缺失即证明，组织独立时钟与具名陈述，限制证据用途并主动申请改写风险分类。"
        },
        "prose_emotion": {
            "emotional_start": "反锁安保室和不完整监控带来的证据焦虑。",
            "emotional_turn": "祁妄在同一秒抬头看应急灯，实体复制假设崩塌；M04无当前责任组却发出关联，把安心立刻推回历史风险。",
            "scene_texture": "反锁门、楼层图、应急灯、第二排椅子、纸袋、巡查终端、退役设备编号和停在桌沿的手。"
        },
        "continuity": {
            "inherited_facts_checked": ["第三晚23:51进入市民中心", "02:26老城门视觉关联", "折行不能制造同秒复制", "吴建成三处目击仍在疲劳复核"],
            "state_change": "第三晚实体复制证据不足；交通风险状态改为路线记录来源冲突；M04成为下一核心节点；祁妄旧审计关联升级。",
            "open_debt": ["M04为什么在2019后仍唤醒", "祁妄审查M04的具体作用域", "吴建成是否看见路线投影", "第一、第二晚是否同机制"]
        },
        "findings": [
            {
                "code": "NEGATIVE_ASSERTION_REFRAIN_DENSITY",
                "risk": "LOW",
                "disposition": "FIVE_CHAPTER_AUDIT",
                "evidence": "本章多次用“没有记录不等于没有发生”“不是某种证明”限制结论，需确认其仍服务证据强度而非形成固定口头模板。",
                "action": "结合具体独立时钟、近距陈述和证据用途限制审查重复感。"
            }
        ]
    },
    "CH015": {
        "architecture": {
            "chapter_function": "RELATION+ACCESS GATE：把旧来源披露转化为三栏相关性测试，合法取得M04最小只读访问，并以无工单逻辑唤醒收尾。",
            "promise_delivery": "祁妄既没有被迫交出全部过去，也不能替林照夜删去会改变访问、安全或责任的事实；访问权限由现行责任组和书面作用域共同成立。",
            "causal_progress": "提出只查设备 -> 识别旧来源持有人资格 -> 三栏相关性测试 -> 核封存单与AUD-LJ-07/M04-R -> 限定不可初始化动作 -> 签一次性作用域 -> 维护组批准 -> 发现02:26逻辑唤醒。"
        },
        "character_relationship": {
            "character_pressure": "祁妄担心旧来源重新挂回当前身份，林照夜则可能因信息不全承担错误现场风险。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "当前相关历史必须披露，但谁决定相关性仍主要靠林照夜追问。",
                "pressure_or_interaction": "双方用访问资格、安全和当前责任三栏逐项判断；祁妄亲自签最小作用域，林照夜书面承认不得借机展开其他旧记录。",
                "after": "形成双方都受限制的合作：祁妄承担历史重新关联，林照夜承担不越界和只读保全责任。"
            },
            "agency_evidence": "她设计相关性测试、缩小同意书时空与对象范围、接受暂不知晓的路径终点，并取得现行维护组批准。"
        },
        "prose_emotion": {
            "emotional_start": "半暗窗口内的克制谈判，双方都清楚披露可能增加现实风险。",
            "emotional_turn": "祁妄按下确认并把自己挂回当前责任，随后完整封条与无工单唤醒形成新的不安。",
            "scene_texture": "半拉百叶窗、桌面窄光、泛黄封存单、红框条款、同意书折痕、地下维护间和早两秒的日志。"
        },
        "continuity": {
            "inherited_facts_checked": ["M04为退役维护路线见证节点", "祁妄曾审过M04", "旧来源可在当前相关时披露", "第三晚02:26关联已被同秒反证"],
            "state_change": "AUD-LJ-07/M04-R作为受限旧来源提交人进入现行案卷；现场只读核验获批；M04逻辑唤醒时间确定为02:26:12。",
            "open_debt": ["唤醒调用者和范围", "最后一次有效见证", "未闭合维护路径终点", "物理封存与逻辑日志为何分离"]
        },
        "findings": [
            {
                "code": "ALTERNATING_DIALOGUE_RUN_REVIEW",
                "risk": "MEDIUM",
                "disposition": "FIVE_CHAPTER_AUDIT",
                "evidence": "前半章存在连续短问答和逐项相关性判断，需确认未延续CH007—CH008已被前向限制的固定谈判节奏。",
                "action": "检查每轮问答是否改变访问资格、现场动作或双方责任，并确认有文件、动作和风险后果打断。"
            }
        ]
    }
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

    rows_11_15: list[dict[str, str]] = []
    review_refs: list[str] = []
    for number in range(11, 16):
        chapter = f"CH{number:03d}"
        formal = PROJECT / quality["chapters"][chapter]["current_formal_path"]
        formal_sha = blob_sha(formal)
        rows_11_15.append({"chapter": chapter, "blob_sha": formal_sha})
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

    open_codes: set[str] = set()
    for chapter in DATA:
        for finding in DATA[chapter]["findings"]:
            if finding.get("risk") in {"MEDIUM", "LOW"} and finding.get("disposition") != "RESOLVED_NOW":
                open_codes.add(str(finding["code"]))

    audit_ref = "audits/CREATIVE_CRAFT_WINDOW_CH011_CH015_20260713.json"
    audit = {
        "gate": "CREATIVE_CRAFT_FIVE_CHAPTER_AUDIT_V1",
        "type": "FIVE_CHAPTER",
        "project": PROJECT.name,
        "from_chapter": 11,
        "to_chapter": 15,
        "profile_id": profile["profile_id"],
        "profile_blob_sha": profile_sha,
        "chapter_blob_set": rows_11_15,
        "result": "PASS",
        "review_dimensions": {
            "reader_promise": "CH011拆开完整路线责任，CH012把匿名实体、视觉节点和结算来源分层，CH013用常守义证明现实离站与历史目的节点冲突，CH014完成同秒反证并定位M04，CH015把旧来源披露和现场访问写成双方受限合作；五章均有独立交付。",
            "architecture": "五章形成“发现多实例—拆责任—跨案验证—同秒反证—取得源端访问”的连续因果。常守义不是独立单元归零，而是提供历史路线机制样本并在章末回扣祁妄第三晚。",
            "character_relationship": "林照夜与祁妄的关系从自述待核、行动克制推进到具体旧节点相关性测试；CH015的同意不是恋爱确认，而是双方各自承担可追踪风险和不越界义务。",
            "prose_emotion": "程序信息密度高，但每章均由现实代价、普通工作人员、物件和身体/动作承载。CH015问答较密，却持续改变访问资格、披露范围和现场禁令，并被封存单、签字动作和折痕打断。",
            "anti_repeat": "五章虽都使用责任拆分方法，但核心变量依次是进站来源、巡乘见证、旧目的节点、同秒实体冲突和历史访问资格；第三方责任人、场景、证据形态和情绪落点均发生变化。"
        },
        "medium_low_risks_reviewed": sorted(open_codes),
        "risk_dispositions": {
            "SHORT_PARAGRAPH_RHYTHM_REVIEW": "CLOSED_FOR_CH011_CH015：CH011短段主要承担系统字段、问答结论和证据层级切换；CH012—CH015长短段比例自然回稳，未形成连续金句化或无锚点碎片。",
            "PROCEDURAL_RHYTHM_REPETITION_REVIEW": "CLOSED_CURRENT_WINDOW_WITH_FORWARD_CONTROL：同一职业方法持续存在，但每章改变责任主体、证据类型和失败风险；CH016—CH020不得再次完整复制“调日志—签字—改状态”的同序列。",
            "CASE_WITHIN_CASE_SCOPE_RISK": "CLOSED_FOR_CH013：常守义提供跨个案历史来源结构、现实离站见证和柳巷旧目的节点，直接触发第三晚同秒核验，不是可删支线。",
            "NEGATIVE_ASSERTION_REFRAIN_DENSITY": "CLOSED_CURRENT_WINDOW_WITH_FORWARD_CONTROL：否定式判断均用于限制证据强度，并由正向证据替代；后续需减少连续使用“没有不等于”“不是证明”的显性阐释。",
            "ALTERNATING_DIALOGUE_RUN_REVIEW": "CLOSED_FOR_CH015_WITH_FORWARD_CONTROL：每轮问答都改变相关性三栏、访问条件、现场禁令或双方责任，且有文书和动作承载；CH016以后不得连续复用同型边界谈判。"
        },
        "prose_changes": [],
        "conclusion": "CH011—CH015正式复审通过，当前正文无需强制改写；中低风险已在五章窗口逐项处置并转为后续前向控制。",
        "next_action": "FORMAL_REVIEW_CH016_CH020_AND_COMPLETE_TEN_CHAPTER_AUDIT_CH011_CH020",
        "reviewed_at": "2026-07-13"
    }
    write_json(PROJECT / audit_ref, audit)

    audit_registry = read_json(AUDIT_REGISTRY_PATH)
    audit_registry["profile_blob_sha"] = profile_sha
    audit_registry["audits"] = [
        item for item in audit_registry.get("audits", [])
        if not (item.get("type") == "FIVE_CHAPTER" and item.get("from_chapter") == 11 and item.get("to_chapter") == 15)
    ]
    audit_registry["audits"].append({
        "type": "FIVE_CHAPTER",
        "from_chapter": 11,
        "to_chapter": 15,
        "review_ref": audit_ref,
        "result": "PASS",
        "chapter_blob_set": rows_11_15,
        "medium_low_risks_reviewed": sorted(open_codes)
    })
    audit_registry["baseline"]["result"] = "IN_PROGRESS_CH001_CH015_PASS"
    audit_registry["progress"] = {
        "whole_book_diagnostic": "MACRO_COMPLETE_BATCH_READING_CONTINUES",
        "completed_batches": ["CH001-CH005", "CH006-CH010", "CH011-CH015"],
        "active_batch": "CH016-CH020",
        "reaudited_until": 15,
        "next_required_audit": "CREATIVE_CRAFT_TEN_CHAPTER_CH011_CH020"
    }
    write_json(AUDIT_REGISTRY_PATH, audit_registry)

    quality["registry_status"] = "CREATIVE_CRAFT_REAUDIT_CH001_CH015_PASS_CH016_CH034_PENDING"
    quality["production_ready"] = False
    quality["creative_craft_reaudit"] = {
        "task_ref": "工程元数据/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_20260713.json",
        "profile_id": profile["profile_id"],
        "profile_blob_sha": profile_sha,
        "completed_until": 15,
        "active_batch": "CH016-CH020",
        "five_chapter_audit_ref": audit_ref,
        "status": "IN_PROGRESS"
    }
    write_json(QUALITY_REGISTRY_PATH, quality)

    validation = validate_range(PROJECT, ROOT, 1, 15, require_scheduled_audits=True)
    validation_ref = "检查点/CREATIVE_CRAFT_RANGE_VALIDATION_CH001_CH015_20260713.json"
    write_json(PROJECT / validation_ref, validation)
    if validation["result"] != "PASS":
        raise SystemExit("Creative Craft CH001-CH015 validation failed: " + "; ".join(validation["blocking_reasons"]))

    task = read_json(TASK_PATH)
    task["progress"] = {
        "whole_book_diagnostic": "MACRO_COMPLETE_BATCH_READING_CONTINUES",
        "completed_batches": ["CH001-CH005", "CH006-CH010", "CH011-CH015"],
        "active_batch": "CH016-CH020",
        "reaudited_until": 15,
        "latest_window_audit_ref": audit_ref,
        "latest_validation_ref": validation_ref,
        "next_action": "FORMAL_REVIEW_CH016_CH020_AND_COMPLETE_TEN_CHAPTER_AUDIT_CH011_CH020"
    }
    write_json(TASK_PATH, task)

    handoff_ref = "handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH015_PASS_20260713.json"
    handoff = {
        "schema_version": "1.0",
        "handoff_id": "FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH015_PASS_20260713",
        "project": PROJECT.name,
        "execution_origin": "web_chatgpt",
        "execution_owner": "web_chatgpt",
        "status": "CH001_CH015_PASS",
        "formal_until": 34,
        "reaudited_until": 15,
        "prose_changed": False,
        "current_batch_blobs": rows_11_15,
        "profile_id": profile["profile_id"],
        "profile_blob_sha": profile_sha,
        "contract_ref": CONTRACT_REF,
        "chapter_review_refs": review_refs,
        "five_chapter_audit_ref": audit_ref,
        "range_validation_ref": validation_ref,
        "next_batch": "CH016-CH020",
        "next_action": "FORMAL_REVIEW_CH016_CH020_AND_COMPLETE_TEN_CHAPTER_AUDIT_CH011_CH020",
        "session_rotation_required": True,
        "resume_entrypoint": "CURRENT.json",
        "created_at": "2026-07-13"
    }
    write_json(PROJECT / handoff_ref, handoff)

    current = read_json(CURRENT_PATH)
    novel = current["novels"]["night-registrar-001"]
    novel.update({
        "status": "FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH015_PASS_CH016_CH034_PENDING",
        "next_action": "FORMAL_REVIEW_CH016_CH020_AND_COMPLETE_TEN_CHAPTER_AUDIT_CH011_CH020",
        "latest_handoff_ref": str((PROJECT / handoff_ref).relative_to(ROOT)),
        "creative_craft_profile_blob_sha": profile_sha,
        "reaudited_until": 15,
        "active_reaudit_batch": "CH016-CH020"
    })
    current_task = current["current_task"]
    current_task.update({
        "phase": "CH001_CH015_PASS_CH016_CH020_REVIEW_NEXT",
        "handoff_path": str((PROJECT / handoff_ref).relative_to(ROOT)),
        "creative_craft_profile_blob_sha": profile_sha,
        "active_batch": "CH016-CH020",
        "completed_batches": ["CH001-CH005", "CH006-CH010", "CH011-CH015"],
        "reaudited_until": 15,
        "next_action": "FORMAL_REVIEW_CH016_CH020_AND_COMPLETE_TEN_CHAPTER_AUDIT_CH011_CH020"
    })
    current["updated_at"] = "2026-07-13"
    write_json(CURRENT_PATH, current)
    print("Creative Craft CH001-CH015 re-audit: PASS")


if __name__ == "__main__":
    main()
