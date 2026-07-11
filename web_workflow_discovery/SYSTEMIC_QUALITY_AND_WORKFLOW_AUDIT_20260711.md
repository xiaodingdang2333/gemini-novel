# SYSTEMIC_QUALITY_AND_WORKFLOW_AUDIT_20260711

branch: web-newbook-female-20260710
status: CANDIDATE_FIXES_IN_PROGRESS
scope: CURRENT.json -> workflow/v2.2-LTS -> mandatory/active overlays -> project bootstrap -> chapter production -> machine P0 -> Strong QA -> commit -> READY -> server handoff/upload -> session resume -> final goal audit
change_policy: DO_NOT_MODIFY_MAIN_OR_WORKFLOW_V2_2_LTS_OR_SERVER_INTEGRATION_CORE_WHILE_SERVER_CODEX_LTS_OPTIMIZATION_IS_ACTIVE

## Executive conclusion

The CH001—CH003 failures in 《夜班户籍员：我给非人办身份证》 are not isolated prose mistakes. A full workflow audit found multiple places where the documented quality policy is stricter than the machine-reachable or machine-enforced execution path.

The dominant failure class is:

`DOCUMENTED_GATE_PRESENT_BUT_NOT_FAIL_CLOSED_IN_EXECUTION`

The system currently has strong rules, but a new executor/session/project can still:

- miss mandatory overlays;
- instantiate stale base templates;
- skip machine evidence generation;
- use project-specific scripts that do not match the current project layout;
- record Markdown PASS or booleans without current-blob evidence closure;
- commit chapters before promotion evidence is machine-complete;
- resume a new session with `workflow_version` but without the effective ruleset identity;
- finish a sub-100-chapter book without the full-book reader-promise/global audit.

Fixing only the three opening chapters would not close these failure classes.

---

## Finding F01 — Canonical ruleset closure failure

severity: CRITICAL
failure_class: ACTIVE_RULESET_NOT_REACHABLE_FROM_CANONICAL_ENTRYPOINT
reproduced: YES

`CURRENT.json` points to `workflow/v2.2-LTS`.
`workflow.json` names protocols but does not enumerate active/mandatory overlays.
`PROTOCOL_INDEX.json` indexes only five base bundles and explicitly instructs executors to read only the bundle(s) required by the requested protocol.
`web_workflow_discovery/ACTIVE_RULESET_MANIFEST.md` separately declares `2.2-LTS plus mandatory/active overlays`, but it is not referenced by CURRENT/workflow/PROTOCOL_INDEX.

Impact reproduced in the current project:

- chapter-length overlay missed;
- P0 prose overlay missed;
- dialogue visual absolute gate missed;
- unsupported Strong QA PASS recorded.

candidate fix:

- machine-readable effective ruleset manifest;
- canonical entrypoint reference;
- protocol overlay bindings;
- ruleset load receipt;
- missing required rule => fail closed before drafting or QA.

refs:
- web_workflow_discovery/EFFECTIVE_RULESET_CLOSURE_FAILURE_20260711.md
- novels/夜班户籍员：我给非人办身份证/工程元数据/EFFECTIVE_RULESET_LOAD_RECEIPT.json

---

## Finding F02 — Base template / overlay field registry drift

severity: CRITICAL
failure_class: BASE_OVERLAY_SYNC_GAP
reproduced: YES

Base CHAPTER_FUNCTION_AND_CONTRACT template does not contain mandatory fields later added by:

- P0 prose authenticity plan;
- chapter length contract;
- hook type/source/target/causal link;
- dialogue visual hard-gate planning and scoped exception fields.

006 and 008 overlays attempt to consolidate the template, but they are themselves overlays and therefore depend on solving F01 first.

Impact reproduced:

Current CH001—CH003 contracts were created from the stale base shape and omitted length and P0/dialogue fields.

candidate fix:

- one machine-readable consolidated contract schema;
- schema preflight before candidate drafting;
- contract schema version and ruleset id stored in every active contract;
- overlays may add fields only through the registry/schema update transaction.

---

## Finding F03 — No production preflight before CH001 drafting

severity: CRITICAL
failure_class: REQUIRED_PROJECT_AUTHORITY_MISSING_BEFORE_DRAFT
reproduced: YES

