# TOMATO_COVER_PROMPT_APPROVAL_GATE_PATCH

patch_id: V2_2_TOMATO_COVER_PROMPT_APPROVAL_GATE_20260708
status: ACTIVE
scope: NEW_BOOK_BOOTSTRAP / TOMATO_BOOK_CREATION_METADATA / COVER_GENERATION

## Hard rule — COVER_PROMPT_APPROVAL_GATE

For every new novel, cover generation MUST NOT start immediately after book metadata is produced.

Required order:

1. Confirm publishing account / author name.
2. Produce Tomato Novel creation metadata.
3. Draft one complete cover-generation prompt for user review.
4. The prompt MUST explicitly target a Tomato Novel commercial cover, not a poster, infographic, character sheet, planning board, presentation page, or book-planning visual.
5. The prompt MUST explicitly specify a 600×800 px vertical cover and 3:4 aspect ratio.
6. The prompt MUST include exact book title and exact author text to be visibly rendered.
7. Present the complete prompt to the user and stop.
8. Generate the cover only after the user explicitly approves the prompt or supplies revisions.

## Default Tomato cover visual contract

Unless the user overrides it, the prompt should request:

- 600×800 px, vertical, 3:4.
- Chinese female-channel web-novel commercial cover suitable for Tomato Novel.
- Strong thumbnail readability and high click-through visual hierarchy.
- One dominant protagonist or one clear two-person relationship composition; avoid crowded ensembles.
- Large, highly readable Chinese title occupying roughly the upper-middle or central visual hierarchy.
- Author text clearly readable but secondary to title.
- Commercial illustration / polished cinematic illustration, not infographic, not UI, not poster layout, not concept sheet.
- Strong emotional hook and genre signal visible at first glance.
- Clean background hierarchy, no dense explanatory text, no tables, no labels, no decorative planning copy.
- No watermark, no platform logo, no random English, no misspelled Chinese.

## QA assertions

- cover_prompt_shown_before_generation == true
- explicit_user_approval_before_image_generation == true
- target_surface == TOMATO_NOVEL_COVER
- output_size == 600x800
- aspect_ratio == 3:4
- infographic_or_planning_board == false
- exact_title_present_in_prompt == true
- exact_author_present_in_prompt == true
