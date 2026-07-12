# CODEX SYSTEMIC WORKFLOW QUALITY AUDIT HANDOFF — 2026-07-11

branch: web-newbook-female-20260710
status: READY_FOR_CODEX_MATERIAL_GAP_CHECK_AFTER_CURRENT_MAIN_LTS_TASK_REACHES_SAFE_POINT
merge_policy: DO_NOT_BLIND_MERGE_BRANCH_CANDIDATES
core_main_modified_by_web: NO

## Codex execution order

1. Read latest `main/CURRENT.json` first.
2. Recover/finish the active server Codex LTS optimization transaction or reach a documented safe point. Do not abandon or overwrite that task because this branch exists.
3. Fetch/compare `web-newbook-female-20260710` against the latest main and the branch start/base history.
4. Read, in order:
   - `web_workflow_discovery/SYSTEMIC_QUALITY_AND_WORKFLOW_AUDIT_20260711.md`
   - `web_workflow_discovery/SYSTEMIC_FIX_STATUS_20260711.json`
   - `web_workflow_discovery/EFFECTIVE_RULESET_CLOSURE_FAILURE_20260711.md`
   - `web_workflow_discovery/CANDIDATE_QUALITY_RUNTIME_SELFTEST_20260711.md`
   - `novels/夜班户籍员：我给非人办身份证/audits/CHAPTER_LENGTH_GATE_INCIDENT_CH001_CH003_20260711.md`
   - `novels/夜班户籍员：我给非人办身份证/audits/P0_DIALOGUE_VISUAL_GATE_INCIDENT_CH001_CH003_20260711.md`
5. Inspect all candidate runtime/model files under:
   - `web_workflow_discovery/candidate-runtime/`
   - `scripts/candidate_quality_runtime/`
6. Inspect current project containment/control assets:
   - `工程元数据/EFFECTIVE_RULESET_LOAD_RECEIPT.json`
   - `工程元数据/PROJECT_LAYOUT.json`
   - `工程元数据/QUALITY_GATE_REGISTRY.json`
   - `工程元数据/PRODUCTION_PREFLIGHT.json`
   - `CHAPTER_LENGTH_CONTRACT.md`
   - migrated `07_章节功能与合同协议.md`
   - `publication-setup/.../PUBLICATION_SETUP_RECEIPT.json`
7. Run `MATERIAL_GAP_CHECK` against the latest core state before changing LTS.
8. Treat the branch as executable reproduction/evidence and candidate design, not as a pre-approved core patch.

## Root systemic failure class

The opening-chapter failures are one systemic REAL_FAILURE_CASE:

`DOCUMENTED_MANDATORY_GATE_PRESENT_BUT_NOT_FAIL_CLOSED_IN_EXECUTION`

The quality rules are often stricter than the machine-reachable/machine-enforced path.

Observed real outcome:

- canonical entry path could legally miss mandatory overlays;
- stale base chapter contract was instantiated;
- no chapter length contract existed;
- no current-blob P0 manifest existed;
- obvious 10+ pure-dialogue hard failure remained in CH001;
- unsupported Strong QA PASS was written;
- CH001/CH002 reached historical COMMITTED state;
- user, not workflow, caught overlong/overloaded chapters and serial Q&A prose.

The invariant to restore is:

`A_DOCUMENTED_MANDATORY_GATE_CANNOT_BE_SKIPPED_AND_STILL_PRODUCE_COMMITTED_OR_READY_STATE`

and:

`ALL_MACHINE_QUALITY_RESULTS_BIND_TO_EXACT_CURRENT_BODY_BLOBS_AND_EXACT_EFFECTIVE_RULESET_ID`

## Priority order

### P0-A — Canonical effective ruleset closure

Implement a machine-readable canonical effective ruleset manifest under the workflow core or an equivalent canonical location.

It must contain:

- base version;
- required machine files;
- base bundles;
- mandatory overlays;
- active overlays;
- protocol-to-overlay bindings;
- ruleset identity/version/hash.

`CURRENT.json` and/or `workflow.json` must point to it.

A mandatory rule may not require model memory or repository-wide search to be discovered.

