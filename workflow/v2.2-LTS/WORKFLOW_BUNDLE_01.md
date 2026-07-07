<!-- FILE: 00_作品总控.md -->

# FILE: 00_作品总控.md

# 作品总控 / ROUTER ONLY

本文件只做工程路由。禁止写入人物伤势、物品位置、剧情事实、伏笔进度等领域事实。

## 基本信息

作品名：
作者名：
平台：
频道：
workflow_version：2.2

## 工程路由

formal_until：0
candidate_chapters：[]
current_volume_id：VOL01
current_arc_id：ARC001
current_hot_state_id：HOT_CH001_CH010
current_contract_id：CONTRACT_CH001_CH004
next_action：

## 最新证据指针

latest_checkpoint：
latest_chapter_ledger：
latest_commit_id：
latest_commit_status：
latest_light_checkpoint：
latest_state_snapshot：
latest_full_recovery_package：

## 市场知识库引用

market_kb_version：
market_kb_snapshot_id：
market_sample_set_id：
market_trope_base_id：

## 当前高风险引用

risk_refs：[]

## 发布创建信息

publication_account_or_author：
publication_setup_status：
publication_setup_ref：

## 规则

1. 00 只保存指针、状态机位置和证据引用。
2. next_action 必须是可执行动作。
3. 提交事务未 COMMITTED 时，不得把 formal_until 指向该章。
4. 恢复时先检查 latest_commit_id，再执行 MILLION_WORD_RESUME。

<!-- FILE: 01_世界观索引.md -->

# FILE: 01_世界观索引.md

# 世界观索引 / WORLD INDEX

本文件不是事实权威库，只用于定位规则。

禁止在本文件保存能力比例、历史真相、制度硬规则、具体交通耗时等事实正文。

## 索引格式

### INDEX-001
主题：
关键词：[]
权威来源：
权威ID：
说明：

## 示例

空间时间规则 → `L0_永久圣经/世界规则.md#CANON-L0-017`
京城至青州交通 → `03_时间线.md#ROUTE-007`
主角当前伤势 → 当前 `L4_热状态`
当前物品位置 → `05_物品流转表.md`
某角色是否知道秘密 → `06_人物认知权限.md`

## 规则

1. 一个索引只能指向一个当前权威源。
2. 权威源迁移时修改索引，不复制事实。
3. Resume 可以先查索引，再加载对应事实。

<!-- FILE: 02_人物状态库.md -->

# FILE: 02_人物状态库.md

# 人物基线库 / ACTOR BASELINE

只保存长期稳定基线，不保存实时状态和成长阶段。

## ACTOR001

姓名：
别名：
性别：
出生时间：
年龄计算基准：
身份基础：
公开基础身份：

### 外貌固定特征
- 

### 核心人格
核心欲望：
核心恐惧：
行为底线：
稳定缺陷：
典型决策偏好：
绝不会无触发做的事：

### 长期目标
- 

### 长期关系基线
- ACTOR002：

### 稳定秘密/背景引用
- 

## 禁止写入

当前位置、当前伤势、体力、精神、短期目标、当前关系温度、当前成长阶段。

这些分别属于 L4 或成长锁。

<!-- FILE: 03_时间线.md -->

# FILE: 03_时间线.md

# 历史时间线 / HISTORICAL TIMELINE

唯一职责：保存已经正式发生的历史事件、交通基准和时间锚。

当前剧情时间不在这里维护；当前时间唯一权威源是 L4。

## ROUTE-001 交通基准

起点：
终点：
正常方式：
正常耗时：
特殊条件：
权威依据：

## TIME-E001 历史事件

剧情日期：
开始：
结束：
事件：
涉及人物：[]
地点：[]
来源章节：CH___
ledger_ref：CHLEDGER-CH___

## 写入规则

CHAPTER_LEDGER 中：

- `timeline_delta.current_end` → 写入 L4 当前时间。
- `timeline_delta.history_events` → 追加到本文件。

不得把当前时间同步成“历史事件状态字段”。

<!-- FILE: 04_伏笔与谜题库.md -->

# FILE: 04_伏笔与谜题库.md

# 伏笔与谜题库

只保存伏笔生命周期事实。风险章数和风险等级属于派生数据，审计时现场计算。

