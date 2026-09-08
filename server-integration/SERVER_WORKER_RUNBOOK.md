# Server Worker Runbook

This runbook describes the server scripts and execution routing for the Git handoff contract.

## 1. Resolve execution origin first

Before any novel-production action, read `CURRENT.json` and the active project handoff.

The active session must declare:

- `execution_origin`: `web_chatgpt` or `server_codex`;
- `execution_owner`: matching the origin unless a safe explicit handoff exists;
- `ownership_started_at`;
- the entry command/event that established ownership.

### Web-origin session

When `execution_origin == web_chatgpt`:

- Web ChatGPT owns story planning, prose generation/revision and semantic editorial decisions.
- The server must not generate or revise prose, choose story direction or continue chapters on its own.
- `工程元数据/PROJECT_STATE.json` remains the single dynamic project-state authority.

There are three distinct server paths. Do not mix their permissions.

#### A. Quality dispatcher autowatch

The repository-managed quality autowatch may automatically react to a **non-automation business commit on a registered active production branch**.

It may only:

1. bind exact candidate bytes and emit the candidate fact packet;
2. run deterministic quality, numeric and structure checks;
3. run calibrated context-isolated Codex review when due;
4. validate exact hash-bound evidence;
5. perform atomic promotion, derived state/evidence updates and post-validation after every applicable gate passes.

It may not create or revise prose. Commits authored by automation/receipt processing must not retrigger it.

The normal Web-origin two-pass quality exchange is automatic:

`Web candidate commit → server exact-byte/check pass → Web exact-hash semantic receipt commit → server resume/check/promote`

The user should normally see only `正在检查` during these internal passes.

#### B. Listener workers

Listener workers may automatically perform:

1. eligible sample-book acquisition and Packet Git upload;
2. exact READY-authorized Fanqie draft-box upload.

They do not own story or prose.

#### C. Explicit delegated write worker

Any other Web-to-server write task, including server prose generation or non-quality project mutation, requires an explicit named handoff with current-conversation user authorization.

### Server-origin session

When the user starts or resumes the book in the server Codex session and the project records `execution_origin == server_codex`, the server executes the complete workflow end to end. This includes research, bootstrap, writing, P0, QA, state, recovery, continuation and upload-ready preparation.

A server-origin session does not need one web-created server-write request per chapter. The recorded server-side user command establishes session ownership.

## 2. Quality control-plane runtime

The repository-managed quality control plane consists of:

- `server-integration/runtime/novel-dispatcher-autowatch` — watches remote `main` and registered `novel/*` branch changes, ignores automation-only receipt changes and starts the supervisor for actionable business changes;
- `server-integration/runtime/novel-parallel-supervisor.py` — validates active projects in parallel, serializes isolated model use/promotion where required and only enters full promotion after validation is ready;
- `scripts/novel_automation/server_entrypoint.py` — canonical dispatcher entry point;
- `scripts/novel_automation/*` and `scripts/novel_quality_runtime/*` — deterministic validation and promotion runtimes.

Quality workers use repository-managed source/worktree isolation and must preserve fail-closed behavior, ff-only source refresh, no force-push and promotion rollback guarantees.

## 3. Candidate fact packet

For a Web-origin candidate batch, exact bytes are represented through:

`audits/WEB_REVIEW_QUEUE.json` → `evidence_binding`

This packet includes the exact candidate SHA256, byte count, line count and batch SHA. Web final semantic review binds to this packet. Any later body edit invalidates downstream body-bound evidence.

## 4. Other listener commands

### Sample acquisition and Packet upload

```bash
python3 /home/admin/ai/scripts/novel-git-sample-worker.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --execute --git-commit --git-push --limit 3 --json
```

Optional server Codex deep teardown remains request-controlled:

```bash
python3 /home/admin/ai/scripts/novel-git-sample-worker.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --execute --git-commit --git-push --run-codex \
  --limit 1 --json
```

### Fanqie draft-box upload

```bash
python3 /home/admin/ai/scripts/novel-git-upload-worker.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --execute --git-commit --git-push --limit 1 --json
```

The upload worker performs `scan`, `drafts`, then `verify`. It never publishes.

## 5. Full server-owned production

Use the full server workflow only after the user starts or resumes the book in the server session and ownership has been persisted as `server_codex`.

The server must then read the latest repository state, finish or recover any safe recorded transaction, and execute all workflow gates itself. It must not depend on Web ChatGPT for prose or continuation during that server-owned session.

A server-origin request record, when used, must satisfy schema version 1.3 and include:

- `execution_origin: server_codex`;
- `session_owner: server_codex`;
- `server_session_user_command_recorded: true`;
- the actual `server_session_entry_command`.

## 6. Web-to-server delegated task

In a Web-origin session, a non-quality server write task is allowed only through an explicit named handoff. The request must satisfy schema version 1.3 and include:

- `execution_origin: web_chatgpt`;
- `session_owner: web_chatgpt`;
- `user_explicit_server_authorization: true`;
- `authorization_source: current_conversation`;
- narrow `authorized_scope` and `authorization_timestamp`.

`allow_server_codex: true` alone is insufficient.

The quality dispatcher autowatch described above is not a delegated prose/write queue and must never use its quality authority to broaden into story work.

## 7. User-visible status

Detailed machine state stays in `audits/AUTOMATION_STATUS.json` and related receipts.

`状态卡/PROJECT_STATUS_CARD.json` is derived display only. Normal user-facing states are:

- 正在写
- 正在检查
- 已正式入库

Exception state:

- 已阻塞

When blocked, report: what happened, affected chapter/range, who handles the next step, and whether user action is required. Do not expose raw machine codes by default.

## 8. Upload safety

The upload worker requires:

- `auto_upload_to_drafts: true`;
- `upload_status: ready_for_draft_upload`;
- correct `fanqie_account`, `expected_author_name` and `fanqie_book_id`;
- exact approved upload range/blob set;
- `ready_evidence.qa_passed: true`;
- `ready_evidence.current_blob_validated: true`;
- any workflow-required approval receipt.

It must never alter prose, broaden the range or publish.

## 9. Sample legal gate

Sample automation runs only when the request or book declares `automation_allowed: true` and an allowed legal/access basis. Otherwise it writes `manual_material_required`.

## 10. Git safety

Workers commit only files they generate or update. They never force-push. If `origin/main` advances before push, retry through the canonical safe integration path.

Neither executor may silently overwrite the other executor's unfinished transaction. Quality promotion must remain atomic and roll back the project tree if post-finalization validation fails.

## 11. Timers and triggers

The quality autowatch is commit-driven through the repository-managed timer/service. It may react only within its quality scope.

Recommended separate listener intervals remain:

- read-only poller: every 1 minute;
- draft-upload worker: every 1 minute;
- explicitly delegated write queue: every 2 minutes;
- sample worker: every 5 minutes.

In Web-origin mode, the delegated write timer must ignore ordinary repository changes and process only schema-valid explicitly delegated requests. Quality autowatch authority comes from the registered production branch and canonical quality policy, not from the delegated write queue. In server-origin mode, full production is driven by the active server session/owner state.
