#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Finalize the Web ChatGPT Creative Craft re-audit for Night Registrar CH016-CH020."""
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
CONTRACT_REF = "章节合同/CREATIVE_CRAFT_REAUDIT_CONTRACT_CH016_CH020_20260713.md"


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def blob_sha(path: Path) -> str:
    return subprocess.check_output(["git", "hash-object", str(path)], cwd=ROOT, text=True).strip()


CONTRACT_TEXT = """# CH016—CH020 Creative Craft 复审合同补充

适用任务：`FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_20260713`
原始合同继续有效；本文件补齐 Creative Craft V1 的章节级字段。

## CH016
- reader_promise：让读者亲眼确认M04没有摄像与人脸能力，当前“视觉关联”来自旧见证被结算层重新解释；并把静态设备谜题升级成影响真实末班列车维护的现实风险。
- emotional_start：林照夜带着受限访问和未恢复的交通责任进入冰冷维护间，所有人只能按现行维护安全组的动作边界行事。
- emotional_turn：封存读取证明M04只返回路线落点后，M11突然主动调用旧见证，07194随即发生现实位置与退役路径冲突。
- relationship_beat：祁妄不越过访客边界、不擅自认路 -> 只在会改变保全动作时说明双端见证与通行风险 -> 林照夜保留其2019来源责任，同时把当前调用与旧参与严格拆开。
- genre_delivery：物理封条、只读适配器、维护触点、调度电话、轨道电路与交通结算共同把退役基础设施异闻落到可追责现场。
- scene_texture：地下冷气、灰色金属槽、透明触点罩、红色锁定牌、突然亮起的铜触点、隧道停车广播和维护图。
- anti_repeat_delta：与CH014的同秒影像反证不同，本章进入无摄像物理源端，并让历史路线错误第一次干扰现实维护接近，而不是再次调查乘客进站。

## CH017
- reader_promise：让读者看到女主在普通救援方案仍有效的前提下，明知个人交通限制会升级，仍为一次受控快线签字；成功与代价必须同时兑现。
- emotional_start：07194安全停车、普通维护组继续接近，林照夜面对的不是非救不可的虚假二选一，而是是否增加一条更快但有明确责任的方案。
- emotional_turn：祁妄完成工具箱交付、现行路线确认恢复优先权；列车安全到站后，林照夜预先读过的交通复核升级也真实落下。
- relationship_beat：祁妄不以乘客安危逼她签字，只补全身体与多点风险 -> 林照夜逐项核普通方案、失败条件和既知代价后自行确认 -> 两人不把选择改写成欠债或牺牲，只共同留下可对照证据。
- genre_delivery：限定维护节点通行、封条交接、便携路线确认标、司机与轨道电路三方位置、担保人复核升级共同完成有成本的规则反转。
- scene_texture：扬声器里的调度回报、封存工具箱、临时卡白光、慢半步的影子、尾端员工门、备用通风和手机限制通知。
- anti_repeat_delta：虽再次出现临时交通担保，但与CH003随机险情不同：普通方案没有停，权限只运送工具、不承担维修，风险和后果预先列明且新增运营方共同签名门槛。

## CH018
- reader_promise：让读者看到成功处置不能抹平责任问题，人物也不能用一份“全责声明”替系统填答案；随后建立一场允许零结果、允许失败、三方互盲的同步观察。
- emotional_start：祁妄刚从路线失稳中恢复，林照夜的限制已经升级，任何人都可能用“事情办成了”急着结束责任审查。
- emotional_turn：林照夜删掉祁妄不实的全责表述，改为各方只承担可核动作；三张预注册结果单把下一轮调查从追错结果转为事前固定责任。
- relationship_beat：祁妄试图用更大的自我归责缩小林照夜风险 -> 林照夜拒绝虚假兜底并保留自己的知情担保责任 -> 双方从“互相挡风险”推进为各自承认真实部分、共同保留未知部分。
- genre_delivery：交通降级材料、责任说明修订、普通访客观察、线路原始记录、被动监听与独立时钟形成基层程序化异闻取证方案。
- scene_texture：新封条、维护间外长凳、脸色未恢复的祁妄、三张纸、透明封袋、空白结果栏和17号窗口的普通维护页面。
- anti_repeat_delta：本章不再开权限或进入线路，而处理后果、责任分配和取证设计；关系变化来自拒绝虚假全责，而非再次逼问旧身份。

## CH019
- reader_promise：让读者获得第一轮互盲同步观察的明确结果：祁妄实体留在窗口、列车正常运行、旧桥仍自行调用并生成身份路线关联，私人相信被独立责任证据替代。
- emotional_start：观察必须保持自愿且不干扰普通运营，祁妄甚至可以因为去洗手间而让整轮作废。
- emotional_turn：三份彼此不可见的结果单同时有效，历史桥两次调用与当前路线归并对齐，推翻“本人必须进入地铁才会产生关联”的前提。
- relationship_beat：祁妄可以退出且不被解释为心虚 -> 林照夜不用要求他证明清白，只依赖市民中心、运营和维护各自签字 -> 合作建立在可撤回同意和独立事实上，而非情感保证。
- genre_delivery：普通访客单、消防巡查、末班车原始运行、零写入监听、封袋结果与跨点时间对齐共同完成规则异闻实验。
- scene_texture：被挪开的椅子、黄色疏散线、纸袋、掉落的自检单、遗落折叠伞、洗手间选择、三个编号封袋和凌晨开放的案卷。
- anti_repeat_delta：与CH014单一同秒反证不同，本章采用三处互盲完整窗口，证明的是旧桥在实体不动时参与当前归并，并引出跨日期令牌族。

## CH020
- reader_promise：让读者看清同一条七年前路线如何被拆成进入、在途、目的三个片段，按现实归并窗口依次注入三趟互不相干的末班车，并首次定位到旧结算兼容层父任务。
- emotional_start：三只彩色文件夹把复杂观察压成可追踪顺序，普通列车和乘客流程必须完全优先于取证。
- emotional_turn：07306因真实乘客遗落物晚点七分钟，历史子槽位也等待七分钟后才落入终到归并，证明旧任务在等待现实结算；3A、3B、3C最终拼出被拆开的旧路线结构。
- relationship_beat：祁妄只说明物理节点不具备建立三个归并槽位的能力 -> 林照夜要求他把判断限制在当前能力边界并具名签署 -> 两人的协作进入源端审计层，但仍不借旧职级扩大权限。
- genre_delivery：三趟正常末班、父子令牌、独立运营责任组、晚点处置单、历史兼容层摘要和源端审计门槛共同推进城市规则主线。
- scene_texture：蓝灰白文件夹、调度运行图、听障乘客到站提醒、遗落物处置、三次短电平、被划掉的数字猜测和单独封存的父任务引用。
- anti_repeat_delta：本章不重复CH019的“实体是否在场”，而测试旧任务如何按三种结算阶段分片；结尾从物理节点调查升级到兼容层源端责任。
"""


