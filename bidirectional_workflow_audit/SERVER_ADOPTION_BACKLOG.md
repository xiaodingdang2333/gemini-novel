# Server Adoption Backlog

## P0: Fix Custom GPT Action Surface

Problem:

- `custom-gpt-instructions.md` says public operations are `runNovelWorkflow`, `runFanqieWorkflow`, `getNovelJob`, `saveNovelAssets`.
- Current `openapi.json` exposes 30 path operations.
- `services/novel-actions/openapi-gpt.json` is absent.

Impact:

- Custom GPT import can hit operation limits.
- Web model sees too many low-level operations.
- The "single GPT can write and upload" goal stays fragile.

Required implementation:

1. Generate or restore a 4-operation `openapi-gpt.json`.
2. Keep detailed endpoints internal.
3. Make setup docs point to the 4-operation URL.
4. Add a test that operation count <= 4.
5. Add a smoke test that all workflow stages route through `/v1/actions/novel` and `/v1/actions/fanqie`.

## P0: Response Size and Resume Capsule Hardening

Problem:

Past web failures were caused by oversized restore snapshots and missing executable `next_action.action/payload_schema`.

Required implementation:

1. Add a compact `resume_capsule` response mode.
2. Enforce `next_action.action` and `payload_schema` for every non-terminal state.
3. Keep full context behind paginated `context_get`.
4. Add regression tests for writing, revision, QA, and upload resume.

## P1: Import Web Current-Blob P0 Gate Into Server QA

Problem:

Web repo has executable current-blob P0 dialogue/page-texture scripts. Server QA has length/short paragraph/dialogue checks, but not the full current-blob manifest discipline.

Required implementation:

1. Port or vendor `p0_dialogue_visual_hard_gate_v2.py`.
2. Generate per-book P0 manifests against server formal chapters.
3. Invalidate P0 when formal text changes.
4. Block upload if stale/missing/failing P0 exists.

## P1: REQUIRED_SAMPLE_QUEUE

Problem:

Server has SoNovel queue execution, but no complete machine-readable sample demand queue with legal access state.

Required implementation:

1. Create `required_sample_queue.jsonl`.
2. Store title, author, platform, channel, purpose, priority, identity confidence, legal status, acquisition status, quality status, teardown status, KB merge status.
3. Expose queue through `novel-actions`.
4. Require title+author on every user-facing sample request.

## P1: Legal Source and Source Quality Manifests

Required implementation:

1. `source_candidates.jsonl`.
2. `legal_access_decisions.jsonl`.
3. `acquisition_manifest.json`.
4. `source_quality_audit.json`.
5. `dedup_manifest.json`.
6. `registration_manifest.json`.

## P2: Git Automation For Authorized Samples

Required implementation:

1. Fetch first.
2. Check dirty worktree.
3. Lock sample commits.
4. Commit only generated manifests and allowed sample artifacts.
5. Never force push.
6. Record commit hash and push status.

## P2: Web-to-Server Handoff Contract

Required implementation:

1. Web identifies material gap.
2. Server creates queue.
3. Server acquires/normalizes/audits allowed samples.
4. Server commits/pushes.
5. Web sees `NEW_SAMPLE_BATCH`.
6. Web decides whether KB teardown or saturation check is needed.