## F001

类型：显性悬念 / 隐性伏笔 / 误导线索 / 气氛细节
名称：
首次出现章节：
首次表现：
读者当前理解：
后台真实含义：
涉及实体：[]
状态：OPEN / CLOSED / APPROVED_ABANDON
最后推进章节：
预计阶段：
必须回答：[]
禁止回收方式：[]

### 推进记录
- CH___：

## 不保存

- 距最近推进章数
- LOW/MEDIUM/HIGH风险等级

审计时用 `formal_until - 最后推进章节` 动态计算。

<!-- FILE: 05_物品流转表.md -->

# FILE: 05_物品流转表.md

# 物品流转表 / PROP AUTHORITY

## PROP001

物品名：
唯一性：
外观固定特征：
能力/用途：
当前持有人：
当前位置：
当前状态：
可访问人物：[]
最近变更章节：

### 流转链
| 章节 | 持有人 | 位置 | 事件 | 状态变化 | ledger_ref |
|---|---|---|---|---|---|

### 使用限制
- 

## 规则

持有人、位置和状态只有本文件是当前权威源。
CHAPTER_LEDGER 只提供变化证据，不保存完整当前状态。

<!-- FILE: 06_人物认知权限.md -->

# FILE: 06_人物认知权限.md

# 人物认知权限 / KNOWLEDGE AUTHORITY

## SECRET001

命题/秘密：
客观真实性：
来源：

### 完全知道
- ACTOR001：获得章节 / 获得方式 / ledger_ref

### 部分知道
- ACTOR002：
  - 已知：
  - 未知：
  - 当前错误理解：

### 不知道
- ACTOR003

### 允许传播路径
- ACTOR001 → ACTOR002
  - 条件：
  - 最早章节：

### 禁止泄露条件
- 

## 规则

认知状态只有本文件是当前权威源。
“角色猜测”必须与“确认知道”区分；CHAPTER_LEDGER 使用 FULL / PARTIAL / MISUNDERSTOOD / CLEARED 表示变化。

<!-- FILE: 07_章节功能与合同协议.md -->

# FILE: 07_章节功能与合同协议.md

# 章节功能与合同协议

协议名：`CHAPTER_FUNCTION_AND_CONTRACT`

目标：防止百万字小说每章都被强迫写成“重大转折 + 不可逆选择 + 真实代价”，造成机械 AI 结构。

## 一、先确定 chapter_function

### PIVOT 重大转折章
必须有：不可逆变化、重要选择、重大后果或代价。

### ADVANCE 推进章
必须有：目标推进、有效阻力、有效状态增量。

### PAYOFF 兑现章
必须有：前置承诺兑现、情绪回报、真实后果。

### RELATION 人物/关系章
必须有：真实互动、认知或关系变化。允许没有外部主冲突。

### RECOVERY 余波/缓冲章
必须有：处理上一事件的身体、心理、资源或关系余波。允许没有新主冲突。

### BRIDGE 转场章
必须有：时间/空间/任务转场，并建立下一阶段必要条件。允许没有重大状态变化。

## 二、合同模板

章节：CH___
chapter_function：
章节目标：
结构功能：
必须继承事实：[]
必须遵守限制：[]
禁止触碰信息：[]
主要场景：[]
核心张力/阻力：
主角主动动作：
必要状态增量：
题材兑现：
必须推进伏笔：[]
章尾功能：
标题方向：

### 功能型附加要求

PIVOT：重要选择 / 不可逆变化 / 后果
ADVANCE：推进对象 / 阻力 / 增量
PAYOFF：兑现对象 / 情绪回报 / 后果
RELATION：互动议题 / 认知差 / 关系变化
RECOVERY：余波来源 / 真实反应 / 恢复或残留
BRIDGE：转场起点 / 终点 / 下一阶段条件

## 三、规则

1. 不强制相邻章节更换冲突引擎；连续追逐、审讯、战斗可合理延续。
2. 不强制每章有不可逆选择或真实代价。
3. “只获得一条线索”若改变策略、认知或关系，可构成有效推进；纯搬运信息不算。
4. 重要胜利必须有合理后果，但后果不必每次都是代价。
5. chapter_function 不是配额，不要求六类轮换。
6. 合同只规定功能和硬边界，不预写全文。

