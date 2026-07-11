# CONTRACT_CH017

contract_id：CONTRACT_CH017  
status：ACTIVE  
所属卷：VOL01  
所属ARC：ARC002  
chapter：CH017  
chapter_function：MIDPOINT+PIVOT  
workflow_base_version：2.2-LTS  
effective_ruleset_candidate_id：V2_2_LTS_EFFECTIVE_RULESET_CANDIDATE_20260711_V1  
p0_reference_policy：ABSOLUTE_ONLY_BOOTSTRAP  
entry_snapshot_ref：状态快照/STATE_SNAPSHOT_CH016_R1_20260711.json

## 章节目标

- 与CH003形成明确结构差异：本次林照夜在普通应急处置持续、真实位置/节点/用途/预计节省时间/镜像升级代价全部已知后，主动签署一次限定维护节点通行。
- 祁妄不维修列车、不替代司机/调度/地面维护组；只沿真实连续M04—M11—现行主线接入点，将现行维护组封存的便携路线确认标和辅助电源复位工具送至07194尾端，由列车工作人员和江桥维护组接手。
- 权限必须限定用途、节点、时限、携带物、禁止进入乘客车厢、禁止偏离路线；M04/M11无现行普通授权，但本次例外范围明确。
- 林照夜完整接受第二次交通镜像后果：现有实名交通冻结继续，复核等级升级；新增城际铁路/公路电子实名购票和车辆租赁电子凭证进入人工复核，后续交通担保须现行运营责任方共同签名。线下人工服务仍可申请，不是永久剥夺。
- 权限使用产生可预期多点结算，但现实任务完成；新记录必须成为后续同步取证证据，而不是简单再罚一次。

## 必须继承事实

- formal_until=16；current_time约2026-10-18 00:43。
- 07194真实停在南浦—江桥主线，司机/轨道电路一致；柳巷旧路线只是结算附件。
- 第四节辅助电源未恢复，应急照明正常、通风备用；普通调度、区间封锁、乘客安抚和江桥维护队持续。
- 江桥维护队CH016末预计17分钟到达尾端。
- M04/M11真实维护路径存在，但两节点无现行普通授权且被系统判为冲突路线。
- 林照夜现有实名交通服务仍暂停；祁妄当前无交通权限，旧一次性权限已消费。
- OLD_ROUTE_INDEX_REPLAY=UNKNOWN；调用者/程序/意图未知。

## 必须遵守限制

- 不得让林照夜因为“相信祁妄”跳过责任说明、普通方案或失败条件。
- 不得把普通处置写停等主角；江桥队伍必须继续。
- 不得让祁妄修理电气设备、指挥司机或独立决定乘客疏散。
- 折行必须沿合同内真实连续节点；不能穿墙、跳点、分身或把设备凭空送达。
- 不得进入乘客车厢制造英雄展示；交接在列车尾端/工作人员区域完成。
- 不得把第二次镜像限制写成物理反噬、刑责替代或永久交通剥夺。
- 不得以本次实时旧路线污染直接确认幕后远程重放程序。

## 主要场景

- RW-04维护间的调度联动与限定通行申请。
- M04—M11退役维护路径、现行主线接入点、07194尾端工作人员区域。
- 江桥维护组到场后的辅助电源复位和列车安全恢复。

## 主角主动动作

- 先确认江桥队伍继续、列车备用通风状态和预计时间。
- 要求维护安全组提供具体携带物和交接人，确认祁妄不承担维修责任。
- 读取第二次镜像限制全部范围，比较不开权限的正常17分钟方案与限定路线预计5分钟交接收益。
- 将通行限定为12分钟、单次往返、M04/M11/现行接入点/07194尾端，携带封存设备编号，禁止乘客区和其他旧节点。
- 由梁峥/现行调度共同签署运营责任，林照夜只承担异常交通担保部分。
- 权限生效后实时核节点，不把多点结算误写成多个实体。

## 必要状态增量

- SECOND_TRAFFIC_GUARANTEE：KNOWN_COST_ACTIVE_CHOICE_CONFIRMED。
- ACTOR002_LIMITED_MAINTENANCE_ROUTE_PERMISSION：12_MIN_ONE_ROUND_TRIP_M04_M11_CURRENT_JUNCTION_TRAIN_TAIL / CONSUMED。
- 07194_AUX_POWER：RESTORED_BY_CURRENT_STAFF_AFTER_ROUTE_BEACON_DELIVERY。
- 07194_PASSENGER_OPERATION：NORMAL_SAFETY_PROCESS_COMPLETED / TRAIN_MOVED_TO_JIANGQIAO_FOR_PASSENGER_EXIT。
- ACTOR001_TRAFFIC_RESTRICTION：REVIEW_LEVEL_UPGRADED_WITH_KNOWN_SCOPE；现有冻结继续，新增城际电子实名购票/车辆租赁电子凭证人工复核，未来担保需运营方共同签名。
- ROUTE_SETTLEMENT_EVIDENCE：M04/M11/current junction产生多点历史/现行并行记录，实体仍唯一；作为CH018复盘和CH019同步取证设计材料。
- RELATIONSHIP：不在本章直接升级；CH018处理知情签字后的责任反应。

## prose / P0

prose_authenticity_priority：P0  
third_person_narrative_carrier：由责任页比较、维护设备封存、节点实时反馈、司机/维护交接和限制通知承担信息；禁止高压短问短答占页。  
dialogue_density_risk：MEDIUM_HIGH  
transcript_mode_risk：MEDIUM  
serial_dialogue_absolute_prohibition：ENABLED  
CH003_DIFFERENCE_GATE：MANDATORY_KNOWN_COST_ACTIVE_CHOICE_REVIEW

## 长度

target_body_chars_min：3400  
target_body_chars_max：4200  
hard_min_body_chars：2200  
short_chapter_exception：NONE

## Hook

hook_type：KNOWN_COST_STATE_CHANGE  
hook_source：SECOND_LIMITED_MAINTENANCE_ROUTE_GUARANTEE_AND_PARALLEL_SETTLEMENT  
hook_target：CH018_RESPONSIBILITY_TRUST_RECOVERY  
hook_causal_link：林照夜完整知情签署→祁妄按限定真实路线交付设备→当前人员恢复07194→M04/M11仍产生多点结算→林照夜复核等级升级且获得一组可用于同步取证的现行/历史并行记录→CH018处理现实后果与双方责任反应。
