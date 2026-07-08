# v2.2-LTS 强制补丁：基础合同、中央错误码、职责矩阵与LTS自审同步收口

patch_id: V2_2_BASE_SYNC_REAL_FAILURE_006
status: MANDATORY_OVERLAY
version_upgrade_reason: REAL_FAILURE_CASE
new_workflow_node: NO

## 真实失败

v2.2-LTS在真实项目修复中连续增加mandatory overlays：
- 段落碎片化001；
- 章节体量002；
- 钩子类型003；
- 显性表层一致性004；
- P0正文真实感005。

但基础 `CHAPTER_FUNCTION_AND_CONTRACT` 模板、中央错误码表和职责矩阵没有同步收口。

这会导致某些执行器如果只读取基础模板或中央错误码表，漏掉mandatory overlay字段和门禁。

failure_class: BASE_OVERLAY_SYNC_GAP

## 一、章节合同唯一合并模板

从本补丁生效起，原 `WORKFLOW_BUNDLE_01.md` 中章节合同模板的字段集合必须解释为以下合并版本。

```yaml
章节: CH___
chapter_function:
章节目标:
结构功能:
必须继承事实: []
必须遵守限制: []
禁止触碰信息: []
主要场景: []
核心张力/阻力:
主角主动动作:
必要状态增量:
题材兑现:

# P0正文真实感计划
prose_authenticity_priority: P0
scene_anchor:
environment_or_background_function:
third_person_narrative_carrier:
interiority_target:
expression_behavior_detail_target:
dialogue_scene_function:
dialogue_density_risk: LOW | MEDIUM | HIGH
transcript_mode_risk: LOW | MEDIUM | HIGH

# 章节体量合同
length_contract_ref:
target_body_chars_min:
target_body_chars_max:
hard_min_body_chars:
short_chapter_exception: NONE | REQUESTED
short_exception_reason:

必须推进伏笔: []
章尾功能:

# 钩子结构
hook_type:
hook_type_zh:
hook_source:
hook_source_zh:
hook_target:
hook_target_zh:
hook_causal_link:
hook_causal_link_zh:

标题方向:
```

### 合同规则

1. 合同仍只规划功能和叙事承载，不预写全文。
2. `P0正文真实感计划` 不是要求环境/心理/表情机械配额，而是防止正文默认退化成纯对白搬运。
3. 对话密集章必须说明 `dialogue_scene_function` 和 `transcript_mode_risk`。
4. length字段读取项目 `CHAPTER_LENGTH_CONTRACT`。
5. hook英文代码对用户展示时必须同时显示中文含义。

若基础Bundle模板缺少上述overlay字段，以本合并模板为准。

## 二、中央章节级错误码增量注册表

原 `WORKFLOW_BUNDLE_02.md` 章节级错误码必须同时注册以下代码：

### P0正文真实感

- PROSE_AUTHENTICITY_GATE_FAIL（P0正文真实感门禁失败）
- DIALOGUE_FRAGMENTATION（对白碎片化）
- DIALOGUE_TRANSCRIPT_MODE（对白记录稿模式）
- SHORT_QA_CHAIN（短问短答链）
- VISUAL_PAGE_FRAGMENTATION（页面视觉碎片化）
- NARRATIVE_CARRIER_DEFICIT（非对白叙事载体不足）
- PARAGRAPH_FRAGMENTATION_RISK（段落碎片化风险）

### 章节体量

- CHAPTER_LENGTH_BELOW_HARD_MIN（章节低于字数硬下限）
- CHAPTER_LENGTH_CONTRACT_MISS（缺少章节体量合同引用）
- INVALID_SHORT_CHAPTER_EXCEPTION（无效短章例外）
- CHAPTER_LENGTH_OVERLOAD_REVIEW（章节体量过载复核）

### 钩子

- HOOK_CAUSAL_WEAKNESS（钩子因果弱）
- HOOK_INSERTED_AT_END（章尾临时塞钩子）
- HOOK_TYPE_FUNCTION_MISMATCH（钩子类型与章节功能错位）

### 显性表层一致性

- EXPLICIT_STRING_COUNT_MISMATCH（显性字符串计数错误）
- ENUMERATION_COUNT_MISMATCH（枚举数量不一致）
- COMPARISON_BASE_AMBIGUITY（比较基准歧义）
- EVIDENCE_SEQUENCE_MISMATCH（证据顺序/编号不一致）
- EXPLICIT_ARITHMETIC_MISMATCH（显性算术不一致）
- LABEL_PUNCTUATION_ERROR（标签引出标点错误）
- SURFACE_GRAMMAR_BREAK（显性句法断裂）

### QA证据

- QA_EVIDENCE_MISSING（QA证据缺失）

## 三、中央10章趋势错误码增量注册表

