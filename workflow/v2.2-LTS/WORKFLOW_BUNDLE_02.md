<!-- FILE: 15_轻量检查点与快照策略.md -->

# FILE: 15_轻量检查点与快照策略.md

# 轻量检查点与快照策略

目标：防止百万字项目每5章重新压缩全书造成累计成本膨胀。

## LIGHT_CHECKPOINT

触发：每5个新 formal 章节。

只记录：
- formal_until；
- latest_chapter_ledger；
- latest_commit_id；
- current_volume/current_arc/current_hot/current_contract；
- next_action；
- 关键权威状态文件 SHA256。

不生成全量 ZIP。

## STATE_SNAPSHOT

触发：每10章审计完成。

包含：
- 00；
- L0索引与相关锁定事实；
- L1；
- 当前 L2/L3/L4；
- 当前物品/认知/伏笔/成长/尺度状态；
- 最近10章 CHAPTER_LEDGER；
- 10章审计报告；
- 最新事务状态。

不重复打包全书正文。

## FULL_RECOVERY_PACKAGE

触发：
- 用户准备换会话；
- 用户明确要求工程快照/恢复包；
- 卷末；
- 每100章全书审计；
- 重大 RETCON 完成。

包含完整小说工程和 manifest，用于跨会话恢复。

## 触发升级

同一节点只生成最高必要资产：

`FULL_RECOVERY_PACKAGE > STATE_SNAPSHOT > LIGHT_CHECKPOINT`

<!-- FILE: 16_错误码与结果码.md -->

# FILE: 16_错误码与结果码.md

# 错误码与结果码

## 章节级

CONTRACT_CORE_MISS
TIMELINE_CONFLICT
LOCATION_CONFLICT
PROP_LOCATION_CONFLICT
PHYSICAL_CONSTRAINT
SOCIAL_CONSTRAINT
KNOWLEDGE_LEAK
KNOWLEDGE_OVERREACH
KNOWLEDGE_SYNC_ERROR
CHARACTER_BREAK
CAUSAL_GAP
NUMBER_CONFLICT
LOCKED_CANON_BREAK
RETCON_RISK
BASIC_PROSE_QUALITY
TITLE_CHAPTER_MISMATCH

## 10章趋势

CONFLICT_ENGINE_REPEAT
HOOK_REPEAT
TITLE_PATTERN
LANGUAGE_ACTION_REPEAT
EMOTIONAL_CURVE_FLAT
SHORT_FORESHADOW_DEBT
GENRE_PAYOFF_LOCAL_MISS
AI_PRODUCTION_PATTERN_LOCAL

## ARC级

ARC_CONTRACT_MISS
ARC_NO_MEANINGFUL_STATE_CHANGE
CHARACTER_GROWTH_REGRESSION
CHARACTER_GROWTH_STAGNATION
POWER_BOUNDARY_BREAK
POWER_INFLATION
THREAT_SCALE_COLLAPSE
RESOURCE_FORGETTING
RESOURCE_DUPLICATION
PLOT_PATTERN_REUSE
GENRE_PAYOFF_ARC_MISS

## 剧情新意

HIGH_CLICHE_MATCH
DEFAULT_SOLUTION_USED
FIRST_OBVIOUS_PLOT_MATCH
ANTAGONIST_STUPIDITY_DEPENDENCY
LOW_BOOK_SPECIFICITY
MARKET_TROPE_SATURATION
GENERIC_PLOT_DEPENDENCY

## 百章级

MAINLINE_STAGNATION
GLOBAL_GROWTH_STAGNATION
GLOBAL_ARC_PATTERN_REUSE
LONG_FORESHADOW_DEBT
READER_PROMISE_DRIFT
WORLD_SCALE_IMBALANCE

## 提交/恢复

STATE_APPLY_MISSING
COMMIT_INCOMPLETE
COMMIT_DUPLICATE_DELTA
ROUTE_POINTER_MISMATCH
SNAPSHOT_INTEGRITY_WARNING
WORKFLOW_VERSION_INCOMPATIBLE

## 样本知识库

EXACT_SAMPLE_MATCH
SAMPLE_INCREMENTAL_UPDATE
SAMPLE_PARTIAL
SAMPLE_FINGERPRINT_CONFLICT
KB_COVERAGE_LOW
KB_FRESHNESS_LOW
KB_SCHEMA_INVALID

