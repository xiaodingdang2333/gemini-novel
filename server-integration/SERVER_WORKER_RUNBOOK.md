# Server Worker Runbook

This runbook describes the server scripts that consume the Git handoff contract.

## Scripts

Server-side scripts live in `/home/admin/ai/scripts/`:

- `novel-git-poller.py`: read-only queue and upload candidate scanner.
- `novel-git-sample-worker.py`: processes `sample-requests/pending/*.json`.
- `novel-git-write-worker.py`: processes explicit `server-write-requests/pending/*.json`.
- `novel-git-upload-worker.py`: uploads projects marked `ready_for_draft_upload`.

The scripts do not use the deprecated custom GPT Action service.

## Dry Run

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

Dry run is read-only unless `--fetch` is used. With `--fetch`, the poller fetches
`origin/main` and fast-forwards the local worktree only when it is clean and has
no local commits ahead of origin. It never force-resets.

## Execute Mode

Sample requests:

```bash
python3 /home/admin/ai/scripts/novel-git-sample-worker.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --execute --git-commit --git-push --limit 3 --json
```

Optional server Codex deep teardown:

```bash
python3 /home/admin/ai/scripts/novel-git-sample-worker.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --execute --git-commit --git-push --run-codex \
  --limit 1 --json
```

`--run-codex` consumes server Codex quota and is intentionally not enabled in
the default timer. It only runs when the request also declares
`analysis_engine: server_codex`, `allow_codex: true`, and
`codex_scope: packet_deep_teardown`.

Upload-ready projects:

```bash
python3 /home/admin/ai/scripts/novel-git-upload-worker.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --execute --git-commit --git-push --limit 1 --json
```

Explicit server-side writing:

```bash
python3 /home/admin/ai/scripts/novel-git-write-worker.py \
  --repo /home/admin/chatgpt-novel-production-system \
  --execute --git-commit --git-push --limit 1 --json
```

This command consumes server Codex quota. It only processes requests that
declare `allow_server_codex: true`.

## Legal Gate

Sample automation runs only when the request or book declares:

- `automation_allowed: true`
- `legal_access_basis` is one of:
  - `public_domain`
  - `open_license`
  - `official_download`
  - `user_authorized_material`
  - `automation_allowed`

Otherwise the worker marks the material as `manual_required`.

## Sample Candidate Pool

For sample acquisition, request files should contain five times the desired
effective sample count:

- need 1 effective sample: provide 5 candidates
- need 2 effective samples: provide 10 candidates
- need 3 effective samples: provide 15 candidates

The worker attempts candidates in order and stops once `min_effective_samples`
is reached. Each candidate attempt updates `sample-results/<request_id>/status.json`
so `/novel-jobs` on the 8090 page can show live progress.

## Git Safety

Workers commit only files they generate or update. They do not force-push.

If `origin/main` advances before push, the worker records
`remote_changed_not_pushed`; a later safe rebase or manual retry is required.

## Fanqie Upload Safety

Upload worker only processes projects whose `00_PROJECT.json` declares:

- `auto_upload_to_drafts: true`
- `upload_status: ready_for_draft_upload`
- `fanqie_account`
- `expected_author_name`
- `fanqie_book_id`
- `ai_use`
- `ready_evidence.qa_passed: true`
- `ready_evidence.current_blob_validated: true`

It exports web project chapters from `formal/CHxxx_*.md` to a temporary
uploader-compatible directory under:

`/home/admin/ai/output/novel-git-upload/`

Then it calls the existing Fanqie uploader:

1. `scan`
2. `drafts`
3. `verify`

It uploads drafts only. It does not publish.

## Installed Timers

The server timer templates are in `/home/admin/ai/systemd/` and are installed as:

- `novel-git-poller.timer`: every 1 minute
- `novel-git-upload-worker.timer`: every 1 minute
- `novel-git-write-worker.timer`: every 2 minutes
- `novel-git-sample-worker.timer`: every 5 minutes

The installed timers run without `--run-codex` by default.
