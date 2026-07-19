# 新书人工确认全书规划硬门禁

状态：MANDATORY_OVERLAY
生效范围：所有新书立项、旧书重开大纲以及尚未建立锁定总纲的项目。

本门禁优先于基础流程包中任何“先生成最终发布资料、后锁定总纲”的旧顺序描述。

## 一、核心规则

任何新书在创建CH001章节合同或正文之前，必须先完成“多方案规划—人工选择—规划固化—生产锁定”。不得先写正文，再补大纲。

## 二、强制顺序

1. 完成市场与来源隔离研究。
2. 一次提供至少2个、建议3个全书方案供人工比较。
3. 每个方案必须明确：
   - 总卷数与各卷名称；
   - 预计总章节数与总字数；
   - 每卷章节范围、卷目标、主要矛盾、卷末成果；
   - 每一章大概讲什么；
   - 每章目标字数或字数区间；
   - 主线、重要人物和感情线进入节奏；
   - 主要风险、续写空间与终局。
4. 人工明确选择一个方案，或提出修改后再确认。
5. 将确认结果写入项目标准目录：
   - `00_作品总控.md`：记录锁定方案ID、规模与人工确认状态；
   - `全书总纲.md`：记录全书卷级路线；
   - `L1_卷层/VOLNN_卷名.md`：记录该卷逐章规划和目标字数；
   - `工程元数据/MASTER_PLAN_LOCK.json`：记录人工确认凭证、文件引用和锁定范围；
   - `audits/HUMAN_MASTER_PLAN_DECISION_YYYYMMDD.json`：保存人工选择事实。
6. 只有上述文件齐全且状态为`HUMAN_CONFIRMED_LOCKED`，才允许建立CH001章节合同。

## 二点五、最终发布资料派生门禁

账号、平台和作者名可以在选题确定后先确认，但这只绑定发布身份，不代表最终发布资料已经获批。

在全书方案达到 `HUMAN_CONFIRMED_LOCKED` 之前，下列内容只能标记为 `CANDIDATE_DRAFT_ONLY`：

- 最终书名；
- 最终平台标签；
- 最终简介；
- 主角展示位；
- 封面提示词；
- 封面成品。

它们不得被标记为 `PUBLICATION_SETUP_READY`，不得用于平台建书、上传或占位，也不得在总纲锁定后未经复核直接沿用。

`TOMATO_PUBLICATION_SETUP` 必须从当前锁定总纲派生最终发布资料，并验证：

- `HUMAN_DECISION_RECEIPT`：存在用户明确选择全书方案的事实凭证；
- `MASTER_PLAN_LOCK`：状态为 `HUMAN_CONFIRMED_LOCKED`；
- `LOCKED_MASTER_PLAN_DERIVATION_RECEIPT`：最终书名、标签、简介、主角展示位和封面视觉均能追溯到锁定总纲；
- `PUBLICATION_SETUP_RECEIPT`：最终发布字段已经完成并经用户确认；
- 封面提示词必须基于锁定主线、关系承诺和核心视觉重新展示，只有用户明确批准后才能生成封面。

缺少任一项时，状态必须为 `BLOCKED_PUBLICATION_BEFORE_MASTER_PLAN_LOCK`，不得生成或上传最终发布资料。

## 三、写作期强制执行

每章写作前必须依次读取：

`00_作品总控.md` → `全书总纲.md` → 当前`L1_卷层/VOLNN_*.md` → 当前线路/热状态 → 对应章节规划。

章节合同必须包含：
- `master_plan_lock_ref`
- `volume_plan_ref`
- `planned_chapter_id`
- `planned_chapter_summary`
- `planned_target_length`
- `plan_alignment_status`

若章节合同与锁定规划不一致，状态必须为`BLOCKED_PLAN_DEVIATION`，不得写正文。

## 四、修改权限

锁定后，模型、服务器worker、脚本或其他执行者均不得自行改变：
- 总卷数；
- 总章节规模；
- 卷边界；
- 核心剧情走向；
- 已规划章节的主要任务；
- 主要人物与感情线进入顺序；
- 终局方向。

只有用户明确提出修改，且生成新的人工变更凭证后，才能更新规划。修改必须写入：
- `audits/HUMAN_MASTER_PLAN_CHANGE_YYYYMMDD_NN.json`
- `工程元数据/MASTER_PLAN_LOCK.json`
- 受影响的总纲、卷层和章节合同。

不得以“写作需要”“节奏优化”“临场创意”作为静默偏离理由。局部场景、对话、线索表现形式可在不改变章节主要任务与因果结果的范围内创新。

## 五、失败关闭

下列任一情况必须阻断新章节生产或最终发布资料生成：
- 未提供多个方案供人工选择；
- 没有人工明确确认；
- 缺少逐卷或逐章规划；
- 缺少目标字数；
- 当前章节不在卷层文件中；
- 章节合同未引用锁定规划；
- 规划文件被修改但没有人工变更凭证；
- 正文核心事件偏离规划且未获人工批准；
- 总纲未锁定却生成、复用或上传最终标签、简介、主角展示位、封面提示词或封面。

错误码：`NEW_BOOK_MASTER_PLAN_GATE_BLOCKED`、`HUMAN_PLAN_DECISION_MISSING`、`CHAPTER_PLAN_ALIGNMENT_FAIL`、`UNAUTHORIZED_MASTER_PLAN_CHANGE`、`BLOCKED_PUBLICATION_BEFORE_MASTER_PLAN_LOCK`。

## 六、旧项目触发

旧项目下一次续写前，如缺少逐章卷层规划，应先补齐并取得人工确认；已有正式正文不因补规划而自动改写，但后续章节必须从锁定规划继续。