## 结果码

NO_EFFECTIVE_ISSUE
NOVELTY_PASS
NOVELTY_CONDITIONAL_PASS
NOVELTY_FAIL
PLOT_PATTERN_REVIEW
INTENTIONAL_PATTERN_REUSE
RECOVERY_PASS
RECOVERY_CONDITIONAL_PASS
RECOVERY_FAIL
MIGRATION_PASS
MIGRATION_CONDITIONAL_PASS
MIGRATION_FAIL
NO_MATERIAL_OPTIMIZATION_FOUND

<!-- FILE: 17_新书启动流程.md -->

# FILE: 17_新书启动流程.md

# 新书启动流程 v2.2 LTS

## PHASE 0：初始化

1. 确认 workflow_version = 2.2。
2. 连接/读取共享市场拆书知识库；没有知识库时创建空库模板。
3. 明确平台、频道和目标字数。

## PHASE 1：样本覆盖检查

执行 `SAMPLE_COVERAGE_CHECK`。

有明确方向：直接按题材/元素查覆盖。

暂时不指定方向：先执行 `MARKET_OPPORTUNITY_SCAN`，生成候选赛道后分别查覆盖。

输入：平台、频道、候选题材/元素（可为空）、目标读者、时间范围。

输出：
- STRUCTURE_COVERAGE；
- GENRE_COVERAGE；
- NICHE_COVERAGE；
- FRESHNESS；
- REUSE_SAMPLE_SET；
- NEED_NEW_SAMPLE_COUNT。

不默认要求6本。

## PHASE 1.1：必要时补样本

若知识库不足：

1. 执行 `SAMPLE_SELECTION_REQUEST`，给用户具体书名和入选理由。
2. 用户合法获取并上传文本文件。
3. 执行 `SAMPLE_DEDUP_CHECK`。
4. EXACT_SAMPLE_MATCH → 直接复用。
5. SAMPLE_INCREMENTAL_UPDATE → 只拆新增章节/新阶段。
6. 新样本 → `MARKET_SAMPLE_TEARDOWN`。
7. 更新共享市场知识库。

## PHASE 1.2：市场结论与候选案

基于已有 + 新增样本：

- 更新/读取 MARKET_TROPE_BASE；
- 生成本项目 `PROJECT_MARKET_SLICE`；
- 识别高频卖点、过度使用结构、稀缺机制、生命周期路径；
- 生成候选案；
- 内部筛选；
- 展示最优方案供用户定案。

用户定案后进入 `PUBLICATION_ACCOUNT_CONFIRM`。

## PHASE 1.5：发布账号确认与番茄建书

严格执行《22_番茄建书信息与封面协议.md》。

1. 确认发布账号/作者名；已有则不重复问。
2. 按频道读取《23_番茄标签词典.md》。
3. 一次性交付书名、标签、主角名1、主角名2、简介。
4. 自动生成含准确书名和作者名的封面。
5. 检查文字和缩略图可读性。
6. 进入 `PUBLICATION_SETUP_READY`。

## PHASE 2：来源隔离与唯一权威源

在建立会进入正文生成上下文的世界观、总纲或章节合同前，先执行
`SOURCE_CONTAMINATION_FIREWALL`：

1. 从本项目实际复用的样本集提取 `protected_surface`，但不把原文、专名表和事件链直接注入写作提示词；
2. 以书名核心承诺、题材 + 职业/机构、题材 + 对象/机制完成公开元数据撞题搜索；发现同核作品即登记为 `EXTERNAL_COLLISION_WATCHLIST`；
3. 建立 `工程元数据/SOURCE_CONTAMINATION_BASELINE.json` 与 `工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json`；
4. 写出本书自己的专名、关系锚点、前十章承重事件和机制锚点；
5. 逐来源给出实质差异，并通过 `SOURCE_CONTAMINATION_BASELINE` 机器预检；
6. 未通过不得写第1章、不得用改名或同义替换绕过。

建立：
- 01世界观索引；
- L0永久圣经；
- 人物基线库；
- 历史时间基准；
- 伏笔库；
- 关键物品库；
- 认知权限库；
- 成长锁；
- 必要尺度账本。

禁止双权威。

## PHASE 3：结构

建立：
- 全书总纲；
- L1；
- 分卷纲和 L2 第一卷；
- 第一批 ARC 和当前 L3；
- 初始 L4；
- 第一批开放伏笔。