Candidate refs:
- `candidate-runtime/EFFECTIVE_RULESET_CANDIDATE_V1.json`
- `candidate-runtime/PROTOCOL_GATE_BINDINGS_CANDIDATE_V1.json`
- `scripts/candidate_quality_runtime/validate_effective_ruleset_preflight.py`

### P0-B — Consolidated contract/schema preflight

Stop creating chapter contracts from the stale base Bundle 01 template.

Create one machine-readable merged contract schema/registry for the effective ruleset. Overlay field additions must update this registry transactionally.

Before CH001 candidate and after ruleset/schema migration, run project production preflight.

Required preflight includes:

- exact ruleset closure;
- project layout;
- project market slice;
- project chapter length recommendation;
- locked project chapter length contract;
- merged active contract schema;
- P0 reference/bootstrap policy;
- quality gate registry;
- publication setup receipt for new books;
- router/L0/L1/current L2/L3/L4 pointers.

Candidate ref:
- `scripts/candidate_quality_runtime/validate_project_production_preflight.py`

### P0-C — Exact-blob quality state authority and commit lock

Introduce one machine quality authority, candidate name:

`工程元数据/QUALITY_GATE_REGISTRY.json`

Commit transaction state and quality promotion state must be separate.

A historically COMMITTED chapter may be demoted to `REVALIDATION_REQUIRED` without rewriting history.

For each exact current formal blob, require:

- length gate;
- P0 numeric gate;
- P0 semantic gate;
- surface gate;
- Strong QA with complete evidence;
- applicable local-window gate;
- holistic READY receipt.

Body SHA change invalidates all body-dependent evidence.

`CHAPTER_COMMIT_TRANSACTION` must require `QUALITY_PROMOTION_PREFLIGHT == PASS` for the exact current blob before PREPARED.

Never accept Markdown `Strong QA: PASS` as a commit precondition by itself.

Candidate refs:
- `candidate-runtime/QUALITY_PROMOTION_MODEL_CANDIDATE_V1.json`
- `scripts/candidate_quality_runtime/validate_ready_promotion_holistic.py`

### P0-D — Generic project-layout-aware quality tooling

Current scripts hard-code one historical project layout and naming pattern.

Core workflow says `正文/`; server tools expect `formal/CHxxx_*`; current project uses `正文/第xxx章_*`.

Add mandatory `PROJECT_LAYOUT` and a common chapter resolver/body extractor used by P0/length/READY/server adapters.

Candidate runtime already supports:

- `CH001_*.md`
- `第001章_*.md`
- `第1章...md`

It removes a normal first-line chapter title when it matches declared title patterns.

It separately classifies spoken dialogue and `【interface/system message】` blocks. UI blocks remain part of short/sawtooth page metrics but do not inflate spoken-dialogue ratios.

New books support `ABSOLUTE_ONLY_BOOTSTRAP`; a failing opening chapter cannot become its own reference band.

Candidate refs:
- `candidate-runtime/PROJECT_LAYOUT_AND_CONTROL_PLANE_CANDIDATE_V1.json`
- `scripts/candidate_quality_runtime/common.py`
- `scripts/candidate_quality_runtime/chapter_metrics_gate.py`

Exact committed Blob selftest evidence:
- `web_workflow_discovery/CANDIDATE_QUALITY_RUNTIME_SELFTEST_20260711.md`
- GitHub Actions run 29135396297 / job 86498604021 — PASS

### P0-E — Server control-plane/evidence binding

Separate ownership:

`00_作品总控.md`
- story/workflow route authority.

`00_PROJECT.json`
- server transport/integration authority only.

Remove independent ownership of `next_action/current_arc/current_volume/story state` from server transport file.
Derived caches such as `formal_until` require `derived_from_router_sha`.

Server upload must not trust `qa_passed=true` and `current_blob_validated=true` booleans as primary evidence.
Require a holistic READY receipt, exact upload blob-set ID, effective ruleset ID/hash and human review evidence when applicable.

Server write requests must pin:

- target branch/ref;
- base commit SHA;
- router SHA;
- expected formal_until;
- latest commit id;
- effective ruleset ID/hash;
- quality registry SHA;
- project layout SHA.

