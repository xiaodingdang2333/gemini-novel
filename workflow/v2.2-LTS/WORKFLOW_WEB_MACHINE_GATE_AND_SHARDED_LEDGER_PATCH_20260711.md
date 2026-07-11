# v2.2-LTS: Web machine gate and sharded chapter ledger patch

status: ACTIVE_SUPPLEMENTAL_PATCH
trigger: WEB_CH003_FALSE_STRONG_QA_AND_MONOLITHIC_LEDGER_WRITE_FAILURE_20260711
priority: P0_TRANSACTION_SAFETY

## 1. Failure evidence

Web ChatGPT wrote CH003 and committed a prose audit claiming Strong QA PASS, but
the repository machine P0 runner failed the same current blob for sustained
short-paragraph and sawtooth runs. The web session also stopped after writing
formal text because it could not safely replace the accumulated
`08_章节事实账本.md` through a whole-file Git write.

This proves two gaps:

1. a model-written PASS string is not machine-gate evidence;
2. an ever-growing monolithic ledger is not a reliable cross-session write
   target for web production.

## 2. Mandatory web-to-server quality handoff

After a web session commits a new or revised formal chapter, its highest allowed
state before server evidence exists is:

`FORMAL_WRITTEN_PENDING_MACHINE_P0`

The same web commit must include a provisional semantic Strong QA file bound to
the new formal SHA-256 and Git blob. It may record `critic_result =
NO_EFFECTIVE_ISSUE` for continuity, causality, originality and character review,
but its final result must remain `PENDING_MACHINE_P0`. This lets the script-only
server distinguish “semantic review completed, machine evidence pending” from
an unreviewed body without spending Codex tokens.

The web session must not set any of these values from prose review alone:

- `qa_result = PASS`
- `current_blob_validated = true`
- `upload_status = ready_for_draft_upload`
- `COMMITTED`

Machine evidence is valid only when all conditions hold:

1. `scripts/p0_dialogue_visual_hard_gate_v2.py` produced a JSON manifest;
2. the manifest records the current Git blob SHA for the chapter;
3. `p0_manifest_result == PASS`;
4. absolute, stale, missing and mandatory-review lists are empty;
5. `scripts/validate_ready_promotion_v22.py` produced `promotion_result == PASS`;
6. the READY manifest still matches the current formal blob.

If machine P0 fails, the server commits the failure artifact and the next web
session must revise the actual chapter body, not only the audit explanation.
Any body edit invalidates all earlier P0/READY evidence.

## 3. Sharded chapter ledger

New chapter transactions use one append-only JSON ledger shard per chapter:

`章节事实账本/CHxxx.json`

The shard is the canonical transaction input for that chapter. It binds the
formal SHA-256, facts, state deltas and state-apply plan without replacing a
growing shared file.

`08_章节事实账本.md` remains a readable legacy aggregate and index. It may be
rebuilt or updated by a server-side serial process, but inability to rewrite it
must not block a transaction whose chapter shard validates successfully.

Rules:

- exactly one canonical shard for each committed chapter;
- the shard chapter, formal path and SHA-256 must match the current formal file;
- facts remain split into confirmed, suspected and disproved;
- `state_apply_plan` must identify every authority file changed by the chapter;
- a shard may not claim `qa_result = PASS` before current-blob machine evidence
  exists;
- server recovery accepts the shard only after its structure and hash pass.

Schema:

`server-integration/schemas/chapter-ledger-shard.schema.json`

## 4. Transaction state extension

The effective state machine is:

`PREPARED`
→ `FORMAL_WRITTEN_PENDING_MACHINE_P0`
→ `MACHINE_P0_PASSED`
→ `STATE_APPLIED`
→ `ROUTE_UPDATED`
→ `COMMITTED`

Compatibility:

- old `FORMAL_WRITTEN` transactions are treated as
  `FORMAL_WRITTEN_PENDING_MACHINE_P0` unless current-blob P0 and READY manifests
  already exist;
- Markdown audit claims never upgrade a transaction;
- server upload preflight independently reruns P0 and READY even for a committed
  transaction.

## 5. Short-command behavior

`启动当前小说生产任务` must execute the current next action. For a chapter
blocked by machine P0, that means reading the committed machine failure,
revising the formal body, committing a new candidate blob and stopping at
`FORMAL_WRITTEN_PENDING_MACHINE_P0`. It must not report completion or upload
readiness until the server has committed passing machine evidence.
