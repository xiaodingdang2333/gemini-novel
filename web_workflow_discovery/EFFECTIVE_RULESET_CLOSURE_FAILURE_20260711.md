# EFFECTIVE_RULESET_CLOSURE_FAILURE_20260711

incident_id: EFFECTIVE_RULESET_CLOSURE_FAILURE_20260711
branch: web-newbook-female-20260710
status: OPEN_SYSTEMIC_BLOCKER
failure_class: ACTIVE_RULESET_NOT_REACHABLE_FROM_CANONICAL_ENTRYPOINT

## Executive finding

The CH001—CH003 chapter-length and P0 dialogue/visual gate misses are not two independent memory mistakes. They expose one systemic routing failure: the canonical workflow entry chain does not provide a closed, machine-resolvable path to the full effective ruleset.

## Canonical entry chain currently observed

1. `CURRENT.json`
   - points to `workflow/v2.2-LTS`
   - declares workflow version/status
   - does not reference an active overlay manifest or effective-ruleset registry

2. `workflow/v2.2-LTS/workflow.json`
   - declares protocol names and machine configuration
   - does not enumerate mandatory/active overlay files
   - does not declare an `effective_ruleset_manifest` field

3. `workflow/v2.2-LTS/PROTOCOL_INDEX.json`
   - indexes five base bundles only
   - entry rule says: read CURRENT, then workflow.json, then only the bundle(s) required by requested protocol
   - does not enumerate or attach mandatory/active overlays to protocols

4. `web_workflow_discovery/ACTIVE_RULESET_MANIFEST.md`
   - separately states effective ruleset is `2.2-LTS plus mandatory/active overlays`
   - enumerates mandatory/active overlays
   - is not referenced by CURRENT.json, workflow.json, or PROTOCOL_INDEX.json

Therefore an executor can follow the documented canonical entry rule and still fail to load mandatory overlays.

## Reproduced impact

For 《夜班户籍员：我给非人办身份证》:

- missed `WORKFLOW_BUNDLE_05_CHAPTER_LENGTH_CONTRACT_PATCH.md`
- missed `WORKFLOW_BUNDLE_05_PROSE_AUTHENTICITY_P0_PATCH.md`
- missed `WORKFLOW_BUNDLE_06_DIALOGUE_VISUAL_ABSOLUTE_HARD_GATE.md`
- created no project chapter-length contract
- omitted required chapter length fields
- failed to generate current-blob P0 metric manifest
- incorrectly recorded Strong QA PASS

The user independently noticed both overlong/overloaded chapters and excessive fragmented serial dialogue.

## Why local memory is not an acceptable fix

A human/model reminder such as “remember to read all patches next time” is non-deterministic and does not fail closed.

The same architecture can later miss any other active overlay, including but not limited to:

- hook type and causal source gate
- explicit surface consistency gate
- prose authenticity P0 gate
- consolidated registry/base sync gate
- dialogue visual absolute hard gate
- sample identity/fallback pool patch
- cover prompt approval gate
- Tomato tag dictionary validation gate
- chat session rotation/handoff patch

Therefore repairing only CH001—CH003 does not close the systemic failure.

## Branch-local containment rule

Until main/LTS architecture is repaired, this branch must treat the effective ruleset as the explicit 19-file closure declared in `web_workflow_discovery/ACTIVE_RULESET_MANIFEST.md`:

Core machine files:
1. workflow/v2.2-LTS/workflow.json
2. workflow/v2.2-LTS/PROTOCOL_INDEX.json

Base bundles:
3. workflow/v2.2-LTS/WORKFLOW_BUNDLE_01.md
4. workflow/v2.2-LTS/WORKFLOW_BUNDLE_02.md
5. workflow/v2.2-LTS/WORKFLOW_BUNDLE_03.md
6. workflow/v2.2-LTS/WORKFLOW_BUNDLE_04.md
7. workflow/v2.2-LTS/WORKFLOW_BUNDLE_05.md

