<!-- FILE: 36_v2.0-v2.1升级v2.2迁移说明.md -->

# FILE: 36_v2.0-v2.1升级v2.2迁移说明.md

# v2.0 / v2.1 升级 v2.2 迁移说明

协议名：`V2_TO_V2_2_MIGRATION`

## 原则

1. 不重新创建小说。
2. 不默认重写formal正文。
3. 不修改已确认书名、作者、标签、主角名、简介、封面，除非用户明确要求。
4. 迁移目标是收敛状态、建立事务和新审计路由，不是重新润色旧文。

## v2.1迁移

1. 00收敛到v2.2路由字段。
2. 01世界观圣经拆为：事实迁入L0/03/尺度等唯一权威源；01改成索引。
3. 04删除派生字段，只保留最后推进章节。
4. 07合同转换为chapter_function模板；不回改旧章合同内容。
5. 08账本把current_end与history_events拆开。
6. 创建提交事务目录；已formal章节视为历史COMMITTED，不逐章补事务文件；从迁移点之后启用。
7. 快照改LIGHT/STATE/FULL。
8. 建立市场知识库引用；旧书无拆书资产时可在规划新ARC前补coverage check。
9. 生成 MIGRATION_CHECKPOINT。

## v2.0迁移

先执行原有状态恢复：

- 章节事实快照 + state_patch 合并成CHAPTER_LEDGER；
- 人物基线、L4实时状态、成长锁分家；
- L0—L4建立；
- 再执行v2.1→v2.2步骤。

## 存量正文审计

调用《47_旧文按v2.2迁移与定向优化协议.md》。

不得让旧章重新逐章走candidate/critic全流程。

<!-- FILE: 37_统一调度与触发矩阵.md -->

# FILE: 37_统一调度与触发矩阵.md

# 统一调度与触发矩阵

协议名：`TRIGGER_DISPATCH`

周期动作唯一调度入口。

## 单章固定顺序

MILLION_WORD_RESUME
→ CHAPTER_FUNCTION_AND_CONTRACT
→ draft_candidate
→ CRITIC_ROUTE
→ conditional revision/verify
→ checkpoint_commit
→ CHAPTER_STRONG_QA
→ CHAPTER_LEDGER
→ CHAPTER_COMMIT_TRANSACTION
→ COMMITTED
→ TRIGGER_DISPATCH

## 触发矩阵

| 条件 | 动作 | 粒度 |
|---|---|---|
| 每5个新formal章节 | LIGHT_CHECKPOINT | 恢复锚点 |
| 每10章 | LOCAL_10_CHAPTER_AUDIT + L4_ROLL + STATE_SNAPSHOT | 局部趋势 |
| 新核心ARC规划完成 | 检查PROJECT_MARKET_SLICE新鲜度 → PLOT_NOVELTY_REVIEW | 结构/市场新意 |
| ARC结束 | ARC_END_AUDIT | 闭环/成长/尺度/自重复 |
| 卷末 | VOLUME_CONVERGENCE + FULL_RECOVERY_PACKAGE | 卷级收敛 |
| 每100章 | GLOBAL_100_CHAPTER_AUDIT + FULL_RECOVERY_PACKAGE | 全书趋势 |
| 用户换会话/明确导出 | FULL_RECOVERY_PACKAGE | 恢复 |
| 重大RETCON关闭 | FULL_RECOVERY_PACKAGE | 新权威基线 |

## 同节点顺序

1. 单章事务已COMMITTED。
2. 10章审计。
3. ARC结束审计。
4. 卷末收敛。
5. 百章全书审计。
6. SNAPSHOT_DISPATCH。

上层引用下层结果，不重跑下层完整检查。

## 快照合并

FULL > STATE > LIGHT，同一节点只生成最高必要资产。

## 失败处理

只修该粒度指出的问题。
ARC FAIL不得无差别重跑所有章节Critic；只定位受影响章。
NOVELTY FAIL在ARC开写前重构ARC，不先写正文再大面积推倒。

<!-- FILE: 38_共享市场知识库总协议.md -->

# FILE: 38_共享市场知识库总协议.md

# 共享市场拆书知识库总协议

协议名：`MARKET_KB`

目标：把每次拆书变成跨小说长期复用资产，避免每开一本小说重新拆6本。

