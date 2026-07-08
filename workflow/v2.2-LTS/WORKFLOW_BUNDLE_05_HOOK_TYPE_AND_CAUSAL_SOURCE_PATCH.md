# v2.2-LTS 强制补丁：钩子类型、因果来源与连续同类钩子门禁

patch_id: V2_2_HOOK_TYPE_BIAS_REAL_FAILURE_003
status: MANDATORY_OVERLAY
version_upgrade_reason: REAL_FAILURE_CASE
new_workflow_node: NO

## 真实失败案例

项目：《离婚当天，我接手了他的烂尾楼》
范围：CH001—CH040

失败现象：
- 原流程已有 `章尾功能`、`HOOK_REPEAT` 和“章尾模板”检查；
- 但没有结构化记录 `hook_type`、`hook_source`、`hook_target`；
- 审计只能判断“表面写法是否重复”，无法识别连续多章虽然证据、人物、问题不同，但本质都使用同一个宏观钩子引擎；
- CH002—CH010中谜团/证据续推比例偏高；
- CH033—CH037连续5章均围绕“十七层还有更深问题”推进，原审计仍判“谜团与兑现交替”，存在 `INVESTIGATION_HOOK_CLUSTER` 漏判。

failure_class: HOOK_TYPE_BIAS
secondary_failure_class: INVESTIGATION_HOOK_CLUSTER
root_cause: 原 `章尾功能` 为自由文本字段，10章审计只有 `HOOK_REPEAT` 概念，没有钩子类型词典、因果来源和宏观钩子引擎连续性检查。

## 一、章节合同增加钩子字段

在 `CHAPTER_FUNCTION_AND_CONTRACT` 中，`章尾功能` 之后强制增加：

- hook_type
- hook_type_zh
- hook_source
- hook_source_zh
- hook_target
- hook_target_zh
- hook_causal_link
- hook_causal_link_zh

### 输出展示规则

当流程、审计、报告或用户可见说明中出现英文代码时，必须同时附中文含义。

正确：
- `hook_type: RELATION_MISREAD（关系误读型钩子）`
- `hook_source: CURRENT_CHAPTER_CONSEQUENCE（来源于本章动作后果）`

禁止只写：
- `hook_type: RELATION_MISREAD`

机器字段需要纯代码时，可另设 `hook_type_code`；用户可见文本仍必须给出中文含义。

## 二、钩子类型词典

### GOAL_REDIRECT（目标转向型钩子）
本章结束时，主角明确下一步目标、对象或任务发生转向。

### RELATION_MISREAD（关系误读型钩子）
一方错误理解另一方的行为、动机或关系信号。

### COGNITIVE_GAP（认知差型钩子）
读者、角色A、角色B对同一事实理解不一致，形成继续阅读欲望。

### STATE_CHANGE（状态变化型钩子）
资金、项目、身份、资源、舆论、关系等真实状态发生变化。

### COST_LANDED（代价落地型钩子）
本章行动产生明确损失、约束、返工、时间成本或责任后果。

### SCENE_PAYOFF（场景兑现型钩子）
前文期待的见面、开工、验收、交锋、到场或场景终于发生，并产生新意义。

### RELATION_SHIFT（关系变化型钩子）
互动后人物关系、尊重、信任、距离或权力位置发生变化。

### EXTERNAL_FEEDBACK（外部反馈型钩子）
业主、媒体、同事、同行、公众或旁观者对本章动作作出反馈，形成二次意义。

### STRATEGY_DEFINITION（策略定义型钩子）
主角形成、修正或明确一条后续可复制的做事规则或推进策略。

### RESOURCE_CLOCK（资源时钟型钩子）
钱、时间、人力、窗口期等形成明确倒计时或资源压力。

### INVESTIGATION_QUESTION（调查问题型钩子）
新证据、新异常、新人物或新信息产生需要继续核验的问题。

### EVIDENCE_CONNECTION（证据连接型钩子）
本章把原本分散的证据、人物或事件连接为新的调查方向。

### REVEAL（揭示型钩子）
重要事实被确认、身份或历史信息被揭开。

### AFTERMATH_RESIDUE（余波残留型钩子）
事件已结束，但身体、心理、关系或资源余波仍未消失。

### OBSERVER_CONFIRMATION（旁观者确认型钩子）
第三方反应确认主角、关系或项目状态已经发生读者可感知的变化。

## 三、钩子来源词典

### CURRENT_CHAPTER_CONSEQUENCE（来源于本章动作后果）
优先级最高。本章核心动作自然产生新的关系意义、代价、状态变化、目标或外部反馈。

### CURRENT_CHAPTER_DECISION（来源于本章人物决定）
人物主动选择下一步方向。

### CURRENT_CHAPTER_INTERACTION（来源于本章人物互动）
人物之间的理解、误解、距离或权力关系变化产生钩子。

### PREVIOUS_PROMISE_PAYOFF（来源于前置承诺兑现）
前文承诺或等待在本章兑现后产生新的后果。

### NEW_EVIDENCE（来源于新证据）
新文件、物品、口供、数据或异常引出调查问题。

### NEW_ENTITY_ENTRY（来源于新人物/新机构进入）
新人物、机构或对手进入。

### EXTERNAL_REACTION（来源于外部反应）
媒体、业主、公众、团队、同行反馈。

## 四、钩子设计原则

