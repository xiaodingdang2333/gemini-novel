# gemini-novel 小说生产流程 4.2.0

本仓库从原版 `chatgpt-novel-production-system` 最新已核验的 4.2.0 重新迁移。版本权威是 [VERSION.json](VERSION.json)，操作入口是 [当前流程](workflow/current/当前流程.md)，重做进度是 [REBUILD_STATE.json](migration/REBUILD_STATE.json)。进度文件中的未完成项全部完成前，不宣称迁移或十章小说验收完成。

人工操控服务器上的 Antigravity（agy）完成立项、规划、写作和修改；独立审核使用全新 agy 会话。规划步骤、样本研究、原创性门禁、开篇牵引、前10万字发动机、标题、连续性、十三项审核维度与五章人工批准仍按原版执行。

每批五章在同一作者会话逐章写作、自检并记录事实增量。候选稿保存在本地隔离工作区。确定性检查通过后，独立审稿会话读取白名单完整正文及规划资料；它使用私有临时目录和只读包，先验证无法读取项目与机器历史，并拒绝出现工具调用或子代理步骤的审核结果。当前 CLI 仍会列出内置工具，不能声称工具能力已被隐藏；模型服务网络保持启用。

审核 PASS 后停在 `PASS_AWAITING_HUMAN_APPROVAL`。展示前情、五章逐章简介与实际字数、后五章计划；收到用户明确批准后才将批准回执和本批正式正文一起提交并推送 `origin/main`，重新核验远端精确字节。满足 `HUMAN_APPROVED_AND_PUSHED` 才能开始下一批。

每章保留原版2000正文非空白字符下限，同时执行用户2500中文汉字下限，标题、标点、数字和英文不能填补中文汉字不足。模型自检、校准通过或机械测试通过均不能代替实际正文质量审核与人工批准。

当前运行模块：`scripts.novel_automation.agy_batch_intake` 和 `scripts.novel_automation.agy_author_session`。模型依赖故障、规划选择或批次人工批准需要用户处理时，提供具体可审阅材料并发送 PushPlus。Git 晋级与平台上传/公开发布分别授权。

原版下载样本和拆书数据保留原始字节，见 `migration/UPSTREAM_ASSET_BASELINE.json`；项目内历史研究另存 `archive/upstream-project-research/`，见对应清单。历史小说、旧迁移结论和旧审核回执不用于新小说验收。保留的旧 Web/Codex/DRC 文件只用于历史兼容，当前生产必须经 agy 入口。

运行前安装已有运行依赖：`python3 -m pip install -r requirements-agy.txt`，并确认 `agy agents` 能列出 `novel-author`。没有小说时使用 `validate_workflow_structure.py . --repository-only` 检查迁移配置；该范围不代表小说门禁已通过。远端分支清理仅保留手动触发，不自动删除工作分支。
