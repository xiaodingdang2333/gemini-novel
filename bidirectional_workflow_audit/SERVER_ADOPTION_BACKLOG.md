# Server Adoption Backlog

## P0: Retire Old Custom GPT Action Mainline

Problem:

- The old "web Custom GPT + `services/novel-actions` server Action + server-side prose save/upload" workflow performed worse in practice than the current 2.2-LTS Git workflow.
- Treating `openapi-gpt.json` or a 4-operation Action surface as P0 would invest in the wrong path.
- The authoritative web workflow is now the latest `main` of `/home/admin/chatgpt-novel-production-system`.

Impact:

- Server adoption work must be designed around Git artifacts, not the abandoned Action service.
- Old `novel-actions` issues may remain useful as failure history, but not as the target workflow.

Required implementation:

1. Mark old Action workflow as deprecated in shared memory and mirrored AI docs.
2. Stop listing 4-operation `openapi-gpt.json` repair as current P0.
3. Build future server integration around `CURRENT.json`, active ruleset, chapter artifacts, current-blob P0 evidence, handoff snapshots, sample registry and Git commits.
4. Do not revive `runNovelWorkflow` / `runFanqieWorkflow` as the main writing path unless the user explicitly requests legacy maintenance.

## P0: Git Artifact Mapping For Server Alignment

Problem:

Server/Codex cannot safely absorb web workflow capabilities until the Git artifacts that represent state, QA, promotion and handoff are mapped.

Required implementation:

1. Read `CURRENT.json` as the canonical pointer.
2. Resolve active version, overlays and patches.
3. Identify machine-readable chapter/project state.
4. Identify current-blob P0 artifacts and promotion validators.
5. Define server-readable inputs and server-written outputs as files committed to Git.
6. Keep old response-size/next-action failures as lessons for any new job API, not as reasons to repair the old Action mainline.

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
3. Expose queue through the chosen Git-aware server tool or manifest, not through deprecated `novel-actions` by default.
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
