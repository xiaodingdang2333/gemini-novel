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
- draft-upload preparation and any other non-publication workflow step.

Web ownership may use an available ephemeral execution environment or repository CI initiated and verified by the web session. This does not transfer ownership to the user's server.

A prose-only/model-written PASS is still not machine evidence. Web may write machine PASS only after the actual canonical scripts have run and their outputs are bound to the exact current Git blob.

## 3. Default server scope

The user's server has only these default responsibilities:

1. download/acquire books requested for market-sample teardown;
2. build, stage and upload the corresponding Packet artifacts through Git handoff.

The server must not, by default, write or revise novel prose, run chapter P0/QA/READY gates, apply story state, close chapter transactions, advance routes, perform recovery/rebind, or upload novel chapters.

## 4. Explicit server authorization gate

Any server task outside sample-book acquisition and Packet upload requires explicit user authorization for that exact task.

A valid non-sample server request must contain all of:

- `user_explicit_server_authorization: true`;
- `authorization_source: current_conversation`;
- a narrow `authorized_scope` describing the named task;
- a request timestamp not earlier than the user's instruction;
- the usual pinned base commit, router, ruleset, registry and target branch.

Broad, inherited, implied or previously granted authorization is invalid. Silence is not authorization. `allow_server_codex: true` alone is not authorization.

Pending non-sample server requests that lack this explicit authorization must be cancelled or ignored without execution.

## 5. Machine-gate behavior under web ownership

After web writes or revises a formal chapter, it may temporarily use `FORMAL_WRITTEN_PENDING_MACHINE_P0` while it prepares the exact-blob runtime. It must then execute the canonical machine gates itself and either:

- commit exact-blob PASS/READY evidence and finish the transaction; or
- commit exact-blob failure evidence, revise the actual body, invalidate stale evidence and rerun.

The web session must not stop merely because the user's server has not run a gate. Server availability is not a prose-production dependency.

## 6. Queue routing

- `sample-requests/` and Packet handoff queues may be consumed by the server by default.
- `server-write-requests/` and other non-sample queues are opt-in only and require the explicit authorization fields above.
- A web session must not create a non-sample server request unless the user has explicitly asked for server execution.

## 7. Current migration rule

On activation of this patch:

- cancel the pending request `write-20260712-night-registrar-ch020-machine-r1` because it predates this ownership policy and lacks explicit user authorization;
- return CH020 machine validation, CH011–CH019 canonical rebind, transaction closure and subsequent continuation to Web ChatGPT;
- preserve all existing prose and evidence; do not mark CH020 PASS without actual exact-blob runtime evidence.

## 8. Invariants

- Quality requirements are unchanged.
- Exact-current-blob binding remains mandatory.
- The server is never used for non-sample work by default.
- The user may explicitly delegate a specific non-sample task to the server at any time.
- User intent overrides executor convenience, but never overrides evidence requirements.
