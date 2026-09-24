# 历史兼容说明（4.2.0 已停用）

本文件描述旧 production branch / Git polling 控制面，仅供历史回执解释。4.2.0 当前生产入口见 WEB_SERVER_BATCH_POLICY.json，不得按本文启动新章节生产。

# P7 生产控制面前置激活规则

生效时间：`2026-08-14T10:18:00+08:00`。

本规则只约束在生效时间及之后确认立项的新项目；更早确认的既有项目不追溯补门禁。

新项目完成 P6、准备进入 P7 时，第一份章节合同、第一份写前授权和第一份候选正文出现之前，必须先完成一次纯控制面的生产激活：

1. 最终书名已经确认，生产分支名按 `novel/<confirmed_book_title>` 固定。
2. `workflow/PROJECT_REGISTRY.json` 中该项目已经在 `main` 上登记为 `ACTIVE_PRODUCTION` / `PRODUCTION`，并绑定唯一生产分支。
3. 激活提交必须已经属于 `origin/main` 历史，生产分支也必须包含该 main 提交。
4. 激活提交只允许修改控制面文件；由生命周期激活事务同时生成的 `workflow/project_lifecycle_receipts/<project_id>/ACTIVATE_*.json` 属于控制面凭证。不得同时加入 `草稿/`、`正文/`、`章节合同/`、`章节授权/` 或 `章节审查/` 下的章节生产材料。项目目录中的 `.gitkeep` 与 `说明.md` 仅作为布局占位文件，不视为章节生产材料。
5. 生产分支随后写入 `工程元数据/PRODUCTION_CONTROL_PLANE_ACTIVATION.json`，记录精确的 main 激活提交 SHA；该回执不能倒填来伪造历史顺序，但允许在历史已经客观证明“激活提交早于首个真实章节产物”时补齐遗漏的记录文件。
6. Git 历史必须证明激活提交早于项目第一份草稿正文提交。若正文已经先写，再补登记 main，机器门禁仍判定失败。

目的：让服务器 dispatcher 在第一批正文产生之前就能从 `origin/main` 发现项目，消除“正文等待服务器审核，但服务器因 main 未注册而看不见项目”的循环依赖。

机器权威见 `workflow/current/PRODUCTION_CONTROL_PLANE_ACTIVATION_POLICY.json`；运行时校验见 `scripts/novel_automation/production_control_plane_activation.py`。