每个核心 ARC 在生成章节合同时先执行 `PLOT_NOVELTY_REVIEW`。

NOVELTY_FAIL → ARC_REDESIGN。
NOVELTY_CONDITIONAL_PASS → 记录风险和限定条件。
NOVELTY_PASS → 进入章节功能规划。

## PHASE 4：章节生产

`MILLION_WORD_RESUME`
→ `CHAPTER_FUNCTION_AND_CONTRACT`
→ `draft_candidate`
→ `CRITIC_ROUTE`
→ 有问题才 revision/verify
→ `checkpoint_commit`
→ `CHAPTER_STRONG_QA`
→ `SOURCE_CONTAMINATION_RANGE_REVIEW`（exact current blob）
→ `CHAPTER_LEDGER`
→ `CHAPTER_COMMIT_TRANSACTION`
→ `TRIGGER_DISPATCH`

## PHASE 5：首3章人工检阅

前三章通过 QA 后交人工检阅；批准后持续生产。

## PHASE 6：持续生产

建议普通批次3—5章，但批次大小不触发完整快照。

周期动作由 TRIGGER_DISPATCH 唯一调度。

<!-- FILE: 18_续写执行清单.md -->

# FILE: 18_续写执行清单.md

# 续写执行清单 v2.2

收到“继续/往后写/再写几章”后：

- [ ] 检查非 COMMITTED 提交事务；必要时 COMMIT_RECOVERY
- [ ] 读取00路由
- [ ] 执行 MILLION_WORD_RESUME
- [ ] 确认 current ARC 已通过 PLOT_NOVELTY_REVIEW
- [ ] 确定 chapter_function
- [ ] 生成/读取章节合同
- [ ] draft_candidate
- [ ] CRITIC_ROUTE → LITE/DEEP
- [ ] 仅在有效问题存在时 revision
- [ ] 修订后 candidate_verify
- [ ] checkpoint_commit
- [ ] CHAPTER_STRONG_QA
- [ ] QA FAIL 时新 revision + 新 checkpoint
- [ ] PASS 后生成 CHAPTER_LEDGER
- [ ] 启动 CHAPTER_COMMIT_TRANSACTION
- [ ] 事务 COMMITTED 后才 TRIGGER_DISPATCH
- [ ] 命中5章节点时 LIGHT_CHECKPOINT
- [ ] 命中10章节点时 LOCAL_10_CHAPTER_AUDIT + L4滚动 + STATE_SNAPSHOT
- [ ] ARC结束时 ARC_END_AUDIT
- [ ] 卷末时 VOLUME_CONVERGENCE + FULL_RECOVERY_PACKAGE
- [ ] 100章节点 GLOBAL_100_CHAPTER_AUDIT + FULL_RECOVERY_PACKAGE
- [ ] 用户换会话/明确导出时 FULL_RECOVERY_PACKAGE

禁止：

- 凭聊天印象续写；
- 为凑 Critic 问题强行返修；
- 每5章重新压缩全书；
- 在旧 checkpoint 静默修改；
- 未审新意就直接启动新的核心 ARC。

<!-- FILE: 19_小说工程恢复协议.md -->

# FILE: 19_小说工程恢复协议.md

# 小说工程恢复协议 v2.2

协议名：`LOCAL_PROJECT_RECOVERY`

## STEP 0：提交事务恢复

先扫描 `提交事务/` 和00中的 latest_commit_id。

存在非 COMMITTED 事务：执行 `COMMIT_RECOVERY`。

事务闭合前禁止 MILLION_WORD_RESUME。

## STEP 1：版本和完整性

确认：
- workflow_version；
- 工程元数据；
- FULL_RECOVERY_PACKAGE manifest；
- 关键权威源 hash。

高版本工程由低版本工作流恢复 → WORKFLOW_VERSION_INCOMPATIBLE。

## STEP 2：读取路由

读取00：
formal_until、candidate、current_volume_id、current_arc_id、current_hot_state_id、current_contract_id、next_action、latest_checkpoint、latest_chapter_ledger、latest_commit_id。

## STEP 3：唯一权威源恢复

按 MILLION_WORD_RESUME 分层读取，不全量顺序读历史正文。

## STEP 4：校验

