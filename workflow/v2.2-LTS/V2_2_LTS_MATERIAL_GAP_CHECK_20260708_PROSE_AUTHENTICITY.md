# v2.2-LTS MATERIAL_GAP_CHECK：正文真实感与流程低级遗漏复盘

result: MATERIAL_GAPS_FOUND_AND_FIXED
review_date: 2026-07-08
trigger: REAL_FAILURE_CASE
primary_project: 离婚当天，我接手了他的烂尾楼

## 审查范围

本次重新梳理：
- WORKFLOW_BUNDLE_01：工程路由、权威源、章节功能与合同；
- WORKFLOW_BUNDLE_02：错误码、新书启动；
- WORKFLOW_BUNDLE_04：迁移、调度、市场KB、样本协议；
- WORKFLOW_BUNDLE_05：去AI、旧文迁移、LTS自审、职责矩阵、完整流程；
- mandatory overlays 001—005；
- 《离婚当天，我接手了他的烂尾楼》CH001—CH010真实QA链。

## 总结

本次发现8个流程级缺口。

其中7个流程缺口已通过：
- V2_2_PROSE_AUTHENTICITY_REAL_FAILURE_005；
- V2_2_BASE_SYNC_REAL_FAILURE_006；

完成规则修复。

CH002—CH010正文仍需按新P0门禁定向回修，不能沿用旧READY结论。

---

## GAP-01：对白统计豁免漏洞

### 现象

规则文字已经要求检查“短问短答逐行拆分”，但实际段落统计逻辑曾使用类似：

`if not is_dialogue(para)`

只统计非对白段。

### 后果

- 普通叙述碎片化能被抓；
- 大量一句对白一段不计入主要风险；
- CH002—CH010视觉上明显碎片化仍能PASS。

### 修复

- ALL_PARAGRAPH_VISUAL_SCAN（全段落视觉扫描）必须包含所有段落类型；
- 对白段不再有统计豁免；
- 新增max_dialogue_only_run、short_qa_chain_max_turns、dialogue_only_short_paragraph_count等指标。

status: FIXED_PROCESS

---

## GAP-02：CRITIC与Strong QA自然度职责存在缝隙

### 现象

原职责矩阵把单章自然度交给CRITIC；Strong QA只拦不可上传级硬问题。

原段落补丁又强调Strong QA不重复完整自然度审计。

### 后果

CRITIC口径出现漏洞后，下游没有独立检查“读者一眼是否觉得假”。

### 修复

CHAPTER_STRONG_QA第一优先级增加：

`P0_PROSE_AUTHENTICITY_GATE（P0正文真实感门禁）`

Strong QA独立复核：
- DIALOGUE_FRAGMENTATION（对白碎片化）
- DIALOGUE_TRANSCRIPT_MODE（对白记录稿模式）
- SHORT_QA_CHAIN（短问短答链）
- VISUAL_PAGE_FRAGMENTATION（页面视觉碎片化）
- NARRATIVE_CARRIER_DEFICIT（非对白叙事载体不足）

status: FIXED

---

## GAP-03：去AI规则可能被过度执行成“少写叙事细节”

### 现象

原FILE46：

`禁止用更多微表情、比喻和空泛心理描写“去AI味”。`

本意是防模板堆叠，但执行时可能被过度解释为：
- 少写环境；
- 少写背景；
- 少写心理；
- 少写表情；
- 少写叙事过渡。

### 后果

正文容易退化为：

事实 → 对白 → 对白 → 对白 → 新事实。

### 修复

新解释：

**少写模板细节，不是少写细节。**

鼓励有功能的：
- 环境锚点；
- 背景语境；
- 第三人称叙事承载；
- 人物心理/认知；
- 真实表情与人物专属行为细节。

禁止无功能模板堆叠。

status: FIXED

---

## GAP-04：基础章节合同模板落后于mandatory overlays

### 现象

体量补丁002、钩子补丁003已经要求章节合同新增字段，但基础WORKFLOW_BUNDLE_01合同模板没有统一收口。

P0正文真实感也需要新增叙事承载字段。

### 后果

只读取基础模板的执行器可能漏：
- length contract；
- hook structure；
- prose authenticity plan。

### 修复

V2_2_BASE_SYNC_REAL_FAILURE_006提供唯一合并合同模板，统一包含：
- P0正文真实感计划；
- 章节体量合同字段；
- 钩子结构字段。

status: FIXED

---

## GAP-05：中央错误码表落后于mandatory overlays

### 现象

补丁001—004已经新增多组错误码，但WORKFLOW_BUNDLE_02中央错误码表没有同步注册。

