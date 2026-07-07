# 大体积小说样本暂存区

用途：存放无法通过聊天网页上传或 Gmail 普通附件稳定传递的小说 TXT 源文件。

## 使用规则

1. 这里只存放“拆书输入源”，不属于正式知识库。
2. 正式知识库仍只保存 source_ref、hash、章节索引、质量审计、结构化 teardown 与 KB_BATCH_MERGE 结果。
3. 新上传小说先进入本目录，再执行：SAMPLE_DEDUP_CHECK → SOURCE_QUALITY_AUDIT → MARKET_SAMPLE_TEARDOWN → STAGING → KB_BATCH_MERGE。
4. 发现同名异书、占位正文、乱码、异书拼接或严重分页噪声时，必须先拦截，不得直接入库。
5. 不得把本目录中的完整小说正文复制进 market-kb 核心 JSON。
6. 完成拆书后，源文件可继续保留作审计引用；知识库引用使用 repository path + content hash。

## 文件命名

推荐：

`书名(作者).txt`

例如：

`难哄(竹已).txt`

若单文件过大且必须拆分：

`书名(作者)_part01.txt`
`书名(作者)_part02.txt`

拆书前必须先校验 part 顺序与章节衔接，并作为同一本样本处理。

## 当前任务

基础样本任务：`FOUNDATION-24-20260707`

本目录仅用于大体积或传输困难的源文本输入。
