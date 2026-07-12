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

When `execution_origin == web_chatgpt`, server timers may automatically perform only:

1. eligible sample-book acquisition and Packet Git upload;
2. exact READY-authorized Fanqie draft-box upload.

They must not run prose generation, chapter revision, P0, Strong QA, READY promotion, state application, recovery or continuation.

### Server-origin session

When the user starts or resumes the book in the server Codex session and the project records `execution_origin == server_codex`, the server executes the complete workflow end to end. This includes research, bootstrap, writing, P0, QA, state, recovery, continuation and upload-ready preparation.

A server-origin session does not need one web-created server-write request per chapter. The recorded server-side user command establishes session ownership.

## 2. Scripts

Server-side scripts live in `/home/admin/ai/scripts/`:

- `novel-git-poller.py`: read-only queue, ownership and upload-candidate scanner;
- `novel-git-sample-worker.py`: processes `sample-requests/pending/*.json`;
- `novel-git-write-worker.py`: processes explicit web-to-server handoffs and may support server-origin execution records;
- `novel-git-upload-worker.py`: uploads exact READY-authorized ranges to drafts only.

The deprecated custom GPT Action service is not used.

## 3. Listener commands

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

## 4. Full server-owned production

Use the full server workflow only after the user starts or resumes the book in the server session and ownership has been persisted as `server_codex`.

The server must then read the latest repository state, finish or recover any safe recorded transaction, and execute all workflow gates itself. It must not depend on Web ChatGPT for P0, QA, state or continuation during that server-owned session.

A server-origin request record, when used, must satisfy schema version 1.3 and include:

- `execution_origin: server_codex`;
- `session_owner: server_codex`;
- `server_session_user_command_recorded: true`;
- the actual `server_session_entry_command`.

## 5. Web-to-server delegated task

In a web-origin session, a non-listener server task is allowed only through an explicit named handoff. The request must satisfy schema version 1.3 and include:

- `execution_origin: web_chatgpt`;
- `session_owner: web_chatgpt`;
- `user_explicit_server_authorization: true`;
- `authorization_source: current_conversation`;
- narrow `authorized_scope` and `authorization_timestamp`.

`allow_server_codex: true` alone is insufficient.

## 6. Upload safety

The upload worker requires:

- `auto_upload_to_drafts: true`;
- `upload_status: ready_for_draft_upload`;
- correct `fanqie_account`, `expected_author_name` and `fanqie_book_id`;
- exact approved upload range/blob set;
- `ready_evidence.qa_passed: true`;
- `ready_evidence.current_blob_validated: true`;
- any workflow-required approval receipt.

It must never alter prose, broaden the range or publish.

## 7. Sample legal gate

Sample automation runs only when the request or book declares `automation_allowed: true` and an allowed legal/access basis. Otherwise it writes `manual_material_required`.

## 8. Git safety

Workers commit only files they generate or update. They never force-push. If `origin/main` advances before push, record `remote_changed_not_pushed` and retry through a safe integration path.

Neither executor may silently overwrite the other executor's unfinished transaction.

## 9. Timers

Recommended timers:

- poller: every 1 minute;
- draft-upload worker: every 1 minute;
- explicitly delegated write queue: every 2 minutes;
- sample worker: every 5 minutes.

In web-origin mode, the write timer must ignore ordinary repository changes and process only schema-valid explicitly delegated requests. In server-origin mode, full production is driven by the active server session/owner state rather than by inferring permission from a new Git commit.
