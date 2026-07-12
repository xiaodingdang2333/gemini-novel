# Codex learning handoff: chapter-length gate incident

branch: web-newbook-female-20260710
incident_ref: novels/夜班户籍员：我给非人办身份证/audits/CHAPTER_LENGTH_GATE_INCIDENT_CH001_CH003_20260711.md
status: OPEN_BLOCKING

## What happened

Web executor produced CH001—CH003 after loading base 2.2-LTS bundles but failed to resolve the effective active ruleset (`2.2-LTS plus mandatory/active overlays`). It therefore missed the mandatory chapter-length contract overlay.

The project was created without `PROJECT_CHAPTER_LENGTH_RECOMMENDATION` and without a locked project `CHAPTER_LENGTH_CONTRACT`. Chapter contracts lacked `length_contract_ref` and required length fields. Strong QA nevertheless returned PASS instead of `CHAPTER_LENGTH_CONTRACT_MISS`.

Checkpoint reporting also used `character_count_utf8_decoded`, while the mandatory chapter-length count method is `NON_WHITESPACE_BODY_CHARACTERS` after removing chapter title and whitespace.

## Required merge-time learning

Treat this as a REAL_FAILURE_CASE in executor/ruleset-loading behavior.

Run MATERIAL_GAP_CHECK before modifying LTS. Preferred direction:

1. Effective ruleset resolution must include active/mandatory overlay registry before execution.
2. Strong QA must fail closed when an active overlay requires a missing project authority file.
3. Count fields must explicitly distinguish decoded characters from authoritative body non-whitespace characters.
4. User-facing chapter-length reporting must state count method.
5. Do not hard-code a universal 3000-character target; preserve per-project CHAPTER_LENGTH_CONTRACT generation from sample evidence, channel/genre/pacing, target total words and planned chapter count.

## Current project block

`novels/夜班户籍员：我给非人办身份证/00_作品总控.md` routes to:

`REPAIR_CHAPTER_LENGTH_CONTRACT_AND_REVALIDATE_CH001_CH003_BEFORE_CH003_COMMIT_OR_MANUAL_APPROVAL`

Do not continue CH003 commit recovery, first-three-chapter approval, or CH004 production until the incident is remediated.
