# CODEX MERGE + LEARN + RESUME HANDOFF — 《夜班户籍员：我给非人办身份证》

handoff_id: CODEX_MERGE_BRANCH_AND_RESUME_YEBAN_HUJiyUAN_20260712
source_branch: web-newbook-female-20260710
target_branch: main
repository: xiaodingdang2333/chatgpt-novel-production-system
status: READY_FOR_SERVER_CODEX_EXECUTION
user_intent: 吸收本分支全部小说生产问题、系统审计与候选修复；安全合并到最新main；将《夜班户籍员：我给非人办身份证》登记为可恢复项目；从CH004继续生产。

## 0. Hard constraints

1. First read the latest `main/CURRENT.json`.
2. Do not abandon, overwrite, or silently invalidate any unfinished server Codex transaction already recorded by latest main.
3. Do not blindly replace latest `workflow/v2.2-LTS/` or `server-integration/` with branch candidates.
4. Run `MATERIAL_GAP_CHECK` against latest main before core migration.
5. Preserve the branch's failure evidence, novel project, exact-blob QA receipts, manual approval receipt, and authoritative session handoff.
6. Never auto-publish to Fanqie. Existing policy remains `DRAFT_UPLOAD_ONLY_NEVER_AUTO_PUBLISH`.
7. Publication/upload scope for this book remains blocked until `PUBLICATION_SETUP_RECEIPT` is revalidated; prose production is allowed.
8. Do not restart `NEW_BOOK_BOOTSTRAP` for this existing book.

## 1. Prepare a safe integration point

On the server repository:

```bash
cd /path/to/chatgpt-novel-production-system
git status --short
git fetch origin --prune
```

If the working tree is dirty, first identify whether it belongs to an active recorded transaction. Finish or checkpoint that transaction according to latest main/CURRENT and workflow rules. Do not use a blind stash that would hide authoritative work.

Then:

```bash
git switch main
git pull --ff-only origin main
cat CURRENT.json
```

Read latest main task/handoff and reach a documented safe point before integration.

## 2. Read the branch evidence in this order

Read from `origin/web-newbook-female-20260710` or a local tracking branch:

1. `handoff/CODEX_SYSTEMIC_WORKFLOW_QUALITY_AUDIT_20260711.md`
2. `web_workflow_discovery/SYSTEMIC_QUALITY_AND_WORKFLOW_AUDIT_20260711.md`
3. `web_workflow_discovery/SYSTEMIC_FIX_STATUS_20260711.json`
4. `web_workflow_discovery/EFFECTIVE_RULESET_CLOSURE_FAILURE_20260711.md`
5. `web_workflow_discovery/QUALITY_PREFLIGHT_CIRCULAR_DEPENDENCY_F25_20260711.md`
6. `web_workflow_discovery/CANDIDATE_QUALITY_RUNTIME_SELFTEST_20260711.md`
7. `handoff/CODEX_MERGE_LEARNING_REQUEST_WEB_NEWBOOK_20260710.md`
8. `handoff/CODEX_F25_QUALITY_PREFLIGHT_DEPENDENCY_LEARNING_20260711.md`
9. `novels/夜班户籍员：我给非人办身份证/handoff/SESSION_HANDOFF_CH001_CH003_20260711.json`
10. `novels/夜班户籍员：我给非人办身份证/工程元数据/QUALITY_GATE_REGISTRY.json`
11. `novels/夜班户籍员：我给非人办身份证/检查点/MANUAL_REVIEW_APPROVAL_CH001_CH003_20260711.json`

Also inspect:

- `web_workflow_discovery/candidate-runtime/`
- `scripts/candidate_quality_runtime/`
- `novels/夜班户籍员：我给非人办身份证/audits/`
- `novels/夜班户籍员：我给非人办身份证/CHAPTER_LENGTH_CONTRACT.md`
- `novels/夜班户籍员：我给非人办身份证/07_章节功能与合同协议.md`

## 3. Perform MATERIAL_GAP_CHECK before merge/core migration

Compare every F01—F25 finding and candidate control with the latest main/LTS/server implementation.

For every finding, record one of:

- `ALREADY_FIXED_IN_LATEST_MAIN` — cite current canonical file/test evidence;
- `PARTIALLY_FIXED_NEEDS_MIGRATION`;
- `NOT_FIXED_ACCEPT_BRANCH_CANDIDATE_DIRECTION`;
- `CANDIDATE_REJECTED_WITH_BETTER_CORE_FIX` — explain and test the better fix.

Do not close a finding merely because prose documents describe a rule. A mandatory gate counts as fixed only when the canonical execution path fails closed and tests prove it.

Minimum acceptance invariants:

