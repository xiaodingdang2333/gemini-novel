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
- 可恢复 Action job
- SoNovel 批量 packet 获取
- 本地脚本执行和自动化
- 导入服务器已有 `txt/` 旧小说

## 当前最大缺口

服务器已经在 shared memory 和 `novel-actions` 里实现了不少网页版思路，但当前缺少一个真正可导入自定义 GPT 的 4 操作 OpenAPI。

具体表现：

- `custom-gpt-instructions.md` 描述的是 4 操作 RPC
- 当前存在的 `openapi.json` 暴露了 30 个 path
- `services/novel-actions/openapi-gpt.json` 缺失

这会直接触发自定义 GPT 的 OpenAPI 操作数量限制问题。

## 当前准备度

`READY_FOR_TARGETED_IMPLEMENTATION_PLANNING`

目前不适合盲目迁移或合并两套系统。

下一步应该窄范围实施：

1. 先修 GPT 专用 4 操作 OpenAPI
2. 再补机器可读样本队列和状态
3. 最后再考虑更大范围的双向能力吸收

## 可行性

- 服务器承接长篇连续生产：`HIGH`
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
- 在自定义 GPT 仍有限制时暴露 30 个 OpenAPI 操作

完整中文版报告见：

`bidirectional_workflow_audit/中文版_双向工作流能力审计报告.md`