## 一、资产独立

市场知识库独立于单本小说工程。

小说工程只保存：
- market_kb_version；
- market_kb_snapshot_id；
- market_sample_set_id；
- market_trope_base_id；
- `市场引用/PROJECT_MARKET_SLICE.json`。

## 二、知识分层

### STRUCTURAL_KB

套路骨架、赢法、开篇、钩子、角色引擎、书籍专属机制、生命周期模型。变化慢，可长期复用。

### MARKET_TREND_KB

按平台/频道/period保存热度、饱和度、近期高频模式和稀缺机制。必须有 `observed_at` 和样本证据。

## 三、PROJECT_MARKET_SLICE

新书立项完成后，从共享知识库抽取与本项目直接相关的最小市场证据切片，写入小说工程：

```json
{
  "kb_snapshot_id": "",
  "sample_set_id": "",
  "trend_ids": [],
  "relevant_trope_ids": [],
  "relevant_win_method_ids": [],
  "saturated_patterns": [],
  "rare_mechanisms": [],
  "observed_at": "",
  "freshness_window_days": 90
}
```

它是审查证据快照，不是市场知识权威库。

新会话没有上传共享KB时：
- 继续当前已批准ARC：不受影响；
- 规划新ARC：可用PROJECT_MARKET_SLICE做结构+基线市场审查；
- 若slice已超新鲜度窗口或用户要求“按最新市场”，必须读取最新共享KB/公开市场信息后刷新slice。

## 四、原文策略

知识库默认不重复打包整本原文。

保存：内容指纹、原文引用、章节hash索引、结构化拆解和证据章节。

原文是证据源；需要追溯时回读用户提供文件。

## 五、批量更新事务

协议名：`KB_BATCH_MERGE`

一次上传多本时：

`DEDUP_ALL`
→ 每本独立TEARDOWN到STAGING
→ 全部样本档案校验
→ `KB_UPDATE_TRANSACTION`

事务状态：

`PREPARED`
→ `REGISTRY_UPDATED`
→ `COVERAGE_UPDATED`
→ `STRUCTURAL_LIBRARIES_UPDATED`
→ `TREND_UPDATED`
→ `MANIFEST_UPDATED`
→ `COMMITTED`

同一批6本只在最后聚合更新覆盖矩阵、套路库和趋势库一次，不拆1本就全库重算一次。

中断恢复从最新事务状态继续；已合并sample_id不得重复计数。

<!-- FILE: 39_SAMPLE_COVERAGE_CHECK样本覆盖检查.md -->

# FILE: 39_SAMPLE_COVERAGE_CHECK样本覆盖检查.md

# SAMPLE_COVERAGE_CHECK 样本覆盖检查

协议名：`SAMPLE_COVERAGE_CHECK`

无明确方向时的子动作：`MARKET_OPPORTUNITY_SCAN`

新书立项第一项市场动作。

## A. 有明确方向

输入：平台、频道、目标题材、核心元素、目标读者、近期窗口（默认90天）。

查询 SAMPLE_REGISTRY、GENRE_COVERAGE_MATRIX、MARKET_TREND_INDEX 和题材专题。

输出：
- STRUCTURE_COVERAGE：LOW/MEDIUM/HIGH
- GENRE_COVERAGE：LOW/MEDIUM/HIGH
- NICHE_COVERAGE：LOW/MEDIUM/HIGH
- FRESHNESS：LOW/MEDIUM/HIGH
- REUSE_SAMPLE_SET：[]
- NEED_NEW_SAMPLE_COUNT：0—6
- 缺口说明

## B. 暂时不指定方向

协议动作：`MARKET_OPPORTUNITY_SCAN`

1. 读取目标平台/频道现有知识库覆盖和最新趋势。
2. 结合最新公开市场信息识别3—5个候选赛道/元素组合。
3. 对每个候选赛道分别执行覆盖检查。
4. 优先保留：有市场信号、知识库可支撑、但高饱和默认套路可规避的赛道。
5. 输出候选赛道、覆盖度、需要新增样本数。
6. 再决定本次要用户补哪些书，而不是先盲目要求6本。

## 新鲜度计算

FRESHNESS基于市场 `observed_at`、样本在相关市场窗口中的有效观察日期和trend period。