New-book PHASE 2/3 creates L0—L4 and ARC structure, then proceeds into chapter production. Mandatory chapter-length policy separately requires PROJECT_CHAPTER_LENGTH_RECOMMENDATION and a locked project CHAPTER_LENGTH_CONTRACT before formal production, but there is no fail-closed pre-draft project readiness gate.

Impact reproduced:

Three chapters were drafted before the missing length authority was discovered.

candidate fix:

Introduce a preflight responsibility, preferably as a precondition of existing `CHAPTER_FUNCTION_AND_CONTRACT`, not a new long-running workflow node:

`PROJECT_PRODUCTION_PREFLIGHT`

Required before CH001 candidate and after any ruleset/schema migration:

- effective ruleset closure PASS;
- project layout manifest PASS;
- PROJECT_MARKET_SLICE schema valid;
- PROJECT_CHAPTER_LENGTH_RECOMMENDATION present;
- CHAPTER_LENGTH_CONTRACT locked;
- consolidated chapter contract schema available;
- P0 reference policy declared (REFERENCE_BAND or ABSOLUTE_ONLY_BOOTSTRAP);
- QUALITY_GATE_REGISTRY initialized;
- publication setup receipt valid for a new project;
- L0/L1/current L2/L3/L4/router pointers valid.

Any missing item => no candidate drafting.

---

## Finding F04 — P0 executable is not project-layout compatible

severity: CRITICAL
failure_class: MACHINE_GATE_PROJECT_LAYOUT_MISMATCH
reproduced: YES

`scripts/p0_dialogue_visual_hard_gate_v2.py` only resolves `CHxxx_*.md`.
Current core workflow directory convention uses `正文/`, and current project uses `第001章_*.md` filenames.
Server upload workers separately require `formal/CHxxx_*.md`.

Impact:

A valid workflow project can be unreadable by P0 and server upload machines.

candidate fix:

- explicit PROJECT_LAYOUT manifest per project;
- generic chapter resolver supporting declared formal_dir and filename regex;
- no script may infer layout from one historical project;
- server/export adapters consume PROJECT_LAYOUT instead of hard-coded `formal/CHxxx_*`.

---

## Finding F05 — P0 body/title extraction does not match count policy

severity: HIGH
failure_class: BODY_EXTRACTION_COUNT_METHOD_DRIFT
reproduced: YES

P0 `body_text()` removes the first line only when it begins with `# `.
Current formal chapter title is a plain first line such as `第1章 ...`.
Therefore title text remains in total body characters and paragraph metrics.

The chapter-length policy requires title removal before NON_WHITESPACE_BODY_CHARACTERS counting.

candidate fix:

- shared body extraction utility;
- PROJECT_LAYOUT declares title mode or resolver recognizes normalized chapter title patterns;
- all P0/length/READY tools import the same extractor;
- metric manifest records `title_removed: true` and extracted title.

---

## Finding F06 — Interface/system UI is conflated with dialogue

severity: HIGH
failure_class: P0_SEMANTIC_CLASSIFICATION_BIAS
reproduced_on_current_genre: HIGH_RISK

P0 v2 regex counts both Chinese quotes and `【...】` as quote content.
Pure `【系统提示】` paragraphs can therefore count as dialogue-only and dialogue characters.

For high-concept system/civic-interface novels, legitimate UI evidence may falsely inflate dialogue ratios and pure-dialogue runs.

candidate fix:

Separate paragraph classes:

- spoken_dialogue;
- interface_or_system_message;
- narration;
- mixed.

P0 dialogue ratios use spoken dialogue only.
UI blocks remain subject to:

- short paragraph/sawtooth page texture;
- interface block dominance;
- repetitive UI template review.

Do not give system UI a page-texture exemption.

---

## Finding F07 — P0 new-book reference-band bootstrap is under-specified

severity: HIGH
failure_class: REFERENCE_BAND_BOOTSTRAP_GAP
reproduced: YES

P0 v2 CLI requires a reference-from/reference-to window. A brand-new book has no approved ordinary-chapter reference band yet.
The script cannot cleanly run in a no-reference absolute-only mode.
A failing CH001 must not silently become the project's style reference.

