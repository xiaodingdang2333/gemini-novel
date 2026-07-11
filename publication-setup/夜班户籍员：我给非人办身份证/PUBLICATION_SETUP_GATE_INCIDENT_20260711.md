# PUBLICATION_SETUP_GATE_INCIDENT_20260711

incident_id: YB-HJ-PUBLICATION-SETUP-RECEIPT-GAP-20260711
branch: web-newbook-female-20260710
status: OPEN_BLOCKING_FOR_FUTURE_NEW_BOOK_PREFLIGHT
failure_class:
- PUBLICATION_SETUP_STATUS_STRING_TRUST
- COVER_PROMPT_APPROVAL_EVIDENCE_MISSING
- COVER_ARTIFACT_ACCEPTANCE_EVIDENCE_MISSING

## Reproduced failure

The active cover overlay requires this order:

1. confirm author;
2. produce Tomato creation metadata;
3. draft one complete cover-generation prompt;
4. show the prompt to the user and stop;
5. generate only after explicit user approval or revision;
6. verify cover surface requirements.

The current `TOMATO_PUBLICATION_SETUP.json` records:

- `status: PUBLICATION_SETUP_READY`;
- `cover_status: GENERATED_AND_DELIVERED_IN_CURRENT_CHAT`;
- title/author typo checks as passed.

But it does not preserve:

- cover prompt reference or prompt SHA;
- evidence that the complete prompt was shown before generation;
- explicit prompt approval state;
- generated cover artifact reference;
- actual pixel-dimension verification;
- final user cover acceptance status.

The user later explicitly reported that the generated cover was wrong and requested regeneration. Therefore the free `PUBLICATION_SETUP_READY` status string and local cover verification fields were insufficient to represent the real user-facing gate.

## Root cause

Base publication protocol still describes automatic cover generation after metadata. A later active overlay changes this to prompt-review/explicit-approval-first. The active overlay is not reachable from the canonical protocol index without solving ruleset closure.

There is also no machine `PUBLICATION_SETUP_RECEIPT` authority. Current project status is written directly by the executor.

## Required candidate control

A machine publication setup receipt should bind:

- tag_dictionary_ref;
- tag_dictionary_blob_sha;
- tag_validation_result;
- synopsis_promise_check;
- cover_prompt_ref;
- cover_prompt_sha256;
- cover_prompt_shown_to_user;
- prompt_approval_status;
- generation_after_approval;
- cover_artifact_ref;
- dimensions_verified;
- exact_title_text_verification;
- exact_author_text_verification;
- user_cover_acceptance_status;
- publication_setup_result.

`PUBLICATION_SETUP_READY` must derive from receipt PASS.

## Current project handling

Do not restart NEW_BOOK_BOOTSTRAP or discard completed worldbuilding. Preserve current work as a remediation case.

For the current book, publication setup receipt is marked `REVALIDATION_REQUIRED` because the historical cover approval/artifact chain is not fully preserved. Before future platform creation or upload-ready claims, the accepted cover and platform identity must be re-bound to evidence.

For all future new books under the candidate runtime, `PROJECT_PRODUCTION_PREFLIGHT` must block CH001 candidate drafting when the publication setup receipt is not PASS.
