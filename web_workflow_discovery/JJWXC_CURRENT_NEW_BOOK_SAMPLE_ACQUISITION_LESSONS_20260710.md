# 2026-07-10 晋江当前新书样本获取：真实问题与经验

## 0. 文档定位

这是一次真实执行中产生的流程证据，不是理论优化建议。

- 日期：2026-07-10
- 分支：`web-newbook-female-20260710`
- 基线：当前 2.2-LTS 隔离快照
- 目的：给后续 Codex 在合并/复盘本分支时执行 `MATERIAL_GAP_CHECK`
- 禁止：仅凭本案例直接修改 LTS；必须先判断是否属于 `REAL_FAILURE_CASE` / `PLATFORM_CHANGE`，以及能否通过修改现有协议而非新增流程解决。

## 1. 真实失败案例

### 用户目标

用户要求：新开一本女频文，先观察晋江当前新书榜最热方向，再基于热方向加入创新。

流程按 2.2-LTS 正常进入：

`MARKET_OPPORTUNITY_SCAN -> SAMPLE_COVERAGE_CHECK -> SAMPLE_SELECTION_REQUEST`

当前共享 KB 对晋江女频结构能力覆盖较高，但缺少 2026-07 当前新书信号，因此判定需要少量新鲜样本。

### 首次执行路径

1. 从晋江当前新书榜真实扫描 67 条榜单记录。
2. 筛出原创 + 言情 + 女主视角 33 本。
3. 识别三个机会方向：年代/生活资源翻转、强关系钩子、高概念女主机制。
4. 选 4 个样本职责。
5. 每个职责给 1 本主样本 + 5 本替代样本。
6. 用户尝试使用 SoNovel 搜索。

### 失败结果

用户反馈：所列主样本和备选样本在 SoNovel 中一本都搜不到。

这是可复现的真实获取失败：

- 榜单和书籍详情经晋江公开客户端榜单/详情接口验证真实存在；
- 失败不是书名臆造、作者名错误或用户搜索操作明显错误；
- 问题发生在“近期在榜新书”与第三方聚合下载工具的收录时滞/覆盖之间；
- 继续机械增加备选书只会增加用户人工搜索成本，不能解决来源职责冲突。

## 2. 现有 2.2-LTS 哪个地方暴露出边界

`SAMPLE_SELECTION_REQUEST` 当前默认获取模型是：

> 需要新样本 -> 给用户具体书名 -> 用户合法获取并上传文本。

协议已经允许“只有部分文本则标记 SAMPLE_PARTIAL 并降低置信度”，但没有明确规定：

> 当任务只是补“当前市场新鲜度/开篇趋势信号”，且完整新书正文难以合法取得时，是否可以先尝试目标平台官方公开免费章节窗口，并把证据用途严格限制为开篇/早期承诺，而不是继续让用户盲搜整本 TXT。

因此问题不是四层拆书协议完全无法处理部分文本；真正缺口更接近“样本获取策略和证据职责路由没有显式化”。

## 3. 已验证的替代方案

本次在隔离分支做了只读验证：

1. 读取晋江官方公开章节目录元数据；
2. 仅选择目录中明确 `isvip=0` 的免费章节；
3. 仅调用公开 `chapterContent`；
4. 不请求 VIP 章节下载接口；
5. 不传 token；
6. 不走解密路径；
7. 不把免费章节冒充完整样本；
8. 原始章节正文不作为共享 KB/Main 的永久知识权威保存。

结果：4 个样本职责全部取得连续开篇免费窗口。

- 《千禧年，拆迁分了十栋楼！》—作者：夜晚与星空：15 章
- 《六零之成了卷王的妹妹》—作者：长欣：17 章
- 《纯白乌鸦》—作者：春风榴火：15 章
- 《蓄意上位[先婚后爱]》—作者：金裕：14 章

全部完整覆盖 CH001—CH010。

证据审计：`market-research/JJWXC_PARTIAL_EVIDENCE_WINDOW_AUDIT_20260710.json`

## 4. 为什么这次免费章节够，但不能泛化成“免费章节永远够”

### 本次样本职责

本次缺口是：

`CURRENT_JJWXC_2026_07_OPENING_AND_EARLY_PROMISE_SIGNAL`

要回答的问题是：

- 当前在榜新书书名/简介承诺什么；
- 第一章如何抓人；
- 前三章如何暴露核心危机或关系机制；
- CH001—CH010 如何兑现第一次承诺；
- 章尾链如何维持前期阅读；
- 年代资源、家庭角色、非人规则、公开/私人关系机制如何启动。

2.2-LTS `OPENING_DEEP_TEARDOWN` 本身要求精读 CH001—CH010，因此连续 10 章以上的真实公开开篇窗口可以支持这一职责。

### 明确不能支持的职责

当前 14—17 章窗口不能支持：

- 完整 `EARLY_ARC_TEARDOWN CH001—CH030`；
- 中期留存判断；
- 第一次大地图/身份升级定位；
- mid_stage / late_stage；
- 完整 lifecycle_model；
- 结局收束；
- 全书高频重复模式统计。

因此必须标记：

`SAMPLE_PARTIAL`

而不是：

`COMPLETE`

并且结构化档案中的 unavailable 字段必须保持未知/未审，不得用简介、目录标题或模型猜测补齐。

## 5. 临时采集器暴露出的一个具体门槛错误

本次临时采集器为了自动切换备选，曾设置：

`MIN_FREE = 8`

但 2.2-LTS 的 `OPENING_DEEP_TEARDOWN` 明确要求 CH001—CH010。