candidate fix:

P0 mode enum:

- `ABSOLUTE_ONLY_BOOTSTRAP`: CH001 onward uses absolute hard limits + mandatory semantic review; no relative band.
- `PROVISIONAL_REFERENCE`: valid external/project reference evidence explicitly approved.
- `PROJECT_REFERENCE_BAND`: only created after current-blob chapters pass P0 and user/workflow approves the reference window.

A failed chapter can never enter a reference band.

---

## Finding F08 — READY promotion validator validates only P0 numeric manifest

severity: CRITICAL
failure_class: READY_VALIDATOR_COVERAGE_GAP
reproduced: YES

`scripts/validate_ready_promotion_v22.py` verifies current blob SHA against P0 manifest and checks P0 result/failure/stale/missing lists.
It does not verify:

- Strong QA machine result;
- chapter length gate;
- length contract reference;
- semantic serial-dialogue/body review result;
- surface literal/arithmetic/evidence sequence checks;
- hook contract/causal checks;
- applicable current-window trend evidence.

Despite its name, it does not verify Strong QA PASS itself.

candidate fix:

Replace project-specific READY validation with a holistic promotion validator consuming a single QUALITY_GATE_REGISTRY.

Promotion requires all applicable gates for the exact current blob SHA.

---

## Finding F09 — No single machine authority for per-chapter quality state

severity: CRITICAL
failure_class: MARKDOWN_PASS_AND_BOOLEAN_STATE_DRIFT
reproduced: YES

QA evidence is spread across Markdown reports, P0 JSON, project-specific READY JSON and server `ready_evidence` booleans.
There is no single machine authority that says which gates passed for which exact formal blob.

Impact reproduced:

CH001/CH002 remain historically COMMITTED with Markdown Strong QA PASS even after missing P0/length evidence was discovered.

candidate fix:

Per-project `工程元数据/QUALITY_GATE_REGISTRY.json` as machine quality-state authority.

Per chapter:

- chapter;
- current_formal_path;
- current_blob_sha;
- contract_ref + contract_schema_version;
- length_manifest_ref/result/blob_sha;
- p0_numeric_manifest_ref/result/blob_sha;
- p0_semantic_review_ref/result/blob_sha;
- surface_check_ref/result/blob_sha;
- strong_qa_ref/result/blob_sha;
- local_window_ref/result/window_blob_set_id when applicable;
- ready_validator_ref/result;
- quality_state: UNCHECKED / REVALIDATION_REQUIRED / BLOCKED / PASS_NOT_READY / READY;
- blocking_codes.

Any formal body SHA change invalidates all body-dependent gates automatically.

Historical COMMITTED transaction state remains historical; quality state may be demoted without pretending the transaction never happened.

---

## Finding F10 — Chapter commit transaction trusts unsupported Strong QA PASS

severity: CRITICAL
failure_class: COMMIT_PRECONDITION_EVIDENCE_GAP
reproduced: YES

Base CHAPTER_COMMIT_TRANSACTION precondition only says `CHAPTER_STRONG_QA = PASS`.
It does not require a current-blob promotion receipt or quality registry entry.

Impact reproduced:

CH001/CH002 could reach COMMITTED while mandatory length/P0 evidence was incomplete.

candidate fix:

Before PREPARED:

`QUALITY_PROMOTION_PREFLIGHT == PASS`

This preflight validates current blob + all applicable gate artifacts in QUALITY_GATE_REGISTRY.

`CHAPTER_STRONG_QA = PASS` text alone is never a commit precondition.

---

## Finding F11 — Workflow control and server upload control overlap

severity: CRITICAL
failure_class: DUAL_PROJECT_CONTROL_PLANE
reproduced: YES

Core workflow defines `00_作品总控.md` as the router authority.
Server integration uses `00_PROJECT.json` for upload and server write eligibility.
Existing E2E project stores overlapping fields in both:

- formal_until;
- current ARC/volume;
- next_action/project_status;
- upload/quality state.

Observed drift:

`00_作品总控.md` next_action points to upload worker while `00_PROJECT.json` next_action points to web CH003 resume.

candidate fix:

