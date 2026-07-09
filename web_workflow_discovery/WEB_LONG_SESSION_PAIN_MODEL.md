# Web Long Session Pain Model

## WHAT_BECOMES_LARGE

Long conversations accumulate chapter drafts, QA reports, script outputs, tool responses, patch explanations, recovery payloads, and repeated project state summaries.

## WHAT_IS_REPEATED

Workflow reminders, current ruleset loading, project summaries, latest QA status, current arc facts, handoff details, P0 evidence, and user-facing progress summaries.

## WHAT_DEPENDS_ON_CHAT_HISTORY

Ideally little. The latest rules state repository state and handoff snapshots are authority. In practice, web sessions still use chat history for recent intent, current approval context, and nuanced revision direction unless those are written back into project state.

## WHAT_ALREADY_USES_MACHINE_STATE

`CURRENT.json`, project JSON, handoff snapshots, QA artifacts, formal chapter blobs, current-blob P0 manifests, market KB JSON, sample registry, transaction files, and audits.

## WHAT_CAN_BE_OFFLOADED_TO_SERVER

Batch writing windows, repeated Strong QA, current-blob metric checks, old draft audits, body-level remediation passes, sample indexing, dedup, source quality audits, Git staging, commit and push, status polling, and resume capsule generation.

## WHAT_MUST_REMAIN_WEB_SIDE

High-level creative direction, user-facing choices, approval of publication setup, cover prompt approval, market direction interpretation, and workflow evolution design unless later replaced by a reviewed server UI.

## SERVER_CAPABILITY_REQUIRED

The server needs resumable jobs, small status endpoints, sliced context retrieval, current-blob QA scripts, per-chapter transactions, idempotent state updates, artifact manifests, batch progress polling, and failure records that do not require the web chat to carry the full execution transcript.

## Classification

ENVIRONMENT_SPECIFIC:

- browser UI slowdown;
- long chat rendering;
- tool block accumulation;
- ChatGPT Action timeout/response-size limits.

CONTEXT_OR_STATE_DESIGN_GAP:

- oversized recovery responses;
- insufficient small next-action APIs;
- repeated full snapshot loading;
- missing explicit resume capsules for some operations;
- relying on chat to keep recent approvals instead of writing durable state.

