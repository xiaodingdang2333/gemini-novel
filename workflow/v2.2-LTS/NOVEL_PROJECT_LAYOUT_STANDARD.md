# 小说项目统一目录与正文命名标准

标准ID：`NOVEL_PROJECT_LAYOUT_STANDARD_20260719_V3`

适用范围：`novels/` 下所有直接子目录。任何活动小说、历史迁移小说或来源隔离项目都必须使用同一顶层结构和同一正式正文文件名格式。

## 标准结构

```text
novels/<书名>/
├── 00_作品总控.md
├── 00_PROJECT.json
├── 01_世界观索引.md
├── 02_人物状态库.md
├── 03_时间线.md
├── 04_伏笔与谜题库.md
├── 05_物品流转表.md
├── 06_人物认知权限.md
├── 07_章节功能与合同协议.md
├── 全书总纲.md
├── CHAPTER_LENGTH_CONTRACT.md
├── L0_永久圣经/
├── L1_卷层/
├── L2_线路层/
├── L3_章层/
├── L4_热状态/
├── 设定/
├── 大纲/
├── 章节合同/
├── 正文/
├── 草稿/
├── 章节事实账本/
├── 状态快照/
├── 工程元数据/
├── audits/
├── 检查点/
├── 提交事务/
├── handoff/
├── 发布资料/
└── 归档/
```

## 正文文件名唯一标准

`正文/` 内的正式章节统一使用：

```text
CH001_章节标题.md
CH002_章节标题.md
CH003_章节标题.md
```

机器格式：

```text
CH{num:03d}_{title}.md
```

正则：

```regex
^CH(?P<num>\d{3})_(?P<title>.+)\.md$
```

强制规则：

- 章节号固定为三位数字，范围 `001—999`；
- `CH` 必须大写；
- 章节号与标题之间必须且只能以一个下划线分隔；
- 标题不得为空；
- 同一小说不得存在重复章节号；
- `第001章_标题.md`、`第001章标题.md`、`001_标题.md` 等格式只允许迁移器识别，不允许继续留在 `正文/`；
- `README.md` 和 `.gitkeep` 可作为非章节占位文件；
- 统一命名只允许移动文件，不得修改正文内容；改名前后的Git Blob与SHA-256必须一致。

上传、质量审计、来源复审和章节解析均以该文件名规则为唯一入口。文件内部首行标题仍按项目标题提取规则处理，不因文件重命名而改写正文。

## 目录准入硬锁（新增）

`草稿/` 与 `正文/` 不是“写作阶段”的同义目录，而是不同的质量状态：

- `草稿/`：唯一候选区。刚写完、待修订、只完成部分扫描、或仍待人工审查的章节只能放在这里。
- `正文/`：唯一可上传源。目录中的每一章都必须已经达到 `READY`，并有与该文件**当前 exact Git blob**一致的完整质量证据。

严禁因为“字数已达标”“准备上传”“本地先存一份”或“等待账号恢复”把候选稿移动进 `正文/`。账号、平台或上传状态不构成正文晋级理由。

晋级必须是原子事务，顺序固定为：

1. 在 `草稿/` 完成修订；
2. 对候选稿生成并通过字数、P0 数值、P0 语义/表层、Creative Craft、来源污染、Strong QA，以及适用的 5/10 章窗口审计；
3. Holistic READY 对当前 exact blob 返回 PASS，且 `QUALITY_GATE_REGISTRY.json` 中该章 `quality_state=READY`；
4. 同一事务内更新章节事实账本、人物/时间线/伏笔、状态快照、提交事务与质量注册表；
5. 最后才把未改字节的文件移入 `正文/` 并提交 Git。

任一步失败、证据过期、正文变更、或没有 `READY` 注册表记录，必须留在或退回 `草稿/`；`formal_until` 不得前移。上传器只允许读取 `正文/`，并须在上传前复验 READY 证据。

## 必备工程文件

`工程元数据/` 必须包含：

- `PROJECT_LAYOUT.json`
- `QUALITY_GATE_REGISTRY.json`
- `CREATIVE_CRAFT_PROFILE.json`
- `CREATIVE_CRAFT_AUDIT_REGISTRY.json`
- `SOURCE_CONTAMINATION_BASELINE.json`
- `SOURCE_CONTAMINATION_AUDIT_REGISTRY.json`
- `PUBLICATION_PROFILE.json`
- `PRODUCTION_PREFLIGHT.json`
- `LAYOUT_NORMALIZATION_RECEIPT.json`

每个 `PROJECT_LAYOUT.json` 必须登记：

```json
{
  "chapter_filename_format": "CH{num:03d}_{title}.md",
  "chapter_filename_patterns": [
    "^CH(?P<num>\\d{3})_(?P<title>.+)\\.md$"
  ]
}
```

缺少真实证据时只能建立 `REVALIDATION_REQUIRED` 占位文件，不得写成PASS或READY。

## 旧目录迁移规则

- `发布信息/` → `发布资料/`
- `证据/` → `audits/legacy-evidence/`
- `追踪/` → `状态快照/legacy-tracking/`
- `封面/` → `发布资料/封面/`
- `备份/` → `归档/备份/`
- `rewrite/` → `归档/rewrite/`
- 根目录 `L1_全书主状态.md` → `状态快照/L1_全书主状态.md`
- 其他未登记顶层文件或目录 → `归档/原结构/`

迁移器必须同步更新仓库当前运行路径引用。重复文件内容相同则去重；内容不同则保留并添加迁移后缀，禁止静默覆盖。

## 权威边界

- `00_作品总控.md`：故事与工作流路由权威。
- `00_PROJECT.json`：服务器传输、账号、作者、book_id和上传状态；不得独立拥有剧情状态。
- `PROJECT_LAYOUT.json`：物理目录与章节文件解析权威。
- `正文/`：已通过完整质量链且 `quality_state=READY` 的唯一上传源；旧仓库导入正文在完成exact-blob复验前必须迁出或标记为不可上传，绝不自动视为 READY。
- `草稿/`：唯一候选正文区；未完成任一门禁的文件不得进入 `正文/`。
- `归档/`：只保留历史、迁移和废弃结构，不参与默认生产读取。

## 强制校验

仓库通过 `scripts/validate_novel_project_layout.py` 校验。以下任一情况必须使CI失败：

- 出现非 `CHNNN_标题.md` 的正式正文文件；
- 同一小说出现重复章节号；
- `正文/` 中任一章节缺少当前 blob 的 READY 质量注册表记录；
- `PROJECT_LAYOUT.json` 仍允许旧格式；
- 新增小说、目录移动或发布准备变更破坏本标准。
