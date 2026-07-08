# v2.2-LTS 强制补丁：P0正文真实感、对白流水账与页面视觉碎片化硬门禁

patch_id: V2_2_PROSE_AUTHENTICITY_REAL_FAILURE_005
status: MANDATORY_OVERLAY
version_upgrade_reason: REAL_FAILURE_CASE
new_workflow_node: NO
priority: P0_HIGHEST_QA_PRIORITY

## 一、真实失败案例

项目：《离婚当天，我接手了他的烂尾楼》
范围：CH002—CH010

失败现象：
- 章节长度、钩子、显性一致性和原段落碎片化审计均曾判PASS；
- 实际移动端阅读仍大量出现“一句对白一段”“一问一答逐行排列”“连续十几段短对白”；
- 页面呈明显锯齿状空白和聊天记录/会议纪要式视觉效果；
- 非对白叙事载体不足，环境、空间背景、第三人称叙事、人物心理、表情和具有功能的动作细节被过度压缩；
- 用户肉眼可直接识别出明显AI批量网文习惯。

failure_class: PROSE_AUTHENTICITY_GATE_MISSING
secondary_failure_class:
- DIALOGUE_FRAGMENTATION
- DIALOGUE_TRANSCRIPT_MODE
- SHORT_QA_CHAIN
- VISUAL_PAGE_FRAGMENTATION
- NARRATIVE_CARRIER_DEFICIT

## 二、根因

### ROOT_CAUSE_1：对白被统计逻辑排除

原段落碎片化补丁虽然文字上已经要求检查“短问短答逐行拆分”，但实际执行器曾使用类似：

`if not is_dialogue(para)`

只统计非对白自然段。

结果：
- 普通叙述碎片化会被抓；
- 一句对白一段几乎不计入风险；
- 全章即使80%页面都是短对白段，也可能被判段落呼吸PASS。

从本补丁生效起：

**任何段落类型都不得因为是对白而被排除在视觉碎片化、短段链和页面节奏检查之外。**

对白可以享有“语义上允许短段”的合理性，但不能享有“统计豁免权”。

### ROOT_CAUSE_2：自然度职责存在缝隙

原职责矩阵：
- 单章自然度由CRITIC主责；
- CHAPTER_STRONG_QA只拦不可上传级硬问题。

原段落补丁又强调Strong QA不重复完整自然度检查。

当CRITIC的统计口径本身存在漏洞时，下游没有第二道门重新看“读者一眼是否觉得假”。

从本补丁生效起：

`P0_PROSE_AUTHENTICITY_GATE（P0正文真实感门禁）`

成为CHAPTER_STRONG_QA执行优先级最高的第一道正文门禁。

CRITIC仍主责自然度诊断和返修；Strong QA必须对以下五类不可上传级AI痕迹做独立复核：
- DIALOGUE_FRAGMENTATION（对白碎片化）
- DIALOGUE_TRANSCRIPT_MODE（对白记录稿模式）
- SHORT_QA_CHAIN（短问短答链）
- VISUAL_PAGE_FRAGMENTATION（页面视觉碎片化）
- NARRATIVE_CARRIER_DEFICIT（非对白叙事载体不足）

命中未修复，直接FAIL，不得读取后续字数、钩子等PASS后综合放行。

## 三、最高优先级写作原则

本流程后续正文优先避免“流水账式对白”。

对白不是信息搬运工具。连续人物说话必须同时存在真实场景中的叙事承载。

优先使用但不机械配额以下载体：

### ENVIRONMENT_ANCHOR（环境锚点）

空间、天气、光线、声音、气味、物体状态、人员位置等环境信息。

要求：环境必须承担至少一项功能：
- 限制人物行动；
- 提供气氛；
- 显示项目/生活真实状态；
- 形成对话潜台词；
- 提供时间或空间定位。

禁止只为“文艺”堆景物。

### BACKGROUND_CONTEXT（背景语境）

职业背景、关系历史、社会规则、现场惯例、项目上下文。

要求：用于解释人物为什么此刻这样理解或选择，不写百科说明书。

### THIRD_PERSON_NARRATIVE（第三人称叙事承载）

在对白之间使用叙述者视角组织：
- 人物位置变化；
- 场面重心；
- 谁在观察谁；
- 谁没有接话；
- 场景发生了什么实际变化。

禁止把正文写成纯台词记录。

### INTERIORITY（人物心理/认知活动）

允许且鼓励有功能的心理活动、记忆触发、判断过程、认知偏移。

要求：心理活动必须体现人物独有认知、关系状态或决策逻辑。

禁止空泛：
- 她有些复杂；
- 心里说不出的感觉；
- 他莫名一怔；
- 一股异样划过心头。

### EXPRESSION_AND_BEHAVIOR_DETAIL（表情与行为细节）

