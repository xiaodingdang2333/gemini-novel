# CONTRACT_CH016

contract_id：CONTRACT_CH016  
status：ACTIVE  
所属卷：VOL01  
所属ARC：ARC002  
chapter：CH016  
chapter_function：ADVANCE  
workflow_base_version：2.2-LTS  
effective_ruleset_candidate_id：V2_2_LTS_EFFECTIVE_RULESET_CANDIDATE_20260711_V1  
p0_reference_policy：ABSOLUTE_ONLY_BOOTSTRAP  
entry_snapshot_ref：状态快照/STATE_SNAPSHOT_CH015_R1_20260711.json

## 章节目标

- 在00:20—01:20合法只读窗口进入老城门西端地下二层RW-04，核M04物理封存、节点实际能力、最后有效见证与02:26:12逻辑调用。
- 由两名现行维护人员承担断电、开柜、只读适配器、校验和与安全隔离；林照夜负责证据作用域，祁妄只在具体动作可能破坏旧见证时提示。
- 证明M04没有现行公众摄像/人脸识别能力，第三晚“视觉关联”不是当晚现场拍摄的当前人像；其输出来自被当前界面重新解释的历史路线落点见证。
- 锁定M04最后有效见证引用的另一处退役维护节点`L7-LXG-M11`（柳巷维护乘降点源端）；该连接与常守义历史目的节点形成证据联系，但不得证明同一对象或完整重放机制。
- 发现逻辑调用通过仍存的历史见证桥进入，当前只确认外部来源请求、非现场设备主动生成；不得确认幕后调用者。
- 章尾让同一历史见证桥在只读检查期间再次被外部调用，并把当夜正在运行的南行末班07194叠入柳巷旧维护路线。正常行车控制立即停车并启动处置，形成CH017已建立因果风险。

## 必须继承事实

- formal_until=15；现场访问窗口次日00:20—01:20。
- M04为退役维护路线落点见证节点；RW-04封条最近检查完整，第三晚02:26:12发生逻辑唤醒。
- 祁妄旧来源作用域`AUD-LJ-07/M04-R`仅限本案，完整职级未知。
- OLD_ROUTE_INDEX_REPLAY=UNKNOWN。
- 林照夜交通实名服务暂停复核；本章不得新增交通担保。
- 常守义当前行程被柳巷旧目的节点持续附着，但长期每日连续性未证明。

## 必须遵守限制

- 不得把设备开柜写成黑客入侵或一键查真相。
- 不得由祁妄主导维护动作、绕开现行安全人员或使用折行。
- 不得把M04无摄像头简化为“监控全是假”；只限定第三晚M04输出性质。
- 不得确认谁发起逻辑调用、是否恶意、是否远程程序或完整旧路线重放。
- 不得因看到L7-LXG-M11就证明常守义属于同一事故名单。
- 不得让现场检查本身无证据地触发风险；必须记录只读适配器无写入，外部调用来自检查作用域之外。
- 普通行车控制与应急停车必须持续，不得被祁妄替代。

## 主要场景

- 老城门站西端地下二层封存维护间。
- RW-04旧接口柜、物理封条、只读适配器、校验和/调用日志。
- 地铁7号线现行调度与当夜南行末班07194外部风险反馈。

## 主角主动动作

- 逐项确认封条号、开柜责任人、只读适配器和操作日志，拒绝初始化/模板迁移。
- 将M04物理能力与当前界面“视觉关联”对照，限定输出性质。
- 仅复制最后有效见证、第三晚调用与本次实时调用相关片段，不扩展其他旧路线。
- 看到L7-LXG-M11后只建立节点连接与常守义材料的待核关联。
- 实时外部调用发生时，先固定检查端无写入，再通知现行调度按普通安全程序确认列车真实位置并停车。

## 必要状态增量

- M04_PHYSICAL_CAPABILITY：UNKNOWN → NO_CURRENT_PUBLIC_CAMERA_OR_FACE_RECOGNITION / ROUTE_LANDING_WITNESS_ONLY。
- THIRD_NIGHT_VISUAL_ASSOCIATION：CURRENT_CAPTURE → DISPROVED；HISTORICAL_WITNESS_OUTPUT_REINTERPRETED_BY_CURRENT_UI。
- M04_LAST_VALID_WITNESS：M04↔L7-LXG-M11_LINK_CONFIRMED / QI_ROUTE_REVIEW_SOURCE_PRESENT。
- HISTORICAL_WITNESS_BRIDGE：EXISTS_AND_ACCEPTS_EXTERNAL_READ_REQUEST；CALLER/PROGRAM/INTENT_UNKNOWN。
- OLD_ROUTE_INDEX_REPLAY：UNKNOWN_BUT_EVIDENCE_STRENGTH_INCREASED。
- CURRENT_LAST_TRAIN_07194：REAL_POSITION_CONFIRMED_BY_DRIVER/TRACK_CIRCUIT；LEGACY_LIUXIANG_ROUTE_ATTACHMENT_ACTIVE；NORMAL_EMERGENCY_STOP_ACTIVE。
- CH017入口：现行调度需在不相信旧维护位置的情况下接近真实列车；祁妄指出一条连续维护路径会跨M04与M11两个未授权节点，只有限定临时交通/维护节点通行才能稳定使用，林照夜必须在已知镜像代价下决定。

## prose / P0

prose_authenticity_priority：P0  
third_person_narrative_carrier：维护人员的锁定挂牌、封条核验、只读接入、校验和变化和调度电话承担机制；禁止祁妄站立讲解。  
dialogue_density_risk：MEDIUM  
transcript_mode_risk：LOW_MEDIUM  
serial_dialogue_absolute_prohibition：ENABLED  
scene_anchor：潮湿维护间、现行安全挂牌、老接口柜、现场工单与调度线路图。

## 长度

target_body_chars_min：3000  
target_body_chars_max：3800  
hard_min_body_chars：2200  
short_chapter_exception：NONE

## Hook

hook_type：ESTABLISHED_MECHANISM_CAUSES_LIVE_OPERATION_RISK  
hook_source：READ_ONLY_M04_INSPECTION_PLUS_EXTERNAL_HISTORICAL_WITNESS_CALL  
hook_target：CH017_KNOWN_COST_SECOND_TRAFFIC_GUARANTEE  
hook_causal_link：现场证明历史见证桥可在封存设备未开启时被外部读取→同类外部调用把正在运行的07194叠入柳巷旧路线→现行控制安全停车但接近路径被两个退役节点污染→祁妄需要跨M04/M11真实维护节点介入→林照夜在完整知情下决定是否开放一次限定通行。