Stale base => fail/requeue, never continue on newer unverified project state.

Candidate ref:
- `candidate-runtime/PROJECT_LAYOUT_AND_CONTROL_PLANE_CANDIDATE_V1.json`

### P1-A — Publication setup receipt authority

Base flow says automatic cover generation; active overlay requires complete prompt display and explicit user approval before generation.

Current project had `PUBLICATION_SETUP_READY` without preserved prompt approval/artifact chain; user later rejected the generated cover.

Add machine `PUBLICATION_SETUP_RECEIPT` and derive READY from receipt PASS.

Do not fabricate historical approval evidence.

Candidate refs:
- `candidate-runtime/WORKFLOW_IDENTITY_REGISTRY_AND_PUBLICATION_CANDIDATE_V1.json`
- current project `PUBLICATION_SETUP_GATE_INCIDENT_20260711.md`
- current project `PUBLICATION_SETUP_RECEIPT.json`

### P1-B — Sample request/evidence scope alignment

Distinguish:

- USER_VISIBLE_POOL: at least 2N verified title+author alternatives when enough sources exist;
- AUTOMATION_CANDIDATE_POOL: default 5N for server fallback.

A shorter user-visible list may be a view over a larger machine pool; server automation still receives 5N.

Remove `automation_allowed` from legal_access_basis. Legal/source authority and automation permission are separate concepts.

For SAMPLE_PARTIAL require:

- available chapter ranges;
- complete chapter boundary status;
- supported teardown layers;
- evidence duties;
- unsupported claims;
- confidence per layer;
- lifecycle_claim_allowed.

PARTIAL evidence cannot populate unsupported mid/late/lifecycle fields as facts.

Candidate ref:
- `candidate-runtime/SAMPLE_AND_FINAL_AUDIT_POLICY_CANDIDATE_V1.json`

### P1-C — Final production-goal audit trigger

Do not wait for 100 chapters before full-book reader-promise/global drift audit.

At `PRODUCTION_GOAL_REACHED` or final completion:

1. audit final trailing partial local window against current blobs;
2. close/audit current ARC if open;
3. run final volume convergence;
4. run GLOBAL_100_CHAPTER_AUDIT responsibilities with `FINAL_BOOK_SCOPE` regardless of chapter count;
5. compare title/synopsis/tags/opening promise/market engine against final book payoffs;
6. run final holistic current-blob READY validation;
7. build final recovery/handoff package.

This is required for 20万字/60—80章 books.

Candidate refs:
- `candidate-runtime/SAMPLE_AND_FINAL_AUDIT_POLICY_CANDIDATE_V1.json`
- `candidate-runtime/PROTOCOL_GATE_BINDINGS_CANDIDATE_V1.json`

### P1-D — Effective ruleset identity in session/server handoff

Persist exact:

- workflow_base_version;
- effective_ruleset_id;
- manifest ref/SHA;
- protocol binding ref/SHA.

SESSION_HANDOFF and server write requests must carry these identities plus ruleset/load/quality/router/layout refs and SHAs.

`2.2`, `2.2-LTS` or `v2.2-LTS-strong` alone are not reproducible rule identities.

Candidate ref:
- `candidate-runtime/WORKFLOW_IDENTITY_REGISTRY_AND_PUBLICATION_CANDIDATE_V1.json`

### P2-A — Execution-policy scope cleanup

Every gate must declare scope:

- GLOBAL
- CURRENT_TASK
- PROJECT_ID
- PROTOCOL
- BRANCH

Current task-specific real Fanqie book-id formal-write gate must not sit as an unscoped global execution-policy field.

### P2-B — Project registry semantics/inventory

Current continue policy says resolve from novels registry, but CURRENT.novels only contains the E2E project while repository novel assets are broader.

Do a repo-wide `novels/` inventory and choose explicitly:

A. CURRENT.novels is complete registry and must be rebuilt/validated; or
B. CURRENT.novels is active cache and a separate complete `PROJECT_REGISTRY.json` becomes canonical.

Candidate recommendation is B.

Do not mark F23 fixed until inventory/reconciliation completes.

## Required negative tests

Core migration is not accepted until these tests are implemented and pass:

