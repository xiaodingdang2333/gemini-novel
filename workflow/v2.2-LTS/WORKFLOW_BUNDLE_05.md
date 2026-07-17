<!-- FILE: 46_去AI味分层审查协议.md -->

# FILE: 46_去AI味分层审查协议.md

# 去AI味分层审查协议

去AI味不是单独再跑一遍全文审稿，而是分层放到现有最合适节点。

## 创意层：PLOT_NOVELTY_REVIEW

防：AI第一反应剧情、通用皮肤套壳、默认赢法、反派配合打脸。

## 单章层：CRITIC_LITE/DEEP

防：
- 指尖微顿/眸光一闪/呼吸一滞等同义微表情堆叠；
- 万能转折词；
- 对话人人说完整逻辑句；
- 先解释情绪再表演情绪；
- 机械“反派加码—主角不解释—统一揭晓”；
- 每段同长度、每个反应都被解释。

## 十章层：LOCAL_10_CHAPTER_AUDIT

防：
- 高频动作同义替换；
- 章尾模板；
- 标题格式统一；
- 同一冲突步数；
- 同一情绪波形；
- 章节字数/分段/句式呈明显批量模板。

## ARC层

防：本书内部换皮重复。

## 百章层

防：全书退化成固定打脸/固定反转/固定对手降智流水线。

## 修复原则

1. 定位模式，不做全书无差别“文学化润色”。
2. 优先改结构、信息顺序、人物决策和反应差异；最后才改句子。
3. 禁止用更多微表情、比喻和空泛心理描写“去AI味”。
4. 已自然的短句和网文表达允许保留。

<!-- FILE: 47_旧文按v2.2迁移与定向优化协议.md -->

# FILE: 47_旧文按v2.2迁移与定向优化协议.md

# 旧文按 v2.2 迁移与定向优化协议

协议名：`LEGACY_TEXT_V2_2_AUDIT`

适用于已按旧流程写了几十章或更多正文。

## 原则

不默认重写、不逐章重新candidate、不强制每章Critic返修。

## STEP 1 状态迁移

执行V2_TO_V2_2_MIGRATION，建立v2.2唯一权威源和迁移检查点。

## STEP 2 全量硬一致性复审

对存量formal正文检查：
时间、位置、物品、认知、数字、LOCKED_CANON、明显CHARACTER_BREAK、硬因果冲突。

只记录真实FAIL。

## STEP 3 每10章趋势审计

检查冲突、钩子、标题、语言动作、情绪、去AI生产模式、题材兑现。

## STEP 4 ARC重建和审计

按自然剧情边界重建历史ARC。

执行：闭环、成长、尺度、资源、自重复。

对重要历史ARC执行“回顾式新意审查”：只识别系统性老套模式，不因市场后来变化追溯性处罚当时合理剧情。

## STEP 5 AI味系统性判定

若某一模式只出现在个别章 → TARGETED_REVISION。

若同一AI式表达/结构模式在一个10章窗口或多个ARC反复出现 → SYSTEMIC_PATTERN_REMEDIATION，先制定模式级修复规则，再只修改受影响章节。

禁止把全书重新“精修一遍”。

## STEP 6 结果

KEEP_FORMAL
TARGETED_REVISION
ARC_REVISE
SYSTEMIC_PATTERN_REMEDIATION

无失败章节保持原文。

完成后生成 MIGRATION_REPORT、MIGRATION_CHECKPOINT 和 FULL_RECOVERY_PACKAGE。

<!-- FILE: 48_LTS自审与变更门禁.md -->

# FILE: 48_LTS自审与变更门禁.md

# LTS自审与变更门禁

协议名：`MATERIAL_GAP_CHECK`

目标：停止“每次复盘都理论上再加一层规则”的无限优化。

## 六维自审

1. EFFICIENCY：是否重复读取、重复写状态、重复审计、重复打包。
2. QUALITY：硬一致性、章节可上传质量、ARC闭环、主线生命周期。
3. CREATIVITY：结构老套、市场饱和、书籍专属机制、AI第一路径。
4. DE_AI：表达模板、生产模式、剧情换皮、人物决策机械化。
5. LONG_RUN：百万字状态膨胀、提交中断、恢复、卷级收敛。
6. LEGACY：旧文迁移是否过度重写、能否定向修复。
7. MARKET_REUSE：无方向开书能否启动、批量样本是否一次聚合、知识库更新能否恢复、跨会话是否需要重复上传整库。