禁止使用：文件上传时间、文件修改时间、知识库拷贝时间来冒充市场新鲜度。

## 样本数量规则

- 覆盖高且近期样本足：0本新增。
- 结构/题材覆盖高但近期不足：补1—3本。
- 细分题材覆盖中：补2—4本。
- 全新题材/覆盖低：建议约6本。
- 除非专项深研，单次新书立项不默认超过6本。

数量以缺口为准，不是配额。

<!-- FILE: 40_样本选书与用户上传协议.md -->

# FILE: 40_样本选书与用户上传协议.md

# 样本选书与用户上传协议

协议名：`SAMPLE_SELECTION_REQUEST`

当 SAMPLE_COVERAGE_CHECK 或 MARKET_OPPORTUNITY_SCAN 判定需要新样本时执行。

## 选书原则

优先：
1. 目标平台和频道近期有效样本；
2. 与目标题材/核心机制强相关；
3. 样本之间结构有差异，避免6本全是同一套路；
4. 同时包含高热样本和可比较的差异样本；
5. 已拆样本不重复推荐，除非需要新版增量。

涉及“近期榜单/当前热门/最近趋势”时必须使用最新公开信息，不凭旧记忆确定书名。

## 给用户的输出

- 需要补充样本数；
- 具体书名；
- 每本入选理由；
- 已有知识库中将复用哪些样本；
- 用户上传格式建议：TXT/EPUB转TXT/分章文本等可读文件。

## 获取边界

工作流不假设自动下载付费小说。
用户合法获取并上传样本文本；若只有部分文本，标记 SAMPLE_PARTIAL，降低分析置信度。

<!-- FILE: 41_SAMPLE_DEDUP与增量拆书协议.md -->

# FILE: 41_SAMPLE_DEDUP与增量拆书协议.md

# SAMPLE_DEDUP 与增量拆书协议

协议名：`SAMPLE_DEDUP_CHECK`

## 内容指纹

保存：
- normalized_title；
- author（可得时）；
- chapter_count；
- total_word_count；
- first_3_chapter_sha256；
- catalog_sha256；
- normalized_content_sha256（统一换行/空白后）；
- chapter_hashes：按标准化章节正文逐章SHA256。

## 判断

### EXACT_SAMPLE_MATCH

normalized_content_sha256一致，或章节hash序列完整一致 → 直接复用。

### SAMPLE_INCREMENTAL_UPDATE

同书候选匹配后，比较chapter_hashes的最长公共前缀/稳定章节ID：

- 旧章节hash序列是新版前缀 → 只拆新增章节；
- 中间插入作者说明/改标题但正文hash稳定 → 按章节正文hash对齐；
- 少量旧章修订 → 标记changed_chapters，只重拆受影响章节及关联ARC/生命周期阶段。

更新latest_arc、late_stage_patterns、lifecycle_model和趋势证据。

### SAMPLE_FINGERPRINT_CONFLICT

书名相同但核心章节内容大面积冲突 → 不自动合并；作为不同edition/source保留并确认。

### NEW_SAMPLE

无匹配 → MARKET_SAMPLE_TEARDOWN。

文件名和ZIP内路径不作为去重依据。

<!-- FILE: 42_MARKET_SAMPLE_TEARDOWN四层拆书协议.md -->

# FILE: 42_MARKET_SAMPLE_TEARDOWN四层拆书协议.md

# MARKET_SAMPLE_TEARDOWN 四层拆书协议

协议名：`MARKET_SAMPLE_TEARDOWN`

高质量拆书以“完整样本文本可索引”为最佳输入，但不把百万字全文一次性长期加载。

## STEP 0 SAMPLE_ACQUIRE/INDEX

用户上传样本文本。

建立：
- metadata；
- chapter catalog；
- chapter_count/word_count；
- content fingerprint；
- chapter offsets或分章索引。

完整原文作为证据源，不默认复制进共享知识库ZIP。

## 第一层 MARKET_SURFACE_SCAN

读取元数据、书名、简介、标签、目录、字数和章节标题分布。

提取：定位、核心承诺、书名卖点、标题阶段变化、疑似地图/身份/能力节点。

## 第二层 OPENING_DEEP_TEARDOWN

精读CH001—CH010，前三章必须深拆。

提取：首章钩子、即时危机、主角优势/限制、金手指出现、第一次主动选择、第一次兑现、前10章承诺、章尾链。

