# CH018_EXACT_BLOB_REFERENCE_INCIDENT_20260711

status: REMEDIATION_REQUIRED_BEFORE_COMMIT

## Incident

CH018 candidate and formal text are identical and their authoritative Git blob is:

`589e1767dbf496f4c542a21211b57a75cdb6d189`

Several first-pass CH018-R2 quality assets incorrectly recorded local text digest `1e8882221739c8128a7b6a4d7e858e311a9ae9e3` as if it were the Git blob SHA. The prose file itself did not drift, but the affected body-dependent evidence cannot support READY or COMMITTED state.

## Invalidated assets

- 检查点/LENGTH_GATE_CH018_R2_20260711.json
- 检查点/P0_NUMERIC_MANIFEST_CH018_R2_20260711.json
- audits/P0_SEMANTIC_REVIEW_CH018_R2_20260711.md
- 检查点/SURFACE_GATE_CH018_R2_20260711.json
- audits/CRITIC_DEEP_CH018_R2_20260711.md
- 检查点/STRONG_QA_CH018_R2_20260711.json
- 检查点/HOLISTIC_READY_PROMOTION_CH018_R2_20260711.json
- 章节账本/CHLEDGER-CH018.md
- 检查点/CP_CH018_R2_20260711.json
- 状态快照/STATE_SNAPSHOT_CH018_R2_20260711.json

They remain only as incident history and must not be used to resume or promote CH018.

## Remediation

Re-run the full body-dependent chain as CH018-R3 against exact Git blob `589e1767dbf496f4c542a21211b57a75cdb6d189`, then create a new immutable ledger, checkpoint, state snapshot and commit transaction. No prose edit is required; formal text remains unchanged.
