# HOOK_TYPE_AUDIT CH001—CH040

result: FAIL_WITH_TARGETED_REMEDIATION
scope: CH001-CH040
patch_id: V2_2_HOOK_TYPE_BIAS_REAL_FAILURE_003

## 审计原则

本报告按“章尾主钩子”分类，不把章节中间出现的所有悬念都算作章尾钩子。

英文代码在用户可见说明中必须同时显示中文含义。

## CH001—CH010

| CH | hook_type | 中文含义 | hook_source | 中文来源 | macro_hook_engine | causal |
|---|---|---|---|---|---|---|
| CH001 | STATE_CHANGE | 状态变化型钩子 | CURRENT_CHAPTER_CONSEQUENCE | 来源于本章动作后果 | IDENTITY_RETURN | YES |
| CH002 | INVESTIGATION_QUESTION | 调查问题型钩子 | NEW_EVIDENCE | 来源于新证据 | DEEPER_MYSTERY_ON_SITE | PARTIAL |
| CH003 | INVESTIGATION_QUESTION | 调查问题型钩子 | NEW_EVIDENCE | 来源于新证据 | DEEPER_MYSTERY_ON_SITE | YES |
| CH004 | STRATEGY_DEFINITION | 策略定义型钩子 | CURRENT_CHAPTER_DECISION | 来源于本章人物决定 | PROJECT_RULE_FORMATION | YES |
| CH005 | EVIDENCE_CONNECTION | 证据连接型钩子 | NEW_EVIDENCE | 来源于新证据 | DEEPER_MYSTERY_ON_HIGH_FLOOR | YES |
| CH006 | RELATION_SHIFT | 关系变化型钩子 | CURRENT_CHAPTER_INTERACTION | 来源于本章人物互动 | TEAM_INVOLVEMENT | YES |
| CH007 | GOAL_REDIRECT | 目标转向型钩子 | CURRENT_CHAPTER_DECISION | 来源于本章人物决定 | NEXT_PROJECT_ACTION | YES |
| CH008 | RESOURCE_CLOCK | 资源时钟型钩子 | CURRENT_CHAPTER_DECISION | 来源于本章人物决定 | CLEARANCE_COUNTDOWN | YES |
| CH009 | EVIDENCE_CONNECTION | 证据连接型钩子 | NEW_EVIDENCE | 来源于新证据 | DEEPER_MYSTERY_ON_HIGH_FLOOR | YES |
| CH010 | INVESTIGATION_QUESTION | 调查问题型钩子 | NEW_EVIDENCE | 来源于新证据 | DEEPER_MYSTERY_ON_HIGH_FLOOR | YES |

### 窗口判断

investigation_hook_count: 5
current_chapter_consequence_hook_count: 5
longest_same_macro_hook_engine_chain: 2
hook_type_bias_status: MINOR_RISK
investigation_hook_cluster: LOCAL

问题不是连续5章同类，而是10章内谜团/证据续推占比偏高，且CH002—CH003、CH009—CH010分别形成双章调查续推。

修复策略：
- 不删除现有脚印、亮灯、现金、七盒资料、付款缺页等事实；
- 在当前CH001—CH010长度回修中，优先让需要补体量的章节形成“本章动作→项目规则/人物卷入/外部反馈/下一步目标”的二次意义；
- CH002—CH010完成体量回修后重新分类；
- 若新主章尾已转为因果型，调查信息保留为次钩子，不再计为主钩子。

## CH011—CH020

| CH | hook_type | 中文含义 | hook_source | 中文来源 | macro_hook_engine | causal |
|---|---|---|---|---|---|---|
| CH011 | GOAL_REDIRECT | 目标转向型钩子 | CURRENT_CHAPTER_DECISION | 来源于本章人物决定 | FIRST_LIGHT_TARGET | YES |
| CH012 | COGNITIVE_GAP | 认知差型钩子 | CURRENT_CHAPTER_INTERACTION | 来源于本章人物互动 | MARRIAGE_COGNITION | YES |
| CH013 | GOAL_REDIRECT | 目标转向型钩子 | CURRENT_CHAPTER_DECISION | 来源于本章人物决定 | DEBT_NEGOTIATION | YES |
| CH014 | INVESTIGATION_QUESTION | 调查问题型钩子 | NEW_EVIDENCE | 来源于新证据 | QZ017_SOURCE | YES |
| CH015 | REVEAL | 揭示型钩子 | CURRENT_CHAPTER_INTERACTION | 来源于本章人物互动 | LU_REVEAL | YES |
| CH016 | STATE_CHANGE | 状态变化型钩子 | CURRENT_CHAPTER_CONSEQUENCE | 来源于本章动作后果 | CHECKLIST_PROGRESS | YES |
| CH017 | STRATEGY_DEFINITION | 策略定义型钩子 | CURRENT_CHAPTER_CONSEQUENCE | 来源于本章动作后果 | TEAM_DEPENDENCE | YES |
| CH018 | AFTERMATH_RESIDUE | 余波残留型钩子 | CURRENT_CHAPTER_CONSEQUENCE | 来源于本章动作后果 | MANAGER_SELF_MANAGEMENT | YES |
| CH019 | RESOURCE_CLOCK | 资源时钟型钩子 | CURRENT_CHAPTER_CONSEQUENCE | 来源于本章动作后果 | CASH_COUNTDOWN | YES |
| CH020 | STRATEGY_DEFINITION | 策略定义型钩子 | CURRENT_CHAPTER_CONSEQUENCE | 来源于本章动作后果 | FINANCING_STRATEGY | YES |

