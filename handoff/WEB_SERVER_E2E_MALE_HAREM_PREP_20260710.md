# WEB/SERVER E2E 男频后宫项目初始化恢复点

status: FANQIE_WORK_CREATED_READY_FOR_WEB_CHAPTER_1
updated_at: 2026-07-10T14:48:00+08:00
workflow_version: 2.2-LTS
current_task: WEB_SERVER_E2E_MALE_HAREM_NOVEL_PRODUCTION_TEST
fanqie_account: account-a
expected_author_name: 西大水怪
publication_policy: DRAFT_UPLOAD_ONLY_NEVER_AUTO_PUBLISH
project_path: novels/她们都以为我只救了她

## 权威恢复顺序

CURRENT.json
-> workflow/v2.2-LTS/workflow.json
-> workflow/v2.2-LTS/PROTOCOL_INDEX.json
-> workflow/v2.2-LTS/WORKFLOW_BUNDLE_02.md
-> workflow/v2.2-LTS/WORKFLOW_BUNDLE_03.md
-> novels/她们都以为我只救了她/00_PROJECT.json
-> novels/她们都以为我只救了她/00_作品总控.md
-> 当前 L1/L2/L3/L4 与关系/认知账本

不得使用旧 custom GPT Action、OpenAPI 或 services/novel-actions。

## 样本结果真实状态

request_id: sample-20260710-web-e2e-male-harem-r0
status: completed
server_result_commit: 07e0b83556283b8af95fc8dff8ee234ceaef41ba
effective_sample_count: 1

候选1《我真没想重生啊》—柳岸花又明：SOURCE_QUALITY_AUDIT 拒绝。原因包括抽样章节中非正文提示、过短碎片与重复章号。不得作为有效样本使用。

候选2《重燃2003》—长卿还成都：quality_status=effective；packet_kind=web_readable_structural_metadata；web_analysis_ready=false。

WEB 端允许使用的结构事实仅包括：
- 抽样16章；
- 抽样30293字符；
- 章长最小1615、最大2122、平均1893.31字符；
- 可见章节标题元数据。

真实性硬规则：
- 不得声称读过完整正文；
- 不得从结构元数据推断其多女主关系写法、人物塑造或读者承诺；
- 不得把该样本合并进 MARKET_KB；
- 不得关闭 OPEN_KNOWLEDGE_GAP_MALE_HAREM_DISTINCT_HEROINES_READER_PROMISE_AND_RELATIONSHIP_ENGINE；
- 本项目创意与原创性审查继续使用 KB-FOUNDATION-023-SATURATED；样本结构元数据只可作为章长/标题运营层参考。

## 已定项目

AUTO_SELECTED_WINNER: 《她们都以为我只救了她》
project_path: novels/她们都以为我只救了她

核心读者承诺：周既明能感知“灾厄前七日”的关键因果点，以不同真实侧面介入多个成年女性的人生风险。至少三位核心女性在前三万字形成有效关系线，并分别认为自己认识的是周既明最真实的一面；关系冲突来自知情权、风险分配和彼此目标冲突，不是单次救美倒贴或纯误会。

## 番茄建书状态

publication_setup_status: FANQIE_WORK_CREATED
fanqie_book_id: 7660787631877278744
creation_url: https://fanqienovel.com/main/writer/book-info/7660787631877278744?type=1
creation_readback: title、账号、男频、标签、主角、简介和书号均已在番茄后台回读确认。
cover_source: fanqie_template_cover
formal_until: 0
formal_text_created: false
auto_upload_to_drafts: false
upload_status: not_ready

建书字段与封面提示词权威文件：
`novels/她们都以为我只救了她/发布信息/TOMATO_PUBLICATION_SETUP.md`

## 初始化资产

已创建：
- 00_PROJECT.json
- 00_作品总控.md
- 01_世界观索引.md
- L0_永久圣经/世界规则.md
- 02_人物状态库.md
- 04_伏笔与谜题库.md
- 06_人物认知权限.md
- 10_关系状态账本.md
- L1_全书主状态.md
- L2_分卷状态/VOL01.md
- L3_ARC状态/ARC001.md
- L4_热状态/HOT_CH001_CH010.md
- 市场引用/PROJECT_MARKET_SLICE.json
- 发布信息/TOMATO_PUBLICATION_SETUP.md

ARC001 已执行 PLOT_NOVELTY_REVIEW，结果 NOVELTY_CONDITIONAL_PASS。正式写 CH001 前必须先生成章节合同，并继承 ARC001 的三条条件风险。

## 禁止事项

当前阶段禁止：
- 把规划事实当成已发生事实；
- 在 CH001 质量门禁通过前标记 ready_for_draft_upload；
- 自动发布；
- 使用 server Codex 进行默认样本分析；
- 声称《重燃2003》语义拆书已完成。

## 后续唯一动作

WEB_WRITE_CHAPTER_1_THROUGH_V22_CHAPTER_TRANSACTION

WEB 先恢复本项目并执行 CH001 章节合同 -> draft_candidate -> CRITIC_ROUTE -> QA -> COMMIT。只有 formal 与 P0/READY 证据均真实存在时，才可按本次用户授权 E2E 测试将 CH001 标记 ready_for_draft_upload；服务器随后独立复验后只上传番茄草稿，绝不自动发布。
