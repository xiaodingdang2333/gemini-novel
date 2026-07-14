# 小说项目统一目录标准

标准ID：`NOVEL_PROJECT_LAYOUT_STANDARD_20260714_V1`

适用范围：`novels/` 下所有直接子目录。任何活动小说、历史迁移小说或来源隔离项目都必须使用同一顶层结构。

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

迁移器必须同步更新仓库文本引用。重复文件内容相同则去重；内容不同则保留并添加迁移后缀，禁止静默覆盖。

## 权威边界

- `00_作品总控.md`：故事与工作流路由权威。
- `00_PROJECT.json`：服务器传输、账号、作者、book_id和上传状态；不得独立拥有剧情状态。
- `PROJECT_LAYOUT.json`：物理目录与章节文件解析权威。
- `正文/`：通过正式晋级后的章节正文；旧仓库导入正文在完成exact-blob复验前不得自动视为正式READY。
- `草稿/`：候选正文。
- `归档/`：只保留历史、迁移和废弃结构，不参与默认生产读取。

## 强制校验

仓库通过 `scripts/validate_novel_project_layout.py` 校验。新增小说、目录移动或发布准备变更若破坏本标准，CI必须失败。