- formal_until 与正文范围一致；
- latest ledger 对应 formal_until；
- latest commit = COMMITTED；
- current L2/L3/L4/contract 指针存在；
- L4 current time 与 ledger current_end 一致；
- ledger delta 已按 commit 应用；
- knowledge/prop/foreshadow/current runtime 无路由冲突；
- market_kb_snapshot_id 若存在，仅用于市场/新意审查，不覆盖小说事实。
- PROJECT_MARKET_SLICE存在且引用ID有效；外部KB缺失时可继续当前已批准ARC。
- 新ARC规划若slice过期或用户要求最新市场，先刷新市场证据。

## STEP 5：结果

RECOVERY_PASS / RECOVERY_CONDITIONAL_PASS / RECOVERY_FAIL

PASS 后生成 RECOVERY_CHECKPOINT，从 next_action 继续。

## 权威冲突顺序

正式正文明确事实
→ 对应 COMMITTED CHAPTER_LEDGER
→ 领域唯一权威源当前状态
→ 合同/规划
→ candidate
→ 聊天历史

涉及 L0 修改必须 RETCON。

<!-- FILE: 20_工程快照与导出协议.md -->

# FILE: 20_工程快照与导出协议.md

# 工程快照与导出协议 v2.2

协议名：`SNAPSHOT_DISPATCH`

## 资产级别

### LIGHT_CHECKPOINT

每5章；仅轻量锚点，不打ZIP。

### STATE_SNAPSHOT

每10章审计后；活跃状态 + 最近10章账本 + 审计，不含全书正文重复副本。

### FULL_RECOVERY_PACKAGE

换会话、用户明确要求、卷末、每100章、重大RETCON完成时生成完整ZIP。

## FULL前置校验

- 无非 COMMITTED 提交事务；
- formal_until明确；
- latest checkpoint/ledger/commit一致；
- 00指针有效；
- next_action明确；
- 当前L2/L3/L4/contract存在；
- 当前共享市场知识库仅保存引用版本，不把整套知识库复制进小说工程。

## FULL内容

- 00—09核心文件；
- L0—L4；
- 成长锁、尺度账本、RETCON；
- 当前和必要历史合同、账本、QA、审计；
- 正文、草稿、检查点、提交事务；
- 工程元数据；
- 最新恢复清单；
- SNAPSHOT_MANIFEST.json。

## 完整性

每个文件 SHA256。
正文/权威源损坏 → RECOVERY_FAIL。
非核心历史审计损坏 → RECOVERY_CONDITIONAL_PASS。

## 快照合并

同一节点：`FULL > STATE > LIGHT`，只生成最高必要资产。

<!-- FILE: 21_跨会话续写操作说明.md -->

# FILE: 21_跨会话续写操作说明.md

# 跨会话续写操作说明 v2.2

## 新开小说

上传：
1. v2.2 LTS工作流；
2. 最新共享市场拆书知识库（已有时）。

发送：

“按v2.2 LTS新开一本小说。先执行 SAMPLE_COVERAGE_CHECK；需要补样本时给我具体书名，我上传文本后再继续。”

## 新会话继续旧小说

上传：
1. v2.2 LTS工作流；
2. 最新小说 FULL_RECOVERY_PACKAGE；
3. 仅当后续要规划新ARC/做市场新意审查时，上传最新共享市场拆书知识库。

发送：

“执行 LOCAL_PROJECT_RECOVERY。先恢复未完成提交事务，再按工程唯一权威源恢复；通过后从 next_action 继续。”

## 原会话继续

直接说：“继续。”

系统应自动：COMMIT_RECOVERY检查 → MILLION_WORD_RESUME → 从next_action继续。

## 准备换会话

发送：

“完成当前安全提交阶段，生成 FULL_RECOVERY_PACKAGE，我要换会话。”

<!-- FILE: 22_番茄建书信息与封面协议.md -->

# FILE: 22_番茄建书信息与封面协议.md

# 番茄建书信息与封面协议

协议名：`TOMATO_PUBLICATION_SETUP`

适用范围：用户准备在番茄小说创建新书时。

本协议是新书流程中的强制门禁。用户确认题材/主题方案后，禁止直接进入世界构建或正文生产，必须先完成发布账号确认与建书信息交付。

---

## 一、触发时机

当用户完成以下任一动作时触发：

- 从候选案中选择最终方案；
- 明确确认书名/题材/核心主题；
- 明确表示“就写这个”“选1/2/3”“按这个开书”。

