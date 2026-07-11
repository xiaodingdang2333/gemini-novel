# CONTRACT_CH018

contract_id：CONTRACT_CH018  
status：ACTIVE  
所属卷：VOL01  
所属ARC：ARC002  
chapter：CH018  
chapter_function：RECOVERY+RELATION  
workflow_base_version：2.2-LTS  
effective_ruleset_candidate_id：V2_2_LTS_EFFECTIVE_RULESET_CANDIDATE_20260711_V1  
p0_reference_policy：ABSOLUTE_ONLY_BOOTSTRAP  
entry_snapshot_ref：状态快照/STATE_SNAPSHOT_CH017_R2_20260711.json

## 章节目标

- 处理CH017后果：林照夜交通复核升级的现实申请材料、祁妄短期路径失稳、07194运营回执与受控并行记录归档。
- 关系推进只发生在责任与证据边界：林照夜不允许祁妄用“全部算我主动偏离”替她降低责任，因为该说法不符合事实；祁妄也不再用“她提前知道”淡化其现实代价。
- 双方把信任/自我牺牲从证据里移除，建立下一轮同步取证：祁妄在一个现行非交通位置自愿停留并由普通责任人见证；当前列车由运营人员记录；M04/M11历史桥由维护组被动记录。
- 不开第三次异常交通权限，不使用路线确认标修旧桥，不让祁妄成为被强制拘束的实验对象。

## 必须继承事实

- formal_until=17；current_time约2026-10-18 01:00。
- 林照夜交通复核等级已升级，未来担保需运营方共同签名。
- 祁妄CH017限定通行已消费，当前无交通权限，指尖/影子边缘短暂不同步。
- 07194已移至江桥，乘客正常离车，辅助电源由现行维护人员恢复。
- 受控对照证据包含M04/M11/JQ-M02、封条工具箱和多人签字时间序列。
- OLD_ROUTE_INDEX_REPLAY=UNKNOWN；历史桥调用者/程序/意图未知。

## 必须遵守限制

- 不得把林照夜的知情签字写成无怨无悔牺牲或恋爱证明。
- 不得让祁妄用不实“主动偏离/全部责任”声明替代实际证据。
- 不得让林照夜说“我相信你”代替同步取证设计。
- 不得强制拘禁祁妄；停留观察必须自愿、限时、可退出，且不等于完整清白证明。
- 不得新增交通权限、担保或折行。
- 不得在恢复章直接确认旧路线重放或幕后主体。
- 不得把受控路线确认标写成以后每次都能解决问题的万能工具。

## 主要场景

- RW-04现场收尾/祁妄短暂休息。
- 次日上午市民中心17号窗口，交通复核升级材料、07194运营回执、同步取证设计。
- 三方协调：市民中心周岑、线路运营/吴建成或罗琴、维护组梁峥。

## 主角主动动作

- 核升级限制没有超出签字范围，申请取得降级所需材料清单。
- 拒绝祁妄提交不实全责声明；要求他只提交真实节点行为和已知风险。
- 将CH017对照证据拆成可复用的责任框架，而不是复用权限：实体位置、人/物当前路径、历史桥调用三处独立记录。
- 设计下一夜同步观察：祁妄自愿留在17号窗口指定45分钟，不使用交通权限；周岑按普通消防/访客流程确认在场；运营方在三趟末班对应节点保存原始记录；梁峥被动记录M04/M11调用，所有时钟由现行责任系统交叉校准。
- 明确任何一方可因安全原因终止，普通运营不为实验改变路线。

## 必要状态增量

- ACTOR001_TRAFFIC_REVIEW_UPGRADE：ACKNOWLEDGED_AND_DOWNGRADE_EVIDENCE_LIST_OPEN。
- ACTOR002_CH017_STRAIN：SHORT_RECOVERY / NO_NEW_FOLD。
- RELATIONSHIP_INFORMATION_BOUNDARY：LIMITED_RESPONSIBILITY_TRUST_STAGE_1 → MUTUAL_FACTUAL_RESPONSIBILITY_STAGE_1（非恋爱）。
- FALSE_TOTAL_BLAME_STATEMENT：REJECTED。
- SYNCHRONIZED_EVIDENCE_PLAN：APPROVED_WITH_THREE_INDEPENDENT_RESPONSIBILITY_STREAMS / NO_ABNORMAL_TRAFFIC_PERMISSION。
- CH019入口：第一轮同步观察开始，目标不是立刻抓幕后人，而是证明旧桥调用与实体/当前列车动作能在同一时间被独立分离。

## prose / P0

prose_authenticity_priority：P0  
third_person_narrative_carrier：由限制回执、身体恢复、错误责任声明的修正和三方计划表推动；禁止情感谈心占主篇幅。  
dialogue_density_risk：MEDIUM  
transcript_mode_risk：MEDIUM  
serial_dialogue_absolute_prohibition：ENABLED

## 长度

target_body_chars_min：2800  
target_body_chars_max：3600  
hard_min_body_chars：2200  
short_chapter_exception：NONE

## Hook

hook_type：CONTROLLED_TEST_READY  
hook_source：CH017_PARALLEL_EVIDENCE_AND_MUTUAL_FACTUAL_RESPONSIBILITY  
hook_target：CH019_FIRST_SYNCHRONIZED_OBSERVATION  
hook_causal_link：双方拒绝用信任或虚假背锅替代证据→把CH017现行/历史并行记录转成三处独立责任流→祁妄自愿固定现实位置、运营和维护各自保全→CH019在不新增权限的情况下开始同步取证。
