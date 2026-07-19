# TOMATO_COVER_PROMPT_APPROVAL_GATE_PATCH

patch_id: V2_2_TOMATO_COVER_PROMPT_APPROVAL_GATE_20260708
status: ACTIVE
scope: NEW_BOOK_BOOTSTRAP / TOMATO_BOOK_CREATION_METADATA / COVER_GENERATION

## Hard rule — MASTER_PLAN_DERIVED_PUBLICATION_SETUP

For every new novel, final Tomato Novel publication metadata and cover generation MUST be derived from a human-confirmed locked master plan.

Required order:

1. Confirm publishing account / author name. This binds publishing identity only.
2. Complete source-isolation research and `NEW_BOOK_HUMAN_CONFIRMED_MASTER_PLAN_GATE`.
3. Verify `MASTER_PLAN_LOCK.status == HUMAN_CONFIRMED_LOCKED` and retain the human decision receipt and locked-file SHA references.
4. Produce final Tomato Novel creation metadata derived from the locked master plan: exact title, platform tags, protagonist display fields, synopsis and core cover visual promise.
5. Record a `LOCKED_MASTER_PLAN_DERIVATION_RECEIPT` linking every final publication field to the locked plan.
6. Draft one complete cover-generation prompt for user review.
7. The prompt MUST explicitly target a Tomato Novel commercial cover, not a poster, infographic, character sheet, planning board, presentation page, or book-planning visual.
8. The prompt MUST explicitly specify a 600×800 px vertical cover and 3:4 aspect ratio.
9. The prompt MUST include exact book title and exact author text to be visibly rendered.
10. Present the complete prompt to the user and stop.
11. Generate the cover only after the user explicitly approves the locked-plan-derived prompt or supplies revisions.
12. Record `PUBLICATION_SETUP_RECEIPT` only after final metadata and cover approval are complete.

Any title, tag set, synopsis, protagonist display field, cover prompt or cover produced before the master-plan lock is `CANDIDATE_DRAFT_ONLY`. It MUST NOT be uploaded, marked `PUBLICATION_SETUP_READY`, or silently reused as the final asset after the plan is locked.

Failure state: `BLOCKED_PUBLICATION_BEFORE_MASTER_PLAN_LOCK`.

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

- human_master_plan_locked_before_metadata == true
- human_decision_receipt_present == true
- locked_plan_sha_binding_present == true
- publication_metadata_derived_from_locked_plan == true
- locked_master_plan_derivation_receipt_present == true
- cover_prompt_shown_before_generation == true
- explicit_user_approval_before_image_generation == true
- target_surface == TOMATO_NOVEL_COVER
- output_size == 600x800
- aspect_ratio == 3:4
- infographic_or_planning_board == false
- exact_title_present_in_prompt == true
- exact_author_present_in_prompt == true
- pre_lock_assets_marked_candidate_only == true