<!-- FILE: 08_章节事实账本.md -->

# FILE: 08_章节事实账本.md

# 章节事实账本 / CHAPTER_LEDGER

本账本是每章确认事实与状态增量的唯一证据记录。它不是当前完整状态库。

## CHLEDGER-CH001

chapter：CH001
formal_version：CH001-R_
title：
chapter_function：
checkpoint_id：
qa_result：PASS
commit_id：

### timeline_delta

start：
current_end：
history_events：
- event_id：TIME-E001
  summary：

### facts

confirmed：
- fact_id：
  proposition：
  evidence：

suspected：
- actor：
  proposition：
  confidence：LOW / MEDIUM / HIGH
  evidence：

disproved：
- proposition：
  evidence：

### state_delta

runtime：
- actor：ACTOR001
  fields_changed：
    location：
    injury：
    stamina：
    mental_state：
    short_term_goal：
    active_action：

relationships_runtime：
- pair：ACTOR001-ACTOR002
  change：
  trigger：

props：
- prop：PROP001
  holder：
  location：
  status：

knowledge：
- secret_or_knowledge：SECRET001
  actor：ACTOR001
  change：FULL / PARTIAL / MISUNDERSTOOD / CLEARED
  detail：

foreshadowing：
- id：F001
  change：OPEN / PROGRESS / CLOSE / APPROVED_ABANDON
  detail：

growth：
- actor：ACTOR001
  stage_change：
  evidence：

scale：
- scale_id：SCALE001
  delta：
  cost：

global_or_volume_or_arc：
- domain：L1 / L2 / L3
  ref：
  delta：

### irreversible_events
- 

### state_apply_plan

只列实际变化的唯一权威源：
- target：L4 / 03 / 04 / 05 / 06 / 成长锁 / 尺度账本 / L1 / L2 / L3 / L0_RETCON_ONLY
  delta_ref：

## 防转述失真

正文中的“怀疑、推测、误解”不得转写为 confirmed。
confirmed 必须有正文证据；suspected 必须保留持有人和置信度。

<!-- FILE: 09_QA问题与修复记录.md -->

# FILE: 09_QA问题与修复记录.md

# QA、Critic 与返修记录

只记录审查和修复动作，不复制章节事实。

## CH001-R1

状态：candidate
critic_mode：LITE / DEEP

### Critic

结论：NO_EFFECTIVE_ISSUE / ISSUE_FOUND
有效问题数量：

#### ISSUE-1
维度：
问题：
位置：
证据：
为什么影响质量：
修复要求：

### Revision

仅在 ISSUE_FOUND 时填写。
新版本：
实际修改：

### Candidate Verify

仅在发生 Revision 时执行。
ISSUE-1：PASS / FAIL

### Checkpoint

Checkpoint ID：
正文版本：
字数：
正文 SHA256：
合同ID：

### Chapter Strong QA

结论：PASS / FAIL
失败错误码：[]

### QA失败修复

新版本：
实际修改：
新 Checkpoint：
重新 QA：

### 提交

chapter_ledger：
commit_id：
commit_status：
formal_version：

<!-- FILE: 10_章节提交事务协议.md -->

# FILE: 10_章节提交事务协议.md

# 章节提交事务协议

协议名：`CHAPTER_COMMIT_TRANSACTION`

目标：解决“正文已晋级但状态未更新”或“状态已更新但 formal_until 未推进”的半提交问题。

这是可恢复逻辑事务，不宣称具备数据库 ACID。

## 一、前置条件

- checkpoint 确定。
- CHAPTER_STRONG_QA = PASS。
- CHAPTER_LEDGER 已生成并通过结构校验。
- state_apply_plan 中每个目标源存在。

## 二、事务文件

保存到：`提交事务/COMMIT_CHxxx_Rx.json`

字段：

```json
{
  "commit_id": "COMMIT_CH001_R2",
  "chapter": "CH001",
  "formal_version": "CH001-R2",
  "ledger_id": "CHLEDGER-CH001",
  "status": "PREPARED",
  "formal_written": false,
  "state_applied": false,
  "route_updated": false,
  "started_at": "",
  "completed_at": ""
}
```