触发后进入状态：

`PUBLICATION_ACCOUNT_CONFIRM`

下一动作必须是确认：

> 这本书发布在哪个账号/作者名下？

若用户已在当前请求中明确给出作者名，则不得重复询问，直接进入 `TOMATO_PUBLICATION_SETUP`。

---

## 二、作者名确认

用户提供作者名后，将其视为本项目发布身份，写入：

- `00_作品总控.md -> 基本信息 -> 作者名`
- 项目创建信息
- 封面文字要求

作者名与真实姓名无关，仅作为平台笔名使用。

同一项目后续默认沿用已确认作者名，除非用户明确要求更换。

---

## 三、强制输出的建书信息

拿到作者名后，必须一次性交付以下字段，字段名称固定：

1. **书名**
2. **标签**
3. **主角名1**
4. **主角名2**
5. **简介**
6. **封面**

不得只给“题材建议”或“简介建议”。

### 3.1 书名

- 必须与最终定案主题一致。
- 优先强化平台首屏识别与一句话钩子。
- 若候选案已有正式书名，默认沿用；发现严重平台识别问题时才提出替代方案。

### 3.2 标签

标签结构固定为：

- 主分类：只能选 1 个。
- 主题：最多 2 个。
- 角色：最多 2 个。
- 情节：最多 2 个。

标签必须从《23_番茄标签词典.md》中当前频道对应的已知平台标签池选择。

禁止：

- 自创平台标签；
- 为了凑满数量选择明显不符的标签；
- 选择与底层真相冲突的标签；
- 为迎合算法给读者制造核心类型误导。

标签不足时允许少选。

### 3.3 主角名1

默认填写第一核心叙事主角。

### 3.4 主角名2

按以下优先级填写：

1. 双主角中的第二主角；
2. 核心搭档；
3. 主要感情线对象；
4. 长线对手角色。

若作品确实不存在第二核心人物，填写：`无`。

禁止为了填字段临时创造角色。

### 3.5 简介

简介必须直接可用于番茄后台。

推荐结构：

`开局异常/强场景 → 核心反差 → 关键台词或事实钩子 → 长线矛盾 → 终句悬念`

要求：

- 前 80 字内出现作品核心卖点；
- 不泄露后台锁死终极谜底；
- 不堆标签词；
- 不使用“且看主角如何……”等老式简介套话；
- 不虚构正文尚不存在且不会兑现的卖点；
- 可直接复制粘贴发布。

---

## 四、封面自动生成

建书信息输出后，必须根据已确认的：

- 书名
- 作者名
- 频道
- 主分类与标签
- 核心钩子
- 主角外观与核心物件

生成一张小说封面。

### 4.1 默认规格

除非用户另有要求：

- 竖版；
- 600×800 视觉比例（3:4）；
- 番茄商业网文封面；
- 书名必须清晰、完整、无错字；
- 作者名必须清晰、完整、无错字；
- 作者名使用已确认的平台笔名；
- 不加水印。

### 4.2 封面构图原则

男频：

- 优先强主体、强动作、强异物/核心物件；
- 画面一眼能识别题材；
- 避免只有“古风帅哥站立”的空泛构图；
- 核心设定物优先占据第二视觉中心。

女频：

- 优先人物情绪、身份压迫、关系张力、题材符号；
- 强化女主主体性；
- 禁止与作品无关的通用古风美女模板；
- 爽文应体现掌控、反杀、清算或身份反差中的至少一种。

### 4.3 文字审核

生成后必须人工检查：

- 书名是否完整；
- 书名是否错字/漏字/拆坏；
- 作者名是否正确；
- 文字是否被人物或装饰遮挡；
- 缩略图状态下是否仍能辨认核心书名。

若文字错误，必须重新生成或修正，禁止把错误封面交付为正式封面。

---

## 五、状态门禁

完成建书信息与封面后，状态改为：

`PUBLICATION_SETUP_READY`

并写入总控：

- 作者名
- 平台
- 频道
- 主分类
- 主题标签
- 角色标签
- 情节标签
- 主角名1
- 主角名2
- 简介版本
- 封面状态

只有达到 `PUBLICATION_SETUP_READY` 后，才允许进入：

`PHASE 2：世界构建`

若用户明确说“暂时不创建平台信息，只做方案”，可暂停在候选选择阶段，但不得假装发布信息已完成。
