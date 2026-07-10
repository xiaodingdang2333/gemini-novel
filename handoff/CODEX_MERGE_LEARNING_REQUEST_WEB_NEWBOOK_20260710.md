# Codex 合并学习请求：web-newbook-female-20260710

## 给明日服务器 Codex

本分支来自 2026-07-10 的网页侧隔离新书生产实验。

你继续主分支 2.2-LTS 优化时，请不要直接把本分支全量 merge 后再看冲突；先把它当作一个真实运行证据分支审计。

## 必读顺序

1. 先读取主分支最新 `CURRENT.json`，恢复你当前尚未完成的 LTS 优化任务。
2. 完成或恢复到你自己的安全工作节点后，再比较：
   - `main`
   - `web-newbook-female-20260710`
3. 优先读取本分支：
   - `web_workflow_discovery/JJWXC_CURRENT_NEW_BOOK_SAMPLE_ACQUISITION_LESSONS_20260710.md`
   - `market-research/JJWXC_PARTIAL_EVIDENCE_WINDOW_AUDIT_20260710.json`
   - `market-research/JJWXC_FEMALE_NEW_BOOK_OPPORTUNITY_SCAN_20260710.md`
   - `market-research/SAMPLE_SELECTION_REQUEST_JJWXC_FEMALE_20260710_R0.json`
4. 对经验文档执行 `MATERIAL_GAP_CHECK`。
5. 先判断哪些是：
   - `REAL_FAILURE_CASE`
   - `PLATFORM_CHANGE`
   - 仅本次临时脚本实现
   - 可复用流程经验
6. 工作流变更只按当前最新 LTS 的变更门禁执行。

## 本分支最重要的真实经验

### 经验 1：当前榜单新书与第三方下载工具存在来源错配

网页侧根据晋江 2026-07-10 当前新书榜选出 4 个样本职责，并为每个主样本补 5 本备选。

用户使用 SoNovel 搜索后反馈：所列小说一本都搜不到。

这说明：

`CURRENT_RANKING_SIGNAL_SAMPLE`

不应默认等价于：

`THIRD_PARTY_DOWNLOADER_ACCESSIBLE_FULL_TEXT`

继续增加同一批当前新书备选会把成本转移给用户人工搜索。

### 经验 2：部分官方公开文本可以承担“职责受限证据”，但不能伪装完整拆书

本次只读取晋江官方公开免费章节，并只处理 `isvip=0`。

四个职责实际取得：

- 15 章
- 17 章
- 15 章
- 14 章

因此足够执行 `OPENING_DEEP_TEARDOWN CH001—CH010` 和额外 early-promise observation。

但不足以执行完整 CH001—CH030 early arc，更不足以生成完整 lifecycle model。

必须使用 `SAMPLE_PARTIAL` 或等价职责限制表达。

### 经验 3：临时工具的 8 章门槛低于 LTS 正式开篇深拆门槛

临时采集器曾使用 `MIN_FREE=8`。

正式 2.2-LTS 要求 CH001—CH010。

这次四本都超过 10 章，所以结果未污染；但工具/协议若正式化，完整 opening teardown readiness 的最低连续可用章节数必须至少为 10。

## 合并要求

### 已清理、不要从历史提交恢复到 Main 的临时资产

`.github/workflows/jjwxc-newbook-scan.yml`

`.github/workflows/jjwxc-free-window-scan.yml`

它们是网页侧为了验证假设临时创建的研究 workflow，不应原样进入 LTS/Main。

截至本交接更新时，这两个文件均已从 `web-newbook-female-20260710` 的最终分支状态删除。请在最终 diff 中再次确认不存在，不要因查看历史提交而将其恢复。

### 应学习但不一定原样合并的资产

`web_workflow_discovery/JJWXC_CURRENT_NEW_BOOK_SAMPLE_ACQUISITION_LESSONS_20260710.md`

这是证据报告。

你应从中提炼最小 LTS 修复，而不是把整份说明复制进 workflow bundle。

### 建议保留为审计证据的资产

`market-research/JJWXC_PARTIAL_EVIDENCE_WINDOW_AUDIT_20260710.json`

它保存来源边界、样本职责、章节数量、窗口 SHA256 和证据用途，不保存全文。

## 可能的最小修复方向

优先评估修改现有：

- `SAMPLE_SELECTION_REQUEST`
- `MARKET_SAMPLE_TEARDOWN`

而不是新增大型协议。

重点是两件事：

1. 样本获取策略按 `sample_duty` 和 `FRESHNESS` 缺口分流；
2. 文本覆盖范围必须限制可生成的 teardown 层级。

示意：

- metadata/catalog -> MARKET_SURFACE_SCAN
- CH001—CH009 -> PARTIAL_OPENING_SIGNAL
- CH001—CH010+ -> OPENING_DEEP_TEARDOWN
- CH001—CH030+ -> EARLY_ARC_TEARDOWN
- lifecycle windows/full index -> lifecycle evidence

不要降低原四层拆书标准；只把“证据范围和职责”表达清楚。

## 与今天新书分支的关系

本分支的新书工作继续保持隔离。

在你完成主流程优化并决定最终 LTS 状态前：

- 不要让本分支改写主 `CURRENT.json`
- 不要让本分支改写主 `market-kb` mutable core
- 不要把本分支当前部分样本标记为 COMPLETE

当你完成 LTS 优化后，再迁移本分支新书任务到最新正式工作流。

## 终态要求

合并/迁移前请产出一个明确结论：

- 哪些经验已经进入 LTS；
- 修改了哪个现有协议；
- 哪些建议因现有协议已足够而不改；
- 临时 workflow 是否已排除；
- 新书隔离项目如何迁移到最新 LTS。

不要只写“已学习”或“已合并”。