因此：

- 8—9 章不能宣称“完整 opening deep teardown ready”；
- 本次没有形成错误结果，因为最终 4 本实际取得 14、15、15、17 章；
- 未来正式工具/协议若采用公开免费窗口，应将“完整开篇深拆门槛”设为至少 10 个连续、可用的开篇章节；
- 只有 1—9 章时仍可作为更弱的 `MARKET_SURFACE_SCAN + PARTIAL_OPENING_SIGNAL`，但必须降低置信度并明确缺失 CH。

这是本次执行中发现的真实质量门禁问题，应进入 Codex 的 `MATERIAL_GAP_CHECK` 证据。

## 6. 建议 Codex 明天评估的最小改法

优先修改现有协议，不新增独立大流程。

候选修改点：

### A. `SAMPLE_SELECTION_REQUEST` 增加“获取策略按样本职责分流”

当满足以下条件：

- `STRUCTURE_COVERAGE = HIGH`；
- `GENRE_COVERAGE = HIGH`；
- 主要缺口是 `FRESHNESS` 或 current trend signal；
- 目标平台存在合法公开免费正文窗口；

则在要求用户人工下载整本前，可以先评估：

`OFFICIAL_PUBLIC_FREE_EVIDENCE_WINDOW`

并记录来源边界。

### B. 将“文本完整度”与“样本职责”绑定

建议明确：

- 元数据/目录/简介：`MARKET_SURFACE_SCAN`
- 连续 CH001—CH009：`PARTIAL_OPENING_SIGNAL`
- 连续 CH001—CH010 及以上：可执行完整 `OPENING_DEEP_TEARDOWN`
- 连续 CH001—CH030 及以上：可执行 `EARLY_ARC_TEARDOWN`
- 只有存在全书可索引证据或足够生命周期窗口：才允许生成完整 `lifecycle_model`

这不是降低四层拆书标准，而是让不同职责使用不同证据门槛。

### C. `SAMPLE_PARTIAL` 必须带 `evidence_scope`

仅有 `SAMPLE_PARTIAL` 太粗。

建议至少允许记录：

- `MARKET_SURFACE_ONLY`
- `PARTIAL_OPENING_SIGNAL`
- `OPENING_DEEP_TEARDOWN_READY`
- `OPENING_AND_EARLY_PROMISE`
- `EARLY_ARC_READY`
- `FULL_LIFECYCLE_EVIDENCE_READY`

Codex 需要判断这是新增长期维护字段是否值得；若不值得，可用已有 `sample_duty + teardown_status + source_ref` 表达，避免新增同步源。

### D. 用户人工成本门禁

当第一批主样本 + 大量同职责备选均因同一来源覆盖问题不可得时，不应继续无限加书名。

建议触发：

`SAMPLE_ACQUISITION_ROUTE_REVIEW`

注意：这可以只是 `SAMPLE_SELECTION_REQUEST` 内部条件分支，不一定新增协议。

先问：

- 是书不存在？
- 是第三方工具收录时滞？
- 是付费/权限问题？
- 是否有官方公开免费证据窗口？
- 是否可以换“同职责、可取得”的非当日样本？

避免把用户变成手工搜索器。

## 7. 不建议做的事

1. 不应把“官方免费 10 章”默认替代完整拆书。
2. 不应因为这次晋江接口可用，就假设所有平台都有等价公开接口。
3. 不应在共享 KB 中把四本标成 COMPLETE。
4. 不应生成 mid_stage / late_stage / lifecycle_model 的猜测字段。
5. 不应把免费章节正文直接合并到 Main 或共享 KB 作为永久内容资产。
6. 不应加入 VIP/token/decryption 获取逻辑。
7. 不应为了自动化删除用户合法上传完整样本的路径；完整文本仍然是高质量四层拆书最佳输入。

## 8. 本次案例对 MATERIAL_GAP_CHECK 的初步映射

### EFFICIENCY

真实失败：用户面对 24 个书名仍一本搜不到；继续加备选会重复无效人工搜索。

### QUALITY

真实风险：若把 8—9 章误判为完整 opening deep teardown ready，会直接低于 CH001—CH010 协议门槛。

### CREATIVITY / MARKET_REUSE

当前榜单信号需要新鲜证据，但完整新书样本往往最难快速取得；缺少职责化部分证据路由，会迫使系统在“用旧 KB”与“要求用户找整本新书”之间二选一。

### LONG_RUN / AUTHORITY

必须防止 PARTIAL 样本污染完整生命周期知识，尤其不能伪造 mid/late-stage 结论。

## 9. 给 Codex 的结论

请不要机械合并今天的临时采集脚本为正式 LTS 功能。

请先执行 `MATERIAL_GAP_CHECK`：

1. 把 SoNovel 对当前晋江新书 24 个候选均不可得视为 `REAL_FAILURE_CASE` 证据；
2. 把 `MIN_FREE=8` 与 `CH001—CH010` 协议不一致视为真实质量门禁证据；
3. 评估是否仅修改 `SAMPLE_SELECTION_REQUEST` / `MARKET_SAMPLE_TEARDOWN` 的获取与 evidence scope 规则即可；
4. 优先最小变更，不新增平行权威源；
5. 若决定升级 LTS，在同一事务更新 workflow 和 CURRENT.json；
6. 若现有字段已足够表达职责化部分样本，则返回 `NO_MATERIAL_OPTIMIZATION_FOUND` 对字段扩展建议，但仍可修正“8 章门槛”和人工盲搜路由。