同时建立 `protected_surface`，仅供来源隔离审计器读取：

- 高辨识度专名、组织/机制名；
- 高辨识度关系锚点；
- CH001—CH010 的承重事件锚点与行动因果标签；
- 可吸收的抽象功能结论与禁止带入的表层组合。

不得把 `protected_surface` 原样放进新书正文生成提示词；它用于阻断复刻，而不是供模型换名改写。

## 第三层 EARLY_ARC_TEARDOWN

读取CH001—CH030正文，按章生成轻量结构账本，再识别前期ARC。

每章只保留：核心事件、主角动作、信息结构、冲突引擎、赢法、状态变化、钩子。

## 第四层 LIFECYCLE_ADAPTIVE_SAMPLING

1. 按全书规模建立窗口。
2. 每窗口先读HEAD/MIDDLE/TAIL代表章节。
3. 生成STAGE_STATE：身份、目标、地图、对手、资源/能力、关系阶段、冲突引擎。
4. 相邻窗口状态差异大 → TRANSITION_DETECTED。
5. 在变化区间扩大读取，定位转折ARC。
6. 精读关键ARC：开篇、第一次大兑现、第一次地图升级、身份升级、中期留存、疑似重复、最新ARC。

## 何时扩大读取

- 状态差异无法解释；
- 生命周期阶段切换；
- 样本结构结论置信度低；
- 新意/套路证据需要原文核验。

## 不默认执行

逐章深拆整本百万字正文。

只有专项深研、证据不足或用户明确要求时升级为 FULL_CHAPTER_TEARDOWN。

## 批量样本执行

一次上传2—6本时：

1. 先对全部文件执行DEDUP_ALL。
2. EXACT_MATCH直接引用；INCREMENTAL只处理增量；NEW_SAMPLE分别拆解。
3. 每本拆解结果先写入独立STAGING SAMPLE档案。
4. 所有STAGING档案完成schema和证据引用校验。
5. 最后只执行一次 `KB_BATCH_MERGE`，统一更新注册表、覆盖矩阵、结构库和趋势库。

禁止每拆完1本就重新聚合整个知识库。

<!-- FILE: 43_样本结构化账本规范.md -->

# FILE: 43_样本结构化账本规范.md

# 样本结构化账本规范

每本拆过的书生成独立SAMPLE档案。

## sample_meta

sample_id：
title：
author：
platform：
channel：
tags：[]
chapter_count：
word_count：
fingerprint：
teardown_status：COMPLETE / PARTIAL / INCREMENTAL
teardown_version：
source_ref：
observed_at：
publication_status：
chapter_hashes_ref：

## protected_surface（来源隔离必填）

protected_proper_names：[{value, role, distinctiveness}]  # 只保存高辨识度项
protected_relationship_anchors：[{id, summary, semantic_tags, distinctiveness}]
protected_opening_event_anchors：[{id, summary, semantic_tags, distinctiveness}]
protected_mechanism_tags：[]
allowed_functional_takeaways：[]
excluded_surface：[]

`semantic_tags` 必须描述行动、关系和因果，不能只写“年代”“系统”“女主”等泛类型词。

## opening_teardown

ch1_hook：
immediate_crisis：
protagonist_advantage：
protagonist_limitation：
golden_finger_activation：
first_active_choice：
first_payoff：
first_10_chapter_promise：

## early_chapter_ledger

CH：
core_event：
protagonist_action：
information_structure：
conflict_engine：
win_method：
state_change：
hook：

## arc_ledger

ARC：
range：
skeleton：
start_status：
conflict_source：
protagonist_strategy：
win_method：
cost_or_consequence：
payoff：
end_status：
book_specific_mechanism：[]

## lifecycle_model

early_stage：
mid_stage：
late_stage：
escalation_path：[]
map_changes：[]
identity_changes：[]
resource_or_power_changes：[]

## AI/套路风险

template_plot：[]
repeated_hook：[]
antagonist_stupidity：
generic_win_methods：[]

## 可复用结论

what_works：[]
what_is_overused：[]
what_not_to_copy：[]
rare_mechanisms：[]

必须结构化保存；“节奏不错、爽点明显”这类空泛报告不能作为知识库主资产。

