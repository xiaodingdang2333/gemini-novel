# ChatGPT 小说生产系统

这是私有长篇小说生产系统权威仓库。

## 当前正式版本

当前唯一正式长篇工作流版本：`3.1.4`。

版本只读取根目录 `VERSION.json（版本权威机器文件）`。当前活动流程位于 `workflow/current/`。

从 2026-09-03 起，长篇小说流程执行“中文优先”原则：用户默认阅读中文文件、中文状态和中文说明；确因 Git、JSON Schema、Python、服务器兼容或历史证据必须保留的英文，只作为机器兼容代号，并必须有中文解释。

中文长期规范：`workflow/current/中文优先规范.md`

当前中文流程入口：`workflow/current/当前流程.md`

## 用户只需要理解的分工

正常网页写书时：

- **网页 ChatGPT 负责写和审**：想剧情、做规划、写正文、判断人物和故事、发现问题后修改正文。
- **服务器负责验和盖章**：读取最终正文真实字节、跑确定性检查、到规定节点让隔离 Codex 复核、所有门禁通过后原子正式入库。
- **Git 仓库负责保存事实**：项目动态状态只认当前小说的 `工程元数据/PROJECT_STATE.json`；状态卡和审计回执都不能另起一套故事状态。

服务器质量自动化可以在已登记的生产分支出现新的非自动化业务提交后自动开始检查，但它在网页发起的会话中**没有故事决策权，也不能生成或改写正文**。除质量验证/晋升、样本处理和已授权草稿箱上传之外的服务器写操作，仍需要明确交接。

## 用户平时只看四种状态

正常过程只有：

1. **正在写**
2. **正在检查**
3. **已正式入库**

异常时才显示：

4. **已阻塞**

发生阻塞时，只需要向用户说明：发生了什么、影响到哪一章、下一步谁处理、是否需要用户操作。SHA、worktree、dispatcher、receipt、promotion 等机器细节默认隐藏，用户主动要求时再展开。

## 最短启动口令

`启动当前小说生产任务`

收到后按以下顺序读取：

1. `VERSION.json`：版本权威机器文件；
2. `workflow/current/当前流程.md`：当前流程中文入口；
3. `workflow/current/中文优先规范.md`：长期中文规则；
4. `workflow/current/WORKFLOW_CURRENT.json`：当前流程机器定义；
5. `workflow/current/EFFECTIVE_RULESET.json`：当前有效规则集机器定义；
6. `CURRENT.json`：当前任务机器指针；
7. 当前小说的中文阅读入口、作品总控、项目状态和派生状态卡；
8. 新项目或明确启用项目的 `项目级要求/`。

能继续时必须实际执行到下一个明确终点。只有登录、用户专属授权、平台硬错误、仓库冲突、重大故事路线决定或必须进行服务器实机维护时才暂停。

## 中文优先规则

- 新小说必须创建 `00_中文阅读入口.md`。
- 新小说的人类可读项目状态优先写入 `工程元数据/项目状态.json`；机器兼容 `PROJECT_STATE.json` 仍是动态状态唯一权威。
- 状态卡只做由项目状态和机器回执派生的通俗展示，不拥有独立的下一步、章节进度或故事状态。
- 服务器暂时依赖的英文文件可以继续作为机器兼容镜像存在，但用户不需要阅读。
- 向用户汇报时不能只说 `PASS`、`BLOCKED`、`P2_RESEARCH` 等英文代号，必须先说中文。
- 旧小说、旧回执、旧审计和历史证据不为中文化而批量重命名，避免破坏哈希和审计链。
- 以后任何流程升级、补丁、模板或自动化改动都必须继续继承中文优先原则，未经用户明确批准不得改回英文默认入口。

## 主要目录

- `workflow/current/`：当前唯一长篇流程；人类默认从 `当前流程.md` 进入。
- `workflow/PROJECT_REGISTRY.json`：小说项目静态登记表机器文件，只做发现、身份和生产分支路由。
- `market-kb/`：共享市场与拆书知识库。
- `novels/`：各小说独立工程。
- `server-integration/`：服务器质量自动化、运行环境、样本和上传交接。
- `scripts/novel_automation/`：统一调度、校验、质量扩展和原子晋升。
- `scripts/novel_quality_runtime/`：当前规则与项目检查程序。
- `.github/workflows/`：长期基础设施工作流。

## 当前主流程——大白话版

用户确认立项和总纲后，正常章节循环只有：

**网页写正文 → 服务器检查 → 有问题网页定点修改 → 服务器重新检查 → 全部通过后正式入库 → 网页继续下一批。**

用户不需要在网页和服务器之间手工搬运检查结果，也不需要理解后台事务。

机器内部仍保留完整安全链：

- 网页完成候选正文并提交生产分支；
- 服务器从最终候选真实字节生成“候选正文事实包”，记录真实哈希、字节数、行数和批次绑定；
- 网页最终语义审稿绑定这个事实包；如果正文再改，旧绑定自动失效；
- 服务器自动恢复检查，执行确定性扫描和到期的隔离 Codex 审稿；
- 字数、连续性、人物、原创、来源污染和回执等全部通过后，服务器原子晋升；
- 晋升失败则回滚，不留下半正式状态；
- 上传草稿箱与公开发布仍是独立授权，服务器永不自行公开发布。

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

只有实际机器运行通过，才能声明机器验证完成。远端文件审查或手写回执不能代替实机结果。