DATA: dict[str, dict[str, Any]] = {
    "CH016": {
        "architecture": {
            "chapter_function": "REVEAL+CRISIS：证实M04无视觉采集能力，定位M04—M11双端历史见证，并让旧桥调用升级为07194现实维护路径冲突。",
            "promise_delivery": "当前视觉关联被拆成物理节点返回与结算层解释；列车没有被写成凭空进入旧线，现实运营和历史结算冲突同时保留。",
            "causal_progress": "核物理封存 -> 读取最后有效见证 -> 发现M11与柳巷连接 -> 还原第三晚调用链 -> M11主动请求 -> 07194位置冲突并安全停车 -> 形成受控快线选择。"
        },
        "character_relationship": {
            "character_pressure": "祁妄熟悉旧路线但没有现行通行资格，任何越界动作都会继续把多点结算压到林照夜名下。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "双方已取得一次性只读访问，旧来源披露仅限M04当前责任。",
                "pressure_or_interaction": "祁妄遵守维护组指令，只在双端保全和受控通行风险会改变决定时发言；林照夜同时保留旧签名事实和当前无写入证据。",
                "after": "祁妄从需要被追问的旧来源持有人转为能在现行权责内克制提供事实的协作者，但仍无线路权限。"
            },
            "agency_evidence": "林照夜先确认外部请求并非现场适配器发出，再坚持普通维护方案继续，最后把是否担保转化为责任、时间和失败条件明确的选择。"
        },
        "prose_emotion": {
            "emotional_start": "地下封存现场的冷、窄和高风险克制。",
            "emotional_turn": "没有镜头的设备被证明参与视觉关联后，铜触点突然亮起并让现实列车维护入口相信退役路径，静态谜题转成乘客等待压力。",
            "scene_texture": "红色锁定牌、冷墙、灰色线槽、透明触点罩、零写入适配器、调度扬声器、隧道停车和维护图。"
        },
        "continuity": {
            "inherited_facts_checked": ["CH015最小作用域只读访问已批准", "M04在第三晚02:26:12无工单唤醒", "祁妄旧来源为AUD-LJ-07/M04-R", "林照夜交通复核仍未恢复"],
            "state_change": "M04无视觉采集能力；最后见证连接柳巷M11；历史桥可由M11主动调用；07194现实维护接近受旧路线冲突影响。",
            "open_debt": ["调用者与路由来源", "结算层如何生成视觉身份", "是否签受控快线", "2019最后见证与柳巷未闭合路线"]
        },
        "findings": [
            {
                "code": "NEGATIVE_ASSERTION_REFRAIN_DENSITY",
                "risk": "MEDIUM",
                "disposition": "TEN_CHAPTER_AUDIT",
                "evidence": "集中使用“没有摄像头/不等于/没有证明”等限制语，但核心反转正是区分节点能力、旧参与和当前调用，需要跨CH011—CH020判断是否形成固定解释腔。",
                "action": "深审否定句是否均被物理设备、调用日志和现实运营正向证据承接。"
            }
        ]
    },
    "CH017": {
        "architecture": {
            "chapter_function": "CHOICE+PAYOFF：在普通维护方案持续的前提下执行一次受控快线，完成工具交付、恢复现行位置优先权，并兑现担保人复核升级。",
            "promise_delivery": "权限没有替代专业维修或正常救援，成功与个人代价同时发生，且所有后果与限制均在确认前可见。",
            "causal_progress": "确认普通方案有效 -> 限定工具交付任务 -> 展开交通升级后果 -> 锁十二分钟单次往返 -> 三方签责 -> 祁妄完成交付 -> 维护组复位 -> 乘客安全离车 -> 林照夜签收升级。"
        },
        "character_relationship": {
            "character_pressure": "更快路线能降低乘客等待，却会加重林照夜长期交通人工复核，祁妄也可能再次路径失稳。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "双方已能共享当前风险，但林照夜尚未在完整预知代价下再次担保。",
                "pressure_or_interaction": "祁妄只补充实体唯一和身体风险，不劝签；林照夜核普通方案、失败接管和新增限制后自行确认。",
                "after": "合作从共同保全证据推进为共同承担一次已知成本行动，但没有形成情感债务或权限依赖。"
            },
            "agency_evidence": "她拒绝虚假二选一，确认普通队伍不停、合同外动作自动终止、失败不续期后才签字，并在结果后逐项核处罚未越界。"
        },
        "prose_emotion": {
            "emotional_start": "列车安全停车下的时间压力与可选择焦虑。",
            "emotional_turn": "工具箱交付让维护接近恢复，祁妄带着失稳返回；乘客安全离车后，手机限制通知把行动胜利压回现实生活代价。",
            "scene_texture": "封存工具箱、三枚封条、临时卡白光、旧防滑板、慢半步影子、尾端员工门、备用通风和限制通知。"
        },
        "continuity": {
            "inherited_facts_checked": ["07194停在南浦—江桥主线", "M04/M11历史桥主动调用", "祁妄无现行线路资格", "普通江桥维护组持续接近"],
            "state_change": "一次限定维护通行已消费；07194乘客安全离车；M04/M11多点结算被前置记录；林照夜交通复核等级升级。",
            "open_debt": ["历史桥主动调用源", "交通复核降级条件", "多条路线摘要的结算机制", "祁妄短时路径失稳余波"]
        },
        "findings": [
            {
                "code": "TRANSPORT_RESCUE_PERMISSION_ECHO",
                "risk": "MEDIUM",
                "disposition": "TEN_CHAPTER_AUDIT",
                "evidence": "再次使用临时交通担保与乘客安全场景，需与CH003比较是否只是权限救援换皮。",
                "action": "核普通方案是否持续、任务是否仅交付工具、代价是否预知且长期化、专业人员是否保留最终处置。"
            }
        ]
    },
    "CH018": {
        "architecture": {
            "chapter_function": "AFTERMATH+METHOD PIVOT：处理担保升级余波，拒绝不实全责声明，并建立三方互盲、可失败的同步观察方案。",
            "promise_delivery": "成功不自动洗清来源，责任按真实动作分配；下一轮调查不以主动唤醒旧桥或逼人物自证获取结果。",
            "causal_progress": "核降级材料缺口 -> 修订祁妄全责声明 -> 分配各方真实责任 -> 判断第三次担保无效 -> 设计三张结果单 -> 锁独立时钟与失败选项 -> 获三方同意 -> 祁妄普通访客入场。"
        },
        "character_relationship": {
            "character_pressure": "祁妄想用个人全责减轻林照夜限制，但这会抹掉外部调用并替未知机制作假。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "双方已共同承担一次行动代价，仍可能回到互相替对方挡责。",
                "pressure_or_interaction": "林照夜划掉全责表述，承认自己的知情担保；祁妄只签真实节点动作，并接受自愿可退出观察。",
                "after": "双方不再用自我牺牲交换安全感，而以各自责任、撤回权和未知保留建立更成熟协作。"
            },
            "agency_evidence": "她不急于申请降级，拒绝第三次担保，设计预注册、互盲、零结果有效和安全优先的取证结构。"
        },
        "prose_emotion": {
            "emotional_start": "成功后的疲惫、限制落地和急于收尾的诱惑。",
            "emotional_turn": "被划掉的全责句让关系从保护性代签转向共同诚实；三张封存空表则把不确定性变成可承受的下一步。",
            "scene_texture": "新封条、长凳、未恢复的脸色、划线责任说明、三张纸、透明封袋、空白结果栏和重新亮起的17号窗口。"
        },
        "continuity": {
            "inherited_facts_checked": ["限定通行已成功且产生多点结算", "林照夜交通复核升级", "祁妄短时间禁止再入线路", "历史桥来源审查仍为空"],
            "state_change": "全责声明被纠正；降级申请暂不提交；三方同步观察协议成立；祁妄自愿作为普通访客参加。",
            "open_debt": ["同步观察是否有效", "历史桥无主动读取时是否调用", "路线关联是否依赖实体移动", "交通复核降级材料"]
        },
        "findings": [
            {
                "code": "EXPERIMENT_PROTOCOL_PROSE_RISK",
                "risk": "MEDIUM",
                "disposition": "TEN_CHAPTER_AUDIT",
                "evidence": "三张表、独立时钟、预注册选项和互盲规则信息密度较高，存在从小说场景滑向实验方案说明的风险。",
                "action": "结合祁妄身体状态、划掉全责、普通工作人员终止权和现场物件复核情绪与人物承载。"
            },
            {
                "code": "RESPONSIBILITY_NEGOTIATION_REPRISE",
                "risk": "LOW",
                "disposition": "TEN_CHAPTER_AUDIT",
                "evidence": "再次围绕谁承担什么进行谈判，需与CH015相关性问答区分。",
                "action": "确认本章改变的是虚假全责和撤回权，而非重复逼问旧历史。"
            }
        ]
    },
    "CH019": {
        "architecture": {
            "chapter_function": "CONTROLLED PAYOFF：完成第一轮互盲同步观察，证明历史桥可在实体不动、无权限、无旧来源提交时参与生成当前路线关联。",
            "promise_delivery": "结论由三个责任点分别成立，不靠林照夜相信祁妄；同时严格限制一轮观察不能推出调用者和通用规则。",
            "causal_progress": "三处独立准备 -> 祁妄现实位置连续 -> M11两次被动调用 -> 07281正常运行并产生归并 -> 三份结果窗口后开放 -> 判有效性与时间对齐 -> 确立旧桥能力 -> 发现0917令牌族跨多晚。"
        },
        "character_relationship": {
            "character_pressure": "观察若以强迫留座或缺失即有罪为前提，就会把人物再次变成证明工具。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "祁妄已同意自愿观察，但撤回权尚未在真实不便中被检验。",
                "pressure_or_interaction": "他提出去洗手间并被明确允许让本轮作废，最终自主留下；林照夜仍不把配合写成清白。",
                "after": "关系增加的不是盲目信任，而是对方的退出权确实可用、独立证据足以承载合作。"
            },
            "agency_evidence": "林照夜按预注册顺序先判三份结果有效，再做时间对齐；拒绝从一轮观察推断幕后程序或清除其他未闭合疑点。"
        },
        "prose_emotion": {
            "emotional_start": "一场可能因普通需求随时作废的克制等待。",
            "emotional_turn": "祁妄在洗手间选择前真实拥有退出门；三份互不可见结果随后同时成立，让私人信任从证据栏中退出。",
            "scene_texture": "挪开的椅子、黄色疏散线、纸袋、自检单、折叠伞、墙上时钟、三只封袋、短电平与凌晨开放的加密案卷。"
        },
        "continuity": {
            "inherited_facts_checked": ["同步观察三方方案已批准", "祁妄无交通权限且可退出", "RW-04保持封存和零写入", "07281第一晚曾出现历史关联"],
            "state_change": "旧桥在实体不动时参与生成路线关联的能力成立；0917令牌族跨多次调用；下一轮扩大为同夜三条现行路线。",
            "open_debt": ["父令牌完整来源", "调用触发条件", "三条路线会获得何种片段", "第一晚匿名男性与第二晚材料"]
        },
        "findings": [
            {
                "code": "EXPERIMENT_PROTOCOL_PROSE_RISK",
                "risk": "MEDIUM",
                "disposition": "TEN_CHAPTER_AUDIT",
                "evidence": "正文完整执行预注册观察与结果判定，需确认没有退化为实验报告。",
                "action": "检查椅子、洗手间、普通巡乘、折叠伞和可撤回同意是否持续提供人物与生活压力。"
            }
        ]
    },
    "CH020": {
        "architecture": {
            "chapter_function": "ESCALATION+SOURCE GATE：用三趟现实末班验证旧路线按进入、在途、目的分片注入，并取得兼容层父任务摘要和源端审计入口。",
            "promise_delivery": "三次返回随现实归并窗口发生，晚点七分钟成为关键反证；结论推进到有结构分配，但不虚构操作者与意图。",
            "causal_progress": "分三车三阶段 -> 3A进入片段 -> 3B在途片段 -> 07306真实晚点 -> 3C目的片段随终到落入 -> 三组独立复核 -> 拼出分片结构 -> 排除数字猜测 -> 祁妄限定能力陈述 -> 开放父任务摘要。"
        },
        "character_relationship": {
            "character_pressure": "祁妄的旧知识能推动源端审计，也可能再次借专业判断扩大个人权限。",
            "relationship_beat": {
                "applicability": "REQUIRED",
                "before": "双方已能用独立证据合作，但对旧结算层的知识仍不对称。",
                "pressure_or_interaction": "祁妄只说明M04/M11不能建立三个归并槽位；林照夜要求他把判断限制为物理节点能力并签名，不追索无关职级。",
                "after": "协作进入兼容层源端，但信息披露仍由当前问题和具名作用域约束。"
            },
            "agency_evidence": "她预先写判断顺序、利用真实晚点验证任务等待结算、划掉数字过度解释，并以三方责任边界取得最小父任务摘要。"
        },
        "prose_emotion": {
            "emotional_start": "三只颜色文件夹带来的秩序感与连续实验疲劳。",
            "emotional_turn": "07306因普通遗落物晚点，3C也被迫等待现实终到；三张过期路条最终拼成被拆散的七年前路线，问题从旧柜子跃迁到仍在工作的兼容层。",
            "scene_texture": "蓝灰白文件夹、实际运行图、听障乘客提醒、遗落物处置单、三次短电平、被划掉的03猜测与单独封存的父任务引用。"
        },
        "continuity": {
            "inherited_facts_checked": ["CH019已证明实体不动仍可生成关联", "0917令牌族跨三晚", "M04无摄像头且只能返回见证", "三趟车必须正常运营不受取证改变"],
            "state_change": "L7-RSET/0917-03父族按3A/3B/3C向三车分片；旧兼容层父任务L7-COMPAT-SETTLE/2019-09-17/03被临时唤醒；下一步进入源端审计。",
            "open_debt": ["谁或什么唤醒父任务", "为何选择2019-09-17/03", "兼容层执行记录", "与47条删籍关联的真实关系"]
        },
        "findings": [
            {
                "code": "TRIPLE_ROUTE_TABLE_PROSE_RISK",
                "risk": "MEDIUM",
                "disposition": "TEN_CHAPTER_AUDIT",
                "evidence": "三辆车、三文件夹、3A—3C和多组时间可能产生表格化阅读感，且连续承接CH018—CH019程序实验。",
                "action": "深审真实晚点、普通乘客细节、责任组差异和源端升级是否形成叙事转折，而非仅完成数据排列。"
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

    rows_16_20: list[dict[str, str]] = []
    review_refs: list[str] = []
    for number in range(16, 21):
        chapter = f"CH{number:03d}"
        formal = PROJECT / quality["chapters"][chapter]["current_formal_path"]
        formal_sha = blob_sha(formal)
        rows_16_20.append({"chapter": chapter, "blob_sha": formal_sha})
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

    rows_11_20: list[dict[str, str]] = []
    open_codes: set[str] = set()
    for number in range(11, 21):
        chapter = f"CH{number:03d}"
        formal = PROJECT / quality["chapters"][chapter]["current_formal_path"]
        rows_11_20.append({"chapter": chapter, "blob_sha": blob_sha(formal)})
        if number <= 15:
            review_path = PROJECT / quality["chapters"][chapter]["creative_craft_gate"]["review_ref"]
            findings = read_json(review_path).get("findings", [])
        else:
            findings = DATA[chapter]["findings"]
        for finding in findings:
            if finding.get("risk") in {"MEDIUM", "LOW"} and finding.get("disposition") != "RESOLVED_NOW":
                open_codes.add(str(finding["code"]))

    audit_ref = "audits/CREATIVE_CRAFT_TEN_CHAPTER_CH011_CH020_20260713.json"
    audit = {
        "gate": "CREATIVE_CRAFT_TEN_CHAPTER_AUDIT_V1",
        "type": "TEN_CHAPTER",
        "project": PROJECT.name,
        "from_chapter": 11,
        "to_chapter": 20,
        "profile_id": profile["profile_id"],
        "profile_blob_sha": profile_sha,
        "chapter_blob_set": rows_11_20,
        "result": "PASS",
        "reader_promise_review": "CH011—CH015把三个祁妄的表象拆成实体、节点与结算责任并取得M04访问；CH016—CH017证明旧节点无摄像能力、旧桥会影响现实维护，并完成有已知代价的受控行动；CH018—CH020以可撤回、互盲和三路线观察证明旧兼容任务按当前结算窗口分配历史路线片段。十章持续兑现规则反转、现实代价和责任重新分配。",
        "architecture_review": "十章形成‘发现多实例—拆责任—跨案验证—同秒反证—访问源端—现实危机—代价行动—方法重建—同步证明—父任务定位’的连续因果。CH013常守义提供机制样本，CH017救援权限产生持久后果，CH018—CH020是逐层升级的一次调查链，均未单元归零。",
        "character_relationship_review": "林照夜与祁妄从自述待核和旧来源相关性边界，推进到祁妄遵守行动限制、林照夜在预知代价下自主担保、双方拒绝虚假全责，并以可退出同意和限定专业签名进入源端审计。关系增长表现为更公平的责任与撤回权，不是同住、救援或信任宣言。",
        "prose_emotion_review": "本窗口程序密度较高，否定式证据限制也较频繁；但地下触点、停驶列车、交通限制、祁妄失稳、被划掉的全责、洗手间退出选择、遗落物晚点和三色文件夹持续把抽象规则落到身体、生活与现场。CH020最接近报告体，但真实晚点改变3C落点时间并推动父任务反转，仍具叙事因果。",
        "anti_repeat_review": "CH016—CH020没有完整复制上一窗口‘调日志—签字—改状态’顺序：物理源端核验、受控工具交付、责任余波、互盲观察和三路线分片的场景与问题变量不同。CH017虽呼应CH003交通授权，但普通方案始终继续、祁妄只运工具、专业维修由运营方完成，且长期限制在签字前明确。CH018—CH020连续使用程序实验已达到窗口上限，CH021以后必须转入源端人物/机构冲突和现实余波，不得再追加第四轮同型观察。",
        "medium_low_risks_reviewed": sorted(open_codes),
        "risk_dispositions": {
            "SHORT_PARAGRAPH_RHYTHM_REVIEW": "CLOSED_FOR_CH011_CH020：CH011短段偏高但服务责任拆分；CH016的连续短否定构成设备能力反转，其他章节长短段恢复稳定，未形成连续金句化。",
            "PROCEDURAL_RHYTHM_REPETITION_REVIEW": "CLOSED_CURRENT_WINDOW_WITH_STRONG_FORWARD_CONTROL：十章共享责任方法但因果阶段连续升级；CH021—CH025不得再以一轮新实验重复‘预注册—互盲—对齐—窄结论’结构。",
            "CASE_WITHIN_CASE_SCOPE_RISK": "CLOSED_FOR_CH013：常守义的旧目的节点直接连接柳巷M11并成为历史路线机制证据。",
            "NEGATIVE_ASSERTION_REFRAIN_DENSITY": "CLOSED_CURRENT_WINDOW_WITH_FORWARD_CONTROL：否定式判断均用于防止越权推断，并由设备能力、现实位置、普通运营或具名责任正向承接；后续应把更多限制隐入动作和后果，减少连续显性‘不等于/不能证明’句式。",
            "ALTERNATING_DIALOGUE_RUN_REVIEW": "CLOSED_FOR_CH011_CH020：CH015与CH018问答分别改变访问相关性和虚假全责，均有文书、动作与后果承载；后续不得连续复用逐项边界问答。",
            "TRANSPORT_RESCUE_PERMISSION_ECHO": "CLOSED_FOR_CH017：普通维护方案从未停止，临时通行只交付工具，不替代司机和维护人员；代价预知、权限单次且新增长期门槛，区别于CH003首次随机险情权限展示。",
            "EXPERIMENT_PROTOCOL_PROSE_RISK": "CLOSED_FOR_CH018_CH019_WITH_FORWARD_CONTROL：设计与执行分别承担关系修正和机制证明，生活动作、撤回权、普通运营和安全终止权打断报告感；同型结构本ARC不得继续叠加。",
            "RESPONSIBILITY_NEGOTIATION_REPRISE": "CLOSED_FOR_CH018：本章纠正的是祁妄虚假全责并建立撤回权，不是再次逼问旧历史，关系后态发生实质变化。",
            "TRIPLE_ROUTE_TABLE_PROSE_RISK": "CLOSED_FOR_CH020_WITH_FORWARD_CONTROL：三色文件夹和3A—3C具表格潜势，但07306真实晚点改变槽位时间、普通乘客事件保持现实运行，最终产生兼容层父任务反转；下一章必须离开三列表格结构。"
        },
        "prose_changes": [],
        "conclusion": "CH011—CH020正式十章深审通过，CH016—CH020当前正文无需强制改写；程序与句式风险已逐项处置，并对CH021以后设置明确前向限制。",
        "next_action": "FORMAL_REVIEW_CH021_CH025",
        "reviewed_at": "2026-07-13",
    }
    write_json(PROJECT / audit_ref, audit)

    audit_registry = read_json(AUDIT_REGISTRY_PATH)
    audit_registry["profile_blob_sha"] = profile_sha
    audit_registry["audits"] = [
        item for item in audit_registry.get("audits", [])
        if not (item.get("type") == "TEN_CHAPTER" and item.get("from_chapter") == 11 and item.get("to_chapter") == 20)
    ]
    audit_registry["audits"].append({
        "type": "TEN_CHAPTER",
        "from_chapter": 11,
        "to_chapter": 20,
        "review_ref": audit_ref,
        "result": "PASS",
        "chapter_blob_set": rows_11_20,
        "medium_low_risks_reviewed": sorted(open_codes),
    })
    audit_registry["baseline"]["result"] = "IN_PROGRESS_CH001_CH020_PASS"
    audit_registry["progress"] = {
        "whole_book_diagnostic": "MACRO_COMPLETE_BATCH_READING_CONTINUES",
        "completed_batches": ["CH001-CH005", "CH006-CH010", "CH011-CH015", "CH016-CH020"],
        "active_batch": "CH021-CH025",
        "reaudited_until": 20,
        "next_required_audit": "CREATIVE_CRAFT_FIVE_CHAPTER_CH021_CH025",
    }
    write_json(AUDIT_REGISTRY_PATH, audit_registry)

    quality["registry_status"] = "CREATIVE_CRAFT_REAUDIT_CH001_CH020_PASS_CH021_CH034_PENDING"
    quality["production_ready"] = False
    quality["creative_craft_reaudit"] = {
        "task_ref": "工程元数据/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH034_20260713.json",
        "profile_id": profile["profile_id"],
        "profile_blob_sha": profile_sha,
        "completed_until": 20,
        "active_batch": "CH021-CH025",
        "ten_chapter_audit_ref": audit_ref,
        "status": "IN_PROGRESS",
    }
    write_json(QUALITY_REGISTRY_PATH, quality)

    validation = validate_range(PROJECT, ROOT, 1, 20, require_scheduled_audits=True)
    validation_ref = "检查点/CREATIVE_CRAFT_RANGE_VALIDATION_CH001_CH020_20260713.json"
    write_json(PROJECT / validation_ref, validation)
    if validation["result"] != "PASS":
        raise SystemExit("Creative Craft CH001-CH020 validation failed: " + "; ".join(validation["blocking_reasons"]))

    task = read_json(TASK_PATH)
    task["progress"] = {
        "whole_book_diagnostic": "MACRO_COMPLETE_BATCH_READING_CONTINUES",
        "completed_batches": ["CH001-CH005", "CH006-CH010", "CH011-CH015", "CH016-CH020"],
        "active_batch": "CH021-CH025",
        "reaudited_until": 20,
        "latest_window_audit_ref": audit_ref,
        "latest_validation_ref": validation_ref,
        "next_action": "FORMAL_REVIEW_CH021_CH025",
    }
    write_json(TASK_PATH, task)

    handoff_ref = "handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH020_PASS_20260713.json"
    handoff = {
        "schema_version": "1.0",
        "handoff_id": "FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH020_PASS_20260713",
        "project": PROJECT.name,
        "execution_origin": "web_chatgpt",
        "execution_owner": "web_chatgpt",
        "status": "CH001_CH020_PASS",
        "formal_until": 34,
        "reaudited_until": 20,
        "prose_changed": False,
        "current_batch_blobs": rows_16_20,
        "profile_id": profile["profile_id"],
        "profile_blob_sha": profile_sha,
        "contract_ref": CONTRACT_REF,
        "chapter_review_refs": review_refs,
        "ten_chapter_audit_ref": audit_ref,
        "range_validation_ref": validation_ref,
        "next_batch": "CH021-CH025",
        "next_action": "FORMAL_REVIEW_CH021_CH025",
        "session_rotation_required": True,
        "resume_entrypoint": "CURRENT.json",
        "created_at": "2026-07-13",
    }
    write_json(PROJECT / handoff_ref, handoff)

    current = read_json(CURRENT_PATH)
    novel = current["novels"]["night-registrar-001"]
    novel.update({
        "status": "FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH020_PASS_CH021_CH034_PENDING",
        "next_action": "FORMAL_REVIEW_CH021_CH025",
        "latest_handoff_ref": str((PROJECT / handoff_ref).relative_to(ROOT)),
        "creative_craft_profile_blob_sha": profile_sha,
        "reaudited_until": 20,
        "active_reaudit_batch": "CH021-CH025",
    })
    current_task = current["current_task"]
    if current_task.get("project_id") == "night-registrar-001":
        current_task.update({
            "phase": "CH001_CH020_PASS_CH021_CH025_REVIEW_NEXT",
            "handoff_path": str((PROJECT / handoff_ref).relative_to(ROOT)),
            "creative_craft_profile_blob_sha": profile_sha,
            "active_batch": "CH021-CH025",
            "completed_batches": ["CH001-CH005", "CH006-CH010", "CH011-CH015", "CH016-CH020"],
            "reaudited_until": 20,
            "next_action": "FORMAL_REVIEW_CH021_CH025",
        })
    current["updated_at"] = "2026-07-13"
    write_json(CURRENT_PATH, current)
    print("Creative Craft CH001-CH020 re-audit: PASS")


if __name__ == "__main__":
    main()