- `A_DOCUMENTED_MANDATORY_GATE_CANNOT_BE_SKIPPED_AND_STILL_PRODUCE_COMMITTED_OR_READY_STATE`
- `ALL_MACHINE_QUALITY_RESULTS_BIND_TO_EXACT_CURRENT_BODY_BLOBS_AND_EXACT_EFFECTIVE_RULESET_ID`
- `CANONICAL_ENTRYPOINT_REACHES_FULL_EFFECTIVE_RULESET`
- `COMMIT_TRANSACTION_STATE_AND_QUALITY_PROMOTION_STATE_ARE_DISTINCT`
- `PRODUCTION_PREFLIGHT_DOES_NOT_DEPEND_ON_CHAPTER_READY_STATE`

Use the 20 negative tests in `handoff/CODEX_SYSTEMIC_WORKFLOW_QUALITY_AUDIT_20260711.md` as required regression targets. Add an explicit F25 regression test for the preflight/READY circular dependency.

## 4. Merge through an integration branch, not directly into main

Create an integration branch from the latest main:

```bash
git switch -c codex/integrate-web-newbook-female-20260712 main
git merge --no-ff origin/web-newbook-female-20260710
```

Resolve conflicts by semantic ownership, not by wholesale `ours/theirs`:

### Latest main/core wins by default

- `CURRENT.json`
- `workflow/v2.2-LTS/**`
- `server-integration/**`
- shared mutable `market-kb/**`

The web branch intentionally did not modify those core paths. If later branch history or conflict resolution presents changes there, do not overwrite newer main blindly.

### Branch project/evidence must be preserved

- `novels/夜班户籍员：我给非人办身份证/**`
- `publication-setup/夜班户籍员：我给非人办身份证/**`
- `web_workflow_discovery/**`
- `scripts/candidate_quality_runtime/**`
- related `handoff/**`
- branch-local current Jinjiang research/staging assets

Candidate runtime/model files may remain as audit/reference assets after canonical migration. Do not delete the evidence merely because equivalent core fixes are implemented.

## 5. Migrate accepted systemic fixes into canonical core

After merge, implement accepted fixes in canonical main-facing paths. At minimum evaluate and close:

1. machine-readable effective ruleset manifest and protocol overlay bindings;
2. merged chapter contract schema registry;
3. fail-closed project production preflight before CH001;
4. generic PROJECT_LAYOUT-based chapter resolver/body extractor;
5. spoken dialogue separated from `【interface/system messages】` while both remain subject to page-texture review;
6. new-book `ABSOLUTE_ONLY_BOOTSTRAP` P0 mode;
7. exact-blob `QUALITY_GATE_REGISTRY` or equivalent authority;
8. holistic READY validator covering length, P0 numeric, P0 semantic, surface, Strong QA, applicable window audit;
9. commit precondition requiring exact-blob quality promotion receipt;
10. server upload/write evidence pinning and dual-control-plane cleanup;
11. sample 2N user-visible vs 5N automation pool alignment;
12. legal access basis vs automation permission separation;
13. partial-sample evidence-scope enforcement;
14. publication setup receipt authority;
15. effective ruleset identity in session/server handoff;
16. final-goal audit for sub-100-chapter books and trailing partial windows;
17. scoped execution-policy gates;
18. canonical project registry semantics/inventory;
19. F25 dependency layering: project production authority must not depend on chapter current-blob READY.

Run existing tests plus new negative/regression tests. Candidate exact-blob selftest evidence is in `CANDIDATE_QUALITY_RUNTIME_SELFTEST_20260711.md`, but canonical migrated code requires its own tests.

## 6. Rebind the novel to the accepted canonical ruleset

After canonical core migration is stable:

1. Read `novels/夜班户籍员：我给非人办身份证/handoff/SESSION_HANDOFF_CH001_CH003_20260711.json`.
2. Verify these opening formal blobs are unchanged:
   - CH001 `61619b9e530ecb0fae5f3c8134dfe0accb330e78`
   - CH002 `aec99bce864a9a91eeab691539c9cf938e88420f`
   - CH003 `dc7eb4baf16ba9d18d061ab04a60dfccd2fb1109`
   - blob set `2a1747beff1fa20155366f6e9235476545f0d9b502d4f697b4b6a115e681676a`
3. Preserve the user manual approval receipt; approval applies only to those exact blobs.
4. If canonical ruleset semantics changed, run a migration/revalidation pass on CH001—CH003. Do not rewrite them unless a real canonical gate fails.
5. Generate a new canonical ruleset load receipt/project layout/quality registry/handoff identity as required by the accepted core model.
6. Preserve historical transaction truth:
   - CH001/CH002 historical committed;
   - old `COMMIT_CH003_R3` superseded;
   - current CH003 transaction `COMMIT_CH003_R4_REMEDIATION` committed;
   - `formal_until=3`.

## 7. Register the novel without destroying other projects

Inventory the latest project registry model.

If canonical `PROJECT_REGISTRY.json` exists, add/update this project there.
If latest main still uses `CURRENT.json.novels`, add an entry without deleting the existing male-harem project.

Required project values:

