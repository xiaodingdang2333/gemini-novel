# CONTRACT_CH012

contract_id：CONTRACT_CH012
status：ACTIVE
所属卷：VOL01
所属ARC：ARC002
chapter：CH012
chapter_function：ADVANCE
workflow_base_version：2.2-LTS
effective_ruleset_candidate_id：V2_2_LTS_EFFECTIVE_RULESET_CANDIDATE_20260711_V1
p0_reference_policy：ABSOLUTE_ONLY_BOOTSTRAP
arc_state_ref：L3_ARC状态/ARC002.md
entry_snapshot_ref：状态快照/STATE_SNAPSHOT_CH011_R3_20260711.json
previous_contract_ref：章节合同/CONTRACT_CH011.md

## 章节目标

- 从第一晚临江东“合并轨迹有进站起点、原始进站责任记录无对应身份”继续，分别取得实体进入、途中节点观察、最终系统结算的具体责任证据。
- 不用祁妄定义交通三层术语；让林照夜在临江东通过闸机责任日志、人工通道交接、离线设备回补、站台/车厢节点记录和结算回执自然完成第一次实证拆分。
- 第一晚形成同等级强不一致：当前实体进入责任只出现一个无法归到祁妄临时身份的匿名人工通道事件；途中多个节点持续关联祁妄；系统最终至少存在不止一个结算来源片段被合并为单一路线。
- 引入具体普通交通责任人，其陈述必须具有现实责任成本，而非专门给异常世界递线索。

## 必须继承事实

[
  current_story_time=2026-10-16约03:45,
  current_location=17号窗口；本章白天/夜间合法转入临江东站协查,
  THREE_LAST_TRAINS_CASE=OPEN,
  TRAFFIC_REVIEW=ACTIVE_THREE_NIGHT_MULTI_INSTANCE_REVIEW,
  Qi 15-minute traffic permission consumed/no renewal,
  first-night train=07281 northbound / Linjiang East,
  first-night route nodes=C17/T07281-06/N04,
  first-night merged origin=Linjiang East,
  raw entry summary covers 17 gates + manual channel + 2 offline devices,
  current conclusion only ENTITY_ENTRY_EVIDENCE_MISSING,
  third-night Window17 position anchor still candidate only,
  OLD_ROUTE_INDEX_REPLAY=UNKNOWN,
  co-resident verified + conditional investigation cooperation + romance_trust 0/5
]

## 必须遵守限制

[
  不得出现三个真实祁妄,
  不得由系统直接宣布旧路线索引重放,
  不得由祁妄连续定义实体进入/节点投影/系统结算,
  不得把闸机设备型号/字段写成说明书,
  不得新增交通担保,
  不得用47条索引或大队列作为页面结构,
  不得完整揭晓07或冻结条款责任,
  不得把物业同住事实用于甜宠桥段,
  不得在本章确认远程程序幕后责任主体
]

## 主要场景

[
  临江东站运营控制室/末班责任交接,
  进站闸机责任日志与人工通道纸质交接,
  两台离线闸机回补结果,
  07281站台C17/车厢T07281-06/北城N04节点记录,
  统一交通服务结算来源摘要,
  普通末班值班司机或站务责任人的风险复核
]

## 核心张力

合并路线把“临江东进站—07281—北城出站”当成一个完整事实，但每一段真正承担责任的人/设备并不说同一件事：十七台在线闸机没有祁妄；两台离线设备回补后也没有；人工通道却有一条未绑定实名身份、由值班员手工放行的异常记录；沿线三个节点持续把画面关联成祁妄；统一交通服务的结算摘要由两个来源片段补成完整北行路线。林照夜必须先确定这些记录能否属于同一个现实乘客。

## 主角主动动作