Field ownership:

`00_作品总控.md`
- story/workflow route authority only.

`00_PROJECT.json`
- server transport/integration state only;
- must reference `workflow_router_ref` and a router/blob SHA;
- may cache derived formal_until/current chapter only with `derived_from_router_sha`;
- must not independently own `next_action`, current ARC or story state.

Upload readiness must derive from QUALITY_GATE_REGISTRY + human review + platform identity, not free booleans.

---

## Finding F12 — Server upload contract validates booleans, not evidence closure

severity: CRITICAL
failure_class: SERVER_UPLOAD_READY_BOOLEAN_TRUST
reproduced: YES

`validate_server_integration_contracts.py` accepts ready projects when:

- ready_evidence.qa_passed == true;
- ready_evidence.current_blob_validated == true;
- human review approved when required.

The validator does not verify referenced P0/QA/READY manifests or current formal blob SHAs.
The server schema does not require those evidence refs.

candidate fix:

Server upload preflight consumes project quality registry and holistic ready receipt.
Require:

- ready_receipt_ref;
- ready_receipt_sha;
- ruleset_id + ruleset_manifest_sha;
- upload range exact blob set id;
- promotion_result PASS;
- human review status where required.

Booleans are derived output, not source evidence.

---

## Finding F13 — Server write requests are not pinned to project/ruleset state

severity: HIGH
failure_class: SERVER_WRITE_STALE_BASE_RISK
reproduced_by_schema: YES

Server write request requires project path/chapter count/quality profile label, but not:

- base commit SHA;
- router SHA;
- expected formal_until;
- latest committed chapter transaction id;
- effective ruleset id/manifest SHA;
- quality registry SHA;
- target branch/ref.

`quality_profile: v2.2-LTS-strong` is a label, not a reproducible rule identity.

candidate fix:

Pin every server write request to exact inputs. Worker must fail/requeue if repo/router/ruleset state changed.

---

## Finding F14 — Server and workflow project layout contracts conflict

severity: CRITICAL
failure_class: FORMAL_PATH_ADAPTER_GAP
reproduced: YES

Core workflow uses `正文/` in its project directory specification.
Server upload runbook exports only `formal/CHxxx_*.md`.
Current new book uses `正文/第xxx章_*.md`.

candidate fix:

PROJECT_LAYOUT manifest is mandatory and adapters resolve chapter files through it.
No server/P0/READY tool hard-codes one historical layout.

---

## Finding F15 — Sample fallback pool policy conflicts across workflow and server

severity: HIGH
failure_class: SAMPLE_REQUEST_POLICY_DRIFT
reproduced: YES

Active sample identity patch requires at least 2N candidates when enough sources exist.
Server integration requires max_attempts >= 5N and number of books >= max_attempts for active requests.

Impact:

A user-facing sample request can satisfy workflow policy but fail server contract validation.

candidate fix:

One machine policy field:

- `candidate_pool_multiplier_default: 5`
- `minimum_user_visible_fallback_multiplier: 2`
- server automation requests must satisfy 5N;
- manual user lists may display a smaller ranked subset only if the machine request retains the full verified pool.

Distinguish USER_VISIBLE_POOL from AUTOMATION_CANDIDATE_POOL.

---

## Finding F16 — `automation_allowed` is incorrectly modeled as a legal access basis

severity: HIGH
failure_class: LEGAL_GATE_SEMANTIC_COLLISION
reproduced: YES

`automation_allowed` appears both as a boolean and as an enum value in `legal_access_basis`.
This makes the authorization decision self-referential.

candidate fix:

Remove `automation_allowed` from legal_access_basis.
Allowed basis must describe source/legal authority only:

- public_domain;
- open_license;
- official_download;
- user_authorized_material.

`automation_allowed` remains a separate boolean derived/approved after basis validation.

---

## Finding F17 — Partial sample evidence scope is not structurally enforced

severity: HIGH
failure_class: SAMPLE_PARTIAL_UNSUPPORTED_LIFECYCLE_CLAIM_RISK
reproduced_in_current_research: YES

Sample ledger template has `teardown_status: PARTIAL`, but the same template still presents early/mid/late lifecycle fields without required coverage scope or unsupported-claim controls.