- title: `夜班户籍员：我给非人办身份证`
- author: `桃枝醒醒`
- project path: `novels/夜班户籍员：我给非人办身份证`
- formal_until: `3`
- current volume: `VOL01`
- current ARC: `ARC001`
- latest commit: `COMMIT_CH003_R4_REMEDIATION`
- latest handoff: `novels/夜班户籍员：我给非人办身份证/handoff/SESSION_HANDOFF_CH001_CH003_20260711.json`
- next action: `CONTINUE_FROM_CH004_RECOVERY`
- publication/upload status: `BLOCKED_PENDING_PUBLICATION_SETUP_RECEIPT_REVALIDATION`
- prose production status: `ALLOWED`

Only switch `current_task` to this novel after any prior active current task is safely completed/checkpointed. Preserve all other novel entries.

## 8. Continue writing from CH004

Resume protocol:

1. Read root `CURRENT.json` first.
2. Resolve this project from the canonical project registry.
3. Read the newest session handoff and exact project authorities.
4. Run `MILLION_WORD_RESUME`.
5. Do not restart new-book bootstrap.
6. Start CH004 at story time `2026-10-13 00:42`, location `地铁7号线市政中心站西端站务/应急响应区域`.
7. CH004 function is `RECOVERY`.

CH004 must:

- begin with Qi Wang's limited response to the 2019 date question;
- distinguish current-responsibility-relevant history from unrelated hidden history;
- process Lin Zhaoye's transport-service suspension and Qi Wang's post-fold instability;
- move toward Wangjiangli 9-2-602 under the still-active 04:00 shared-address verification deadline;
- upgrade their cooperation rule to require disclosure of history that changes current responsibility/action;
- make forced co-residence a practical responsibility/life friction, not romance confirmation;
- remain one RECOVERY chapter and not also contain the full CH005 third-party medical case payoff.

Continue the preferred production window CH004—CH010 according to the session handoff:

- CH005: third-party abnormal child medical case enters through an established/legitimate intake chain, not random danger;
- CH006: medical permission payoff must differ functionally from transport permission;
- CH007: second independent 2019 deletion-conflict sample;
- CH008: old audit terminology and information-boundary conflict;
- CH009: continuous-observation witness clause prepares anti-clearance action;
- CH010: case-by-case witness payoff, old audit code, 47-person index trigger, local 10-chapter audit and ARC001 closure.

For each chapter:

`CHAPTER_FUNCTION_AND_CONTRACT -> candidate -> CRITIC_ROUTE -> revision -> exact-blob length/P0 numeric/P0 semantic/surface -> Strong QA -> holistic promotion -> CHAPTER_LEDGER -> CHAPTER_COMMIT_TRANSACTION -> TRIGGER_DISPATCH`

At CH005 run the 5-chapter light checkpoint responsibilities. At CH010 run local 10-chapter audit, L4 roll/state snapshot responsibilities, ARC end audit, and any canonical trigger dispatch requirements.

## 9. Save learning and integration evidence

Before merging integration branch to main, create:

- `handoff/CODEX_BRANCH_INTEGRATION_REPORT_WEB_NEWBOOK_20260712.md`
- a machine status matrix mapping F01—F25 to final canonical evidence/tests;
- migration notes for existing projects/server workers;
- the canonical post-migration session handoff for this novel;
- test results and exact commit SHAs.

The integration report must state:

- which candidate fixes were accepted/rejected/replaced;
- which latest-main fixes already covered findings;
- all conflict resolutions;
- tests run and results;
- whether CH001—CH003 were revalidated under canonical ruleset;
- exact canonical next action for CH004;
- publication/upload remains blocked unless separately revalidated.

## 10. Merge to main only after validation

When integration tests, project migration, registry update and continuity checks pass:

```bash
git switch main
git merge --no-ff codex/integrate-web-newbook-female-20260712
git push origin main
```

Then re-read `main/CURRENT.json`, canonical project registry, this novel router and latest handoff from main. Confirm:

- project is discoverable;
- `formal_until=3`;
- opening exact blobs/approval are preserved or canonical revalidation is recorded;
- next action is CH004 RECOVERY;
- no other project/current task was lost;
- no auto-publish permission was introduced.

Finally continue prose production from CH004 on main under the accepted canonical ruleset.

## One-command user instruction

The user can tell server Codex:

`读取最新main/CURRENT.json，并执行 origin/web-newbook-female-20260710 分支中的 handoff/CODEX_MERGE_BRANCH_AND_RESUME_YEBAN_HUJiyUAN_20260712.md。先完成或检查点化当前服务器任务，再做MATERIAL_GAP_CHECK和临时集成分支合并；吸收F01—F25及候选修复并跑负向测试；验证后合并到main，注册并从最新快照恢复《夜班户籍员：我给非人办身份证》，从CH004继续写。不得盲目覆盖最新LTS/server-integration，不得重启新书流程，不得自动发布。`
