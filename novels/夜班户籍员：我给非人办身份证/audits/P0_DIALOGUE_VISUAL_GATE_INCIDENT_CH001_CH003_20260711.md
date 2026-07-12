# P0_DIALOGUE_VISUAL_GATE_INCIDENT_CH001_CH003_20260711

incident_id: YB-HJ-P0-DIALOGUE-VISUAL-GATE-MISSING-20260711
branch: web-newbook-female-20260710
status: OPEN_BLOCKING
failure_class:
- SERIAL_DIALOGUE_GATE_MISSING
- DIALOGUE_VISUAL_GATE_MISSING
- CURRENT_BLOB_P0_MANIFEST_MISSING
workflow_version: 2.2-LTS plus mandatory/active overlays

## Incident summary

User visually identified excessive paragraph fragmentation and serial Q&A dialogue in the first three chapters of 《夜班户籍员：我给非人办身份证》. Re-audit against active mandatory overlays confirms the prior Critic/Strong QA path failed to apply:

- `WORKFLOW_BUNDLE_05_PROSE_AUTHENTICITY_P0_PATCH.md`
- `WORKFLOW_BUNDLE_06_DIALOGUE_VISUAL_ABSOLUTE_HARD_GATE.md`

The prior QA records used a loose `BASIC_PROSE_QUALITY: PASS` statement without current-blob P0 metric manifest evidence.

## Direct hard-fail evidence

### CH001

The formal CH001 blob contains at least fourteen consecutive dialogue-only paragraphs in the identity inquiry sequence:

- “姓名。”
- “祁妄。”
- “哪个祁？”
- “祈祷的祈，去掉示字旁。”
- “妄想的妄？”
- “嗯。”
- “身份证号。”
- “没有。”
- “原户籍地。”
- “没有。”
- “户口簿呢？”
- “没有。”
- “出生证明？”
- “也没有。”

This exceeds the absolute hard-fail rule `max_dialogue_only_run >= 10`.

Result: CH001 P0 must be FAIL with at least `SERIAL_DIALOGUE_ABSOLUTE_FAIL` and/or `DIALOGUE_PAGE_DOMINANCE` candidate review; no ordinary scene exception is valid for 10+ consecutive pure-dialogue paragraphs.

### CH002

CH002 contains repeated long information-extraction chains where Lin Zhaoye asks one short question, Qi Wang answers one short answer, and the next question immediately follows. Examples include the transport-permission explanation sequence and multiple permission-field interrogations. Even where a few narrative bridge paragraphs interrupt the raw run, the long scene remains semantically close to customer-service/interview transcript mode.

Required semantic review codes:
- SERIAL_DIALOGUE_ABSOLUTE_FAIL candidate
- CHAT_LOG_PAGE_TEXTURE candidate
- SHORT_QA_CHAIN candidate
- DIALOGUE_PAGE_DOMINANCE candidate

### CH003

CH003 repeatedly uses short question-answer ladders to explain fold movement, route nodes, transport permission risk, and guarantee responsibility. The mechanism explanation and emergency authorization scene contain multiple Q&A clusters. The chapter also uses extensive one-line paragraph segmentation around interface fields and action beats.

Required semantic review codes:
- SHORT_QA_CHAIN candidate
- SAWTOOTH_SHORT_PARAGRAPH_PAGE candidate
- DIALOGUE_PAGE_DOMINANCE candidate
- SERIAL_DIALOGUE_ABSOLUTE_FAIL semantic review

## Why the previous PASS was invalid

The active absolute gate requires a current-blob machine P0 manifest with at least:

- blob_sha
- total_body_chars
- total_paragraphs
- single_sentence_paragraph_count / ratio
- short_paragraph_le20_count / ratio
- short_paragraph_le40_count / ratio
- dialogue_only_paragraph_count / ratio
- dialogue_led_paragraph_count / ratio
- dialogue_character_ratio
- non_dialogue_narrative_character_ratio
- max_dialogue_only_run
- max_short_paragraph_le20_run
- max_short_paragraph_le40_run
- max_sawtooth_run

No such project-specific current-blob manifest was created for CH001—CH003.

Strong QA is forbidden from promoting READY based on Markdown text saying `P0: PASS`. Without current-blob metric manifest, `READY_AFTER_STRONG_QA = NO` and upload status is NOT_READY.

The prior QA note `BASIC_PROSE_QUALITY: PASS` is therefore insufficient and invalid as P0 promotion evidence.

## Root cause

Same executor/ruleset-loading class as `CHAPTER_LENGTH_GATE_INCIDENT_CH001_CH003_20260711.md`:

- base bundles were loaded;
- active mandatory overlay manifest was not fully resolved before writing/QA;
- prose P0 and absolute dialogue visual gate were omitted;
- manual qualitative review focused on causality, canon, mechanism and character decisions but did not run mandatory page-texture metrics or semantic transcript-mode hard gate.

## Impact

- CH001 and CH002 remain historically COMMITTED transactions, but their promotion/Strong QA evidence is invalid for P0 prose authenticity.
- CH003 remains FORMAL_WRITTEN and must not continue commit recovery.
- first-three-chapter manual approval gate remains BLOCKED.
- CH004 production remains BLOCKED.
- chapter-length remediation must not be performed independently from P0 remediation, because length edits require full current-blob P0 rerun.

## Required remediation

1. Build a project `PROSE_REFERENCE_BAND` or explicit provisional reference policy from valid female-channel evidence; do not inherit a male/other-project band blindly.
2. Run full current-blob machine P0 metrics on CH001—CH003.
3. Mark CH001 hard FAIL if `max_dialogue_only_run >= 10` is confirmed on the formal blob.
4. Perform semantic transcript-mode review on all three chapters.
5. Rewrite at正文 level, not by deleting blank lines or mechanically joining different speakers.
6. Restore scene state, character-specific judgment source, third-person organization, background context, information cost, action result, and relationship-position changes between dialogue turns.
7. Preserve valid chapter facts, timeline, permission rules, ledgers and chapter contracts while revising prose presentation.
8. After every current-blob prose edit: recount chapter length using `NON_WHITESPACE_BODY_CHARACTERS`, rerun full P0 metrics, rerun Critic, rerun Strong QA, and refresh any affected window trend evidence.
9. Only after supported PASS may CH001/CH002 promotion evidence be repaired and CH003 commit recovery resume.

## Anti-fix rules

Do not:
- merely remove blank lines;
- mechanically concatenate different speakers into one paragraph;
- turn short sentences into comma chains;
- insert filler weather, drinking-water, looking-out-window, finger-pauses, breath-stops or generic microexpressions;
- add dialogue to hit chapter length targets.

The fix must restore prose carriers that were compressed out by transcript-style drafting.
