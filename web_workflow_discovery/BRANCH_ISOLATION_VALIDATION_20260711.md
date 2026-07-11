# BRANCH_ISOLATION_VALIDATION_20260711

branch: web-newbook-female-20260710
branch_start_commit: 33186188065d14ddf507cd83d2cbc4ffefc23901
validation_method: GitHub compare_commits(base=branch_start_commit, head=web-newbook-female-20260710) plus final cleanup review
status: PASS

## Forbidden core paths checked

No final branch changes are present under:

- `CURRENT.json`
- `workflow/v2.2-LTS/`
- `server-integration/`
- `market-kb/`

Therefore the web systemic audit/candidate remediation did not modify:

- root authoritative CURRENT router;
- active 2.2-LTS core workflow files;
- server integration core contracts/runbooks;
- shared market KB mutable core.

## Temporary execution assets cleanup

Removed from final branch state:

- `.github/workflows/candidate-quality-runtime-selftest-20260711.yml`
- `tools/tmp_apply_ch003_state_20260711.py`

Closed without merge:

- PR #21 `test: validate candidate quality runtime exact blobs`

The successful exact-blob candidate runtime validation evidence is preserved in:

- `web_workflow_discovery/CANDIDATE_QUALITY_RUNTIME_SELFTEST_20260711.md`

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

## Merge rule

Codex must compare these candidate assets against latest main after its active LTS task reaches a safe point and run MATERIAL_GAP_CHECK.

Do not merge candidate runtime/models blindly.
Do not treat branch PASS as proof main/LTS/server core has already been fixed.
