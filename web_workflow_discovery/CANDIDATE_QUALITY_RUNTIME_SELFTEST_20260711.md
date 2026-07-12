# CANDIDATE_QUALITY_RUNTIME_SELFTEST_20260711

branch: web-newbook-female-20260710
validation_scope: exact committed GitHub branch blobs
workflow_run_id: 29135396297
job_id: 86498604021
workflow_name: Candidate quality runtime exact-blob selftest
result: PASS

## Why this validation was required

During candidate implementation, the locally compiled source for `chapter_metrics_gate.py` was accidentally transcribed into the GitHub write payload with Python `False` changed to JSON-style `false`. The branch Blob would have failed at runtime even though the pre-write local source compiled.

The branch Blob was fetched, corrected, and the validation policy was changed to test exact committed GitHub content rather than trusting temporary/generated source.

## Exact-blob validation results

All workflow steps completed successfully:

1. `Compile exact committed candidate Python blobs` — PASS
   - command: `python3 -m py_compile scripts/candidate_quality_runtime/*.py`

2. `Validate exact effective ruleset closure` — PASS
   - candidate manifest: `web_workflow_discovery/candidate-runtime/EFFECTIVE_RULESET_CANDIDATE_V1.json`
   - expected exact rule files: 19
   - resolved exact rule files: 19
   - ruleset load result asserted PASS

3. `Build layout and UI/dialogue classification fixture` — PASS
   - fixture used `正文/第001章_*.md` naming rather than historical `formal/CH001_*.md`

4. `Verify title removal and UI/dialogue separation` — PASS
   Assertions passed:
   - plain first-line `第1章 ...` title removed;
   - extracted title recorded;
   - one `【系统提示】` paragraph classified as interface-only;
   - two spoken quote paragraphs classified as dialogue-only;
   - interface block did not inflate dialogue-only paragraph count;
   - interface character count and spoken-dialogue character count were both recorded separately;
   - candidate numeric gate explicitly asserted `semantic_pass_claimed is False`.

5. `Verify ten pure-dialogue paragraphs fail closed` — PASS
   Assertions passed:
   - `max_dialogue_only_run == 10`;
   - exact chapter metrics gate returned non-zero;
   - absolute failures contained `SERIAL_DIALOGUE_ABSOLUTE_FAIL`;
   - numeric P0 manifest result was FAIL.

## Validated candidate files

- `scripts/candidate_quality_runtime/common.py`
- `scripts/candidate_quality_runtime/validate_effective_ruleset_preflight.py`
- `scripts/candidate_quality_runtime/chapter_metrics_gate.py`
- `scripts/candidate_quality_runtime/validate_project_production_preflight.py`
- `scripts/candidate_quality_runtime/validate_ready_promotion_holistic.py`

## Important boundary

This selftest validates candidate runtime implementation behavior on the isolated branch. It does not mean the core `workflow/v2.2-LTS`, `server-integration`, or main branch have already adopted the candidate architecture.

Codex must still run MATERIAL_GAP_CHECK, migrate the accepted controls into canonical core paths, add migration tests for existing projects, and ensure the final core loader/server workers use the generic layout and holistic quality evidence model.

## Cleanup policy

The temporary validation workflow and validation PR are not merge artifacts. After this report is persisted, remove `.github/workflows/candidate-quality-runtime-selftest-20260711.yml` from the final branch state and close the draft validation PR without merge.
