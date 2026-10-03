# 服务器集成说明（agy 4.2.0）

服务器上的 agy 承担作者与独立审稿角色；人工负责原版规划决策和每五章批准。当前权威操作说明为 [当前流程](../workflow/current/当前流程.md)，执行契约为 [TARGET_EXECUTION_AUTHORITY.json](../workflow/current/TARGET_EXECUTION_AUTHORITY.json)。

候选传输仅限服务器本地受管 review workspace。作者每章自检和事实增量通过后进入下一章；精确五章包通过机器检查后交给全新、只读的 agy 审稿会话；执行记录中出现工具调用或子代理步骤时拒绝接收判断。当前 CLI 仍会列出内置工具，不把角色配置中的空工具列表当成有效能力隔离证明。独立审核只能提交 findings，正文修订由作者完成。

`agy_batch_intake` 固定选择本仓库审稿 wrapper 和校准凭证，覆盖进程中遗留的旧迁移环境变量。私有临时 agy home 不继承作者历史，bwrap 先检测仓库与机器历史不可见、审核包不可写，然后才调用模型。

PASS 只在本地工作区暂存正式化结果。用户明确批准并绑定本批精确 SHA 后才 commit/push；远端 blob 验证是成功必要条件。项目动态状态继续以 `工程元数据/PROJECT_STATE.json` 为权威，旧回执保留为历史记录。

此目录内旧服务器合同和 schema 保留原版兼容意义，不授权恢复网页传稿、DRC、Codex 审核或自动平台发布。当前批次策略见 [AGY_SERVER_BATCH_POLICY.json](../workflow/current/AGY_SERVER_BATCH_POLICY.json)。

### 原生 agy 程序版本固定

部署或明确升级时执行 `python3 scripts/novel_quality_runtime/pin_agy_runtime.py`，将实际安装的原生 agy 程序保存为哈希命名快照。作者与独立审核共同使用该快照；独立审核仍把程序只读挂载到 bwrap。固定版本后运行完整校准；校准回执绑定程序 SHA256 和审核代码。全局审核正在执行时，先等待 `/tmp/novel-isolated-review-scheduler.lock` 再启动校准，不绕过全局串行门禁。程序升级或审核代码变化后，旧校准不能继续授权生产。快照和登录资料均在服务器本地，不提交 Git。
