# Patch Status

Active canonical base: `workflow/v2.2-LTS`.

Mandatory overlays are effective and should be read with the base bundles:

- `V2_2_PARAGRAPH_FRAGMENTATION_REAL_FAILURE_001`
- `V2_2_CHAPTER_LENGTH_REAL_FAILURE_002`
- `V2_2_HOOK_TYPE_BIAS_REAL_FAILURE_003`
- `V2_2_EXPLICIT_SURFACE_CONSISTENCY_REAL_FAILURE_004`
- `V2_2_PROSE_AUTHENTICITY_REAL_FAILURE_005`
- `V2_2_BASE_SYNC_REAL_FAILURE_006`
- `V2_2_DIALOGUE_VISUAL_ABSOLUTE_HARD_GATE_REAL_FAILURE_007`
- `V2_2_DIALOGUE_VISUAL_GATE_REGISTRY_SYNC_008`

Active supplemental patches:

- `V2_2_SAMPLE_IDENTITY_FALLBACK_POOL_20260708`
- `V2_2_TOMATO_COVER_PROMPT_APPROVAL_GATE_20260708`
- `V2_2_TOMATO_TAG_DICTIONARY_VALIDATION_GATE_20260708`
- `V2_2_CHAT_SESSION_ROTATION_AND_HANDOFF_20260709`

Material gap report:

- `V2_2_LTS_MATERIAL_GAP_CHECK_20260708_PROSE_AUTHENTICITY.md` records fixed process gaps and is evidence that the prose authenticity/QA overlays are real-failure driven, not speculative.

Current interpretation:

The latest effective ruleset is base v2.2-LTS plus all listed overlays. Older permissive interpretations are superseded where overlays conflict, especially around P0 prose authenticity, current-blob evidence, sample identity, tag validation, cover approval, and session handoff.

