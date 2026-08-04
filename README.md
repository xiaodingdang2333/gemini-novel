# ChatGPT Novel Production System

这是私有长篇小说生产系统权威仓库。

## 当前正式版本

当前唯一正式长篇工作流版本：`3.1.1`。

版本只读取根目录 `VERSION.json`。当前活动流程固定存放在 `workflow/current/`；历史目录、旧脚本、旧回执和内部代号不具有当前解释权。3.0.1项目证据保持有效，3.1.0新书继续保留全部3.1新项目质量门禁；3.1.1只加固自动化可靠性、证据重绑顺序、单一动态状态源和事故复盘，不追溯否定已经有效的3.1.0正文证据。

## 最短启动口令

`启动当前小说生产任务`

收到后按以下顺序读取：

1. `VERSION.json`
2. `workflow/current/WORKFLOW_CURRENT.md`
3. `workflow/current/WORKFLOW_CURRENT.json`
4. `workflow/current/EFFECTIVE_RULESET.json`
5. `CURRENT.json`
6. `workflow/current/RELIABILITY_HARDENING_POLICY.json`
7. 当前小说的静态项目文件、`PROJECT_STATE.json` 和状态卡
8. 新项目或明确启用项目的 `项目级要求/`

能继续时必须实际执行到下一个明确终点。只有登录、用户专属授权、平台硬错误、仓库冲突、重大故事路线决定或必须进行服务器实机操作时才暂停。

任何生产问题解决后必须做一次复发风险复盘：如果可以通过流程或自动化优化避免同类问题再次出现，先向用户说明改进方案；只有用户明确同意后才能修改当前权威流程，并应补回归或E2E测试后再继续正常生产。

## 主要目录

- `workflow/current/`：当前唯一长篇流程
- `workflow/PROJECT_REGISTRY.json`：小说项目静态登记表，只做发现、身份和生产分支路由
- `market-kb/`：共享市场与拆书知识库
- `novels/`：各小说独立工程，活动进度只以各项目 `PROJECT_STATE.json` 为动态权威
- `server-integration/`：服务器监听、运行环境、样本和上传交接
- `scripts/novel_automation/`：统一调度、校验、质量扩展和原子晋升
- `scripts/novel_quality_runtime/`：当前规则与项目检查程序
- `.github/workflows/`：仅长期基础设施工作流

## 3.1.1主流程

立项确认
→ 合法研究；必要时抽取新闻创意种子
→ 2—3个方向与创意核心
→ 用户选方向
→ 总纲和滚动卷规划
→ 用户锁定总纲
→ 故事阶段与前三章试播
→ 发布资料确认
→ 网页ChatGPT写候选批次
→ 最终候选正文提交唯一生产分支
→ 服务器按当前真实字节给出精确SHA/字节数/行数/批次哈希
→ 网页端按确定性绑定写入或重绑语义回执、项目要求合规和handoff
→ 服务器每批确定性AI纹理扫描
→ 指定边界执行校准过的隔离Codex审稿
→ 原有字数、连续性、人物、原创、来源污染和网页审稿回执校验
→ 原子晋升并快进main，同时继续复用同一本书的唯一生产分支
→ 每10章生成网页会话交接
→ 上传草稿箱
→ 循环直到完结

项目级要求可以覆盖通用创作和质量规则，但不能削弱禁止抄袭、证据真实性、当前正文哈希绑定、Git并发与原子晋升、禁止强推、公开发布授权和禁止倒签要求这七项底线。

3.1.1服务器可靠性补丁还规定：干净但分叉的dispatcher缓存worktree自动从远端重建；dirty缓存失败关闭并保留；systemd使用仓库管理的env并在每轮前ff-only更新main；运行前执行明确preflight。

## 当前检查入口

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