### 窗口判断

investigation_hook_count: 1
current_chapter_consequence_hook_count: 8
longest_same_macro_hook_engine_chain: 1
hook_type_bias_status: PASS
investigation_hook_cluster: NONE

结论：当前前40章中钩子类型最成熟窗口之一，无需为钩子单独重写。

## CH021—CH030

| CH | hook_type | 中文含义 | hook_source | 中文来源 | macro_hook_engine | causal |
|---|---|---|---|---|---|---|
| CH021 | STATE_CHANGE | 状态变化型钩子 | PREVIOUS_PROMISE_PAYOFF | 来源于前置承诺兑现 | FUNDING_ARRIVAL | YES |
| CH022 | RELATION_SHIFT | 关系变化型钩子 | CURRENT_CHAPTER_INTERACTION | 来源于本章人物互动 | LU_STOPS_DECIDING_FOR_HER | YES |
| CH023 | GOAL_REDIRECT | 目标转向型钩子 | CURRENT_CHAPTER_DECISION | 来源于本章人物决定 | PERFORMANCE_INTERVIEW | YES |
| CH024 | RELATION_SHIFT | 关系变化型钩子 | CURRENT_CHAPTER_INTERACTION | 来源于本章人物互动 | PROJECT_TO_PROJECT_EQUALITY | YES |
| CH025 | SCENE_PAYOFF | 场景兑现型钩子 | CURRENT_CHAPTER_CONSEQUENCE | 来源于本章动作后果 | REAL_METHOD_ROOM | YES |
| CH026 | OBSERVER_CONFIRMATION | 旁观者确认型钩子 | EXTERNAL_REACTION | 来源于外部反应 | OWNER_EXPECTATION | YES |
| CH027 | RELATION_SHIFT | 关系变化型钩子 | CURRENT_CHAPTER_INTERACTION | 来源于本章人物互动 | LU_LEARNS_NOT_TO_PREJUDGE | YES |
| CH028 | EXTERNAL_FEEDBACK | 外部反馈型钩子 | EXTERNAL_REACTION | 来源于外部反应 | PUBLIC_TRUST_SHIFT | YES |
| CH029 | STATE_CHANGE | 状态变化型钩子 | CURRENT_CHAPTER_CONSEQUENCE | 来源于本章动作后果 | SAFE_ENTRY_CREDIT | YES |
| CH030 | INVESTIGATION_QUESTION | 调查问题型钩子 | NEW_EVIDENCE | 来源于新证据 | HIGH_FLOOR_PURPOSE | YES |

### 窗口判断

investigation_hook_count: 1
current_chapter_consequence_hook_count: 8
longest_same_macro_hook_engine_chain: 1
hook_type_bias_status: PASS
investigation_hook_cluster: NONE

结论：钩子类型分布成熟，主要依赖本章动作产生二次意义，无需为钩子单独重写。

## CH031—CH040