1. 优先使用 `CURRENT_CHAPTER_CONSEQUENCE（来源于本章动作后果）`。
2. 章尾最好是“本章主要事件产生的二次意义”，而不是最后300字临时塞入新异常、新文件、新人物或新问题。
3. `INVESTIGATION_QUESTION（调查问题型钩子）` 本身合法，不设机械配额。
4. 但同一项目若连续多章依赖“发现新异常→提出新问题→下一章继续查”，必须检查宏观hook engine是否重复。
5. chapter_function与钩子类型应匹配，但不做一对一死配额：
   - PIVOT优先：STATE_CHANGE / COST_LANDED / RELATION_SHIFT / REVEAL；
   - ADVANCE优先：GOAL_REDIRECT / STRATEGY_DEFINITION / STATE_CHANGE / RESOURCE_CLOCK；
   - PAYOFF优先：SCENE_PAYOFF / EXTERNAL_FEEDBACK / OBSERVER_CONFIRMATION / STATE_CHANGE；
   - RELATION优先：RELATION_MISREAD / COGNITIVE_GAP / RELATION_SHIFT；
   - RECOVERY优先：AFTERMATH_RESIDUE / RELATION_SHIFT / STRATEGY_DEFINITION；
   - BRIDGE优先：GOAL_REDIRECT / RESOURCE_CLOCK / NEW_ENTITY_ENTRY。
6. 章节可以使用不在“优先列表”的钩子，只要因果自然。
7. 禁止为了“钩子多样化”机械轮换类型。

## 五、CRITIC增加钩子检查

CRITIC_LITE/DEEP必须检查：

### HOOK_CAUSAL_WEAKNESS（钩子因果弱）
章尾钩子与本章核心动作关系弱，只靠最后突然出现新信息续命。

### HOOK_INSERTED_AT_END（章尾临时塞钩子）
新异常、新文件、新人物、新问题在最后才出现，前文没有行动或因果铺垫。

### HOOK_TYPE_FUNCTION_MISMATCH（钩子类型与章节功能错位）
例如PAYOFF章完成阶段成果后，却用无关新谜团完全覆盖兑现感。

发现问题时优先修：
1. 让本章动作产生后果；
2. 改变信息顺序；
3. 增加人物对本章结果的差异理解；
4. 增加真实外部反馈；
5. 最后才考虑保留或更换新证据型钩子。

## 六、LOCAL_10_CHAPTER_AUDIT增加结构化钩子趋势审计

每10章必须记录：

- chapter_hook_map
  - CHxxx
  - hook_type / hook_type_zh
  - hook_source / hook_source_zh
  - hook_target / hook_target_zh
  - macro_hook_engine
  - causal_from_current_chapter: YES | PARTIAL | NO

增加字段：

- dominant_hook_type
- dominant_hook_type_zh
- investigation_hook_count
- current_chapter_consequence_hook_count
- longest_same_macro_hook_engine_chain
- hook_type_bias_status: PASS | MINOR_RISK | FAIL
- investigation_hook_cluster: NONE | LOCAL | SYSTEMIC

### 宏观钩子引擎

表面类型不同不代表宏观引擎不同。

例如连续章节分别是：
- EVIDENCE_CONNECTION（证据连接型钩子）
- INVESTIGATION_QUESTION（调查问题型钩子）
- REVEAL（揭示型钩子）

若读者体验始终是：
“关于同一秘密，还有更深一层问题”

则统一标记：
`macro_hook_engine: DEEPER_MYSTERY_ON_SAME_THREAD（同一调查线继续下潜）`

## 七、连续同类钩子门禁

不设置“每10章最多X个谜团钩子”的机械配额。

但出现以下情况必须强制审查：

1. 同一 `macro_hook_engine` 连续3章：标记 `HOOK_CLUSTER_REVIEW（钩子集群复核）`；
2. 连续4章且主要靠同一调查线继续下潜：至少 `MINOR_RISK`；
3. 连续5章同一调查线下潜：默认 `INVESTIGATION_HOOK_CLUSTER（调查型钩子集群）= SYSTEMIC`，除非章节功能和读者回报明显不同且有强证据说明；
4. SYSTEMIC时，上传窗口不得直接READY，必须执行定向修复；
5. 修复不要求删掉调查线，优先在相关章节中让主线动作、关系、代价、PAYOFF或外部反馈成为章尾主钩子，把调查信息降为段内/次钩子。

## 八、旧文迁移

LEGACY_TEXT_V2_2_AUDIT发现 `INVESTIGATION_HOOK_CLUSTER（调查型钩子集群）` 时：

- 不全书重写；
- 结合字数回修、段落回修或真实FAIL章节一起处理；
- 优先修改正好需要补体量的章节；
- 保留既有证据事实和伏笔生命周期；
- 调整章尾重心和信息顺序；
- 可将调查证据提前到章中，把本章动作产生的后果/关系变化/外部反馈放到章尾；
- 修后重跑对应10章钩子趋势审计。

## 九、上传门禁

出现以下任一情况时，上传窗口不得READY：

- `hook_type_bias_status: FAIL（钩子类型偏科失败）`
- `investigation_hook_cluster: SYSTEMIC（系统性调查型钩子集群）`
- 受影响章节存在 `HOOK_CAUSAL_WEAKNESS（钩子因果弱）` 且未修复
- 受影响章节存在 `HOOK_INSERTED_AT_END（章尾临时塞钩子）` 且未修复

## 权威声明

本补丁不新增独立审稿流程，只具体化原 `章尾功能`、`HOOK_REPEAT`、章尾模板检查和LOCAL_10_CHAPTER_AUDIT职责。

后续读取v2.2-LTS时，本补丁与段落碎片化补丁、章节体量合同补丁同时生效。
