# 单书拆书资产目录

每本书必须存放于：

`market-kb/books/<平台>/<频道>/<书名>__<作者>/`

人工查找请先打开 [`market-kb/书目索引.md`](../书目索引.md)。

## 单书入口页的可点击字段

每本书的 `README.md` 必须把以下字段渲染为 Markdown 链接，不得只显示不可点击的反引号文本：

- 原文；
- 内容指纹；
- 章节索引；
- 来源质量；
- 历史拆书状态；
- 知识库和聚合结论；
- 来源隔离规则。

仓库内原文必须直接链接到对应文件。`user_upload:` 等仓库外来源无法直接打开时，必须链接到 `01_SAMPLE_REGISTRY.json` 的精确行，并明确标注“原文件未纳入仓库”，不得伪造路径。

生成与校验命令：

```bash
python scripts/market_kb_book_navigation.py --write
python scripts/market_kb_book_navigation.py --check
```

GitHub Actions 会在注册表或单书入口变化时自动刷新并校验全部入口页。

## 固定文件

1. `README.md`
2. `00_书籍信息.json`
3. `01_原文来源.json`
4. `02_章节索引.json`
5. `03_来源质量审计.json`
6. `04_去重结果.json`
7. `05_拆书主档案.json`
8. `06_来源隔离表.json`
9. `07_人工阅读版拆书报告.md`
10. `08_合并记录.json`

旧目录只作为证据来源，不再作为人工主入口。禁止以 sample_id、平台书号、处理日期或批次 ID 作为唯一人工入口。
