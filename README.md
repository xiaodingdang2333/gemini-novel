# ChatGPT 小说生产系统

这是私有长篇小说生产系统权威仓库。

## 当前正式版本

当前唯一正式长篇工作流版本：`3.1.4`。

版本只读取根目录 `VERSION.json（版本权威机器文件）`。当前活动流程位于 `workflow/current/`。

从 2026-09-03 起，长篇小说流程执行“中文优先”原则：用户默认阅读中文文件、中文状态和中文说明；确因 Git、JSON Schema、Python、服务器兼容或历史证据必须保留的英文，只作为机器兼容代号，并必须有中文解释。

中文长期规范：`workflow/current/中文优先规范.md`

当前中文流程入口：`workflow/current/当前流程.md`

## 最短启动口令

`启动当前小说生产任务`

收到后按以下顺序读取：

1. `VERSION.json`：版本权威机器文件；
2. `workflow/current/当前流程.md`：当前流程中文入口；
3. `workflow/current/中文优先规范.md`：长期中文规则；
4. `workflow/current/WORKFLOW_CURRENT.json`：当前流程机器定义；
5. `workflow/current/EFFECTIVE_RULESET.json`：当前有效规则集机器定义；
6. `CURRENT.json`：当前任务机器指针；
7. 当前小说的中文阅读入口、作品总控、项目状态和状态卡；
8. 新项目或明确启用项目的 `项目级要求/`。

能继续时必须实际执行到下一个明确终点。只有登录、用户专属授权、平台硬错误、仓库冲突、重大故事路线决定或必须进行服务器实机操作时才暂停。

## 中文优先规则

- 新小说必须创建 `00_中文阅读入口.md`。
- 新小说的人类可读项目状态优先写入 `工程元数据/项目状态.json`。
- 新小说的人类可读状态卡优先写入 `状态卡/项目状态卡.json`。
- 新小说的立项说明、项目创建回执、创意核心、总纲锁、发布资料、当前卷等，也优先使用中文文件名。
- 服务器暂时依赖的英文文件可以继续作为机器兼容镜像存在，但用户不需要阅读。
- 向用户汇报时不能只说 `PASS`、`BLOCKED`、`P2_RESEARCH` 等英文代号，必须先说中文，例如“已通过（机器代号：PASS）”。
- 旧小说、旧回执、旧审计和历史证据不为中文化而批量重命名，避免破坏哈希和审计链。
- 以后任何流程升级、补丁、模板或自动化改动都必须继续继承中文优先原则，未经用户明确批准不得改回英文默认入口。

## 主要目录

- `workflow/current/`：当前唯一长篇流程；人类默认从 `当前流程.md` 进入。
- `workflow/PROJECT_REGISTRY.json`：小说项目静态登记表机器文件，只做发现、身份和生产分支路由。
- `market-kb/`：共享市场与拆书知识库。
- `novels/`：各小说独立工程。
- `server-integration/`：服务器监听、运行环境、样本和上传交接。
- `scripts/novel_automation/`：统一调度、校验、质量扩展和原子晋升。
- `scripts/novel_quality_runtime/`：当前规则与项目检查程序。
- `.github/workflows/`：长期基础设施工作流。

## 当前主流程

立项确认
→ 合法研究和创意种子
→ 2—3 个整书方向与创意核心
→ 用户选方向
→ 总纲和滚动卷规划
→ 用户锁定总纲
→ 故事阶段与前三章开局
→ 发布资料确认
→ 网页 ChatGPT 写候选批次
→ 提交唯一生产分支
→ 服务器生成真实哈希、字节数、行数和批次绑定
→ 网页端生成或重绑语义证据
→ 服务器执行确定性 AI 纹理扫描
→ 指定边界执行隔离 Codex 审稿
→ 字数、连续性、人物、原创、来源污染和回执校验
→ 原子晋升并快进主分支
→ 持续循环直到完结
→ 经单独授权后上传草稿箱或发布

项目级要求可以覆盖通用创作和质量规则，但不能削弱禁止抄袭、证据真实性、当前正文哈希绑定、Git 并发与原子晋升、禁止强推、公开发布授权和禁止倒签要求这七项底线。

## 当前检查入口

下面命令属于机器检查命令，保留英文文件路径是技术兼容需要：

```bash
python -m compileall -q scripts/novel_automation scripts/novel_quality_runtime scripts/validate_novel_project_layout.py scripts/validate_server_integration_contracts.py
python -m unittest discover -s tests/novel_automation -p 'test_*.py'
python scripts/novel_quality_runtime/validate_active_workflow_allowlist.py .
python scripts/novel_quality_runtime/test_workflow_pipeline.py
python scripts/novel_quality_runtime/selftest_canonical.py
python scripts/novel_quality_runtime/selftest_synopsis_gate.py
python scripts/novel_quality_runtime/test_sample_selection_5n_gate.py
python scripts/novel_quality_runtime/test_long_batch_execution_policy.py
python scripts/validate_server_integration_contracts.py
python scripts/novel_quality_runtime/validate_workflow.py .
```

隔离审稿命令首次部署或变更后，还必须运行：

```bash
python scripts/novel_quality_runtime/calibrate_isolated_reviewer.py
```

只有实际机器运行通过，才能声明服务器验证完成。远端文件审查或手写回执不能代替实机结果。
