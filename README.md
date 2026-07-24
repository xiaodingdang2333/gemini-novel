# ChatGPT Novel Production System

这是私有长篇小说生产系统权威仓库。

## 当前正式版本

当前唯一正式工作流版本：`3.0.1`。

版本只读取根目录 `VERSION.json`。当前活动流程使用稳定路径 `workflow/current/`，目录名不再跟随每次修订版本变化。旧目录名、旧脚本名、历史回执名和内部代号都不能代表当前版本。

## 最短启动口令

`启动当前小说生产任务`

收到后必须按以下顺序读取：

1. `VERSION.json`
2. `workflow/current/WORKFLOW_CURRENT.md`
3. `workflow/current/WORKFLOW_CURRENT.json`
4. `workflow/current/EFFECTIVE_RULESET.json`
5. `CURRENT.json`
6. 当前小说的 `工程元数据/PROJECT_STATE.json` 和通俗状态卡

如果当前任务可以继续，必须实际执行到下一个明确终点。只有登录、用户专属授权、平台硬错误、仓库冲突或重大故事路线决定才允许暂停。

## 主要目录

- `workflow/current/`：当前唯一活动流程
- `workflow/PROJECT_REGISTRY.json`：小说项目静态登记表
- `market-kb/`：共享市场与拆书知识库
- `novels/`：各小说独立工程
- `server-integration/`：样本处理和草稿上传交接
- `scripts/novel_quality_runtime/`：当前机器检查程序
- `.github/workflows/`：只允许长期基础设施工作流；活动文件集合由 `workflow/current/ACTIVE_WORKFLOW_ALLOWLIST.json` 精确限制

## 当前主流程

立项确认
→ 按风险研究
→ 提供2—3个完整方向
→ 用户选方向
→ 全书路线和滚动卷规划
→ 用户锁定总纲
→ 当前卷故事阶段七步设计
→ 从总纲生成最终发布资料
→ 用户一次确认发布资料
→ 章节生产
→ 每章快检
→ 每5章小复查
→ 每卷深检并自动细化下一卷
→ 每100章全书检查
→ 上传草稿箱
→ 循环直到完结

最终书名、简介、标签和封面必须在总纲锁定后生成。

## 短故事七步在长篇中的位置

七步只在“当前卷主要故事阶段设计”中完整执行一次：

1. 目标：包括为什么现在必须做和失败代价；
2. 阻碍；
3. 努力与办法调整；
4. 阶段结果；
5. 破坏性意外，可为空；
6. 认识变化或反转，可为空；
7. 结局：包括事情收尾、人物变化和下一阶段触发。

单章只继承本章承担的任务，不重新制造一套七步。

## 跨会话和历史项目

- 不从模型记忆恢复流程。
- 不拼装历史补丁决定当前顺序。
- 历史项目中的旧回执和旧文件名是不可改写证据，可以保留旧代号，但不再拥有当前流程解释权。
- 旧项目成为活动项目时，只迁移当前路由、动态状态、当前卷指针、状态卡和后续故事阶段，不改写已提交正文和证据。
- 已完成的单书修复、章节批次、迁移、导出和热修复工作流不保留为GitHub Actions按钮；Git历史即归档。

## 当前检查入口

```bash
python -m compileall -q scripts/novel_quality_runtime scripts/validate_novel_project_layout.py scripts/validate_server_integration_contracts.py
python scripts/novel_quality_runtime/validate_active_workflow_allowlist.py .
python scripts/novel_quality_runtime/test_workflow_pipeline.py
python scripts/novel_quality_runtime/selftest_canonical.py
python scripts/novel_quality_runtime/selftest_synopsis_gate.py
python scripts/novel_quality_runtime/test_sample_selection_5n_gate.py
python scripts/novel_quality_runtime/test_long_batch_execution_policy.py
python scripts/validate_server_integration_contracts.py
python scripts/novel_quality_runtime/validate_workflow.py .
```

`validate_workflow.py`会再次执行活动工作流白名单、精确规则集闭合、长批次规则、服务器交接合同、项目目录、阶段门禁、项目状态、滚动规划和正文证据链检查。

上述命令必须在本地机器或可用的自动检查环境实际运行后，才可以声明机器验证通过。仅完成远端文件审查不等于运行通过。