| CH | hook_type | 中文含义 | hook_source | 中文来源 | macro_hook_engine | causal |
|---|---|---|---|---|---|---|
| CH031 | COST_LANDED | 代价落地型钩子 | CURRENT_CHAPTER_CONSEQUENCE | 来源于本章动作后果 | TRACEABILITY_COST | YES |
| CH032 | STRATEGY_DEFINITION | 策略定义型钩子 | CURRENT_CHAPTER_CONSEQUENCE | 来源于本章动作后果 | BROKEN_CHAIN_RULE | YES |
| CH033 | EVIDENCE_CONNECTION | 证据连接型钩子 | NEW_EVIDENCE | 来源于新证据 | DEEPER_MYSTERY_ON_SAME_THREAD | YES |
| CH034 | INVESTIGATION_QUESTION | 调查问题型钩子 | NEW_EVIDENCE | 来源于新证据 | DEEPER_MYSTERY_ON_SAME_THREAD | YES |
| CH035 | EVIDENCE_CONNECTION | 证据连接型钩子 | NEW_EVIDENCE | 来源于新证据 | DEEPER_MYSTERY_ON_SAME_THREAD | YES |
| CH036 | INVESTIGATION_QUESTION | 调查问题型钩子 | CURRENT_CHAPTER_INTERACTION | 来源于本章人物互动 | DEEPER_MYSTERY_ON_SAME_THREAD | YES |
| CH037 | REVEAL | 揭示型钩子 | CURRENT_CHAPTER_INTERACTION | 来源于本章人物互动 | DEEPER_MYSTERY_ON_SAME_THREAD | YES |
| CH038 | GOAL_REDIRECT | 目标转向型钩子 | CURRENT_CHAPTER_DECISION | 来源于本章人物决定 | RETURN_TO_SITE_WORK | YES |
| CH039 | INVESTIGATION_QUESTION | 调查问题型钩子 | NEW_EVIDENCE | 来源于新证据 | DEEPER_MYSTERY_ON_SAME_THREAD | YES |
| CH040 | STATE_CHANGE | 状态变化型钩子 | CURRENT_CHAPTER_CONSEQUENCE | 来源于本章动作后果 | FIRST_OPERATING_MONEY | YES |

### 窗口判断

investigation_hook_count: 6
current_chapter_consequence_hook_count: 4
longest_same_macro_hook_engine_chain: 5
hook_type_bias_status: FAIL
investigation_hook_cluster: SYSTEMIC

### 真实FAIL

CH033—CH037连续5章虽然表面分别是证据连接、问题、转述变形、追人、揭示，但读者宏观体验均为：

`DEEPER_MYSTERY_ON_SAME_THREAD（同一调查线继续下潜）`

因此原 `LOCAL_10_CHAPTER_AUDIT_CH031_CH040` 中“谜团与兑现交替”的PASS判定过宽。

CH039再次回到同一宏观调查引擎，加重偏科感。

### 修复策略

不删除QZ-017、林语桐、郑博、邓林、极光互动、顾言策、设备移出确认等既定事实。

结合当前长度回修处理：
- CH033：保留台账分类被改事实，但章尾主重心优先落到“项目建立历史变更分类复核规则”，调查连接降为次钩子。
- CH034：保留施工触发点问题，章尾主重心优先落到魏承海书面承担其口头反对但未形成停工链的责任后果，使用 `COST_LANDED（代价落地型钩子）` 或 `RELATION_SHIFT（关系变化型钩子）`。
- CH035：保留双路径送图事实，章尾主重心优先落到陆沉舟第一次必须面对“自己的高效转交也是信息链的一环”，使用 `COGNITIVE_GAP（认知差型钩子）`。
- CH036：保留追到郑博，但章尾主重心优先落到“项目以后不接受口头专业意见直接进入施工指令”的规则形成，使用 `STRATEGY_DEFINITION（策略定义型钩子）`。
- CH037：保留顾言策死亡与极光互动事实，但不得让“技术负责人死了”压过本章关系/责任含义；章尾主重心优先落到林语桐承认自己把“暂缓”解释为“没有直接否掉”及其责任关系变化，使用 `RELATION_SHIFT（关系变化型钩子）` 或 `COST_LANDED（代价落地型钩子）`。
- CH039：保留残留舱体和重新合闸推断，但章尾主重心优先落到二次闭水兑现、现场规则和宋维提供设备移出确认后的项目决策，调查推断降为次钩子。

修复后必须重跑CH031—CH040钩子趋势审计。

## 总结

CH001—CH010:
hook_type_bias_status: MINOR_RISK
investigation_hook_cluster: LOCAL
remediation_route: MERGE_WITH_LENGTH_REMEDIATION

CH011—CH020:
hook_type_bias_status: PASS
investigation_hook_cluster: NONE
remediation_route: KEEP_FOR_HOOK

CH021—CH030:
hook_type_bias_status: PASS
investigation_hook_cluster: NONE
remediation_route: KEEP_FOR_HOOK

CH031—CH040:
hook_type_bias_status: FAIL
investigation_hook_cluster: SYSTEMIC
remediation_route: MERGE_WITH_LENGTH_REMEDIATION_AND_TARGETED_HOOK_REBALANCE

## Gate

hook_status: FAIL
blocking_issue: INVESTIGATION_HOOK_CLUSTER（调查型钩子集群）
upload_status: NOT_READY
next_action: COMPLETE_CH001_CH010_LENGTH_AND_HOOK_REMEDIATION_THEN_REMEDIATE_LENGTH_FAIL_CHAPTERS_WITH_CH033_CH037_HOOK_REBALANCE
