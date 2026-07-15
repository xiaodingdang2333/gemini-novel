# 拆书资产单书目录与中文人工入口补丁

协议名：`MARKET_SAMPLE_HUMAN_NAVIGATION`

状态：`MANDATORY_OVERLAY`

## 目标

拆书资产必须同时满足机器可追溯和人工可查找。用户只知道书名和作者时，必须能在不理解平台代码、批次 ID、英文状态字段的情况下，于两次点击内找到该书的拆书主档案和中文阅读报告。

## 一、唯一权威单书目录

每本样本必须建立唯一目录：

`market-kb/books/<平台>/<频道>/<书名>__<作者>/`

平台和频道使用中文目录名。书名、作者中的路径非法字符按统一转义表替换；机器 `sample_id`、平台书号和批次 ID 只保存在元数据中，不得作为人工主目录名。

目录至少包含：

- `README.md`：该书入口页和状态总览；
- `00_书籍信息.json`：sample_id、书名、作者、平台、频道、标签、观察日期；
- `01_原文来源.json`：原文路径、来源合法性、内容指纹；
- `02_章节索引.json`：章节目录、offset、章节 hash；
- `03_来源质量审计.json`；
- `04_去重结果.json`；
- `05_拆书主档案.json`；
- `06_来源隔离表.json`：protected_surface；
- `07_人工阅读版拆书报告.md`；
- `08_合并记录.json`。

允许文件内容通过 `source_ref` 引用旧路径，迁移期不得为整理目录重复复制大体积原文。

## 二、中文书目索引

必须维护：

- `market-kb/书目索引.md`：面向人工；
- `market-kb/书目索引.json`：面向机器。

每本书条目至少展示：

- `《书名》—作者：作者名`；
- 平台、频道；
- 拆书状态和已拆范围；
- 缺失范围；
- 来源质量状态；
- 知识库合并状态；
- 单书目录；
- 拆书主档案路径；
- 中文人工报告路径。

索引必须可通过书名或作者直接搜索，不得要求用户先知道 sample_id。

## 三、拆书流程强制落盘顺序

`SAMPLE_DEDUP_CHECK`
→ 建立或定位单书目录
→ 写入来源、章节索引、质量审计和去重结果
→ `MARKET_SAMPLE_TEARDOWN`
→ 写入 `05_拆书主档案.json`
→ 写入 `06_来源隔离表.json`
→ 生成 `07_人工阅读版拆书报告.md`
→ 更新单书 `README.md`
→ 更新中文书目索引 MD/JSON
→ schema 与引用校验
→ `KB_BATCH_MERGE`
→ 写入 `08_合并记录.json`
→ 更新索引合并状态。

## 四、完成门禁

以下任一缺失时，不得标记 `teardown_status=COMPLETE` 或 `MERGED`：

1. 唯一单书目录；
2. `05_拆书主档案.json`；
3. `06_来源隔离表.json`；
4. `07_人工阅读版拆书报告.md`；
5. `书目索引.md` 和 `书目索引.json` 中的有效入口；
6. `01_SAMPLE_REGISTRY.json` 中的 `book_asset_dir`、`teardown_file_ref`、`human_report_ref`。

部分样本允许 `PARTIAL`，但必须明确已拆范围、缺失范围和置信度，不得用缺字段静默表示未完成。

## 五、注册表新增字段

`01_SAMPLE_REGISTRY.json` 每条样本必须新增：

- `book_asset_dir`；
- `teardown_file_ref`；
- `protected_surface_ref`；
- `human_report_ref`；
- `index_entry_status`；
- `missing_scope`；
- `merge_transaction_ref`。

## 六、旧资产迁移

旧的 `market-research/staging/`、`market-kb/staging/`、`sample-results/` 和 `source-samples/` 文件可继续作为证据源，但必须建立迁移映射，不得直接删除或破坏既有引用。

迁移顺序：

1. 按 `01_SAMPLE_REGISTRY.json` 枚举已有样本；
2. 以书名和作者建立单书目录；
3. 只创建引用文件和人工报告，避免复制大文件；
4. 补齐来源隔离表；
5. 更新中英文机器注册表路径；
6. 完成后将旧散落路径标记为 `LEGACY_SOURCE_REF_ONLY`。

## 七、命名与语言

- 人工可见目录、入口页、报告标题优先中文；
- JSON 字段可保留英文以兼容机器；
- 禁止仅使用数字平台书号作为主文件名；
- 禁止以处理日期或批次 ID 作为人工查找的唯一入口；
- 所有对用户展示的书单格式至少为 `《书名》—作者：XXX`。

## 八、单书入口字段必须可点击

单书 `README.md` 中用于人工查找的字段不得只显示不可点击的代码文本，至少必须满足：

1. `原文`：仓库内来源直接链接到原文文件；`user_upload:` 等仓库外来源链接到注册表精确记录，并显式标注原文件未纳入仓库；
2. `内容指纹`、`章节索引`、`来源质量`、`历史拆书`：链接到 `01_SAMPLE_REGISTRY.json` 中该书的精确记录；
3. `知识库`、`聚合结论`：直接链接到对应知识库文件；
4. `来源隔离`：直接链接到当前有效审计政策；
5. 所有相对链接必须通过自动校验，不得出现点击后 404、跳到错误书目或静默回退到仓库根目录。

现有和新增单书入口统一由：

`python scripts/market_kb_book_navigation.py --write`

生成；由：

`python scripts/market_kb_book_navigation.py --check`

进行一致性和仓库内原文存在性校验。注册表、生成器或单书入口变化时，GitHub Actions 必须执行该校验；未通过时不得合并。
