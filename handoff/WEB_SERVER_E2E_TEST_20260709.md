# WEB/SERVER E2E TEST HANDOFF

status: ACTIVE
updated_at: 2026-07-09T23:35:00+08:00

## 最短启动口令

用户以后在网页 ChatGPT 中只需要说：

`启动当前小说生产任务`

网页 ChatGPT 必须自动按本文件继续执行当前 ACTIVE 任务，不得要求用户重复说明终极目标或本轮测试链路。

本口令的语义是 `EXECUTE_CURRENT_NEXT_ACTION_TO_TERMINAL_STATE`。不得只做恢复说明或进度汇报。本轮当 `next_action=WEB_NEW_CHAT_RESUME_AND_WRITE_CH003` 时，必须实际完成 CH003 候选、Critic、返修、Strong QA、提交事务、Git push 和草稿待上传标记后再结束回复。

## 用户当前目标

用户要测试一条完整的网页 ChatGPT + 服务器 Git 队列小说生产链路，不希望再向网页 ChatGPT 重复解释整套任务。

## 用户今晚确认的终极目标

这套仓库和服务器自动化的长期目标不是只完成一次测试，而是建立可长期生产小说的网页/服务器协作系统：

1. 尽量节省服务器 Codex token。主要由网页 ChatGPT 写小说；服务器 Codex 只在明确需要时参与，例如服务器代写、小批量接力、深度拆书或高价值质量审计。
2. 网页 ChatGPT 和服务器 Codex 使用同一套小说质量标准。两边都必须遵守 2.2-LTS 工作流、章节质量门禁、P0/READY 证据、去 AI 味审查、原创性审查和番茄上传前质量要求。
3. 网页 ChatGPT 与服务器 Codex 能互相接力写同一本小说。任何一方写完后都要把正式章节、状态、handoff、QA证据和上传状态提交到 Git，另一方从 Git 恢复继续。
4. 拆书样本尽量由服务器自动完成。服务器可按合法来源和授权边界去起点、飞卢、七猫、晋江、番茄等渠道扫榜/取样；能合法自动下载的自动下载、清洗、packet、基础统计和可选深度拆书；失败或不合规的跳过并换同类替代样本。
5. 如果服务器主动建设长期拆书库，拆书结果必须上传 Git，供后续无论在服务器 Codex 还是网页 ChatGPT 开新书时复用，以减少每次新书拆书耗时。
6. 如果网页开书需要拆书，优先由网页提交样本请求到 Git；服务器自动处理后把结果写回 Git；网页通过 Git 发现结果并继续写作。也可以后续扩展为网页通知服务器接口，但当前权威方案是 Git 队列。
7. 如果服务器开书需要拆书，服务器直接调用样本 worker / SoNovel / 合法来源适配器处理；下载失败、错书、质量不合格或法律状态不允许自动获取时，必须跳过或标记 `MANUAL_MATERIAL_REQUIRED`，不得虚构成功。
8. 用户当前主要使用番茄账号 `桃枝醒醒` 和 `西大水怪`。长期目标是在质量达标、拆书库越来越丰富、流程越来越稳定后，尽量做到每天每个账号都能新开一本书。
9. 每本书开书时目标先写到约十五万字并上传草稿箱，后续用户根据数据人工决定是否续写。
10. 无论正文由网页 ChatGPT 写还是服务器 Codex 写，只要达到上传标准，都应能自动进入番茄草稿上传流程：网页写完后提交 Git，服务器拉取/轮询发现达标正文并上传；服务器写完后也按同一上传契约自动上传。
11. 番茄上传默认只上传草稿，不自动发布。发布、续写、账号策略和是否继续投入由用户根据数据人工决策。
12. 任何自动化都不能牺牲质量。服务器上传前必须独立复验质量，防止网页或服务器自称 QA 通过但实际章节字数不足、格式不统一、正文模板化、AI 味重或证据缺失。

长期职责倾向：

- 网页 ChatGPT：主要写作、新书方向、创意判断、轻量拆书理解、跨会话接力。
- 服务器脚本：Git 轮询、样本请求处理、下载/清洗/packet/基础统计、番茄草稿上传、低成本机械验证。
- 服务器 Codex：可选深度拆书、显式服务器代写、复杂修复、流程审计和高价值质量改造。

重要：不要把旧 custom GPT Action / `services/novel-actions` 当成当前方案。旧方案已废弃。当前终极目标必须围绕 Git 仓库、Git 队列、2.2-LTS 质量证据和服务器 worker 实现。

网页 ChatGPT 读取本仓库后，应主动知道当前测试目标：

1. 网页新开一本小说。
2. 网页按 2.2-LTS 流程判断样本缺口，并把需要下载/拆书的书名和作者名写入 `sample-requests/pending/*.json`。
3. 服务器自动处理样本请求，把 packet/基础统计/可用拆书结果写回 `sample-results/<request_id>/` 并提交 Git。
4. 网页读取服务器返回的样本结果，继续完成新书流程。
5. 网页写第 1 章，按 2.2-LTS 强质量标准自检，通过后保存到项目 `formal/`，并在 `00_PROJECT.json` 标记本章范围 `upload_status=ready_for_draft_upload`。
6. 服务器 upload worker 自动复验质量并上传第 1 章到番茄草稿箱。
7. 网页提交 `server-write-requests/pending/*.json`，请求服务器 Codex 续写第 2 章。
8. 服务器 write worker 写第 2 章，跑质量门禁，通过后标记待上传；upload worker 再上传第 2 章到草稿箱。
9. 用户在网页 ChatGPT 新开会话后，网页应从 Git 恢复项目状态，继续写第 3 章，通过质量门禁后标记待上传；服务器再自动上传草稿。