## 提出优化前必须回答

- 有真实可复现失败案例吗？
- 现有哪个协议无法处理？
- 新步骤是否已被其他粒度包含？
- 是否会增加同步源或长期维护字段？
- 能否通过修改现有协议而非新增流程解决？

## 版本升级允许条件

REAL_FAILURE_CASE
GOAL_CHANGE
PLATFORM_CHANGE
RECOVERY_BUG
AUTHORITY_CONFLICT

至少一个成立并提供证据。

## 默认结论

若六维检查没有实证缺口：

`NO_MATERIAL_OPTIMIZATION_FOUND`

不得为了显示“还能优化”提出纯理论新流程。

<!-- FILE: 49_职责矩阵与非重复审计表.md -->

# FILE: 49_职责矩阵与非重复审计表.md

# 职责矩阵与非重复审计表

| 风险/事实 | 主责节点 | 其他节点允许做什么 |
|---|---|---|
| 永久设定 | L0 | QA只拦违反 |
| 当前时间/位置/伤势 | L4 | ledger记录delta，QA核验 |
| 历史事件 | 03 | ledger提供history event |
| 物品当前状态 | 05 | QA核验、ledger提供delta |
| 人物认知 | 06 | QA核验、ledger提供delta |
| 伏笔生命周期 | 04 | 10章/100章现场算债务 |
| 单章硬错 | CHAPTER_STRONG_QA | Critic不重复数据库核验 |
| 单章自然度 | CRITIC | QA只拦不可上传级问题 |
| 10章模板趋势 | LOCAL_10_CHAPTER_AUDIT | 单章不做趋势统计 |
| ARC闭环/成长/尺度 | ARC_END_AUDIT | 单章只拦明显硬越界 |
| 本书ARC自重复 | ARC相似度审计 | 10章不做全书ARC比较 |
| 市场老套/AI第一路径 | PLOT_NOVELTY_REVIEW | ARC结束只看本书自重复 |
| 全书主线/承诺漂移 | GLOBAL_100_CHAPTER_AUDIT | ARC不重跑百章问题 |
| 去AI味 | 分层协议46 | 不增加单独全量审稿流程 |
| 旧文升级 | LEGACY_TEXT_V2_2_AUDIT | 不重新走新章生产全流程 |
| 市场样本复用 | MARKET_KB | 单本小说工程只引用 |

发现同一风险被两个节点完整审计，应优先删除重复职责。

<!-- FILE: 50_终版完整流程总览.md -->

# FILE: 50_终版完整流程总览.md

# v2.2 LTS 完整流程总览

## 新书

工作流/知识库加载
→ 有方向：SAMPLE_COVERAGE_CHECK / 无方向：MARKET_OPPORTUNITY_SCAN→各赛道COVERAGE
→ 需要补样本？
  → 否：复用已有样本集
  → 是：SAMPLE_SELECTION_REQUEST → 用户上传 → DEDUP/INCREMENTAL/NEW → TEARDOWN
→ KB_BATCH_MERGE更新MARKET_KB
→ 生成PROJECT_MARKET_SLICE
→ 市场结论
→ 12案/筛选/用户定案
→ 作者名确认
→ 番茄建书信息+封面
→ PUBLICATION_SETUP_READY
→ SOURCE_CONTAMINATION_BASELINE
→ L0—L4/总纲/分卷/ARC
→ PLOT_NOVELTY_REVIEW
→ 章节功能/合同
→ 正文生产

## 单章

COMMIT_RECOVERY检查
→ MILLION_WORD_RESUME
→ chapter_function
→ contract
→ candidate
→ CRITIC_ROUTE
→ 条件返修
→ checkpoint
→ CHAPTER_STRONG_QA
→ SOURCE_CONTAMINATION_RANGE_REVIEW（exact current blob）
→ ledger
→ CHAPTER_COMMIT_TRANSACTION
→ TRIGGER_DISPATCH

## 周期

5章：LIGHT_CHECKPOINT
10章：LOCAL_10_CHAPTER_AUDIT + L4滚动 + STATE_SNAPSHOT
ARC前：PLOT_NOVELTY_REVIEW
ARC后：ARC_END_AUDIT
卷末：VOLUME_CONVERGENCE + FULL_RECOVERY_PACKAGE
100章：GLOBAL_100_CHAPTER_AUDIT + FULL_RECOVERY_PACKAGE
换会话：FULL_RECOVERY_PACKAGE