允许且鼓励真实、有区分度的表情、姿态、手部动作、身体反应和工作动作。

禁止同义微表情批量轮换：
- 眸光一闪；
- 指尖微顿；
- 呼吸一滞；
- 喉结滚动；
- 薄唇抿紧。

正确原则：不是“少写细节”，而是“少写模板细节，多写场景和人物专属细节”。

## 四、章节合同强制增加正文质感计划

CHAPTER_FUNCTION_AND_CONTRACT新增：

- prose_authenticity_priority: P0
- scene_anchor
- environment_or_background_function
- third_person_narrative_carrier
- interiority_target
- expression_behavior_detail_target
- dialogue_scene_function
- dialogue_density_risk: LOW | MEDIUM | HIGH
- transcript_mode_risk: LOW | MEDIUM | HIGH

解释：
- 这些字段只规划“本章靠什么承载叙事”，不预写全文；
- 不要求每章平均出现环境、心理、表情各几次；
- 不允许机械轮换；
- 对话密集章必须提前写明为什么需要密集对白，以及用什么非对白载体避免记录稿感。

## 五、P0_PROSE_AUTHENTICITY_GATE（P0正文真实感门禁）

CHAPTER_STRONG_QA进入任何其他门禁前，先执行本项。

### 5.1 ALL_PARAGRAPH_VISUAL_SCAN（全段落视觉扫描）

统计和审阅对象必须包括：
- 叙述段；
- 对白段；
- 对白+动作段；
- 列举段；
- 短强调段。

禁止通过`is_dialogue`等逻辑整体排除对白段。

必须记录：
- total_paragraphs
- single_sentence_paragraph_count
- short_paragraph_count
- dialogue_only_paragraph_count
- dialogue_only_short_paragraph_count
- max_all_short_paragraph_run
- max_dialogue_only_run
- short_qa_chain_max_turns
- dialogue_character_ratio
- non_dialogue_narrative_character_ratio
- visual_fragmentation_status

### 5.2 DIALOGUE_FRAGMENTATION（对白碎片化）

以下必须审查：
- 大量一句对白单独成段；
- 同一话题下每一句换一段；
- 动作标签与直接对白被拆成两个段；
- 同一人物连续表达被人为切成多段。

默认风险：
- 连续6个对白独立短段：必须复核；
- 连续8个对白独立短段：默认FAIL，除非明确属于高速争吵、审讯、抢险口令、喜剧节拍等特殊功能；
- 连续10个对白独立短段：强FAIL，特殊场景也必须给出逐段节奏理由。

正确修法：
- 同一人物的动作、观察与台词合入一个自然段；
- 同一轮普通问答可将2—4个关联回合组织为带叙事承载的语义段组；
- 人物切换、态度变化、权力变化、关键反击时再断段。

禁止机械把两句不同人物台词直接拼成一段而不提供说话人和场景承载。

### 5.3 DIALOGUE_TRANSCRIPT_MODE（对白记录稿模式）

满足以下多项时默认FAIL：
- 场景主要靠台词传递事实；
- 人物像会议纪要一样逐项问答；
- 删除引号后正文近似采访记录/客服聊天记录；
- 对话之间缺少人物观察、空间变化、心理判断、背景语境或实际动作；
- 人物说话人人都是完整逻辑句；
- 不同人物只承担“提出问题/回答问题/追问下一个问题”的工具角色。

关键判定句：

**读者是在“看人物身处一个场景里说话”，还是在“看作者借人物嘴搬运信息”？**

后者直接FAIL。

### 5.4 SHORT_QA_CHAIN（短问短答链）

定义：
连续多轮出现：
`短问 → 短答 → 短问 → 短答`
且缺少场景状态、人物意图、认知变化或动作结果。

- 连续4轮：必须复核；
- 连续6轮：默认FAIL；
- 若属于审讯/抢险/高速交易等场景，仍必须存在权力变化、信息代价或场景推进，不能只是问卷式信息获取。

### 5.5 VISUAL_PAGE_FRAGMENTATION（页面视觉碎片化）

不只看句法，也要模拟读者手机屏幕。

每章至少检查：
- 开头连续屏幕感；
- 中段最密集区域；
- 章尾最后一段链。

若视觉上长期呈现：
- 一行；
- 空行；
- 一行；
- 空行；
- 短对白；
- 短对白；

即使每一段单独都“合理”，整章仍判风险。

禁止用平均段长掩盖页面锯齿化。

### 5.6 NARRATIVE_CARRIER_DEFICIT（非对白叙事载体不足）

对白密集本身不自动FAIL。

但如果一个普通场景持续较长篇幅，主要事实、人物态度和场景变化几乎都靠对白直接说出来，而以下承载长期缺失：
- 环境/空间；
- 背景语境；
- 第三人称叙事组织；
- 人物心理/认知；
- 有功能的表情或行为细节；

