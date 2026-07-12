# Web Default Execution Ownership Patch — 2026-07-13

## 1. Purpose and precedence

This patch is a mandatory overlay for workflow/v2.2-LTS and supersedes any earlier rule that assigns prose production, machine P0, Strong QA, READY promotion, chapter state application, ledger/checkpoint writing, transaction closure, recovery, or continuation to the user's server by default.

The quality gates remain mandatory. Only the default executor changes.

## 2. Default execution owner

Unless the user explicitly requests server execution for a named task in the current conversation, Web ChatGPT owns and completes all novel-production work, including:

- new-book bootstrap and market reasoning;
- chapter contracts, drafting and revision;
- critic review and Strong QA;
- actual machine P0 execution for the exact current Git blob;
- length, surface, semantic and READY validation;
- chapter-ledger shard, checkpoint and state-snapshot writes;
- commit-transaction closure, recovery/rebind and route advancement;
- local ten-chapter audits and global audits;
- draft-upload preparation and every other production step not explicitly assigned to the server below.

Web ownership may use an available ephemeral execution environment or repository CI initiated and verified by the web session. This does not transfer ownership to the user's server.

A prose-only/model-written PASS is still not machine evidence. Web may write machine PASS only after the actual canonical scripts have run and their outputs are bound to the exact current Git blob.

## 3. Default server scope

The user's server has exactly these default responsibilities:

1. download/acquire books requested for market-sample teardown;
2. build, stage and upload the corresponding Packet artifacts through Git handoff;
3. upload already-authorized, READY-validated novel chapters to the Fanqie draft box.

Draft-box upload is transport only. The server must verify the exact approved upload range and current-blob READY evidence before upload. It must never auto-publish, release, schedule publication, alter chapter prose, or expand the approved upload range.

Outside these three default responsibilities, the server must not, by default, write or revise novel prose, run chapter P0/QA/READY gates, apply story state, close chapter transactions, advance routes, or perform recovery/rebind.

## 4. Explicit server authorization gate

Any server task outside sample-book acquisition, Packet upload, and authorized draft-box upload requires explicit user authorization for that exact task.

A valid non-default server request must contain all of:

- `user_explicit_server_authorization: true`;
- `authorization_source: current_conversation`;
- a narrow `authorized_scope` describing the named task;
- a request timestamp not earlier than the user's instruction;
- the usual pinned base commit, router, ruleset, registry and target branch.

Broad, inherited, implied or previously granted authorization is invalid. Silence is not authorization. `allow_server_codex: true` alone is not authorization.

Pending non-default server requests that lack this explicit authorization must be cancelled or ignored without execution.

## 5. Machine-gate behavior under web ownership

After web writes or revises a formal chapter, it may temporarily use `FORMAL_WRITTEN_PENDING_MACHINE_P0` while it prepares the exact-blob runtime. It must then execute the canonical machine gates itself and either:

- commit exact-blob PASS/READY evidence and finish the transaction; or
- commit exact-blob failure evidence, revise the actual body, invalidate stale evidence and rerun.

The web session must not stop merely because the user's server has not run a gate. Server availability is not a prose-production dependency.

## 6. Queue routing

- `sample-requests/` and Packet handoff queues may be consumed by the server by default.
- draft-upload queues may be consumed by the server by default only for an exact READY-validated range that has the workflow-required upload authorization/approval receipt.
- `server-write-requests/` and all other non-default queues are opt-in only and require the explicit authorization fields above.
- A web session must not create a non-default server request unless the user has explicitly asked for server execution.

## 7. Current migration rule

On activation of this patch:

- cancel the pending request `write-20260712-night-registrar-ch020-machine-r1` because it predates this ownership policy and lacks explicit user authorization;
- return CH020 machine validation, CH011–CH019 canonical rebind, transaction closure and subsequent continuation to Web ChatGPT;
- preserve all existing prose and evidence; do not mark CH020 PASS without actual exact-blob runtime evidence;
- preserve server draft-box upload as a default responsibility, subject to exact-range READY validation and the existing `DRAFT_UPLOAD_ONLY_NEVER_AUTO_PUBLISH` policy.

## 8. Invariants

- Quality requirements are unchanged.
- Exact-current-blob binding remains mandatory.
- Server default scope is limited to sample-book download, Packet upload and authorized draft-box upload.
- The user may explicitly delegate a specific additional task to the server at any time.
- Draft upload never means publication.
- User intent overrides executor convenience, but never overrides evidence requirements.