1. Ignore/remove chapter-length overlay -> production/Strong QA preflight fails before PASS.
2. Ignore/remove dialogue visual overlay -> P0/Strong QA preflight fails.
3. Add a new mandatory overlay to canonical manifest -> loader discovers it without prompt/model-memory change.
4. Start a new book without PROJECT_CHAPTER_LENGTH_RECOMMENDATION -> CH001 candidate blocked.
5. Start a new book without CHAPTER_LENGTH_CONTRACT -> CH001 candidate blocked.
6. Use `正文/第001章_*.md` -> P0/length/READY resolve the chapter correctly.
7. Use a UI-heavy chapter with multiple `【system message】` blocks -> UI is separate from spoken-dialogue ratio but still participates in sawtooth/page texture.
8. Create 10 pure-dialogue paragraphs -> numeric hard gate fails `SERIAL_DIALOGUE_ABSOLUTE_FAIL`.
9. P0 numeric values pass but semantic review says transcript-mode FAIL -> READY remains blocked.
10. Write Markdown `Strong QA: PASS` without exact-blob machine evidence -> commit PREPARED blocked.
11. Commit a chapter, then change formal body SHA -> quality state becomes REVALIDATION_REQUIRED; historical commit remains historical.
12. Manually flip server `qa_passed/current_blob_validated` booleans -> upload validator still blocks without ready receipt exact blob closure.
13. Create server write request, then change router/formal_until/ruleset manifest -> stale request fails/requeues.
14. Generate a workflow-valid 2N user sample list but machine automation pool <5N -> server request construction must expand/retain machine pool rather than surprise-fail after handoff.
15. Use `legal_access_basis=automation_allowed` -> schema rejects it.
16. Mark sample PARTIAL with CH001—CH015 and populate mid/late lifecycle facts -> scope validator rejects unsupported claims.
17. Generate cover without preserved prompt approval evidence -> publication setup receipt does not PASS.
18. Finish a 67-chapter or 70-chapter book -> FINAL_BOOK_SCOPE global audit and trailing-window policy run.
19. Resume new chat with handoff manifest SHA different from current effective ruleset -> resume blocks for migration/reload.
20. Existing project has both 00 router and server transport state with different next_action -> control-plane validator identifies drift; server state cannot override story router.

## Current novel handling

Do not continue CH003 commit recovery or CH004 yet.

Current project state is intentionally honest:

- CH001 historical transaction: COMMITTED; quality_state: REVALIDATION_REQUIRED.
- CH002 historical transaction: COMMITTED; quality_state: REVALIDATION_REQUIRED.
- CH003 historical transaction: FORMAL_WRITTEN; quality_state: REVALIDATION_REQUIRED.

Project ruleset closure: PASS for branch candidate 19/19 exact rules.
Project layout: declared.
Project market slice chapter-length recommendation: added EVIDENCE_PARTIAL.
Project chapter length contract: LOCKED.
CH001—CH003 contracts: migrated to merged active-overlay candidate schema.
Project production preflight: still BLOCKED only on:

- PUBLICATION_SETUP_RECEIPT_PASS;
- CURRENT_BLOB_QUALITY_REVALIDATION_COMPLETE_CH001_CH003.

The opening prose still needs正文-level P0 remediation, exact current-body recount, numeric+semantic P0 rerun, surface gate, Critic, Strong QA and holistic promotion.

Do not mechanically merge short paragraphs or delete dialogue. Preserve locked facts/ledgers and restore scene state, character-specific judgment sources, third-person organization, background context, information cost and action results.

## Candidate code validation boundary

Candidate runtime exact committed Git blobs passed selftest.

This does NOT mean core workflow/server integration is already fixed. The branch deliberately did not modify:

- root CURRENT.json;
- workflow/v2.2-LTS/;
- server-integration/;
- shared market-kb mutable core.

Codex must migrate accepted controls deliberately and run existing-project compatibility tests.

## Final instruction

Do not close this work by saying “the three chapters were repaired.”

The novel is the reproduction case.

The task is closed only when the canonical core path makes it impossible for a documented mandatory gate to be skipped while still producing COMMITTED or READY state, and migration tests show existing projects/server workers still operate safely.
