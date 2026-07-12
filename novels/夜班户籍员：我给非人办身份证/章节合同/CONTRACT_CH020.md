# CONTRACT_CH020

contract_id：CONTRACT_CH020  
status：ACTIVE  
所属卷：VOL01  
所属ARC：ARC002  
chapter：CH020  
chapter_function：ADVANCE+SCALE  
workflow_base_version：2.2-LTS  
effective_ruleset_candidate_id：V2_2_LTS_EFFECTIVE_RULESET_CANDIDATE_20260711_V1  
p0_reference_policy：ABSOLUTE_ONLY_BOOTSTRAP  
entry_snapshot_ref：状态快照/STATE_SNAPSHOT_CH019_R1_20260711.json

## 章节目标

- 在不新增交通权限、不改变普通运营的情况下，同一晚保全三趟正常末班车的原始结算窗口与M04/M11历史桥被动调用。
- 不重复CH019“祁妄是否在场”的完整实验流程；上一轮已证明实体不必进入。祁妄本章只保持普通访客状态，现实位置用于辅助排除，不作为新的戏剧核心。
- 三趟车分别由不同运营责任组保存进入、在途、终到和归并记录；维护组只保存历史桥调用顺序和令牌族。
- 证明同一历史令牌父族在一个夜间窗口内按顺序产生不同子令牌，并分别挂到三条当前路线；旧片段不是随某个当前实体移动，而是在结算窗口到达时被依次分配。
- 将`OLD_ROUTE_INDEX_REPLAY`从UNKNOWN提升到`HIGH_CONFIDENCE_SCHEDULED_ROUTE_FRAGMENT_INJECTION`，但仍不得确认具体调用程序、操作者、恶意意图或完整实现。
- 章尾获得一项合法可追的结算父任务引用，进入CH021源端审计，而不是猜幕后人。
- 正文完成后执行CH011—CH020本地十章审计；REFERENCE_BAND需独立判断，不因窗口完成自动建立。

## 必须继承事实

- formal_until=19；第一轮同步观察有效。
- 历史桥可在祁妄实体不动、无权限/折行/旧来源主动提交时参与生成当前路线关联。
- 历史令牌族跨第一晚、第三晚、CH017和CH019，日期字段指向2019-09-17；令牌不是调用者身份。
- 林照夜交通复核升级持续；不得用新担保推进。
- 吴建成疲劳/操作复核仍OPEN。
- M04无摄像，M04-M11为退役维护路线见证桥。
- 完整07身份、冻结条款责任、白页事故责任链仍禁止揭晓。

## 必须遵守限制

- 不得把三趟车写成三次几乎相同的观察段落；每趟应承担不同证据功能：入口/在途/终到归并。
- 不得让三趟车为取证改线、停站或制造乘客风险。
- 不得让祁妄移动或折行“测试”。
- 不得把子令牌顺序直接解释为某人手动点击或恶意攻击。
- 不得因同一父族就把47条记录全部等同为路线重放对象。
- 不得让系统直接给出幕后姓名；只允许合法结算父任务引用/执行摘要。
- 不得把十章审计写进正文。

## 主要场景

- 市民中心17号窗口的集中只读案卷台。
- 三趟正常末班车各自运营责任点：临江东入口、跨线在途节点、北城/老城门终到归并。
- RW-04外部被动监听与结算层只读审计摘要。

## 主角主动动作

- 将三趟车的证据功能拆开，避免重复整套取证。
- 先封存每趟车归并前原始记录，再查看归并后旧来源附件。
- 按调用时间、父族令牌、子令牌、当前列车结算窗口比较，不按“像不像祁妄”比较。
- 对异常子令牌只记录其分配顺序和目标路线，不推定操作者。
- 通过当前交通复核案与运营共同签名，申请查看不含个人名单的父任务执行摘要。

## 必要状态增量

- THREE_ROUTE_SYNCHRONIZATION：VALID_COMPLETE。
- HISTORICAL_TOKEN_PARENT_FAMILY：ONE_PARENT_THREE_ORDERED_CHILDREN_IN_ONE_NIGHT。
- CURRENT_ROUTE_ATTACHMENTS：THREE_DISTINCT_TRAINS_RECEIVE_DISTINCT_HISTORICAL_FRAGMENTS。
- ENTITY_MOVEMENT_DEPENDENCY：DISPROVED_FOR_ROUTE_FRAGMENT_DISTRIBUTION。
- OLD_ROUTE_INDEX_REPLAY：HIGH_CONFIDENCE_SCHEDULED_ROUTE_FRAGMENT_INJECTION / IMPLEMENTATION_CALLER_INTENT_UNKNOWN。
- SETTLEMENT_PARENT_TASK_REF：LEGALLY_VISIBLE_NON_PERSONAL_SUMMARY_LOCKED_FOR_CH021。
- CH011_CH020_LOCAL_AUDIT：REQUIRED_AFTER_FORMAL_QUALITY_CLOSURE。
- CH021入口：父任务执行摘要显示来源不是M04/M11本地设备，而是旧交通结算兼容层的封存任务；需合法审计其执行记录。

## prose / P0

prose_authenticity_priority：P0  
third_person_narrative_carrier：三趟车分别承担不同证据作用，林照夜按令牌与归并窗口推进；禁止列表式重复。  
dialogue_density_risk：LOW_MEDIUM  
transcript_mode_risk：LOW  
serial_dialogue_absolute_prohibition：ENABLED

## 长度

target_body_chars_min：3000  
target_body_chars_max：3800  
hard_min_body_chars：2200  
short_chapter_exception：NONE

## Hook

hook_type：TRACEABLE_PARENT_TASK  
hook_source：THREE_ROUTE_ORDERED_CHILD_TOKENS  
hook_target：CH021_OLD_SETTLEMENT_COMPATIBILITY_TASK_AUDIT  
hook_causal_link：同夜三趟当前路线按归并窗口依次收到同父族不同子令牌→排除随实体移动和单节点偶发污染→运营共同签名解锁不含人员名单的父任务摘要→摘要指向旧交通结算兼容层封存任务，进入CH021源端审计。
