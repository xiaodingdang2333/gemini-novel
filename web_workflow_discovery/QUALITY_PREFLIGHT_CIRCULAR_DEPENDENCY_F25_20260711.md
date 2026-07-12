# F25 — QUALITY_PREFLIGHT_CIRCULAR_DEPENDENCY

incident_id: QUALITY_PREFLIGHT_CIRCULAR_DEPENDENCY_F25_20260711
branch: web-newbook-female-20260710
severity: CRITICAL
status: BRANCH_RUNTIME_FIXED_CORE_MIGRATION_REQUIRED

## Reproduction

The initial candidate `PROJECT_PRODUCTION_PREFLIGHT` design included `CURRENT_BLOB_QUALITY_REVALIDATION_COMPLETE_CH001_CH003` as a production blocker.

The holistic READY validator also required project production preflight PASS before evaluating the exact-current-blob quality registry.

This created a circular dependency:

`chapter quality must be complete -> production preflight PASS`

and

`production preflight PASS -> holistic chapter quality promotion may run`

Therefore a fully repaired chapter could remain unable to obtain the very promotion result needed to clear the preflight blocker.

## Root cause

Gate ownership and dependency layers were not separated clearly enough.

Three distinct responsibilities had been mixed:

1. PROJECT PRODUCTION AUTHORITY
   - Is the project structurally ready for prose production?
   - ruleset closure, layout, market slice, length recommendation/contract, contract schema, P0 bootstrap policy, quality registry, router/L0-L4.

2. CHAPTER CURRENT-BLOB QUALITY
   - Has this exact chapter body passed length, numeric P0, semantic P0, surface and Strong QA?
   - authority: QUALITY_GATE_REGISTRY + HOLISTIC_READY_PROMOTION.

3. ROUTE/HUMAN GATES
   - May the workflow proceed to CH004 after the first three revised chapters?
   - authority: first-three manual review route gate.

Publication/cover evidence is a fourth scope and belongs to PUBLICATION/UPLOAD, not prose production.

## Branch fix

- `scripts/candidate_quality_runtime/validate_project_production_preflight.py`
  - production preflight validates project production authorities only;
  - publication setup receipt is classified under PUBLICATION scope;
  - chapter quality is not a production-preflight dependency.

- `scripts/candidate_quality_runtime/validate_ready_promotion_holistic.py`
  - reads `production_preflight_result` from the scoped preflight;
  - ignores publication-preflight BLOCKED status for prose quality promotion;
  - still requires exact-current-blob gate closure from QUALITY_GATE_REGISTRY.

- current project `工程元数据/PRODUCTION_PREFLIGHT.json`
  - `production_preflight_result: PASS`;
  - `publication_preflight_result: BLOCKED`;
  - chapter quality authority explicitly delegated to QUALITY_GATE_REGISTRY + HOLISTIC_READY_PROMOTION;
  - first-three manual review explicitly delegated to a separate CH004 route gate.

## Exact-blob validation

GitHub Actions run `29137923851`, job `86505689248` passed:

- candidate Python compile;
- CH001—CH003 exact-blob numeric metrics;
- project production preflight PASS;
- publication preflight BLOCKED accepted as a separate scope;
- holistic exact-blob promotion PASS.

Artifact:
- id: `8244182669`
- digest: `sha256:623132d41c64f67057e90d70a37522b621ea55b724be04e09c63971fe171f2c5`

## Core migration requirement for Codex

Codex must preserve an acyclic dependency graph.

Recommended layering:

`RULESET_LOAD`
-> `PROJECT_PRODUCTION_PREFLIGHT`
-> `CHAPTER_CONTRACT/DRAFT`
-> `CURRENT_BLOB_QUALITY_GATES`
-> `HOLISTIC_READY_PROMOTION`
-> `CHAPTER_COMMIT_TRANSACTION`
-> `ROUTE_TRIGGER/HUMAN_REVIEW`

`PUBLICATION_SETUP_RECEIPT`
-> only `PLATFORM_CREATE / DRAFT_UPLOAD / PUBLICATION` actions.

No downstream gate may be required to pass its own upstream precondition.

Required negative test:

- set chapter quality to REVALIDATION_REQUIRED while all project authorities are valid;
- PROJECT_PRODUCTION_PREFLIGHT must PASS;
- HOLISTIC_READY_PROMOTION must run and fail/pass solely on chapter current-blob evidence;
- after exact chapter gates PASS, holistic promotion must PASS without rewriting project preflight;
- publication receipt BLOCKED must not prevent prose quality promotion.