## 三、状态机

`PREPARED`
→ `FORMAL_WRITTEN`
→ `STATE_APPLIED`
→ `ROUTE_UPDATED`
→ `COMMITTED`

### FORMAL_WRITTEN

确定版本写入正文目录；不得更新 formal_until。

### STATE_APPLIED

按 CHAPTER_LEDGER 的 state_apply_plan 将 delta 写入唯一权威源：

- CURRENT_TIME / runtime actor / runtime relation → L4
- HISTORICAL_EVENT → 03
- FORESHADOW → 04
- PROP → 05
- KNOWLEDGE → 06
- GROWTH → 成长锁
- SCALE → 尺度账本
- GLOBAL → L1
- VOLUME → 当前 L2
- ARC → 当前 L3
- L0 → 只能引用已批准 RETCON

### ROUTE_UPDATED

更新 00：formal_until、latest_chapter_ledger、latest_commit_id、next_action 等。

### COMMITTED

事务闭合，才允许 TRIGGER_DISPATCH。

## 四、恢复

协议名：`COMMIT_RECOVERY`

恢复时先读取 latest_commit_id 和 `提交事务/` 中所有非 COMMITTED 事务。

- PREPARED：核验 checkpoint/ledger 后继续。
- FORMAL_WRITTEN：补 state_apply。
- STATE_APPLIED：补 route update。
- ROUTE_UPDATED：校验 formal_until 与 ledger 后标记 COMMITTED。

不得重新生成已存在的章节正文。

## 五、幂等要求

state_apply 必须按 `commit_id + delta_ref` 识别是否已应用。已应用的 delta 不得二次追加。

<!-- FILE: 11_Critic分级审稿协议.md -->

# FILE: 11_Critic分级审稿协议.md

# Critic 分级审稿协议

协议名：`CRITIC_ROUTE`

目标：普通章节快速筛查，关键章节集中深审；禁止为了“显得严格”强行制造问题。

## CRITIC_LITE

默认用于普通章节。

快速检查：

1. 是否有明显节奏问题。
2. 人物是否明显失真。
3. 是否存在无效信息或机械搬运。
4. 推进是否过于顺滑、依赖巧合或模板桥段。
5. 是否出现明显 AI 式表达：动作同义替换堆叠、微表情滥用、万能转折、空泛心理解释、人人说完整逻辑句。

输出：

`NO_EFFECTIVE_ISSUE` 或 `ISSUE_FOUND`

## CRITIC_DEEP

以下条件触发：

- CH001—CH003；
- ARC 开篇；
- ARC 中点变化；
- ARC 高潮/核心 PAYOFF；
- 卷末高潮；
- 上一轮 QA FAIL 章节；
- 10章审计标记高风险章节；
- PLOT_NOVELTY_REVIEW 标记条件通过的核心章；
- 用户明确要求重点复审。

检查：

节奏、人物、信息结构、冲突成立性、情绪、读者预期、章尾、语言自然度、题材兑现、书籍专属机制是否落地。

## 规则

1. critic_review 必须执行，但有效问题允许为0。
2. 有问题才 revision。
3. 无问题直接 checkpoint。
4. 不允许“为了返修而返修”。
5. Critic 不承担时间/物品/认知数据库式校验，那是 CHAPTER_STRONG_QA 职责。

<!-- FILE: 12_章节强QA协议.md -->

# FILE: 12_章节强QA协议.md

# 章节强 QA 协议

协议名：`CHAPTER_STRONG_QA`

目标：每章只拦截本章可可靠判断的硬错误和不可上传级成文问题。

## 前置

只检查已 checkpoint 的确定版本；使用最新 MILLION_WORD_RESUME payload。

## 必查

