# Execution-Origin Ownership Patch — 2026-07-13

## 1. Purpose and precedence

This mandatory workflow/v2.2-LTS overlay defines who owns a novel-production session according to where the user starts or resumes it.

It supersedes both of these incorrect global assumptions:

- that Web ChatGPT always owns all production work;
- that the user's server always owns machine P0 or continuation work.

Quality gates, exact-current-blob evidence, state transactions and draft-only publication safety remain unchanged. This patch changes executor routing only.

## 2. Session owner is selected by entry surface

A new-book or continuation session must record one of these execution origins:

- `web_chatgpt`
- `server_codex`

The origin is determined by where the user issues the command that starts the new book or resumes the novel.

### 2.1 Web-origin session

When the user starts or resumes a book in Web ChatGPT, Web ChatGPT owns the complete production workflow for that session, including:

- market research and sample requirements;
- new-book bootstrap and publication setup preparation;
- chapter contracts, drafting, revision and continuity control;
- actual machine P0 execution for the exact current Git blob;
- critic review, Strong QA, length/surface/semantic gates and READY promotion;
- chapter-ledger shards, checkpoints, state snapshots and transaction closure;
- recovery/rebind, route advancement, ten-chapter audits and global audits.

In a web-origin session, the server runs only its repository-listener automation:

1. when Git contains a new eligible sample request, download/acquire the requested books and upload the resulting Packet artifacts through Git handoff;
2. when Git contains a newly READY-validated and upload-authorized formal range, upload that exact range to the corresponding Fanqie account's draft box.

The server must not take over prose, P0, QA, state application or continuation merely because it detected repository changes.

### 2.2 Server-origin session

When the user starts or resumes a book directly in the server Codex session, the server owns the complete production workflow for that book session, including:

- market research and sample orchestration;
- sample acquisition and Packet production;
- new-book bootstrap and publication setup preparation;
- chapter contracts, drafting and revision;
- machine P0, critic review, Strong QA and READY promotion;
- ledger/checkpoint/state writes, transaction closure and recovery;
- continuation, audits and upload-ready preparation;
- draft-box upload after the applicable READY and authorization gates.

A server-origin session does not require a separate web-created server-write request for every chapter. The user's server-side new-book or continuation command is the session authorization, and the server must persist the origin/owner in the project handoff and CURRENT state.

## 3. Repository-listener responsibilities

Regardless of who owns the active writing session, the server may continuously listen for these eligible queues:

- sample acquisition and Packet handoff;
- Fanqie draft-box upload.

In web-origin sessions these are the server's only automatic production actions.

In server-origin sessions they are part of the server-owned end-to-end workflow.

## 4. Draft-box upload safety

Draft upload is transport only and must satisfy all of the following:

- exact approved chapter range;
- exact current Git blob set;
- READY evidence for that range;
- correct Fanqie account, author identity and book ID;
- workflow-required upload authorization or approval receipt.

The server may upload drafts automatically when these repository gates are present. It must never publish, release, schedule publication, alter prose during upload, or expand the approved range.

## 5. Ownership persistence and takeover

Every active project/session handoff must record:

- `execution_origin`;
- `execution_owner`;
- `ownership_started_at`;
- the user command or entry event that established ownership.

Ownership persists across short reconnects and server/web restarts for the same active transaction.

Ownership changes only when one of these happens:

1. the user explicitly starts/resumes the book from the other surface and the current transaction is at a safe checkpoint;
2. the user explicitly delegates a named task to the other executor;
3. the current owner writes a safe handoff accepted by the other executor.

Neither side may silently take over an unfinished transaction.

## 6. Machine-gate evidence

A prose-only or model-written PASS is never machine evidence.

The active session owner must actually execute the canonical scripts and bind P0/READY evidence to the exact current Git blob. If the body changes, prior body-bound evidence becomes stale and must be regenerated.

The executor may be web or server; the evidence standard is identical.

## 7. Queue routing

- `sample-requests/` may be consumed by the server listener by default.
- Packet result/handoff queues may be written by the server listener by default.
- draft-upload queues may be consumed by the server listener for an exact READY-authorized range.
- `server-write-requests/` are used only when a web-origin session explicitly hands a named non-listener task to the server; they are not required for server-origin sessions.

## 8. Current migration

For `夜班户籍员：我给非人办身份证`, the current continuation was initiated in Web ChatGPT, so the active session owner remains `web_chatgpt`.

The old pending request `write-20260712-night-registrar-ch020-machine-r1` remains cancelled. The server must not execute it.

The server continues listening for:

- future eligible sample-book/Packet requests;
- future READY and authorized draft-upload ranges for the correct Fanqie account.

## 9. Invariants

- Entry surface selects the full workflow owner.
- Web-origin means web-owned production plus server sample/Packet and draft-upload listeners.
- Server-origin means server-owned end-to-end production.
- No silent cross-executor takeover.
- Exact-current-blob quality evidence is mandatory regardless of executor.
- Draft upload never means publication.
