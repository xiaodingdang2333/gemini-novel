# Market-KB 全库检索、复用与防重复拆书政策

## 目标

每次新书进入 P3 前，必须证明：已有拆书经验已经被完整检索、相关经验已经被实际考虑、新拆书确实来自知识缺口，而不是因为执行器忘记旧样本或没有查到旧资料。

## 固定顺序

`P1 → SAMPLE_COVERAGE_CHECK → 全结构化KB索引遍历 → KB_RETRIEVAL_RECEIPT → KB_REUSE_OR_GAP_DECISION → 必要时新增/增量拆书并KB_BATCH_MERGE → 再次检索当前快照 → 三路创意 → KB_CONSUMPTION_RECEIPT → P3`

## 全库遍历的含义

全库遍历指机器扫描所有当前可用的结构化知识源：03—10聚合库、incremental增量知识、标准化单书 `BOOK_TEARDOWN.json` 中的 `knowledge_atoms`。遍历结果绑定确定性 `index_snapshot_sha256`。

**不允许**为了证明全库遍历而把所有样本全文重新注入模型。原文只作为拆书证据；新书规划只读取检索命中的抽象知识条目及其防抄边界。

## 复用优先

对本书所需职责逐项判断：开篇、故事发动机、人物/关系、资源/升级、长篇生命周期、目标平台等。

- `REUSE_EXISTING`：已有知识足够，直接复用原子规律；
- `PARTIAL_GAP_INCREMENTAL`：旧知识部分够，补特定窗口/新增章节/特定问题；
- `NEW_SAMPLE_REQUIRED`：当前库确实没有承担该职责的有效知识，才允许选新样本。

不能因为“这本书看起来很像当前题材”就自动重复全文拆书。

## 防重复拆书

选择新全文样本前必须扫描**全部当前样本注册表**：

- `market-kb/01_SAMPLE_REGISTRY.json`：foundation 样本；
- `market-kb/13_INCREMENTAL_SAMPLE_REGISTRY.json`：foundation 之后所有已合并增量样本。

两张表共同构成防重复发现面，不能只查其中一张。

- 同书同内容已完整拆：`BLOCK_DUPLICATE_FULL_TEARDOWN`；
- 同书有新增章节或新版本：`SAMPLE_INCREMENTAL_UPDATE_ONLY`；
- 两张注册表均无匹配且确实对应知识缺口：才允许 `NEW_FULL_TEARDOWN_ALLOWED`。

新增 KB 增量事务只要引入了新样本，就必须同步登记到 `13_INCREMENTAL_SAMPLE_REGISTRY.json`，否则该事务不视为防重复闭环完成。

## P3 知识消费

每个 P3 候选方向必须列出真正使用的 `knowledge_id`、用于解决什么问题、如何功能化改造；不能只写“参考拆书库”。

检索结果中的所有高相关条目必须满足二选一：

1. 被某个方向实际消费；或
2. 在 `rejected_high_relevance` 中说明不用的原因，例如与原创核心冲突、题材不适配、会导致模板化、平台角色不匹配。

所有 P3 候选合计至少实际消费 3 个不同 `knowledge_id`。如果连 3 个有效知识都找不到，应优先判定存在知识覆盖缺口，而不是空写消费回执。

## 单书拆书新标准

新增结构型全文拆书必须符合 `market-kb/BOOK_TEARDOWN.schema.json`，同时生成 `SOURCE_QUALITY_MAP`。只有市场榜单、简介和荣誉页只能形成市场信号，不得冒充开篇/生命周期全文拆书。

来源存在拼书、错章、重复或随机污染时，必须标成 `PARTIAL_VERIFIED_WINDOWS`；只有 `SOURCE_QUALITY_MAP.overall_status=CLEAN_FULL_TEXT` 才能宣称全文验证。

## 防抄

知识消费只允许功能规律进入新书规划；禁止把样本专名、特有人物关系、连续事件链、独特机制组合、原句或受保护正文注入创作上下文。