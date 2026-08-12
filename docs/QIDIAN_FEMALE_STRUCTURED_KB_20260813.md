# 起点女频结构化拆书增量审计｜2026-08-13

本批在新 `BOOK_TEARDOWN + SOURCE_QUALITY_MAP` 标准生效后处理 7 个用户提供样本：

- 《秩序游戏》南月知清
- 《逆霖》希行
- 《御兽从零分开始》给我加葱
- 《天灾第十年跟我去种田》南极蓝
- 《宋檀记事》荆棘之歌
- 《被夺一切后我成了仙道魁首》盛唐无夜
- 《伪像报告》须尾俱全

所有源均经过章节连续性与污染窗口检查；本批没有任何一本被宣称为 `CLEAN_FULL_TEXT`，七本统一按 `PARTIAL_VERIFIED_WINDOWS` 使用。污染、错章、拼书、重复和未验证窗口不进入可迁移知识。

本批还补齐了历史增量样本发现面：`13_INCREMENTAL_SAMPLE_REGISTRY.json` 登记了 2026-07-17 的 6 本男频增量和本批 7 本女频增量。新书防重复拆书门禁同时扫描 foundation 与 incremental 两张注册表。

共享 KB 事务：`KB-QIDIAN-FEMALE-STRUCTURED-20260813`。
目标快照：`KB-FOUNDATION-036-QIDIAN-FEMALE-STRUCTURED`。

A/B 项目不在本批修改范围；必须等该 KB 快照成为 main 权威后，再从 P2 重新检索和消费。