Today the web workflow had to manually prevent 14—17 free opening chapters from being used to fabricate mid-stage/late-stage/lifecycle conclusions.

candidate fix:

Add mandatory sample evidence scope:

- available_chapter_ranges;
- complete_chapter_boundary_status;
- supported_teardown_layers;
- evidence_duties;
- unsupported_claims;
- confidence_by_layer;
- lifecycle_claim_allowed: false unless lifecycle sampling coverage exists.

Schema validator rejects PARTIAL samples with unsupported populated lifecycle fields.

---

## Finding F18 — Publication setup READY is not backed by a machine gate receipt

severity: HIGH
failure_class: PUBLICATION_SETUP_STATUS_STRING_TRUST
reproduced: YES

Base flow says metadata output is followed by automatic cover generation.
Active cover patch instead requires complete prompt display, user approval, then generation.
Current publication setup JSON says `PUBLICATION_SETUP_READY` and `cover_status: GENERATED_AND_DELIVERED_IN_CURRENT_CHAT`, but stores no approved prompt ref, user approval evidence, cover artifact ref, pixel dimension evidence or post-generation user acceptance.

The user later reported a generated cover was wrong and requested regeneration.

candidate fix:

PUBLICATION_SETUP_RECEIPT machine authority:

- tag_dictionary_ref + blob SHA;
- tag validation result;
- synopsis promise check;
- cover_prompt_ref + prompt SHA;
- prompt_shown_to_user;
- prompt_approval_status;
- generation_after_approval;
- cover_artifact_ref;
- dimensions_verified;
- title/author text verification status;
- user_cover_acceptance_status;
- publication_setup_result.

`PUBLICATION_SETUP_READY` derives from receipt PASS; free status strings are not authoritative.

---

## Finding F19 — Workflow identity loses effective overlay identity

severity: CRITICAL
failure_class: WORKFLOW_VERSION_ALIAS_AMBIGUITY
reproduced: YES

Different assets use:

- workflow version `2.2`;
- `2.2-LTS`;
- effective claim `2.2-LTS plus mandatory/active overlays`.

Project router template stores `workflow_version: 2.2`.
Session handoff requires only workflow_version.
Server write uses quality profile string `v2.2-LTS-strong`.

None uniquely identifies the exact effective ruleset closure.

candidate fix:

Persist everywhere needed:

- workflow_base_version: 2.2-LTS;
- effective_ruleset_id;
- effective_ruleset_manifest_ref;
- effective_ruleset_manifest_sha;
- protocol_binding_version.

Session resume/server write/quality artifacts must reject incompatible or missing effective ruleset identity.

---

## Finding F20 — Session handoff does not preserve ruleset closure or machine quality state

severity: HIGH
failure_class: CROSS_SESSION_GATE_CONTEXT_LOSS
reproduced_by_schema: YES

SESSION_HANDOFF requires workflow_version and chapter length contract, but not:

- effective ruleset identity;
- load receipt;
- quality gate registry ref/SHA;
- project layout manifest;
- publication setup receipt.

candidate fix:

Extend handoff snapshot requirements to include exact ruleset and machine quality/control references.
Resume preflight verifies them before reading prose continuity.

---

## Finding F21 — Sub-100-chapter books may finish without full-book global audit

severity: CRITICAL
failure_class: FINAL_GOAL_AUDIT_TRIGGER_MISSING
reproduced_by_current_goal: YES

Workflow supports approximately 200,000-word books.
Current project plans 70 chapters.
GLOBAL_100_CHAPTER_AUDIT checks mainline stagnation, reader promise drift and AI long-form drift only every 100 chapters.
TRIGGER_DISPATCH has no production-goal/final-completion trigger.

Impact:

A 70-chapter book can finish without the full-book reader-promise/global drift audit.
If final chapter count is not divisible by 10, the trailing partial window can also avoid a complete local trend audit.

candidate fix:

Reuse existing audit responsibilities at final-goal completion:

