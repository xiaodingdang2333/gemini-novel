# Server Worker Runbook

This runbook describes the server scripts that consume the Git handoff contract.

## Execution ownership

Default novel-production owner is Web ChatGPT.

The user's server has exactly three default responsibilities:

1. acquire/download books requested for market-sample teardown;
2. build, stage and upload the corresponding Packet artifacts through Git handoff;
3. upload READY-validated and workflow-authorized chapters to the Fanqie draft box.

The server does not, by default, write or revise prose, run chapter P0/QA/READY gates, apply story state, close chapter transactions, advance routes, or perform recovery/rebind.

Any non-default server task requires a request created after explicit user authorization in the current conversation. The request must pass the current `server-write-request.schema.json`, including:

- `user_explicit_server_authorization: true`;
- `authorization_source: current_conversation`;
- a narrow `authorized_scope`;
- `authorization_timestamp` not earlier than the user's instruction.

`allow_server_codex: true` by itself is insufficient.

## Scripts

Server-side scripts live in `/home/admin/ai/scripts/`:

- `novel-git-poller.py`: read-only queue and upload candidate scanner.
- `novel-git-sample-worker.py`: processes `sample-requests/pending/*.json`.
- `novel-git-write-worker.py`: processes only explicitly authorized non-default `server-write-requests/pending/*.json`.
- `novel-git-upload-worker.py`: uploads projects marked `ready_for_draft_upload` to drafts only.

The scripts do not use the deprecated custom GPT Action service.

## Dry run

```bash
python3 /home/admin/ai/scripts/novel-git-poller.py \
  --repo /home/admin/chatgpt-novel-production-system --json

python3 /home/admin/ai/scripts/novel-git-sample-worker.py \
  --repo /home/admin/chatgpt-novel-production-system --json

python3 /home/admin/ai/scripts/novel-git-upload-worker.py \
  --repo /home/admin/chatgpt-novel-production-system --json

python3 /home/admin/ai/scripts/novel-git-write-worker.py \
  --repo /home/admin/chatgpt-novel-production-system --json
```

Dry run is read-only unless `--fetch` is used. With `--fetch`, the poller fetches `origin/main` and fast-forwards the local worktree only when it is clean and has no local commits ahead of origin. It never force-resets.

## Execute mode

### Sample acquisition and Packet handoff — default server responsibility

```bash
python3 /home/admin/ai/scripts/novel-git-sample-worker.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --execute --git-commit --git-push --limit 3 --json
```

Optional server Codex deep teardown consumes server Codex quota and remains off by default:

```bash
python3 /home/admin/ai/scripts/novel-git-sample-worker.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --execute --git-commit --git-push --run-codex \
  --limit 1 --json
```

It only runs when the request declares `analysis_engine: server_codex`, `allow_codex: true`, and `codex_scope: packet_deep_teardown`.

### Fanqie draft-box upload — default server responsibility

```bash
python3 /home/admin/ai/scripts/novel-git-upload-worker.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --execute --git-commit --git-push --limit 1 --json
```

This is transport only. It uploads drafts and never publishes, releases or schedules publication.

### Non-default server execution — explicit user authorization only

```bash
python3 /home/admin/ai/scripts/novel-git-write-worker.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --execute --git-commit --git-push --limit 1 --json
```

The worker must reject or skip any request that lacks the explicit current-conversation authorization fields required by schema version 1.2. Pending legacy requests without those fields must not be executed.

## Legal gate for sample acquisition

Sample automation runs only when the request or book declares:

- `automation_allowed: true`;
- `legal_access_basis` is one of `public_domain`, `open_license`, `official_download`, `user_authorized_material`, or `automation_allowed`.

Otherwise the worker marks the material as `manual_required`.

## Sample candidate pool

For sample acquisition, request files should contain five times the desired effective sample count:

- need 1 effective sample: provide 5 candidates;
- need 2 effective samples: provide 10 candidates;
- need 3 effective samples: provide 15 candidates.

The worker attempts candidates in order and stops once `min_effective_samples` is reached. Each candidate attempt updates `sample-results/<request_id>/status.json` so `/novel-jobs` on the 8090 page can show live progress.

## Git safety

Workers commit only files they generate or update. They do not force-push.

If `origin/main` advances before push, the worker records `remote_changed_not_pushed`; a later safe rebase or manual retry is required.

## Fanqie upload safety

Upload worker only processes projects whose project metadata declares the required upload controls, including:

- `auto_upload_to_drafts: true`;
- `upload_status: ready_for_draft_upload`;
- `fanqie_account`;
- `expected_author_name`;
- `fanqie_book_id`;
- `ai_use`;
- `ready_evidence.qa_passed: true`;
- `ready_evidence.current_blob_validated: true`;
- an exact approved upload range/blob set;
- any workflow-required human approval receipt.

It exports formal chapters to a temporary uploader-compatible directory under `/home/admin/ai/output/novel-git-upload/`, then calls the existing Fanqie uploader in this order:

1. `scan`;
2. `drafts`;
3. `verify`.

It uploads drafts only. It never publishes.

## Installed timers

The server timer templates are in `/home/admin/ai/systemd/`:

- `novel-git-poller.timer`: every 1 minute;
- `novel-git-upload-worker.timer`: every 1 minute;
- `novel-git-write-worker.timer`: every 2 minutes, but it must process only schema-valid explicitly authorized requests;
- `novel-git-sample-worker.timer`: every 5 minutes.

Server availability is never a dependency for web-owned prose production, machine P0, QA, state application or route advancement.
