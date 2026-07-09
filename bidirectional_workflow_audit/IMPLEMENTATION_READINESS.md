# Implementation Readiness

## Ready Now

- Mark the old Custom GPT / `novel-actions` writing mainline as deprecated.
- Build a Git artifact map from the 2.2-LTS workflow to server-readable inputs and outputs.
- Port current-blob P0 manifest scripts into server QA.
- Add `REQUIRED_SAMPLE_QUEUE` schema and empty state.

## Needs Design Before Coding

- exact sample queue storage location;
- whether sample artifacts live in web repo, server repo, or a shared material repo;
- Git push authority for automated sample commits;
- legal-source adapter list;
- how web discovers `NEW_SAMPLE_BATCH`.

## Not Ready

- fully automatic copyrighted full-novel acquisition;
- direct remote main mutation by long-running server jobs without lock and fetch-first policy;
- replacing web workflow with server-only process;
- replacing server production with web-only process;
- reviving the deprecated Custom GPT Action writing flow as the main path.

## Recommended Next Implementation Order

1. Retire the old Custom GPT Action mainline in docs and memory.
2. Map the 2.2-LTS Git workflow artifacts to server-side execution responsibilities.
3. Add current-blob P0 to server QA/upload gate.
4. Add required sample queue schema.
5. Add legal/source-quality manifests.
6. Add safe Git automation for authorized sample batches.
7. Add web discovery of server sample batches.

## Success Criteria

- Reports and memory no longer present the old 4-operation OpenAPI as the current P0.
- Server tooling can read the current web workflow pointer and identify required artifacts without relying on chat history.
- A long-running server job can complete an 8-10 chapter window and produce a handoff snapshot.
- Upload cannot run when QA/P0 evidence is stale.
- Sample queue can mark allowed, blocked, manual-required, duplicate, quality-rejected and merged states.