<!-- FILE: 44_MARKET_TROPE_BASE与趋势库协议.md -->

# FILE: 44_MARKET_TROPE_BASE与趋势库协议.md

# MARKET_TROPE_BASE 与趋势库协议

## STRUCTURAL_TROPE_LIBRARY

长期保存抽象骨架，不复制具体小说正文。

每个PATTERN记录：
- pattern_id；
- skeleton；
- common_trigger；
- common_protagonist_strategy；
- common_win_method；
- common_payoff；
- common_failure_mode；
- supporting_sample_ids；
- last_updated。

## MARKET_TREND_BASE

按 `platform + channel + period` 建立。

记录：
- 高频题材；
- 高频开篇；
- 高频ARC；
- 高频赢法；
- 高饱和套路；
- 近期上升机制；
- 样本中稀缺机制；
- sample_set_id；
- evidence_count。

## 更新原则

1. 结构库长期累积。
2. 趋势库带时间，不用旧趋势冒充当前市场。
3. 只有结构化拆书证据进入统计。
4. SAMPLE_PARTIAL不得单独支撑“市场高饱和”结论。
5. 不输出虚构精确百分比；样本量不足时用LOW/MEDIUM/HIGH并标明样本数。

## 市场时间证据

trend必须记录：
- observed_at：本次市场观察日期；
- period：趋势窗口；
- public_source_refs：公开市场来源引用；
- sample_set_id。

不得使用用户上传文件的CreatedAt/ModifiedAt推断该书在市场上的新鲜度。

<!-- FILE: 45_PLOT_NOVELTY_REVIEW双层新意审查.md -->

# FILE: 45_PLOT_NOVELTY_REVIEW双层新意审查.md

# PLOT_NOVELTY_REVIEW 双层剧情新意审查

协议名：`PLOT_NOVELTY_REVIEW`

执行时点：核心ARC规划完成、章节合同生成前。

目标：判断“逻辑没问题但是否老套、没新意、像AI第一反应”。

## 第一层 STRUCTURAL_NOVELTY

### A. CLICHE_SUMMARY_CHECK

把ARC压缩为一句话和5—7步骨架；去掉人物名、题材名、专有名词。

### B. PLOT_SKIN_STRIP_TEST

去掉古言/军区/修仙/豪门等皮肤后，是否与高频通用骨架几乎相同。

### C. DEFAULT_SOLUTION_CHECK

先列该冲突最容易想到的3—5种默认解法，再检查正式核心赢法是否直接使用默认解法且无第二层设计。

### D. FIRST_OBVIOUS_PLOT_CHECK

先列OBVIOUS_PATH_A/B/C。正式ARC若直接采用第一反应完整路径 → FIRST_OBVIOUS_PLOT_MATCH。

### E. ANTAGONIST_DECISION_TREE

对手是否必须连续选择高风险、低收益、最愚蠢选项，剧情才成立。

### F. BOOK_SPECIFICITY

核心ARC至少应有一个“只有本书设定/主角限制/制度机制才能自然发生”的BOOK_SPECIFIC_MECHANISM。

## 第二层 MARKET_TROPE_CHECK

将ARC指纹与：
- STRUCTURAL_TROPE_LIBRARY；
- 当前项目相关 MARKET_TREND_BASE；
- 复用样本集的高频赢法/开篇/ARC模式；
进行比较。

判断：
HIGH_CLICHE_MATCH
MARKET_TROPE_SATURATION
GENERIC_PLOT_DEPENDENCY

## 结果规则

### NOVELTY_PASS

无高风险结构，或常见装置被明显重构；存在BOOK_SPECIFIC_MECHANISM。

### NOVELTY_CONDITIONAL_PASS

存在一个高风险项，但书籍专属机制强、后果/赢法明显变形，记录限定条件并在关键章触发CRITIC_DEEP。

### NOVELTY_FAIL

满足任一：
- 两个及以上高风险项，且BOOK_SPECIFICITY低；
- 市场高饱和 + 默认解法直接使用 + 无第二层设计；
- 剧情成立高度依赖反派连续降智；
- 完整路径与OBVIOUS_PATH_A高度一致且无专属机制。

FAIL → ARC_REDESIGN。

## 禁止伪分数

不输出“新意83分”。输出风险画像、证据和必须重构的核心项。