- 到临江东后先核运营责任组保全范围，不要求删除或改写合并轨迹。
- 核两台离线设备回补是否完成；确认结果后关闭“可能只是延迟回补”这一条解释。
- 逐项对人工通道纸质交接的时间、放行原因、值班员签名和现场同行描述。
- 将人工通道匿名事件只标为实体进入候选，不直接挂祁妄。
- 核C17/T07281-06/N04节点的原始观察时间与相邻节点连续性，确认多个观察节点存在。
- 追统一交通服务结算来源，发现合并北行路线由至少两个上游结算片段补齐；不得在本章解释为什么会补齐。
- 让具体司机/值班站务对自己真实看到的乘客负责签字；其陈述与系统对其疲劳/操作异常风险判断冲突。

## 必要状态增量

- FIRST_NIGHT_ENTITY_ENTRY：SOURCE_GAP → ONE_ANONYMOUS_MANUAL_CHANNEL_ENTRY_CANDIDATE / NOT_LINKED_TO_QI。
- OFFLINE_GATE_DELAY_EXPLANATION：CLOSED_FOR_NIGHT1，因为两台设备回补完成且无祁妄相关记录。
- FIRST_NIGHT_ROUTE_NODE_OBSERVATION：THREE_NODES_PRESERVED并确认时间顺序连续，但只能证明节点持续关联同一视觉身份。
- FIRST_NIGHT_SETTLEMENT：发现完整北行轨迹由至少两个上游结算来源片段组合。
- ROUTE_DATA_LAYER_MODEL：WORKING_HYPOTHESIS → EVIDENCE_SPLIT_CONFIRMED_FOR_NIGHT1；仍不得宣称旧路线重放机制。
- 新增普通交通责任人ACTOR005（姓名正文自然确定）；其现实目击/签名成为后续责任证据入口。

## 题材兑现

城市交通系统作为责任网络运转：闸机负责放行、人工通道由值班员签字、节点设备负责观察、统一服务负责结算。错误不是“机器坏了”一句话，而是不同责任层的真实记录被合并成一个过度完整的身份事实。

## 必须推进伏笔

[F005, F006]

## 章尾功能

普通末班责任人确认自己在07281上连续三次看见“同一个男乘客”出现在不同车厢/交接位置，并因此被系统标记为疲劳或操作异常风险；但其当晚排班、酒测/休息和交接记录没有支持疲劳判断。林照夜不先替他洗清，只要求保全其三次具体目击位置。CH013由其中一次目击引出同一路线上的失籍老人滞留末班车问题。

## prose / P0

prose_authenticity_priority：P0
scene_anchor：运营保全单、离线设备回补完成标记、人工通道纸质交接、C17/T07281-06/N04原始时间、结算来源片段、司机/站务风险复核单。
third_person_narrative_carrier：林照夜按“谁愿意在这条记录下签字负责”组织信息，不由祁妄讲规则。
interiority_target：林照夜面对越来越像MAIN-001外溢的迹象，仍压住“一切都是2019幕后黑手”的先验结论。
expression_behavior_detail_target：翻纸质交接、对时间、看签名、让责任人复述具体位置、固定原始摘要；减少眼神/沉默描写。
dialogue_scene_function：工作人员对白用于确认其签字责任、当晚操作和具体目击；不得连续问术语。
dialogue_density_risk：MEDIUM
transcript_mode_risk：MEDIUM
serial_dialogue_absolute_prohibition：ENABLED
dense_dialogue_exception：NONE

## 长度

target_body_chars_min：3000
target_body_chars_max：3800
hard_min_body_chars：2200
short_chapter_exception：NONE

## Hook

hook_type：HUMAN_WITNESS_SYSTEM_RISK_CONFLICT
hook_source：NIGHT1_THREE_LAYER_RESPONSIBILITY_SPLIT
hook_target：CH013_LAST_TRAIN_STRANDED_DEREGISTERED_ELDER
hook_causal_link：临江东实体进入候选与多节点观察/多来源结算不一致→普通末班责任人必须为三次具体目击签字→系统却把其陈述归为疲劳/操作异常→林照夜保全三次目击位置→其中一次位置关联到同车失籍老人下车结算失败，进入CH013。