则判 `NARRATIVE_CARRIER_DEFICIT（非对白叙事载体不足）`。

修复时优先补“本来就应该在场景里存在的信息”，而不是凭空加描写。

## 六、最高优先级QA顺序

CHAPTER_STRONG_QA顺序强制改为：

0. `P0_PROSE_AUTHENTICITY_GATE（P0正文真实感门禁）`
1. `NUMERIC_CONTINUITY_CHECK（数字连续性检查）`
2. `SURFACE_LITERAL_CHECK（显性文字核对）`
3. `EVIDENCE_SEQUENCE_CHECK（证据顺序检查）`
4. `LABEL_AND_GRAMMAR_CHECK（标签与显性句法检查）`
5. 字数合同门禁
6. 人物/认知/时间/位置/物品/社会/物理约束
7. 章节功能/因果/题材兑现
8. 钩子因果与类型
9. 其他项目级门禁

P0失败时：
- 立即停止QA；
- 返回CRITIC_REVISION_REQUIRED；
- 修复后重新从P0开始；
- 不允许先用“剧情好、数字对、字数达标”覆盖正文真实感FAIL。

## 七、LOCAL_10_CHAPTER_AUDIT新增趋势字段

必须增加：
- dialogue_fragmentation_status: PASS | MINOR_RISK | FAIL
- dialogue_transcript_mode_status: PASS | MINOR_RISK | FAIL
- short_qa_chain_status: PASS | MINOR_RISK | FAIL
- visual_page_fragmentation_status: PASS | MINOR_RISK | FAIL
- narrative_carrier_balance_status: PASS | MINOR_RISK | FAIL
- dialogue_only_paragraph_trend: LOW | MODERATE | HIGH
- dialogue_only_run_max_by_chapter
- dialogue_character_ratio_by_chapter
- non_dialogue_narrative_ratio_by_chapter
- prose_authenticity_status: PASS | FAIL

任一以下字段FAIL：
- dialogue_fragmentation_status
- dialogue_transcript_mode_status
- visual_page_fragmentation_status
- narrative_carrier_balance_status

则：
`upload_status: NOT_READY`

## 八、QA证据门禁

真实失败还暴露另一个漏洞：QA报告可以写PASS，但缺少足够可复算证据。

新增：

`QA_EVIDENCE_MISSING（QA证据缺失）`

凡是可计算/可扫描门禁，PASS必须至少保留：
- 输入范围；
- 检查口径；
- 核心指标；
- 风险命中位置或NONE；
- 修复后复算结果。

适用：
- 字数；
- 段落/对白碎片化；
- 钩子趋势；
- 显性字符串计数；
- 算术；
- 证据顺序；
- 标题模式等可测趋势。

禁止只写：
`paragraph_breathing_status: PASS`

却没有统计对白段、全部短段链和视觉密集区。

无证据PASS视为无效PASS，上传门禁不得读取。

## 九、旧文修复规则

LEGACY_TEXT_V2_2_AUDIT发现本模式时：
- 不仅允许调整空行；
- 若正文已经进入对白记录稿模式，必须允许修改句子组织和叙事承载；
- 保留锁定事实、数字、人物认知、伏笔和后续承接；
- 可把部分对白信息转为第三人称叙述、人物判断、现场观察或背景语境；
- 可给对白补必要的动作、心理、表情、空间与场景变化；
- 禁止只用“自动合并空行”宣称问题解决。

## 十、与原去AI规则的关系

原规则“禁止用更多微表情、比喻和空泛心理描写去AI味”继续有效，但解释修正为：

**禁止无功能、模板化、批量堆叠。**

不得错误执行为：
- 少写环境；
- 少写背景；
- 少写第三人称叙事；
- 少写人物心理；
- 少写表情和行为细节。

本流程鼓励功能性叙事细节，禁止模板细节。

## 十一、英文代码展示

用户可见输出继续执行英文代码+中文含义，例如：

`DIALOGUE_TRANSCRIPT_MODE（对白记录稿模式）`

不得只输出英文代码。

## 权威声明

本补丁不新增工作流节点，而是提高CHAPTER_STRONG_QA内部检查优先级，并修复原段落碎片化补丁的对白统计豁免漏洞。

本补丁与：
- V2_2_PARAGRAPH_FRAGMENTATION_REAL_FAILURE_001
- V2_2_CHAPTER_LENGTH_REAL_FAILURE_002
- V2_2_HOOK_TYPE_BIAS_REAL_FAILURE_003
- V2_2_EXPLICIT_SURFACE_CONSISTENCY_REAL_FAILURE_004

同时生效。

若原职责矩阵、FILE46或段落碎片化补丁存在“Strong QA不复核自然度”或“仅统计非对白段”的旧解释，以本补丁为准。