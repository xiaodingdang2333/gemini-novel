# 双向工作流能力审计总结

审计范围：

- WEB WORKFLOW NODE：`/home/admin/chatgpt-novel-production-system`
- SERVER PRODUCTION NODE：`/home/admin/ai`

本审计比较的是能力，不是文件级一致性。

目标是：

`CAPABILITY_PARITY_WHERE_APPROPRIATE`

## 总体结论

两套系统互补，应该长期并存。

网页版更强的是：

- 规范化协议设计
- 市场知识库结构
- current-blob P0 证据纪律
- 8-10 章窗口 handoff
- 跨平台样本角色建模
- 基于真实失败的流程补丁体系

服务器更强的是：

- 长任务真实执行
- 本地文件和数据库状态
- 番茄草稿上传和验收
- 可恢复后台任务和本地脚本执行
- SoNovel 批量 packet 获取
- 本地脚本执行和自动化
- 导入服务器已有 `txt/` 旧小说

## 当前最大缺口

必须先澄清流程边界：旧“网页自定义 GPT + `services/novel-actions` 服务器 Action + 服务器保存正文/上传”的小说生产流程已经废弃。

用户实践后明确认为：这套旧流程不如当前“网页版 ChatGPT 按 2.2-LTS Git 仓库流程写作，然后上传 Git”的流程。

因此，下面这些不再是当前 P0：

- 修复 `openapi-gpt.json`
- 修复 4 操作 Custom GPT Action Surface
- 让旧 `novel-actions` 承担网页版长篇写作主线

当前真正缺口是：服务器还没有围绕最新 2.2-LTS Git 仓库产物建立能力对齐方案。

## 当前准备度

`READY_FOR_TARGETED_GIT_WORKFLOW_ALIGNMENT`

目前不适合盲目迁移或合并两套系统。

下一步应该窄范围实施：

1. 先确认旧自定义 GPT Action 主线废弃，不再投入主线修复
2. 建立 2.2-LTS Git 工作流到服务器的 artifact 映射
3. 再补机器可读样本队列、状态和安全 Git 流水线

## 可行性

- 服务器承接长篇连续生产：`MEDIUM_TO_HIGH`
- 服务器样本获取流水线：`MEDIUM`
- 服务器承接后简化网页流程：`HIGH`
- 完整自动合法样本获取：`LOW_TO_MEDIUM`

## 禁止事项

暂时不要：

- 整体替换任一系统
- 没有测试就推工作流变更
- 自动获取受保护或盗版完整小说
- 把 ChatGPT 聊天记录当项目权威
- 让手写 Markdown PASS 覆盖 current-blob QA 证据
- 把旧 `novel-actions` 自定义 GPT 流程当作当前主线继续修

完整中文版报告见：

`bidirectional_workflow_audit/中文版_双向工作流能力审计报告.md`
