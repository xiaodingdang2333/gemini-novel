# ChatGPT Novel Production System

这是 zheng zhang 的私有长篇小说生产系统权威仓库。

- `CURRENT.json`：全局入口与权威版本路由
- `workflow/`：本地长篇小说工作流
- `market-kb/`：共享番茄小说市场拆书知识库
- `novels/`：各小说独立工程

默认工作流：`v2.2-LTS`。

后续跨会话执行小说任务时，应先读取 `CURRENT.json`，再按路由读取对应工作流、市场知识库或小说工程。
