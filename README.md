# ChatGPT Novel Production System

这是 zheng zhang 的私有长篇小说生产系统权威仓库。

- `CURRENT.json`：全局入口与权威版本路由
- `workflow/`：本地长篇小说工作流
- `market-kb/`：共享番茄小说市场拆书知识库
- `novels/`：各小说独立工程

默认工作流：`v2.2-LTS`。

## 跨会话读取规则

1. 先读取根目录 `CURRENT.json`。
2. 根据 `system.workflow_path` 读取 `workflow.json` 与 `PROTOCOL_INDEX.json`。
3. 只加载本次任务需要的 `WORKFLOW_BUNDLE_*.md` 协议文本，不全量读取所有流程。
4. 新书市场研究读取 `market-kb/` 的最新可变核心文件。
5. 继续旧小说时，从 `CURRENT.json.novels` 找到项目路径，先恢复未完成提交事务，再执行 `MILLION_WORD_RESUME`。
6. 拆书、写章、迁移或真实LTS修复完成后，在同一任务中更新对应GitHub状态和 `CURRENT.json`。

工作流协议采用 connector-friendly 文本 bundle 保存，机器路由由 `workflow/v2.2-LTS/workflow.json` 与 `PROTOCOL_INDEX.json` 管理；这样不同ChatGPT会话可以按协议名直接定位需要的规则。