## 旧文

恢复旧工程
→ V2_TO_V2_2_MIGRATION
→ LEGACY_TEXT_V2_2_AUDIT
→ 只修真实FAIL和系统性模式
→ MIGRATION_CHECKPOINT
→ FULL_RECOVERY_PACKAGE
→ next_action继续

<!-- FILE: 51_项目命令与用户常用指令.md -->

# FILE: 51_项目命令与用户常用指令.md

# 项目命令与用户常用指令

## 新书

“按v2.2 LTS新开一本番茄女频小说，先查共享拆书知识库覆盖度；需要新样本时给我具体书名，我上传文本。”

## 上传样本后

“对我上传的样本执行SAMPLE_DEDUP_CHECK；已拆过的复用，新版做增量，新样本按MARKET_SAMPLE_TEARDOWN拆解并更新知识库。”

## 原会话续写

“继续往后写5章，按next_action执行。”

## 新会话继续

“执行LOCAL_PROJECT_RECOVERY；先恢复未完成提交事务，恢复通过后从next_action继续。”

## 旧v2.0/v2.1工程升级

“执行V2_TO_V2_2_MIGRATION和LEGACY_TEXT_V2_2_AUDIT。formal正文默认保留，只修实际FAIL和系统性高风险模式。”

## 换会话

“完成当前安全提交阶段，生成FULL_RECOVERY_PACKAGE。”

## 再检查工作流

“对v2.2执行MATERIAL_GAP_CHECK。没有真实可复现缺口时，不提出理论性新增流程。”

<!-- FILE: L1_卷层/current -->

# FILE: L1_卷层/current

# L1 全书主状态

作品：
formal_until：0
当前卷：VOL01
当前ARC：ARC001
全书主线阶段：

## 主角全局状态
核心身份：
公开身份：
核心能力阶段：
核心长期目标：

## 世界格局
主要势力：
当前平衡：
公开冲突：
隐藏冲突：

## 大主线
### MAIN-001
状态：
当前阶段：
最近推进：
下一阶段门槛：

## 核心长期对手
- 

## 全书开放大伏笔引用
- 

## 全书不可逆事件引用
- 

## 百章风险引用
- 

## 最近更新
chapter：
commit_id：

<!-- FILE: README.md -->

# FILE: README.md

# 本地长篇小说工作流 v2.2 LTS（百万字长期固定版）

适用于 20 万—200 万字级长篇小说，重点支持番茄长篇、百万字持续创作、跨会话恢复、市场拆书复用、剧情新意控制、去 AI 味和旧文定向升级。

## LTS原则

v2.2 不追求“规则最多”，只保留对质量、创意、一致性或恢复能力有明确收益的动作。

1. 一个事实只有一个权威源。
2. 一个风险只在最合适的粒度完整审计一次。
3. 派生数据现场计算，不长期同步。
4. 普通章节轻审，关键章节深审。
5. 章节提交使用可恢复逻辑事务，禁止正文与状态半提交。
6. 每5章只做轻量检查点；完整恢复包只在关键节点生成。
7. 市场拆书结果进入共享知识库，同一本书只完整拆一次；同一题材优先复用，缺口才增量补样本。
8. 剧情新意采用“双层审查”：结构套路审查 + 当前市场饱和审查。
9. 旧文升级默认保留 formal 正文，只修明确失败章节或系统性高风险模式。
10. 不依赖聊天记忆续写；工程文件和共享知识库是证据源。
11. 新书主题定案后必须确认发布账号/作者名；番茄建书门禁完整保留。
12. 工作流进入 LTS 冻结：未来没有真实失败案例或目标变化，不因“理论上还能加规则”升级版本。

## 三类独立资产

### A. 工作流包

负责：怎么研究市场、怎么立项、怎么写、怎么审、怎么恢复。

### B. 共享市场拆书知识库

负责：以前拆过哪些书、题材覆盖度、套路骨架、常用赢法、开篇结构、生命周期模型、近期市场趋势和书籍专属机制。

知识库跨小说共享，不放进单本小说工程。

### C. 单本小说工程