Mandatory/active overlays:
8. workflow/v2.2-LTS/WORKFLOW_BUNDLE_05_PARAGRAPH_FRAGMENTATION_PATCH.md
9. workflow/v2.2-LTS/WORKFLOW_BUNDLE_05_CHAPTER_LENGTH_CONTRACT_PATCH.md
10. workflow/v2.2-LTS/WORKFLOW_BUNDLE_05_HOOK_TYPE_AND_CAUSAL_SOURCE_PATCH.md
11. workflow/v2.2-LTS/WORKFLOW_BUNDLE_05_EXPLICIT_SURFACE_CONSISTENCY_PATCH.md
12. workflow/v2.2-LTS/WORKFLOW_BUNDLE_05_PROSE_AUTHENTICITY_P0_PATCH.md
13. workflow/v2.2-LTS/WORKFLOW_BUNDLE_05_CONSOLIDATED_REGISTRY_AND_BASE_SYNC_PATCH.md
14. workflow/v2.2-LTS/WORKFLOW_BUNDLE_06_DIALOGUE_VISUAL_ABSOLUTE_HARD_GATE.md
15. workflow/v2.2-LTS/WORKFLOW_BUNDLE_06_DIALOGUE_VISUAL_GATE_REGISTRY_SYNC.md
16. workflow/v2.2-LTS/WORKFLOW_SAMPLE_IDENTITY_AND_FALLBACK_POOL_PATCH_20260708.md
17. workflow/v2.2-LTS/WORKFLOW_TOMATO_COVER_PROMPT_APPROVAL_GATE_PATCH_20260708.md
18. workflow/v2.2-LTS/WORKFLOW_TOMATO_TAG_DICTIONARY_VALIDATION_GATE_PATCH_20260708.md
19. workflow/v2.2-LTS/WORKFLOW_CHAT_SESSION_ROTATION_AND_HANDOFF_PATCH_20260709.md

Before any further writing/QA/promotion on this branch, executor must create/update `工程元数据/EFFECTIVE_RULESET_LOAD_RECEIPT.json` with every applicable file resolved. Missing mandatory file => FAIL_CLOSED; no drafting, QA PASS, commit recovery, manual approval or CH004 production.

## Preferred LTS architecture repair for MATERIAL_GAP_CHECK

Do not add another prose protocol. Repair ruleset discovery/routing.

Preferred options, in order:

### Option A: canonical machine-readable effective ruleset manifest

Add a machine-readable manifest under `workflow/v2.2-LTS/`, for example `EFFECTIVE_RULESET.json`, containing:

- ruleset_id
- base_version
- required_machine_files
- base_bundles
- mandatory_overlays
- active_overlays
- protocol_overlay_bindings
- manifest_sha / version

Then point to it from CURRENT.json and/or workflow.json.

### Option B: extend PROTOCOL_INDEX with overlay bindings

For each protocol, declare all mandatory overlay dependencies. Example:

`CHAPTER_STRONG_QA -> BUNDLE_01 + CHAPTER_LENGTH + P0_PROSE + DIALOGUE_VISUAL + EXPLICIT_SURFACE + REGISTRY_SYNC`

`TOMATO_PUBLICATION_SETUP -> BUNDLE_02 + COVER_PROMPT_APPROVAL + TAG_DICTIONARY_VALIDATION`

The loader must resolve transitive dependencies and fail closed if any required file is missing/unread.

### Required invariant

`CANONICAL_ENTRYPOINT_REACHES_FULL_EFFECTIVE_RULESET = TRUE`

A ruleset file marked mandatory must not depend on executor memory or repository-wide search to be discovered.

## Validation requirement

After architecture repair, run negative tests:

1. Remove/ignore chapter-length overlay -> Strong QA preflight must fail before chapter QA.
2. Remove/ignore dialogue visual overlay -> P0/Strong QA preflight must fail before promotion.
3. Remove/ignore cover approval overlay -> cover generation must block.
4. Remove/ignore tag dictionary overlay -> publication setup must block.
5. Add a new mandatory overlay to manifest -> loader must discover it without prompt/model memory changes.

## Merge-learning instruction

Codex should treat this file together with:

- `novels/夜班户籍员：我给非人办身份证/audits/CHAPTER_LENGTH_GATE_INCIDENT_CH001_CH003_20260711.md`
- `novels/夜班户籍员：我给非人办身份证/audits/P0_DIALOGUE_VISUAL_GATE_INCIDENT_CH001_CH003_20260711.md`

as one systemic REAL_FAILURE_CASE.

Do not close the issue merely by repairing the novel text. The novel is the reproduction case; ruleset closure is the root-cause class.
