# CHAPTER_LENGTH_GATE_INCIDENT_CH001_CH003_20260711

incident_id: YB-HJ-CHAPTER-LENGTH-GATE-MISSING-20260711
branch: web-newbook-female-20260710
status: OPEN_BLOCKING
failure_class: CHAPTER_LENGTH_GATE_MISSING
workflow_version: 2.2-LTS plus mandatory/active overlays

## Incident summary

During initial production of 《夜班户籍员：我给非人办身份证》 CH001—CH003, the executor loaded base workflow bundles and chapter QA rules but failed to apply the active mandatory overlay `workflow/v2.2-LTS/WORKFLOW_BUNDLE_05_CHAPTER_LENGTH_CONTRACT_PATCH.md`.

As a result:

1. `PROJECT_MARKET_SLICE.json` was created without mandatory `PROJECT_CHAPTER_LENGTH_RECOMMENDATION` fields.
2. No project-level authoritative `CHAPTER_LENGTH_CONTRACT` was created before formal production.
3. CH001—CH003 chapter contracts did not contain `length_contract_ref`, `target_body_chars_min`, `target_body_chars_max`, `hard_min_body_chars`, or short-exception fields.
4. CHAPTER_STRONG_QA incorrectly returned PASS without raising `CHAPTER_LENGTH_CONTRACT_MISS`.
5. Checkpoint reporting used `character_count_utf8_decoded`, not the mandatory `NON_WHITESPACE_BODY_CHARACTERS` method.
6. User-facing reporting therefore presented 4714 / 4841 / 6179 decoded characters as chapter-length figures even though those are not the authoritative contract count method.

## Evidence

Active ruleset manifest states the effective workflow is `2.2-LTS plus mandatory/active overlays` and lists `WORKFLOW_BUNDLE_05_CHAPTER_LENGTH_CONTRACT_PATCH.md` as mandatory.

The length patch requires:

- sample length profile when evidence permits;
- `PROJECT_CHAPTER_LENGTH_RECOMMENDATION` in project market slice;
- project-level `CHAPTER_LENGTH_CONTRACT` before formal production;
- mandatory length fields in chapter contracts;
- live count by `NON_WHITESPACE_BODY_CHARACTERS` during Strong QA;
- `CHAPTER_LENGTH_CONTRACT_MISS` if `length_contract_ref` is absent;
- overload review above `soft_max_review_threshold`.

Current project evidence:

- `市场引用/PROJECT_MARKET_SLICE.json` has no chapter-length recommendation.
- no `CHAPTER_LENGTH_CONTRACT.md` exists in the project.
- `合同/CONTRACT_CH001_CH003.md` was created without mandatory length fields.
- CH001 checkpoint reports `character_count_utf8_decoded: 4714`.
- CH002 checkpoint reports `character_count_utf8_decoded: 4841`.
- CH003 checkpoint reports `character_count_utf8_decoded: 6179`.

## Impact assessment

- CH001 and CH002 are transactionally COMMITTED, but their previous Strong QA PASS is incomplete with respect to chapter-length gating.
- CH003 is FORMAL_WRITTEN but not STATE_APPLIED / ROUTE_UPDATED / COMMITTED.
- Manual approval gate for the first three chapters is BLOCKED.
- CH004 production is BLOCKED.
- No conclusion may be made that CH001/CH002/CH003 are overlong solely from decoded-character counts; the mandatory count method must be rerun first.
- No prior content fact ledger is invalidated by this incident; this incident concerns promotion/QA evidence and production gating.

## Required remediation

1. Re-read `CURRENT.json`, `ACTIVE_RULESET_MANIFEST.md`, active workflow pointer, protocol index, and all mandatory overlays relevant to writing/QA.
2. Build `PROJECT_CHAPTER_LENGTH_RECOMMENDATION` using available evidence. Current fresh JJWXC samples are partial opening windows and may only provide `PARTIAL_LENGTH_PROFILE`; do not fabricate full-book percentiles.
3. Create project-level locked `CHAPTER_LENGTH_CONTRACT` using `NON_WHITESPACE_BODY_CHARACTERS`.
4. Amend CH001—CH003 chapter contract evidence with the required length fields or create an explicit contract migration record preserving original text history.
5. Recount CH001—CH003 from current formal/candidate blobs using the authoritative count method: remove chapter title, remove spaces/tabs/newlines, count non-whitespace body characters.
6. Re-run Critic length overload review where applicable.
7. Re-run CHAPTER_STRONG_QA length gate for CH001—CH003.
8. If any chapter has a real functional overload or clean split point, revise/split only with continuity-safe migration; do not mechanically delete or pad text to hit a number.
9. Only after all three chapters have supported PASS evidence may CH003 commit recovery continue and the first-three-chapter manual approval gate reopen.

## Codex learning requirement

When the branch is later audited/merged, Codex must treat this as a reproducible executor failure caused by incomplete active-ruleset loading, not as evidence that the base workflow lacks a chapter-length rule.

Candidate process improvement for MATERIAL_GAP_CHECK:

- strengthen entry/resume load order so `ACTIVE_RULESET_MANIFEST.md` or equivalent machine-readable overlay registry is always resolved before bundle execution;
- Strong QA should fail closed when mandatory project authority files referenced by active overlays are missing;
- checkpoint count fields should use explicit names distinguishing `decoded_characters` from authoritative `body_non_whitespace_characters`;
- user-facing word-count reporting must name the count method.

Do not merge a blind workaround that simply hard-codes 3000 characters for every project.
