# MATERIAL_GAP_CHECK — 2026-07-07

## Trigger

目标从“番茄单平台市场拆书知识库”变更为“中文网文跨平台创作知识库基础母库”。

## Result

`MATERIAL_CHANGE_REQUIRED`

## Reproducible gap

现有 v1.0 KB 只有样本、题材、套路、赢法、开篇、钩子、角色、专属机制、生命周期、趋势和选择日志等库，但样本与知识项没有平台身份和平台职责维度。

因此当前 schema 无法稳定回答：

1. 某条知识来自哪个平台、哪个频道。
2. 某样本是用于提供创意结构、免费阅读商业转化，还是目标平台适配。
3. 一条规律应进入结构知识、商业转化知识，还是目标平台趋势知识。
4. 同一模式在不同平台出现时，是跨平台稳定结构，还是目标平台短期趋势。

把起点、晋江、七猫和番茄样本直接合并进原库会污染聚合结论，并把平台差异压平为无角色的“高频套路”。

## Minimal required schema change

保留现有 00–12 核心文件和 `KB_BATCH_MERGE` 更新协议，仅增加以下必需字段/分区：

- `platform`
- `channel`
- `platform_role`: `CREATIVE_SOURCE` / `COMMERCIAL_TRANSFORMATION` / `TARGET_PLATFORM`
- `knowledge_role`: `STRUCTURAL_KNOWLEDGE` / `COMMERCIAL_TRANSFORMATION_KNOWLEDGE` / `TARGET_PLATFORM_TREND_KNOWLEDGE`
- 平台×频道×平台角色覆盖矩阵
- 趋势索引按目标平台与时间窗存储，禁止把短期趋势提升为跨平台结构规律

## Non-goals

- 不新增第二套 KB。
- 不改写 v2.2-LTS 长篇生产主流程。
- 不移除现有 12 个核心库。
- 不改变 `KB_BATCH_MERGE` 事务要求。
- 不因 schema 变更直接写小说正文。

## Decision

这是由明确目标变化触发的必要兼容升级，符合 v2.2-LTS 的 evidence-based change 条件。