负责：当前小说的 L0—L4 状态、正文、章节账本、合同、审计和恢复锚点。

## 单一权威源

| 事实类型 | 唯一权威源 |
|---|---|
| 工程进度、指针、next_action、最新事务 | `00_作品总控.md` |
| 世界观导航 | `01_世界观索引.md`（只存引用，不存事实正文） |
| 永久锁定设定 | `L0_永久圣经/` |
| 全书主线与世界格局 | `L1_卷层/current` |
| 当前卷合同与卷级状态 | 当前 `L1_卷层/VOLxx.md` |
| 当前 ARC 合同与进度 | 当前 `L2_线路层/ARCxxx.md` |
| 当前时间、人物位置、伤势、体力、精神、短期动作、实时关系 | 当前 `L4_热状态/HOT_*.md` |
| 人物稳定基线 | `02_人物状态库.md` |
| 已正式发生的历史事件 | `03_时间线.md` |
| 伏笔生命周期事实 | `04_伏笔与谜题库.md` |
| 物品当前持有人、位置、状态 | `05_物品流转表.md` |
| 人物知识与秘密权限 | `06_人物认知权限.md` |
| 当前章节功能和结构要求 | `07_章节功能与合同协议.md` |
| 每章确认事实与状态增量 | `08_章节事实账本.md` |
| Critic、QA、返修结果 | `09_QA问题与修复记录.md` |
| 提交事务状态 | `提交事务/COMMIT_*.json` |
| 人物成长阶段 | `L0_永久圣经/成长锁/` |
| 能力与资源尺度 | `L0_永久圣经/尺度账本/` |
| 市场拆书资产 | 独立 `番茄小说市场拆书知识库`；小说工程仅保存 `PROJECT_MARKET_SLICE` 证据切片 |

## 新书主流程

`INIT_WORKFLOW`
→ 有明确方向：`SAMPLE_COVERAGE_CHECK`
→ 无明确方向：`MARKET_OPPORTUNITY_SCAN` 后逐赛道 `SAMPLE_COVERAGE_CHECK`
→ 必要时 `SAMPLE_SELECTION_REQUEST → 用户上传样本 → SAMPLE_DEDUP_CHECK → MARKET_SAMPLE_TEARDOWN`
→ 更新共享市场知识库
→ 12案与筛选
→ 用户定案
→ `PUBLICATION_ACCOUNT_CONFIRM`
→ `TOMATO_PUBLICATION_SETUP`
→ 自动生成封面
→ `PUBLICATION_SETUP_READY`
→ 建立 L0—L4、总纲、分卷、ARC
→ `PLOT_NOVELTY_REVIEW`
→ 章节生产

## 单章主流程

`MILLION_WORD_RESUME`
→ 确定 `chapter_function`
→ 章节合同
→ `draft_candidate`
→ `CRITIC_ROUTE`
→ 有有效问题才 revision
→ `checkpoint_commit`
→ `CHAPTER_STRONG_QA`
→ `CHAPTER_LEDGER`
→ `CHAPTER_COMMIT_TRANSACTION`
→ `TRIGGER_DISPATCH`

## 审计粒度

- 每章：硬一致性、合同核心、基础成文质量。
- 每10章：冲突/钩子/标题/语言动作/情绪曲线/短期伏笔/局部题材兑现。
- 每个 ARC：闭环、成长、尺度、资源、剧情自重复。
- 每100章：主线停滞、长期成长、跨 ARC 重复、大伏笔、读者承诺、世界尺度。
- ARC 开写前：剧情新意双层审查。

## 恢复资产

- 每5章：`LIGHT_CHECKPOINT`，不打全量 ZIP。
- 每10章：`STATE_SNAPSHOT`，保存活跃状态和最近账本。
- 换会话、卷末、每100章、重大 RETCON：`FULL_RECOVERY_PACKAGE`。

## LTS变更门禁

未来再次审查本工作流时，必须先执行 `MATERIAL_GAP_CHECK`。

只有以下情况允许提出版本升级：

- 实际小说工程出现可复现失败；
- 实际拆书知识库出现错误复用或覆盖失真；
- 平台/用户目标发生实质变化；
- 现有协议存在明确冲突、丢状态或不可恢复路径。

纯理论“还可以再加一个检查”不是升级理由。没有实证缺口时结论应为：`NO_MATERIAL_OPTIMIZATION_FOUND`。
