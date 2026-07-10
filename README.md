# ChatGPT Novel Production System

这是 zheng zhang 的私有长篇小说生产系统权威仓库。

## 最短启动口令

以后在网页 ChatGPT 中开始当前小说生产任务，只需要说：

`启动当前小说生产任务`

网页 ChatGPT 收到这句话后，必须从 `CURRENT.json` 开始读取；如果 `current_task.status` 为 `ACTIVE`，立即读取 `current_task.handoff_path`，并按当前任务执行。不得要求用户重复解释长期目标、网页/服务器分工、Git 队列或旧 Action 废弃原因。

“启动”是执行口令，不是状态查询。只要 `current_task.next_action` 是网页侧可执行动作，必须在本次会话中实际执行到该动作的终态，例如完成正文、Critic/Strong QA、章节提交事务、Git 提交和 `ready_for_draft_upload` 标记；不得只复述当前状态后结束。只有账号登录、用户专属授权、平台硬错误或仓库冲突确实需要人工时才停下。

- `CURRENT.json`：全局入口与权威版本路由
- `workflow/`：本地长篇小说工作流
- `market-kb/`：共享番茄小说市场拆书知识库
- `novels/`：各小说独立工程
- `server-integration/`：网页写作与服务器样本/上传自动化的 Git 交接协议
- `sample-requests/`：网页或服务器提交的样本获取/拆书请求
- `sample-results/`：服务器返回的样本获取、清洗、统计和拆书结果
- `server-write-requests/`：显式允许服务器 Codex 续写的 Git 请求队列

默认工作流：`v2.2-LTS`。

## 跨会话读取规则

1. 先读取根目录 `CURRENT.json`。
   - 如果 `current_task.status` 为 `ACTIVE`，必须读取 `current_task.handoff_path` 指向的交接文件，并按其中的当前任务执行。
2. 根据 `system.workflow_path` 读取 `workflow.json` 与 `PROTOCOL_INDEX.json`。
3. 只加载本次任务需要的 `WORKFLOW_BUNDLE_*.md` 协议文本，不全量读取所有流程。
4. 新书市场研究读取 `market-kb/` 的最新可变核心文件。
5. 继续旧小说时，从 `CURRENT.json.novels` 找到项目路径，先恢复未完成提交事务，再执行 `MILLION_WORD_RESUME`。
6. 拆书、写章、迁移或真实LTS修复完成后，在同一任务中更新对应GitHub状态和 `CURRENT.json`。
7. 需要服务器下载样本、服务器代写小批次章节或上传番茄草稿时，只通过 `server-integration/` 定义的 Git 文件交接，不使用旧网页 Action。

工作流协议采用 connector-friendly 文本 bundle 保存，机器路由由 `workflow/v2.2-LTS/workflow.json` 与 `PROTOCOL_INDEX.json` 管理；这样不同ChatGPT会话可以按协议名直接定位需要的规则。