1. CONTRACT_CORE_MISS：当前 chapter_function 的核心要求是否兑现。
2. TIMELINE_CONFLICT：日期、时辰、顺序、恢复时间、年龄、季节。
3. LOCATION_CONFLICT：瞬移、双地点、交通耗时。
4. PROP_LOCATION_CONFLICT：物品使用违反当前权威状态。
5. PHYSICAL_CONSTRAINT：伤势、体力、年龄、能力边界。
6. SOCIAL_CONSTRAINT：身份、制度、官职、礼制、法律、权限。
7. KNOWLEDGE_LEAK：使用未获得信息。
8. KNOWLEDGE_OVERREACH：不足线索精准猜中真相。
9. KNOWLEDGE_SYNC_ERROR：无交流角色异常同步认知。
10. CHARACTER_BREAK：无触发的人格/决策突变。
11. CAUSAL_GAP：本章因果链缺节点。
12. NUMBER_CONFLICT：年龄、金额、数量、距离、日期。
13. LOCKED_CANON_BREAK：违反 L0。
14. RETCON_RISK：以“其实一直如此”静默覆盖既有事实。
15. BASIC_PROSE_QUALITY：流水账、机械转折、信息堆砌、异常复读、对话失真、段落呼吸严重不达标。
16. TITLE_CHAPTER_MISMATCH：标题与真实记忆点无关或套壳。

## 不在每章完整检查

冲突引擎/章尾/标题模式/语言动作重复 → 10章审计。
成长/尺度/资源/ARC自重复 → ARC审计。
主线停滞/长期伏笔/读者承诺 → 百章审计。
市场老套/AI第一路径 → ARC开写前 PLOT_NOVELTY_REVIEW。

## 结论

PASS / FAIL

FAIL：`revision → new checkpoint → CHAPTER_STRONG_QA`

禁止在旧 checkpoint 静默修改。

<!-- FILE: 13_十章局部趋势审计协议.md -->

# FILE: 13_十章局部趋势审计协议.md

# 每10章局部趋势审计

协议名：`LOCAL_10_CHAPTER_AUDIT`

范围：最近10章正式正文 + CHAPTER_LEDGER。

## 必查趋势

1. CONFLICT_ENGINE_REPEAT：同类冲突是否过密；连续剧情合理延续不误判。
2. HOOK_REPEAT：章尾悬念模板重复。
3. TITLE_PATTERN：长度、句式、语法、悬念模式过度统一。
4. LANGUAGE_ACTION_REPEAT：高频动作、微表情、转折词、句尾、万能描述。
5. EMOTIONAL_CURVE_FLAT：连续同一情绪，无释放/转换。
6. SHORT_FORESHADOW_DEBT：现场计算伏笔距最后推进章数，检查新增失控和30—50章未推进风险。
7. GENRE_PAYOFF_LOCAL_MISS：近期是否仍兑现题材核心体验。
8. AI_PRODUCTION_PATTERN_LOCAL：是否出现“每章同长度、同冲突步数、同钩子强度、同反应模板”的批量生产感。

## 派生数据

伏笔风险使用：`formal_until - last_progress_chapter` 现场计算，不写回04。

## 输出

只列趋势问题、证据章节范围和最小必要修复。

PASS / CONDITIONAL_PASS / FAIL

审计后滚动 L4 并生成 STATE_SNAPSHOT。

<!-- FILE: 14_卷末收敛协议.md -->

# FILE: 14_卷末收敛协议.md

# 卷末收敛协议

协议名：`VOLUME_CONVERGENCE`

每卷结束只生成两个核心产物。

## VOL_CANONICAL_LEDGER

回答：这一卷永久发生了什么？

包含：
- 时间范围；
- 主线因果链；
- 不可逆事件；
- 已关闭伏笔及答案；
- 重要确认事实；
- 核心人物关键成长；
- 世界格局、制度、资源尺度变化；
- RETCON 引用。

不保存下一卷实时伤势等临时状态。

## NEXT_VOLUME_SEED

回答：下一卷开局必须继承什么？

包含引用或当前状态：
- 活跃人物 L4 状态；
- 关键物品；
- 当前人物认知；
- 开放伏笔；
- 当前关系温度；
- 当前资源和尺度；
- 当前大主线；
- 下一卷初始风险。

## 收敛动作

1. 当前 L2 标记 CLOSED。
2. 当前 ARC 已完成审计和新意回顾。
3. 旧 L4 封存。
4. 用 NEXT_VOLUME_SEED 创建新 L2/L4。
5. 历史卷细状态退出日常 Resume。
6. 生成 FULL_RECOVERY_PACKAGE。