## 硬规则

- 不使用旧 custom GPT Action / `services/novel-actions` / OpenAPI Action 流程。
- 所有网页与服务器交接只走 Git 文件。
- 网页默认负责主要写作和创意判断。
- 服务器默认负责样本获取/packet/基础统计、显式代写请求、番茄草稿上传。
- 服务器 Codex 代写会消耗服务器 token，只能在 `server-write-requests/pending/*.json` 中显式声明 `allow_server_codex: true` 后执行。
- 服务器上传前会独立复验质量；网页不能只写“QA通过”，必须提交可被脚本校验的正式章节和证据。
- 番茄只上传草稿，不自动发布。

## 网页 ChatGPT 新会话启动时必须读取

1. `CURRENT.json`
2. `workflow/v2.2-LTS/workflow.json`
3. `workflow/v2.2-LTS/PROTOCOL_INDEX.json`
4. 本文件：`handoff/WEB_SERVER_E2E_TEST_20260709.md`
5. `server-integration/README.md`
6. `server-integration/SERVER_WORKER_RUNBOOK.md`
7. 需要提交样本时读取 `sample-requests/examples/`
8. 需要请求服务器代写时读取 `server-write-requests/examples/server-write-request.example.json`

## 样本请求要求

当新书流程需要服务器下载/拆书时，网页应创建：

`sample-requests/pending/<request_id>.json`

样本请求必须使用 5 倍候选池：

- 需要 1 本有效样本：提交 5 本候选。
- 需要 2 本有效样本：提交 10 本候选。
- 需要 3 本有效样本：提交 15 本候选。

字段要求：

- `min_effective_samples = N`
- `max_attempts = N * 5`
- `books.length >= max_attempts`
- `fallback_round` 从 0 开始；补样请求每轮加 1。
- 如果是补样请求，必须设置 `parent_request_id` 指向上一轮失败或不足的请求。

每本样本必须写：

- `title`
- `author`
- `channel`
- `identity_confidence`
- `legal_access_basis`
- `automation_allowed`

不得只给书名。

## 样本任务进度查看规则

网页 ChatGPT 提交样本请求后，不应只等待聊天会话持续运行。后续任意会话都必须通过 Git 状态文件恢复进度：

1. 先读取 `sample-requests/pending/<request_id>.json`。
2. 再读取 `sample-results/<request_id>/status.json`。
3. 如果 `status.json` 不存在，说明服务器尚未回写结果，状态仍按请求文件中的 `status` 判断。
4. 如果 `status.json` 存在且 `status=running`，说明服务器 worker 已认领并正在处理，向用户展示 `progress.stage`、`progress.message` 和已排队书目。
5. 如果 `status=completed` 或 `partially_completed`，读取 packet/teardown/统计结果继续新书流程。
6. 如果 `status=failed`、`manual_material_required` 或有效样本数不足，必须按 2.2-LTS 缺口规则换同类替代样本或扩大搜索范围，不得停在“等服务器”。
7. 自动补样最多 3 轮。第 3 轮仍不足时，停止自动补样，汇总失败原因，建议换相邻题材、扩大平台或由用户提供人工样本。

默认不要让 ChatGPT 高频轮询。用户需要实时看进度时，优先打开 8090 网页：

`/novel-jobs`

该页面从 Git 状态文件读取 sample / upload / server-write 进度，只读展示，不触发任务。

当前 E2E 测试的样本请求如果失败，网页应继续补同一缺口：`OPEN_KNOWLEDGE_GAP_FAST_TRANSMIGRATION_RECENT_NEW_BOOK_SIGNAL`，优先选择同题材、同平台、近期新书信号明确且能通过身份校验的替代样本。

## 服务器代写请求要求

当需要服务器续写 1 章时，网页应创建：

`server-write-requests/pending/<request_id>.json`

最小必要字段：

```json
{
  "schema_version": "1.0",
  "request_id": "write-唯一ID",
  "status": "pending",
  "created_at": "ISO时间",
  "requested_by": "web_chatgpt",
  "project_path": "novels/具体书名",
  "target_mode": "continue_formal",
  "start_after_chapter": 1,
  "chapter_count": 1,
  "quality_profile": "v2.2-LTS-strong",
  "allow_server_codex": true,
  "auto_upload_to_drafts_after_write": true
}
```

## 上传就绪要求

网页写完第 1 章或第 3 章后，如果要求服务器自动上传草稿，必须在该项目 `00_PROJECT.json` 中满足上传契约：

- `auto_upload_to_drafts: true`
- `upload_status: "ready_for_draft_upload"`
- `upload_range.from_chapter`
- `upload_range.to_chapter`
- `fanqie_account`
- `expected_author_name`
- `fanqie_book_id`
- `ai_use`
- `ready_evidence.qa_passed: true`
- `ready_evidence.current_blob_validated: true`

服务器仍会独立复验，不达标则不会上传。

## 用户不需要重复说明的内容

网页 ChatGPT 看到本文件后，应直接按上述端到端测试执行。除非缺少：

- 目标发布账号。
- 番茄作品 ID。
- 用户是否已经在番茄创建作品。
- 合法样本授权/来源依据。

否则不要再要求用户重复解释“网页写、服务器下书拆书、服务器上传、服务器续写”的整体流程。
