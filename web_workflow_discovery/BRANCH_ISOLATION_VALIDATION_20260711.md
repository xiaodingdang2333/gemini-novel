# BRANCH_ISOLATION_VALIDATION_20260711

branch: web-newbook-female-20260710
branch_start_commit: 33186188065d14ddf507cd83d2cbc4ffefc23901
final_revalidation_head: 2a3cc21b18b86caa7700fc94a30e8e34c8569f17
validation_method: GitHub compare_commits(base=branch_start_commit, head=web-newbook-female-20260710) plus final cleanup review after CH001—CH003 remediation and CH003-R4 commit closure
status: PASS

## Forbidden core paths checked

No final branch changes are present under:

- `CURRENT.json`
- `workflow/v2.2-LTS/`
- `server-integration/`
- `market-kb/`

Therefore the web systemic audit/candidate remediation/opening rewrite did not modify:

- root authoritative CURRENT router;
- active 2.2-LTS core workflow files;
- server integration core contracts/runbooks;
- shared market KB mutable core.

## Temporary execution assets cleanup

Removed from final branch state:

- `.github/workflows/candidate-quality-runtime-selftest-20260711.yml`
- `.github/workflows/opening-remediation-exact-blob-qa-20260711.yml`
- `tools/tmp_apply_ch003_state_20260711.py`

Closed without merge:

- PR #21 `test: validate candidate quality runtime exact blobs`

PR #21 was temporarily reopened only to trigger exact-current-blob opening validation and was closed again after PASS. It remains draft, closed and not merged.

Persistent validation evidence is preserved in:

- `web_workflow_discovery/CANDIDATE_QUALITY_RUNTIME_SELFTEST_20260711.md`
- `novels/夜班户籍员：我给非人办身份证/检查点/P0_NUMERIC_MANIFEST_CH001_CH003_R5_20260711.json`
- `novels/夜班户籍员：我给非人办身份证/audits/P0_SEMANTIC_REVIEW_CH001_CH003_R5_20260711.md`
- `novels/夜班户籍员：我给非人办身份证/检查点/STRONG_QA_CH001_CH003_R5_20260711.json`
- `novels/夜班户籍员：我给非人办身份证/检查点/HOLISTIC_READY_PROMOTION_CH001_CH003_R5_20260711.json`
- `web_workflow_discovery/QUALITY_PREFLIGHT_CIRCULAR_DEPENDENCY_F25_20260711.md`

## Final branch artifact classes

The branch intentionally retains only:

- branch-local market research/staging;
- isolated novel project assets;
- project containment/control metadata;
- systemic failure and audit evidence;
- candidate machine models under `web_workflow_discovery/candidate-runtime/`;
- candidate generic quality runtime under `scripts/candidate_quality_runtime/`;
- Codex learning/merge handoffs;
- publication setup evidence/incident records.

## Current opening route boundary

- CH001 exact current blob READY.
- CH002 exact current blob READY.
- CH003-R4 exact current blob READY and `COMMIT_CH003_R4_REMEDIATION` COMMITTED.
- project `formal_until=3`.
- next route gate is revised first-three-chapter manual review.
- CH004 candidate/prose production remains blocked until explicit user approval of the revised opening.
- publication/upload actions remain separately blocked by publication setup receipt revalidation.

## Merge rule

Codex must compare these candidate assets against latest main after its active LTS task reaches a safe point and run MATERIAL_GAP_CHECK.

Do not merge candidate runtime/models blindly.
Do not treat branch PASS as proof main/LTS/server core has already been fixed.
