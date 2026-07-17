# 小说生产系统全局流程与冗余审计（2026-07-17）

## 结论

当前系统不能视为“全链路一致”。发现 4 个 P0、9 个 P1 和若干冗余/冲突文件。`《全县等死，我把死县救活了》`应暂停 CH005，先完成流程闭环与当前项目复验。

## P0：必须先修复

### P0-01 新增全书规划门禁未进入唯一有效规则集

已存在：
- `workflow/v2.2-LTS/WORKFLOW_NEW_BOOK_HUMAN_CONFIRMED_MASTER_PLAN_GATE_20260717.md`
- `workflow/v2.2-LTS/NEW_BOOK_MASTER_PLAN_GATE.json`
- `workflow/v2.2-LTS/NEW_BOOK_MASTER_PLAN_LOCK.template.json`
- `workflow/v2.2-LTS/EFFECTIVE_RULESET_ADDENDUM_20260717_MASTER_PLAN_GATE.json`

但 `CURRENT.json` 仍指向 `V2_2_LTS_EFFECTIVE_RULESET_20260715_V9`，`EFFECTIVE_RULESET.json` 未纳入上述文件，`PROTOCOL_GATE_BINDINGS.json` 的 `NEW_BOOK_BOOTSTRAP`、`PROJECT_PRODUCTION_PREFLIGHT`、`CHAPTER_FUNCTION_AND_CONTRACT` 也未绑定该门禁。

影响：规则文件虽然存在，但新的执行器只读取 `CURRENT.json -> EFFECTIVE_RULESET.json` 时可能完全不知道该规则。

### P0-02 目录标准与生产预检脚本互相矛盾

目录标准要求：
- `L1_卷层/`
- `L2_线路层/`
- `L3_章层/`
- `工程元数据/市场引用/`

但正式预检脚本仍检查：
- 根目录 `L1_全书主状态.md`
- `L2_分卷状态/`
- `L3_ARC状态/`
- 根目录 `市场引用/PROJECT_MARKET_SLICE.json`

这些旧路径已被目录标准声明为废弃路径。按新模板建立的项目会被旧预检脚本判失败。

### P0-03 当前项目的“PASS预检”不是正式运行时输出

`工程元数据/PRODUCTION_PREFLIGHT.json` 手工写成 `PASS_FOR_CH004_PREWRITE`，但正式脚本实际要求的多项条件未满足：
- 缺少 `EFFECTIVE_RULESET_LOAD_RECEIPT.json`
- 缺少 `CHAPTER_LENGTH_CONTRACT.md/json`
- `CREATIVE_CRAFT_PROFILE.json` 不符合正式模板字段
- `07_章节功能与合同协议.md` 缺少合并合同字段
- `PROJECT_MARKET_SLICE.json` 路径/文件缺失
- `PROJECT_LAYOUT.json` 未声明 `p0_reference_policy`
- L1/L2/L3 路径与脚本要求不一致

影响：现有 PASS 不能作为机器门禁证据。

### P0-04 CH001—CH004 未完成正式晋级证据链

未发现本项目的：
- 当前正文 Blob 绑定的 P0 数值清单
- P0 语义复核
- 长度门禁结果
- READY_PROMOTION 当前 Blob 凭证
- `提交事务/COMMIT_CHxxx_Rx.json`

现有 `CHxxx_STRONG_QA_20260717.json` 是人工摘要式检查，不能替代机器证据。因此当前状态应描述为“正文文本已存在 CH001—CH004，但 canonical READY 尚未复验”，而不是完整正式晋级完成。

## P1：状态与注册同步问题

1. `CURRENT.json` 未登记 `dead-county-revival-001`，更新时间仍为 2026-07-15。
2. `workflow/PROJECT_REGISTRY.json` 未登记该项目，恢复和发现可能失败。
3. `00_PROJECT.json` 仍显示当前正式章节 CH003、下一步建立 CH004。
4. `工程元数据/PROJECT_MANIFEST.json` 仍显示 CH002 进行中，并引用已删除的 `全书总纲/八卷总纲_方案二_从一县改变天下.md`。
5. `QUALITY_GATE_REGISTRY.json` 只记录 CH001—CH003，下一章仍为 CH004。
6. `SOURCE_CONTAMINATION_AUDIT_REGISTRY.json` 和 `CREATIVE_CRAFT_AUDIT_REGISTRY.json` 均只到 CH003。
7. `PUBLICATION_PROFILE.json` 仍写“正文仅完成前三章”。
8. CH004 合同状态仍为 `READY_TO_WRITE`，且缺少后来新增的规划锁绑定字段。
9. `LAYOUT_NORMALIZATION_RECEIPT.json` 只记录保留 CH001—CH003，并称旧目录“后续迁入归档”，与实际已删除/迁移状态不一致。

