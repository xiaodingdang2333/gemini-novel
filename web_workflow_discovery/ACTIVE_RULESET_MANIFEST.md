# Active Ruleset Manifest

Entrypoint: `CURRENT.json`

Active workflow pointer:

- `system.workflow_version`: `2.2-LTS`
- `system.workflow_path`: `workflow/v2.2-LTS`
- workflow status: `LTS`

Base version: `2.2-LTS`

Active version: `2.2-LTS plus mandatory/active overlays`

Core machine files:

- `workflow/v2.2-LTS/workflow.json`
- `workflow/v2.2-LTS/PROTOCOL_INDEX.json`

Base protocol bundles:

- `WORKFLOW_BUNDLE_01.md`
- `WORKFLOW_BUNDLE_02.md`
- `WORKFLOW_BUNDLE_03.md`
- `WORKFLOW_BUNDLE_04.md`
- `WORKFLOW_BUNDLE_05.md`

Active or mandatory overlays:

- `WORKFLOW_BUNDLE_05_PARAGRAPH_FRAGMENTATION_PATCH.md` - mandatory
- `WORKFLOW_BUNDLE_05_CHAPTER_LENGTH_CONTRACT_PATCH.md` - mandatory
- `WORKFLOW_BUNDLE_05_HOOK_TYPE_AND_CAUSAL_SOURCE_PATCH.md` - mandatory
- `WORKFLOW_BUNDLE_05_EXPLICIT_SURFACE_CONSISTENCY_PATCH.md` - mandatory
- `WORKFLOW_BUNDLE_05_PROSE_AUTHENTICITY_P0_PATCH.md` - mandatory
- `WORKFLOW_BUNDLE_05_CONSOLIDATED_REGISTRY_AND_BASE_SYNC_PATCH.md` - mandatory
- `WORKFLOW_BUNDLE_06_DIALOGUE_VISUAL_ABSOLUTE_HARD_GATE.md` - mandatory
- `WORKFLOW_BUNDLE_06_DIALOGUE_VISUAL_GATE_REGISTRY_SYNC.md` - mandatory
- `WORKFLOW_SAMPLE_IDENTITY_AND_FALLBACK_POOL_PATCH_20260708.md` - active
- `WORKFLOW_TOMATO_COVER_PROMPT_APPROVAL_GATE_PATCH_20260708.md` - active
- `WORKFLOW_TOMATO_TAG_DICTIONARY_VALIDATION_GATE_PATCH_20260708.md` - active
- `WORKFLOW_CHAT_SESSION_ROTATION_AND_HANDOFF_PATCH_20260709.md` - active

Supporting evidence files:

- `LTS_RELEASE_NOTE.md`
- `V2_2_LTS_MATERIAL_GAP_CHECK_20260708_PROSE_AUTHENTICITY.md`

Effective rule-file count: 19 protocol/rule files, excluding `CURRENT.json` as router and excluding release/evidence notes.

Superseded or narrowed behavior:

- Looser paragraph and dialogue checks are superseded by P0 dialogue visual absolute hard gate.
- Strong QA cannot rely on stale Markdown pass text; current Git blob evidence is required.
- Sample counts are not mechanical quotas; coverage and saturation govern expansion.
- Cover generation cannot start before prompt approval.
- Tomato tags cannot be invented outside the confirmed dictionary.

