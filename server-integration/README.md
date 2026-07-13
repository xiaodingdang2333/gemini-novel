# Server Integration Contract

This directory defines the Git-based handoff between Web ChatGPT and the server production node.

The old custom GPT Action workflow is not part of this contract. Both execution surfaces exchange authoritative state through committed repository files.

## Execution ownership

The user chooses the complete workflow owner by where the new-book or continuation command is issued.

### Web-origin session

When the user starts or resumes a book in Web ChatGPT:

- Web ChatGPT owns the complete novel-production workflow, including prose, P0, QA, READY, ledgers, state, recovery and continuation.
- The server acts as a repository listener only for:
  1. eligible sample-book acquisition and Packet upload;
  2. exact READY-authorized Fanqie draft-box upload.
- The server must not silently take over writing, quality gates or state transactions.

### Server-origin session

When the user starts or resumes a book directly in the server Codex session:

- Server Codex owns the complete end-to-end novel-production workflow.
- The server may perform market research, sample orchestration, bootstrap, drafting, revision, P0, QA, READY, ledger/state writes, recovery, continuation and draft-upload preparation.
- The user's server-side command is the session authorization; a separate web-created server-write request is not required for every chapter.

Every active handoff must persist `execution_origin`, `execution_owner`, `ownership_started_at` and the entry command/event.

Ownership may change only at a safe checkpoint through an explicit user command or an accepted handoff. Neither side may silently take over an unfinished transaction.

## Sample requests and Packet handoff

Web-origin and server-origin sessions may place eligible sample requests under:

`sample-requests/pending/<request_id>.json`

Every requested book must include title and author. Acquisition automation must declare an allowed legal/access basis and `automation_allowed: true`. Materials that cannot be legally acquired automatically must be marked `manual_material_required`.

Server workers write progress and results under:

`sample-results/<request_id>/status.json`

Allowed committed artifacts include acquisition manifests, normalized Packets, basic statistics and explicitly authorized teardown outputs. Raw copyrighted full text must not be committed unless storage is legally allowed.

## Draft-box upload

The server continuously listens for upload-ready repository state. It may upload only when all workflow gates are present, including:

- exact approved chapter range;
- exact current Git blob set;
- READY evidence for that range;
- a passing project `CREATIVE_CRAFT_PROFILE` and exact-blob sequential Creative Craft review receipt for every chapter to which that profile applies;
- correct Fanqie account, author identity and book ID;
- required upload authorization/approval receipt.

Draft upload is transport only. The server must never publish, release, schedule publication, alter prose during upload or expand the approved range.

## Server write requests

`server-write-requests/pending/` is used only when a web-origin session explicitly hands a named non-listener task to the server.

Such a request must satisfy schema version 1.3 and include current-conversation explicit authorization fields.

A server-origin session does not require this queue for its normal end-to-end work. When a server-origin request record is used, it must identify `execution_origin: server_codex`, `session_owner: server_codex` and the recorded server-side user entry command.

## Quality evidence

A prose-only or model-written PASS is not machine evidence. The active execution owner—web or server—must actually run the canonical scripts and bind P0/READY and Creative Craft evidence to the exact current Git blob. Body edits invalidate prior body-bound evidence.

## Polling

Recommended listener intervals:

- sample queue: every 5 minutes;
- draft-upload readiness: every 1 minute;
- explicitly delegated web-to-server requests: every 2 minutes.

In a web-origin session, polling must not turn repository detection into writing or quality-gate takeover.

Operational commands are documented in `server-integration/SERVER_WORKER_RUNBOOK.md`.

## Safety

Server tools must not:

- bypass paywalls, login controls, CAPTCHA, DRM or anti-crawl controls;
- force-push the repository;
- overwrite the other executor's active transaction;
- upload without account, identity, range and READY verification;
- publish or schedule publication;
- infer execution ownership from convenience rather than the recorded entry surface.
