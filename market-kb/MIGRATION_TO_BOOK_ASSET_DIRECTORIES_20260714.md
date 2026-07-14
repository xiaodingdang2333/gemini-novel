# 旧拆书资产迁移到单书目录

## 范围

迁移现有 `01_SAMPLE_REGISTRY.json` 中全部样本，并覆盖散落于：

- `source-samples/`
- `market-kb/staging/`
- `market-research/staging/`
- `sample-results/`

的原文、章节索引、质量审计、拆书档案和服务器结果。

## 原则

- 不移动或删除大体积原文；单书目录通过引用指向原位置。
- 不改变既有 sample_id 和内容指纹。
- 先建立人工入口，再补齐缺失的 protected_surface 和人工报告。
- 部分样本必须保留 PARTIAL，不得伪装为完整。

## 执行批次

1. 生成旧路径到 `market-kb/books/<平台>/<频道>/<书名>__<作者>/` 的映射清单。
2. 为每本书生成固定十文件入口。
3. 从现有 SAMPLE、结构库和注册表生成中文人工报告。
4. 补齐 `06_来源隔离表.json`；证据不足时标记待复核。
5. 更新 `01_SAMPLE_REGISTRY.json` 的导航字段。
6. 填充 `书目索引.md` 和 `书目索引.json`。
7. 校验所有引用存在、书名作者可搜索、重复书名能由作者区分。
8. 迁移完成后，旧路径标记为 `LEGACY_SOURCE_REF_ONLY`。

## 验收

随机抽取至少五本书，只给验收者书名，不提供 sample_id；验收者应在两次点击内找到中文拆书报告、主档案、原文引用和合并状态。
