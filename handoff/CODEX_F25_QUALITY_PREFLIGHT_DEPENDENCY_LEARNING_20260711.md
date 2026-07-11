# CODEX F25 LEARNING — QUALITY PREFLIGHT CIRCULAR DEPENDENCY

branch: web-newbook-female-20260710
primary_systemic_handoff_ref: handoff/CODEX_SYSTEMIC_WORKFLOW_QUALITY_AUDIT_20260711.md
finding_ref: web_workflow_discovery/QUALITY_PREFLIGHT_CIRCULAR_DEPENDENCY_F25_20260711.md
status: ADDITIONAL_REAL_FAILURE_CASE_DISCOVERED_DURING_OPENING_REMEDIATION

## What Codex must add to MATERIAL_GAP_CHECK

The systemic audit originally enumerated F01—F24. During exact-current-blob CH001—CH003 remediation, the branch candidate runtime reproduced F25:

`QUALITY_PREFLIGHT_CIRCULAR_DEPENDENCY`

Initial candidate project preflight required opening chapter quality revalidation to be complete.
Holistic READY promotion required production preflight PASS.
This produced a dependency cycle.

Do not migrate that initial design into core.

## Required dependency ownership

1. RULESET_LOAD
   - exact effective ruleset closure.

2. PROJECT_PRODUCTION_PREFLIGHT
   - project production authority only:
     ruleset, project layout, market slice, chapter length recommendation/contract, consolidated contract schema, P0 policy, quality registry existence, router/L0-L4.

3. CHAPTER_CURRENT_BLOB_QUALITY
   - length, P0 numeric, P0 semantic, surface, Strong QA for exact body blob.

4. HOLISTIC_READY_PROMOTION
   - verifies all applicable chapter body gates for exact current blob(s).

5. CHAPTER_COMMIT_TRANSACTION
   - requires holistic quality promotion preflight PASS.

6. ROUTE/HUMAN_GATE
   - first-three manual review, periodic triggers, next chapter permission.

7. PUBLICATION/UPLOAD
   - publication setup receipt, platform identity and upload receipts; independent from prose quality throughput.

Required invariant:

`QUALITY_GATE_DEPENDENCY_GRAPH_IS_ACYCLIC`

## Validation evidence

Branch fix passed exact committed GitHub Blob CI:

- run id `29137923851`
- job id `86505689248`
- artifact id `8244182669`
- artifact digest `sha256:623132d41c64f67057e90d70a37522b621ea55b724be04e09c63971fe171f2c5`

The run asserted:

- production preflight PASS;
- publication preflight BLOCKED;
- candidate prose production authority allowed;
- holistic exact-current-blob promotion PASS;
- publication BLOCKED ignored for prose quality promotion.

## Required negative test

With all project production authorities valid:

1. set chapter quality to REVALIDATION_REQUIRED;
2. production preflight must still PASS;
3. holistic promotion must run and fail because chapter quality evidence is incomplete;
4. add exact-blob quality gate PASS evidence;
5. holistic promotion must PASS without rewriting project preflight;
6. keep publication receipt BLOCKED throughout; prose promotion must remain unaffected.

Treat this handoff as an addendum to the main systemic quality audit. Update the core migration plan and final negative-test suite before closing the systemic task.