`PRODUCTION_GOAL_REACHED`
-> audit trailing partial local window against current blobs;
-> close/audit current ARC;
-> run VOLUME_CONVERGENCE for final volume;
-> run GLOBAL_100_CHAPTER_AUDIT responsibilities with FINAL_BOOK_SCOPE even when chapter count <100;
-> reader promise/title/synopsis/tag payoff audit;
-> final current-blob holistic READY validation;
-> final recovery/handoff package.

Do not require 100 chapters before final-book audit.

---

## Finding F22 — `CURRENT.json` contains task-specific formal write gate in global execution policy

severity: HIGH
failure_class: ROUTER_SCOPE_AMBIGUITY
reproduced: YES

`execution_policy.formal_write_gate` contains a real Fanqie book-id gate specific to the current male-harem E2E task, but is stored under global execution policy.

Impact reproduced:

The web executor had to manually determine that this gate did not apply to the isolated female new book.
A stricter executor may incorrectly block all new books; a looser executor may ignore a genuinely required task gate.

candidate fix:

Every gate requires explicit scope:

- global;
- current_task;
- project_id;
- protocol;
- branch.

Move task-specific formal write gate under current_task/project policy or add scope metadata.

---

## Finding F23 — Canonical novel registry coverage/semantics are unclear

severity: HIGH
failure_class: PROJECT_DISCOVERY_AUTHORITY_GAP
status: REQUIRES_REPO_WIDE_MIGRATION_SCAN

`CURRENT.json.execution_policy.continue_novel` says resolve novel from novels registry.
Current `CURRENT.json.novels` contains one E2E project entry while the repository contains multiple novel project assets.

Risk:

Existing novels may not be reachable through canonical continue_novel routing, creating duplicate-project or stale-project recovery risk.

candidate fix:

Codex should inventory `novels/` and choose one explicit model:

A. CURRENT.novels is a complete project registry and must be rebuilt/validated; or
B. CURRENT.novels is active-task cache only, and a separate machine project registry/discovery index becomes canonical.

Do not leave semantics implicit.

---

## Finding F24 — Goal-level average is not distinguished from chapter length contract

severity: MEDIUM
failure_class: COUNT_METHOD_AND_TARGET_AUTHORITY_AMBIGUITY
reproduced: YES

Current GOAL_200K records `planned_average_chars_per_chapter: 2700-3200 Chinese characters` while the mandatory chapter contract uses `NON_WHITESPACE_BODY_CHARACTERS` and project-specific ranges.

Risk:

Executors may treat an approximate goal planning string as the chapter length authority or report decoded characters as word count.

candidate fix:

Goal assets must use:

- total_target_count_method;
- total_target_value;
- arithmetic_average_diagnostic;
- explicit `not_chapter_length_contract: true`.

All user-facing length reporting names the count method.

---

## Candidate remediation package

This branch will persist candidate controls without editing main workflow/server core:

1. `web_workflow_discovery/candidate-runtime/EFFECTIVE_RULESET_CANDIDATE_V1.json`
2. `web_workflow_discovery/candidate-runtime/PROTOCOL_GATE_BINDINGS_CANDIDATE_V1.json`
3. `web_workflow_discovery/candidate-runtime/QUALITY_PROMOTION_MODEL_CANDIDATE_V1.json`
4. `web_workflow_discovery/candidate-runtime/PROJECT_LAYOUT_AND_CONTROL_PLANE_CANDIDATE_V1.json`
5. `web_workflow_discovery/candidate-runtime/SAMPLE_AND_FINAL_AUDIT_POLICY_CANDIDATE_V1.json`
6. candidate generic preflight/metrics/promotion scripts under `scripts/candidate_quality_runtime/`
7. current-project PROJECT_LAYOUT / QUALITY_GATE_REGISTRY / PRODUCTION_PREFLIGHT containment files
8. Codex merge-learning handoff with negative tests and migration requirements

## Acceptance principle

The target architecture is not “more prose rules”.

The target invariant is:

`A_DOCUMENTED_MANDATORY_GATE_CANNOT_BE_SKIPPED_AND_STILL_PRODUCE_COMMITTED_OR_READY_STATE`

and:

`ALL_MACHINE_QUALITY_RESULTS_ARE_BOUND_TO_EXACT_CURRENT_BODY_BLOBS_AND_EXACT_EFFECTIVE_RULESET_ID`.
