# 番茄简介字数与质量硬门禁（2026-07-15）

status: CANONICAL_ACTIVE  
gate_id: `TOMATO_SYNOPSIS_LENGTH_AND_QUALITY_GATE_20260715_V1`  
machine_policy: `workflow/v2.2-LTS/TOMATO_SYNOPSIS_GATE.json`  
machine_runtime: `scripts/novel_quality_runtime/check_synopsis_gate.py`  
evidence: `market-research/SYNOPSIS_LENGTH_BENCHMARK_20260715.md`

## 1. 适用范围

本门禁适用于新书发布资料生成、已有项目下一次修订/READY、服务器草稿箱上传复验。简介唯一权威源为项目 `工程元数据/PUBLICATION_PROFILE.json` 的 `synopsis` 字段；其他发布页只能同步引用，不得另存冲突版本。

## 2. 字数计算与硬阻断

1. 将 CRLF/CR 统一为 LF，执行 Unicode NFC，去除首尾空白。
2. 主计数包含汉字、字母、数字、标点、空格和内部换行；另记录非空白计数。
3. 番茄平台上限按 500 字处理，工作流硬上限设为 480 字，预留 20 字安全缓冲。
4. 少于 80 字或多于 480 字直接 `BLOCK`。
5. 再按类型档位校验：超出该档 `allowed_min/allowed_max` 直接 `BLOCK`；落在允许区但不在推荐区为 `REVIEW`；在推荐区且语义项全通过为 `PASS`。

## 3. 类型档位

- `MALE_FAST_PLOT`：推荐 160—260，允许 100—360。
- `FEMALE_EMOTION_STORY`：推荐 260—420，允许 180—460。
- `SUSPENSE_HYBRID`：推荐 220—360，允许 160—440。
- `GENERAL_FALLBACK`：推荐 180—360，允许 120—440；仅在题材无法可靠归档时使用。

## 4. 语义必备项

简介必须明确：主角或核心主体、核心冲突、差异化机制/故事发动机、读者承诺、结尾悬念或未解决压力；不得虚假承诺、提前泄露未成立事实，也不得复用市场样本的专名、句式或事件链。任何必备项失败均 `BLOCK`。

## 5. 证据绑定

`synopsis_gate_receipt` 必须记录类型、两个计数、文本 SHA-256、逐项语义结果和最终状态。新书创建完成、READY 晋级和草稿上传时，收据哈希必须与当前简介 exact text 一致；缺失、过期或哈希不一致一律 fail closed。

## 6. 存量项目

本次已对 `workflow/PROJECT_REGISTRY.json` 中 5 个可发现项目建立统一简介档案并执行门禁。简介调整不自动恢复任何正文 READY 或上传资格；项目仍须满足各自来源污染、exact-blob、Holistic READY、账号/作者/book_id 与服务器复验门禁。
