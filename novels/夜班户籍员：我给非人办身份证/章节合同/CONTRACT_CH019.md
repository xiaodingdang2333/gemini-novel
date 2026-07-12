# CONTRACT_CH019

contract_id：CONTRACT_CH019  
status：ACTIVE  
所属卷：VOL01  
所属ARC：ARC002  
chapter：CH019  
chapter_function：ADVANCE+EVIDENCE_PIVOT  
workflow_base_version：2.2-LTS  
effective_ruleset_candidate_id：V2_2_LTS_EFFECTIVE_RULESET_CANDIDATE_20260711_V1  
p0_reference_policy：ABSOLUTE_ONLY_BOOTSTRAP  
entry_snapshot_ref：状态快照/STATE_SNAPSHOT_CH018_R3_20260711.json

## 章节目标

- 执行第一轮无权限同步观察；三处在观察窗口结束前互不交换结果。
- 市民中心独立闭合祁妄23:50—00:35现实在场；参与自愿，可退出，无交通权限/折行。
- 07281照常运行，临江东、六号车厢、北城N04只保存原本业务数据；吴建成不得主动寻找“像祁妄的人”。
- RW-04仅被动监听M04/M11历史见证桥，不开柜、不发请求。
- 允许正结果、零结果或普通故障无效。若出现关联，必须先固定各自记录，再在窗口结束后对时。
- 本轮应形成高价值但有限结论：祁妄实体在市民中心、07281实体与运营记录正常、历史桥自行调用，随后当前结算在没有祁妄进入/权限/来源签名的情况下生成与祁妄关联的路线片段。
- 不直接确认幕后主体或完整旧路线重放程序；只能确认历史桥具备在实体不移动时把旧见证写入当前结算的可重复能力。

## 必须继承事实

- formal_until=18；current_time=2026-10-19 23:46。
- 林照夜交通复核升级持续，降级申请未提交。
- 祁妄当前无交通权限，观察期间禁止折行。
- 三方时钟独立校准，结果单预注册且互相隐藏。
- 吴建成疲劳/操作异常复核仍OPEN。
- M04无摄像/人脸模块，M04-M11历史桥可接受外部请求；调用者/程序/意图未知。
- OLD_ROUTE_INDEX_REPLAY=UNKNOWN。

## 必须遵守限制

- 不得写成逐秒实验报告；信息由候办区动作、正常列车工作和维护监听事件交替承担。
- 不得让祁妄被强制固定；其自愿状态和退出权必须现实存在。
- 不得因一次零结果宣告清白；若正结果也只证明本轮机制能力。
- 不得让吴建成成为完美目击者；他只记录本职位置/车厢事实。
- 不得改变07281正常运营、制造乘客危机或新增权限。
- 不得用系统全知直接告诉调用者或程序。
- 不得完整揭晓07身份、冻结条款责任或白页事故链。

## 主要场景

- 市民中心17号窗口候办区。
- 正常07281北行末班及临江东/六号车厢/北城N04责任节点。
- RW-04外部被动监听点。
- 窗口结束后的三方封条开封与时间对齐。

## 主角主动动作

- 在观察中不根据单方消息调整其他两处行为；仅安全事件可提前终止。
- 窗口结束后按预注册顺序先核各方是否有效，再开结果，不先看“有没有祁妄”。
- 将实体位置、当前列车位置、历史桥调用、结算生成按来源分别排列。
- 只在证据闭合后把本轮结论写成“无当前实体进入支持的历史见证参与当前路线结算”。

## 必要状态增量

- SYNCHRONIZED_OBSERVATION_ROUND1：VALID_COMPLETE。
- QI_REALITY_POSITION：23_50_TO_00_35_MUNICIPAL_CENTER_INDEPENDENTLY_SUPPORTED。
- 07281_CURRENT_OPERATION：NORMAL_REAL_ROUTE_CONFIRMED。
- HISTORICAL_BRIDGE_CALL：PASSIVE_EXTERNAL_CALL_DURING_WINDOW_CONFIRMED。
- CURRENT_QI_ROUTE_ASSOCIATION_WITHOUT_ENTITY_ENTRY：CONFIRMED_FOR_ROUND1。
- OLD_ROUTE_BRIDGE_REPEATABILITY：HIGH_CONFIDENCE / CALLER_PROGRAM_INTENT_UNKNOWN。
- WU_JIANCHENG：NEW_ROUND_NO_PHYSICAL_QI_CLAIM / OLD_FATIGUE_REVIEW_STILL_OPEN。
- CH020入口：现有三晚与受控轮次的调用/结算摘要出现同一历史路由令牌族，需建立CH020三路线同步取证窗口并执行CH011—CH020本地审计。

## prose / P0

prose_authenticity_priority：P0  
third_person_narrative_carrier：三地各自正常动作、封存结果与窗口后开封承担证据；禁止字段清单占页。  
dialogue_density_risk：MEDIUM  
transcript_mode_risk：LOW_MEDIUM  
serial_dialogue_absolute_prohibition：ENABLED

## 长度

target_body_chars_min：3000  
target_body_chars_max：3800  
hard_min_body_chars：2200  
short_chapter_exception：NONE

## Hook

hook_type：REPEATABLE_SOURCE_TOKEN  
hook_source：VALID_SYNCHRONIZED_ROUND1  
hook_target：CH020_THREE_ROUTE_SYNCHRONIZATION  
hook_causal_link：三方独立证明实体不动/列车正常/历史桥自行调用→当前结算仍生成祁妄路线关联→与前三晚和CH017受控记录比较时出现同一历史路由令牌族→CH020建立覆盖三条末班路线的同步窗口，但不先确认调用主体。