### 后果

错误码注册与实际门禁不一致，执行器可能无法统一路由。

### 修复

V2_2_BASE_SYNC_REAL_FAILURE_006建立中央增量注册表，统一收口：
- P0正文真实感；
- 段落碎片化；
- 字数合同；
- 钩子；
- 显性一致性；
- QA证据。

并补10章趋势错误码。

status: FIXED

---

## GAP-06：QA可以缺少证据直接写PASS

### 现象

历史审计曾出现：

`paragraph_breathing_status: PASS`

但未统计：
- 对白独立短段；
- 全部短段链；
- 页面视觉密集区域。

### 后果

错误口径生成的PASS没有可复算证据，却仍可被上传门禁读取。

### 修复

新增：

`QA_EVIDENCE_MISSING（QA证据缺失）`

所有可计算/可扫描门禁PASS必须记录：
- input_scope；
- check_method；
- core_metrics；
- hit_locations；
- post_fix_recalculation。

无证据PASS无效。

status: FIXED

---

## GAP-07：MATERIAL_GAP_CHECK自身存在低级计数错误

### 现象

FILE48标题写：

`六维自审`

正文实际列出：
1. EFFICIENCY
2. QUALITY
3. CREATIVITY
4. DE_AI
5. LONG_RUN
6. LEGACY
7. MARKET_REUSE

实际为7维。

后文又写“若六维检查没有实证缺口”。

### 修复

统一权威解释为：
- 七维自审；
- 若七维检查没有实证缺口。

并新增自审必答问题：

`新增mandatory overlay后，是否同步中央错误码注册、基础合同模板、职责矩阵和上传门禁？`

status: FIXED

---

## GAP-08：仅调整空行可能被误判为解决AI对白问题

### 现象

段落reflow可以保证正文非空白字符不变，只调整空行。

这适合真正的“分段问题”。

但CH002—CH010当前问题不仅是空行，而是：
- 对白承载事实过多；
- 短问短答链过密；
- 第三人称叙事承载不足；
- 人物心理、空间、环境、背景和真实行为细节不足。

### 后果

只合并空行后，页面可能更密，但正文仍像聊天记录。

### 修复

旧文定向回修规则明确：

命中DIALOGUE_TRANSCRIPT_MODE（对白记录稿模式）或NARRATIVE_CARRIER_DEFICIT（非对白叙事载体不足）时，必须允许正文级定向返修。

可以：
- 把部分台词信息转为第三人称叙述；
- 增加本来就存在的场景状态；
- 增加人物专属判断、心理、表情和行为细节；
- 重组同一轮对白；
- 保留事实、数字、人物认知、伏笔和后续承接。

禁止仅靠空行重排宣称解决。

status: FIXED_PROCESS
text_status: CH002_CH010_PENDING_REMEDIATION

---

## P0正文真实感门禁最终优先级

CHAPTER_STRONG_QA内部顺序：

0. P0_PROSE_AUTHENTICITY_GATE（P0正文真实感门禁）
1. NUMERIC_CONTINUITY_CHECK（数字连续性检查）
2. SURFACE_LITERAL_CHECK（显性文字核对）
3. EVIDENCE_SEQUENCE_CHECK（证据顺序检查）
4. LABEL_AND_GRAMMAR_CHECK（标签与显性句法检查）
5. CHAPTER_LENGTH_GATE（章节体量门禁）
6. 人物/认知/时间/位置/物品/社会/物理约束
7. 章节功能/因果/题材兑现
8. 钩子因果与类型
9. 其他门禁

P0 FAIL立即返回CRITIC_REVISION_REQUIRED。

不能用：
- 字数达标；
- 剧情好；
- 数字正确；
- 钩子PASS；

覆盖正文真实感FAIL。

---

## 最终流程判断

本次仔细梳理后，**没有发现需要新增独立工作流节点的其他实证缺口**。

现有：
- 恢复与事务提交；
- L0—L4权威源；
- 5章/10章/ARC/卷/100章周期；
- 市场样本复用；
- 新意审查；
- 旧文定向修复；

结构仍可保留。

本次核心问题是：
1. 规则和实际检查口径不一致；
2. CRITIC与Strong QA职责间存在漏检缝隙；
3. mandatory overlays没有同步收口基础模板与中央注册；
4. QA PASS缺少证据门禁；
5. FILE48自身出现六维/七项低级计数错误。

因此采用mandatory overlay收口，不新增平行审稿流程，不升级大版本。

next_action: REPAIR_CH002_CH010_UNDER_P0_PROSE_AUTHENTICITY_GATE
