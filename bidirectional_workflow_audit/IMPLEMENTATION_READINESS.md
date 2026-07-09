# Implementation Readiness

## Ready Now

- Create 4-operation `openapi-gpt.json`.
- Add operation-count test.
- Add compact resume capsule.
- Add response-size regression tests.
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
- replacing server production with web-only process.

## Recommended Next Implementation Order

1. Fix Custom GPT 4-operation OpenAPI.
2. Add compact resume and next-action contract tests.
3. Add current-blob P0 to server QA/upload gate.
4. Add required sample queue schema.
5. Add legal/source-quality manifests.
6. Add safe Git automation for authorized sample batches.
7. Add web discovery of server sample batches.

## Success Criteria

- Custom GPT import succeeds under 30-operation and 8000-instruction constraints.
- A web GPT can write/revise a 4-chapter segment through server next_action without guessing fields.
- A long-running server job can complete an 8-10 chapter window and produce a handoff snapshot.
- Upload cannot run when QA/P0 evidence is stale.
- Sample queue can mark allowed, blocked, manual-required, duplicate, quality-rejected and merged states.