## 事实账本与状态层问题

- `workflow.json` 规定新章节事实账本为 `章节事实账本/CHxxx.json`。
- 当前项目使用 `CH001_CH003_FACT_LEDGER.md` 与 `CH004_FACT_LEDGER.md`。
- 应迁移为 CH001.json、CH002.json、CH003.json、CH004.json；旧聚合文件归档，不应继续作为默认事实权威。
- `状态快照/CH004_POST_STATE_20260717.md` 与 `L4_热状态/HOT_CH001_CH010.md` 不是冗余：前者是历史快照，后者是当前热状态，应同时保留。

## 冗余或冲突文件

### 应归档/删除

1. `工程元数据/PROJECT_MANIFEST.json`
   - 与 `00_PROJECT.json`、`00_作品总控.md`、`MASTER_PLAN_LOCK.json` 职责重叠。
   - 内容严重过期，引用失效路径。

2. `大纲/CH001_CH030_商业主线规划.md`
   - 与锁定的 `L1_卷层/VOL01_死县九十日.md` 冲突。
   - 旧文件将首次复核放在 CH030，新锁定规划放在 CH035。

3. `workflow/v2.2-LTS/EFFECTIVE_RULESET_ADDENDUM_20260717_MASTER_PLAN_GATE.json`
   - 在规则正式并入 `EFFECTIVE_RULESET.json` 后应转为迁移凭证或删除。
   - 不应长期与唯一有效规则清单并列，避免“双权威”。

4. `scripts/candidate_quality_runtime/`
   - 与 `scripts/novel_quality_runtime/` 存在同名候选运行时脚本。
   - 当前有效规则只应指向 canonical runtime；候选目录若无测试用途应归档，若保留必须明确 `NON_CANONICAL_EXPERIMENTAL`。

5. `检查点/CHxxx_STRONG_QA_*.json`
   - 强QA证据按成熟项目惯例位于 `audits/`；`检查点/`应保存阶段恢复/晋级结果。
   - 现有文件可归档或迁入 audits，但不得继续与正式机器 QA 混用。

### 必要分层，不属于冗余

- `全书总纲.md` 与 `L1_卷层/VOLNN_*.md`：总纲与逐卷执行层。
- `MASTER_PLAN_LOCK.json` 与 `HUMAN_MASTER_PLAN_DECISION_*.json`：机器锁与人工事实凭证。
- `00_作品总控.md`、`00_PROJECT.json`、`PROJECT_LAYOUT.json`：分别承担故事/流程路由、传输发布绑定、物理目录解析。
- `状态快照/` 与 `L4_热状态/`：历史状态与当前状态。
- 空目录 README：Git 不保存空目录，README 占位符合目录标准，不应视为冗余。

## 规划门禁自身的问题

1. 规则已要求章节合同绑定规划，但没有运行时校验脚本。
2. 目录标准未把 `MASTER_PLAN_LOCK.json` 列入必备工程文件。
3. 正式预检没有检查人工决策凭证、8卷文件完整性、章节覆盖连续性、目标字数完整性。
4. 尚未定义规划文件修改后的 Blob/SHA 校验，无法可靠识别“无人工凭证的静默修改”。
5. “字数”与“中文字符数”混用：卷规划使用“字”，章节合同使用 `target_length_chinese_chars`，应由统一长度合同定义唯一指标。

## 推荐修复顺序

1. 统一目录标准与正式预检脚本，并补回归测试。
2. 将全书规划门禁正式并入 EFFECTIVE_RULESET、CURRENT、workflow.json 和 PROTOCOL_GATE_BINDINGS。
3. 增加 master-plan 机器校验器，校验人工凭证、卷文件、310章连续覆盖、目标长度和文件 Blob。
4. 更新 CURRENT 与 PROJECT_REGISTRY，登记当前项目。
5. 对当前项目运行真实 production preflight。
6. 将 CH001—CH004 重新执行 current-blob P0、来源审计、创作审计、READY_PROMOTION 和提交事务。
7. 原子同步总控、项目状态、质量注册表、来源注册表、创作注册表、事实账本、快照与热状态。
8. 归档冲突和冗余文件。
9. 全部通过后才建立 CH005 合同。

## 当前建议状态

`GLOBAL_WORKFLOW_REMEDIATION_REQUIRED`

在上述 P0 修复和 CH001—CH004 复验完成前，不应继续 CH005 正文生产，也不应宣称当前项目已通过完整 v2.2-LTS 正式门禁。

## 修复状态

上述问题已由`GLOBAL_WORKFLOW_CLOSURE_AUDIT_20260717.json`逐项复验关闭。后续以闭环审计JSON为当前状态权威，本文件保留为问题发现历史。
