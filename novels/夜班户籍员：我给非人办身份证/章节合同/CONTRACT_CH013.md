# CONTRACT_CH013

contract_id：CONTRACT_CH013  
status：ACTIVE  
所属卷：VOL01  
所属ARC：ARC002  
chapter：CH013  
chapter_function：CASE+ADVANCE  
workflow_base_version：2.2-LTS  
effective_ruleset_candidate_id：V2_2_LTS_EFFECTIVE_RULESET_CANDIDATE_20260711_V1  
p0_reference_policy：ABSOLUTE_ONLY_BOOTSTRAP  
arc_state_ref：L3_ARC状态/ARC002.md  
entry_snapshot_ref：状态快照/STATE_SNAPSHOT_CH012_R2_20260711.json

## 章节目标

- 从07281终点清车记录、吴建成签字目击与空置三天的人工处理栏进入姓常老人案件。
- 通过北城站人工处理责任链和当晚07281现场观察，确认老人是现实乘客而非仅存在于影像/结算中的虚构对象。
- 只处理老人当次下车/离站最小交通节点问题；不得为其开放完整交通权限或建立大批量担保。
- 老人的异常数据形态必须区别于祁妄：现实实体可被具体工作人员持续看见，但系统把多年的旧乘车路线片段叠入当晚下车结算，使其每到终点都回到“仍在途中”。
- 推进MAIN-001：老人旧交通记录与`历史路线关联来源`属于同一类可识别来源结构，但仍不得直接宣布2019旧路线索引重放。

## 必须继承事实

- formal_until=12；current_story_time=2026-10-16约13:50。
- 姓常老人来自第一晚07281既有证据链，不得随机出现。
- 第一晚匿名人工进站男性未绑定祁妄；C17/T07281-06/N04只证明视觉关联；完整北行结算由至少两个上游片段组合。
- 吴建成ACTOR006三次签字目击保留，疲劳/操作异常复核仍OPEN。
- 祁妄一次性15分钟交通权限已消费，本章不得续开或新增担保。
- 林照夜个人实名交通服务仍暂停复核。
- OLD_ROUTE_INDEX_REPLAY=UNKNOWN；047仍非数量编码；47仍为关联记录数。

## 必须遵守限制

- 不得重复CH012“三个问题/三层标题”作为页面模板。
- 不得把老人写成全知讲述者或七年前事故说明书。
- 不得让系统凭空定位老人；必须通过吴建成、终点人工处理纸单、站务轮班或现场候车链找到。
- 不得用“老人坐了七年”直接证明连续七年每天乘车；需核纸证、责任记录或现实见证范围。
- 不得新增交通担保、完整交通权限或大批量队列。
- 不得确认远程程序、幕后责任人、完整07身份或冻结条款责任。
- 不得把救助写成祁妄英雄折行；本章祁妄不得折行。

## 主要场景

- 北城终点站人工处理室/遗失物与滞留乘客纸质移交。
- 当晚07281末班车六号车厢与北城终点站台。
- 老人保存的旧纸质月票、剪票痕迹或站务人工凭条。

## 主角主动动作

- 先追空白处理栏的责任移交，不把“空白”当老人消失。
- 找到当晚经办人员和老人可能重复乘车的现实规律，申请限定范围现场复核。
- 在07281上由吴建成/站务承担普通安全责任，林照夜只做异常身份受理观察，不替代地铁运营。
- 对老人当前下车失败，只建立一次现实离站见证与人工出口责任记录，验证实体已离开；不恢复其完整交通账户。
- 比较老人手中纸证与统一交通服务历史来源摘要，确认同类来源结构但不命名最终机制。

## 必要状态增量

- STRANDED_ELDER：UNKNOWN_SELF_REPORT → REAL_ENTITY_CONFIRMED / SURNAME_CHANG / CURRENT_EXIT_SETTLEMENT_FAILURE。
- TERMINAL_MANUAL_PROCESSING_BLANK：责任链恢复，确认三天前老人经人工出口离开但电子结果未结算。
- ELDER_ROUTE_PATTERN：现实每晚乘车范围获得有限人证/纸证支持；七年每日连续性仍不成立。
- OLD_ROUTE_SOURCE_FAMILY：老人记录与祁妄结算中的历史来源结构出现同类标识，证据强度升级但OLD_ROUTE_INDEX_REPLAY仍UNKNOWN。
- CH014入口：一条祁妄第二晚投影与其已签纸质现实位置发生时间冲突，进入高置信记录层分裂核验。

## prose / P0

prose_authenticity_priority：P0  
third_person_narrative_carrier：由林照夜追责任移交、核纸证、观察老人实际下车和建立人工离站见证组织信息；禁止老人/祁妄连续解释设定。  
dialogue_density_risk：MEDIUM  
transcript_mode_risk：MEDIUM  
serial_dialogue_absolute_prohibition：ENABLED

## 长度

target_body_chars_min：3000  
target_body_chars_max：3800  
hard_min_body_chars：2200  
short_chapter_exception：NONE

## Hook

hook_type：REALITY_ANCHOR_CONFLICT  
hook_source：ELDER_CURRENT_EXIT_WITNESS_PLUS_HISTORICAL_SOURCE_FAMILY  
hook_target：CH014_QI_PROJECTION_WITHOUT_ENTITY_ENTRY  
hook_causal_link：老人案件证明历史来源能把旧路线持续附着到现实乘客的当前结算→林照夜回查同类来源时发现第二晚祁妄投影发生于一份有独立签名的现实位置记录期间→CH014核验至少一次祁妄实体未进入对应路线。