原中央10章趋势错误码必须同时注册：

- SYSTEMIC_PARAGRAPH_FRAGMENTATION（系统性段落碎片化）
- HOOK_TYPE_BIAS（钩子类型偏科）
- INVESTIGATION_HOOK_CLUSTER（调查型钩子集群）
- DIALOGUE_FRAGMENTATION_LOCAL（局部对白碎片化趋势）
- DIALOGUE_TRANSCRIPT_MODE_LOCAL（局部对白记录稿趋势）
- VISUAL_PAGE_FRAGMENTATION_LOCAL（局部页面视觉碎片化趋势）
- NARRATIVE_CARRIER_DEFICIT_LOCAL（局部非对白叙事载体不足趋势）

## 四、职责矩阵强制覆盖

原职责矩阵：

`单章自然度 | CRITIC | QA只拦不可上传级问题`

从本补丁起解释为：

`单章自然度 | CRITIC主责诊断与返修 | CHAPTER_STRONG_QA第一步独立执行P0_PROSE_AUTHENTICITY_GATE（P0正文真实感门禁），对白记录稿、对白碎片化、短问短答链、页面视觉碎片化、非对白叙事载体不足属于不可上传级问题`

Strong QA不需要重复CRITIC全部文学判断，但必须独立回答：

**这章作为成品交给普通读者，是否存在一眼可见的AI流水账式对白或页面假感？**

若YES，直接FAIL。

## 五、FILE46修复原则解释覆盖

原：

`禁止用更多微表情、比喻和空泛心理描写“去AI味”。`

正确解释：

`禁止用无功能、模板化的微表情、比喻和空泛心理描写“去AI味”；但不得因此压缩必要的环境、背景、第三人称叙事、人物心理、真实表情和人物专属行为细节。`

核心：

**少写模板细节，不是少写细节。**

**避免流水账对白，不是把对白机械拼长；要恢复场景、人物和叙事承载。**

## 六、MATERIAL_GAP_CHECK低级文字错误修正

原FILE48标题写“六维自审”，正文实际列出：
1. EFFICIENCY
2. QUALITY
3. CREATIVITY
4. DE_AI
5. LONG_RUN
6. LEGACY
7. MARKET_REUSE

实际为7维。

从本补丁起：
- `六维自审` 解释为 `七维自审`；
- `若六维检查没有实证缺口` 解释为 `若七维检查没有实证缺口`。

同时MATERIAL_GAP_CHECK新增必答问题：

`新增mandatory overlay后，是否同步了中央错误码注册、基础合同模板、职责矩阵和上传门禁？`

任一不同步，不得输出 `NO_MATERIAL_OPTIMIZATION_FOUND（没有实质优化空间）`。

## 七、QA证据硬规则

凡是可计算或可扫描门禁，PASS必须带可复算证据。

至少记录：
- input_scope（输入范围）
- check_method（检查口径）
- core_metrics（核心指标）
- hit_locations（风险命中位置或NONE）
- post_fix_recalculation（修复后复算）

适用：
- 字数；
- 段落碎片化；
- 对白碎片化；
- 短问短答链；
- 页面视觉碎片化；
- 对白/非对白叙事载体比例；
- 钩子趋势；
- 显性字符串计数；
- 算术；
- 证据顺序；
- 标题模式等可测趋势。

只写 `PASS` 而没有证据：

`QA_EVIDENCE_MISSING（QA证据缺失）`

该PASS无效，上传门禁不得读取。

## 八、Strong QA强制顺序

内部顺序唯一解释为：

0. P0_PROSE_AUTHENTICITY_GATE（P0正文真实感门禁）
1. NUMERIC_CONTINUITY_CHECK（数字连续性检查）
2. SURFACE_LITERAL_CHECK（显性文字核对）
3. EVIDENCE_SEQUENCE_CHECK（证据顺序检查）
4. LABEL_AND_GRAMMAR_CHECK（标签与显性句法检查）
5. CHAPTER_LENGTH_GATE（章节体量门禁）
6. 人物/认知/时间/位置/物品/社会/物理约束
7. 章节功能/因果/题材兑现
8. 钩子因果与类型
9. 项目其他门禁

P0失败立即返回CRITIC_REVISION_REQUIRED，不得继续累积其他PASS来综合放行。

## 九、权威声明

本补丁是v2.2-LTS对基础Bundle与mandatory overlays字段/错误码/职责不同步的统一收口。

它不新增平行流程，不改变单章节点顺序。

当：
- WORKFLOW_BUNDLE_01基础合同模板；
- WORKFLOW_BUNDLE_02中央错误码；
- WORKFLOW_BUNDLE_05 FILE46/48/49；

与mandatory overlays存在字段或职责粒度差异时，以本文件和对应真实失败补丁的具体规则为准。