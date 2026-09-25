# ChatGPT 小说生产系统

这是私有长篇小说生产系统权威仓库。

## 当前正式版本

当前唯一正式长篇工作流版本：`4.2.0`。

版本只读取根目录 `VERSION.json`。当前流程位于 `workflow/current/`，中文入口为 `workflow/current/当前流程.md`。

从 2026-09-03 起长期执行“中文优先”原则；机器兼容字段、历史回执和代码路径可以保留英文，但用户默认阅读中文说明。

## 当前最简流程

网页写书时只走这一条正常路径：

**网页逐章写作并自检 PASS → 累计正好 5 章 → DRC 直接上传服务器 → 服务器机器检查 → GPT-6 Luna/max 隔离强审 → 不通过则网页定点修改 → 审核通过后停在服务器工作区，不提交 Git → 网页展示“前情摘要 + 本五章摘要 + 后五章规划 + 五章完整正文” → 用户明确人工确认 → 服务器把批准回执与这五章一起 commit/push origin/main → 校验 Git 精确字节 → 返回 HUMAN_APPROVED_AND_PUSHED → 才允许下一批。**

候选正文在服务器 PASS 前不得进入 Git。Git 不再承担网页到服务器的候选传输，也不再通过小说 production branch 轮询触发审核。

## 两端分工

- **网页 ChatGPT**：故事规划、正文写作、正文修改、每章轻量作者自检、五章批次内连续性记账。
- **服务器**：接收 DRC 五章包、确定性检查、隔离 Codex 强审、在隔离工作区暂存正式化结果与审核证据；只有用户看完四项人审包并明确批准后，才执行 Git 提交、push 和最终 blob 校验。
- **Git `origin/main`**：只保存服务器已审核通过的权威历史。
## 每章与每五章的硬边界

每写完一章，网页必须先完成轻量自检。只有该章自检 PASS，才允许写下一章；第五章自检 PASS 后，才允许上传本批。

网页自检不是正式质量权威，不生成旧式 Web semantic review 回执，也不需要 SHA 链。五章包只保留每章简单的 `web_self_check=PASS` 声明和 `fact_delta`。

服务器每五章固定执行一次完整质量关：

1. 校验必须正好五章且连续；
2. 校验基线 `base_main_commit` 仍等于当前 `origin/main`；
3. 校验网页没有提前修改正式正文、正式 evidence、长期记忆或项目状态；
4. 执行确定性质量/结构/数值检查；
5. 机器检查通过后调用一次 context-isolated GPT-6 Luna，reasoning effort = max；
6. 有问题返回 `REVISION_REQUIRED`，网页在同一 review workspace 修改后复核；
7. PASS 后只在隔离 review workspace 中正式化五章并生成五份章节审核结果，返回 `PASS_AWAITING_HUMAN_APPROVAL`，此时严禁 commit/push；
8. 网页必须先展示本批之前剧情、本五章剧情、后五章规划，以及五章完整正文；
9. 用户明确人工确认后，服务器才生成绑定五章 SHA 的人工批准回执，并把批准回执与五章正文一次 commit/push 到 `origin/main`；
10. 从远端重新验证五章正式 blob 与审核字节完全一致。

只有 `HUMAN_APPROVED_AND_PUSHED + origin_main_verified=true` 成立，网页才可开始下一批。

## Git 与旧流程

4.2.0 已停用以下旧章节生产路径：

- 网页先上传 GitHub candidate/production branch；
- GitHub Git Data API 作为候选正文传输；
- production branch autowatch / polling；
- 网页 Git 批次与服务器 Git 批次之间的 SHA 对账；
- 仅为双端 Git 同步服务的 Web review receipt SHA 链和 prewrite SHA 链。

仍保留精确哈希用于真正需要的完整性证明：服务器收到的正文、隔离审核合同、审核证据、最终 Git blob。
旧 production branch、dispatcher、parallel supervisor 等代码和历史字段可以为旧回执解释与兼容而保留，但不是 4.2.0 当前章节生产入口。服务器对应旧 systemd 单元必须保持 disabled/inactive。

## 项目状态

项目动态状态唯一权威仍是当前小说的 `工程元数据/PROJECT_STATE.json`。状态卡和审核回执只做派生展示或证据，不能另起一套进度。

用户平时只需要看到四种状态：

1. 正在写
2. 正在检查
3. 已正式入库
4. 已阻塞（异常时）

阻塞报告必须说明：发生了什么、影响到哪一章、下一步谁处理、是否需要用户操作。

## 最短启动口令

`启动当前小说生产任务`

收到后依次读取：

1. `VERSION.json`
2. `workflow/current/当前流程.md`
3. `workflow/current/中文优先规范.md`
4. `workflow/current/WORKFLOW_CURRENT.json`
5. `workflow/current/EFFECTIVE_RULESET.json`
6. `CURRENT.json`
7. 当前小说的作品总控、PROJECT_STATE、长期记忆和项目级要求

能继续时必须实际执行到下一个明确终点；不能只报“准备继续”。

## 故事质量原则

总字数、总卷数、总章节数不是硬门禁。不得为凑体量重复实验、解释规则、拆章或拖慢剧情。

前 10 万字优先保证强故事发动机、真实事件、外部压力、人物主动性和读者兑现。标题质量、正文 AI 机械感、连续性、人物知识边界、伏笔债务和宏观结构重复继续是正式质量检查的一部分。
## 当前机器入口

服务器五章入口：

`scripts/novel_automation/server_batch_intake.py`

主要检查命令：

```bash
python3 -m unittest tests.novel_automation.test_server_batch_intake -v
python3 -m compileall -q scripts/novel_automation scripts/novel_quality_runtime
python3 scripts/novel_quality_runtime/validate_workflow.py .
python3 scripts/novel_quality_runtime/selftest_canonical.py
python3 scripts/novel_quality_runtime/test_workflow_pipeline.py
python3 scripts/novel_quality_runtime/test_long_batch_execution_policy.py
python3 scripts/validate_server_integration_contracts.py
python3 server-integration/runtime/verify_parallel_control_plane.py
```

隔离审稿运行时首次部署或变更后，还必须运行：

```bash
python3 scripts/novel_quality_runtime/calibrate_isolated_reviewer.py
```

只有真实机器检查通过，才能声明机器验证完成。

## 发布边界

服务器审核通过并进入 Git 只代表仓库正式版本更新，不代表公开发布授权。平台草稿箱上传和公开发布仍需用户单独授权。
