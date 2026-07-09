# WORKFLOW FAILURE AUDIT — DIALOGUE STANDARD DRIFT

result: CONFIRMED_SYSTEMIC_IMPLEMENTATION_GAP
book_case: 《离婚当天，我接手了他的烂尾楼》
case_scope: CH011-CH040
workflow: v2.2-LTS
audit_date: 2026-07-09
user_rule: 流水账式对白绝对禁止

## Executive finding

CH011—CH040标准并非在v2.2-LTS规则文字中被正式放宽。

真实失败是：中央规则要求量化P0证据，但执行层允许人工P0报告缺少量化指标仍写PASS；Strong QA读取了该PASS文本，没有验证证据完整性和当前Blob绑定，最终手工修改项目状态为READY。

classification:
- IMPLEMENTATION_GAP
- TEST_COVERAGE_GAP
- PROMOTION_GAP
- STALE_EVIDENCE_INHERITANCE_GAP
- EXCEPTION_SCOPE_GAP

## Evidence chain

### E1 — central P0 already required calculable evidence

`WORKFLOW_BUNDLE_05_PROSE_AUTHENTICITY_P0_PATCH.md` requires ALL_PARAGRAPH_VISUAL_SCAN to record paragraph counts, single-sentence counts, short paragraphs, dialogue-only counts, max short runs, max dialogue runs, short-QA turns, dialogue character ratio and non-dialogue narrative ratio.

It also states calculable/scannable PASS must retain input_scope, check_method, core_metrics, hit_locations and post_fix_recalculation; a bare PASS is QA_EVIDENCE_MISSING and invalid.

### E2 — CH011—CH040 P0 violated E1 but still passed

`P0_PROSE_AUTHENTICITY_AUDIT_CH011_CH040_POST_REMEDIATION_20260709.md` declares `PASS_MANUAL_SCAN`.

It records qualitative manual review but does not provide the required per-chapter paragraph/dialogue metrics. Its final statement explicitly says no numeric paragraph metrics are provided.

This audit should have been rejected as `P0_METRIC_MANIFEST_MISSING / QA_EVIDENCE_MISSING`.

### E3 — stale/inadequate paragraph evidence was inherited

The CH011—CH040 manual P0 says preserved chapters inherit prior paragraph-fragmentation evidence where blobs were unchanged.

However earlier paragraph-breathing history included a final audit path described as running only the non-dialogue paragraph fragmentation audit. Therefore unchanged blob does not imply valid dialogue-inclusive P0 evidence.

Evidence validity depends on check method + blob, not blob alone.

### E4 — Strong QA trusted a PASS string instead of validating evidence

`CHAPTER_STRONG_QA_CH011_CH040_POST_REMEDIATION_20260709.md` reads the manual P0 audit and records P0 PASS.

It validates exact length with machine evidence, but no equivalent current-blob machine P0 manifest is required before READY promotion.

Thus length had executable evidence while prose authenticity remained a trust-based text assertion.

### E5 — post-P0 length edits were not followed by full machine P0 rerun

CH029/CH033/CH036/CH037/CH038 received exact-length body additions after the base manual P0.

A manual delta P0/CRITIC rescan was used. No full quantitative dialogue/page-texture recalculation was required for changed blobs before READY.

This violates the central rule that calculable P0 evidence must be recomputed and creates an incentive for cheap length growth via short dialogue/short paragraphs.

### E6 — READY was a manually writable project state

`00_PROJECT.json` and handoff fields could be manually changed to READY after a Markdown Strong QA report declared PASS.

No validator checked:
- P0 manifest exists;
- all target chapters are represented;
- manifest blob SHA equals current formal blob SHA;
- absolute dialogue/page failures are empty;
- reference-band mandatory review list is empty.

Therefore promotion was not cryptographically/current-blob bound to P0 evidence.

### E7 — CH001 functional exception had no executable scope lock

CH001's 8-turn high-pressure clause-confirmation chain was correctly documented as KEEP_FUNCTIONAL and explicitly not a batch template.

But there was no machine-readable exception object with chapter/paragraph range/function/reason. Later execution could use the existence of a dense CH001 dialogue scene as a soft stylistic precedent.

Exception non-propagation existed in prose, not enforcement.

### E8 — old metrics were too easy to game

`dialogue_only` alone misses:
- dialogue-led paragraphs with a tiny action tag;
- alternating short narration / short dialogue / short narration / short dialogue;
- one-sentence action fragments used to break a dialogue-only run numerically while preserving chat-log page texture.

The CH020+ failure shows this mutation: pure-dialogue ratios may fall while short-paragraph and one-sentence sawtooth texture worsens.

A hard gate must therefore measure both dialogue dominance and page texture, including dialogue-led paragraphs and sawtooth runs.

## Why CH001—CH010 passed while CH011—CH040 drifted

CH001—CH010 received an actual body-level P0 rewrite and a chapter-by-chapter quantitative audit tied to Git blob SHAs.

CH011—CH040 received functional/body expansions aimed at consequence, length and hook balance, followed by a qualitative manual P0 that treated the existence of project/action carriers as sufficient evidence that transcript mode was gone.

The same named gate was used, but execution evidence was not equivalent.

This is standard drift through implementation, not an approved rule change.

## Other similar loopholes found

1. `PASS_TEXT_TRUST`: downstream gate trusts a Markdown PASS string rather than validating evidence schema.
2. `STALE_METHOD_INHERITANCE`: unchanged blob inherits an old PASS even if the old check method is now known invalid.
3. `POST_GATE_BODY_EDIT`: body changes after P0 can be covered by manual delta review instead of full calculable gate rerun.
4. `SINGLE_METRIC_BLINDNESS`: dialogue-only metric can be reduced by adding tiny action tags while page texture remains transcript-like.
5. `AVERAGE_MASKING`: average paragraph length can hide long local sawtooth chains.
6. `FUNCTION_OVER_PROSE_OVERRIDE`: chapter consequence/function completeness is incorrectly used to infer prose authenticity.
7. `EXCEPTION_PROPAGATION`: location-level functional exceptions are described but not scope-locked.
8. `LENGTH_P0_DECOUPLING`: length repair can add the cheapest text form and does not automatically invalidate prose READY.
9. `WINDOW_INHERITANCE`: 10-chapter trend audit can inherit stale chapter prose PASS instead of recalculating current blobs.
10. `MANUAL_READY_WRITE`: project/handoff READY state can be written without a promotion validator.

## Remediation applied

### R1 — absolute mandatory overlay

Added:
`workflow/v2.2-LTS/WORKFLOW_BUNDLE_06_DIALOGUE_VISUAL_ABSOLUTE_HARD_GATE.md`

Rule: 流水账式对白绝对禁止; current blob without P0 evidence can never be READY.

### R2 — executable P0 quantitative gate

Added:
`scripts/p0_dialogue_visual_hard_gate_v2.py`

Measures current blob SHA, dialogue-only, dialogue-led, dialogue chars, single-sentence paragraphs, short20/short40, pure-dialogue runs and sawtooth runs; compares targets against the approved reference window and enforces absolute ceilings.

### R3 — READY promotion validator

Added:
`scripts/validate_ready_promotion_v22.py`

It ignores prose audit Markdown PASS strings. READY requires a PASS machine P0 manifest with exact current blob SHA coverage and empty failure/stale/missing/review lists.

## Required workflow semantics from now on

WRITE/REMEDIATE BODY
-> MACHINE P0 DIALOGUE_VISUAL_HARD_GATE ON CURRENT BLOBS
-> BODY-LEVEL REVISION FOR ALL FAIL/REVIEW CHAPTERS
-> MACHINE P0 RECALCULATION
-> CRITIC
-> OTHER STRONG QA GATES
-> LENGTH FIX IF NEEDED
-> MACHINE P0 RERUN FOR EVERY CHANGED BODY BLOB
-> CURRENT 10-CHAPTER TREND RECALCULATION
-> READY PROMOTION VALIDATOR
-> ONLY THEN READY_AFTER_STRONG_QA

No manual report may shortcut the machine P0 manifest.

## Current project consequence

CH001—CH010 retain READY because they have the approved reference-window body-level remediation and quantitative audit.

CH011—CH040 remain NOT_READY_REOPENED. They must be body-level remediated under the new absolute dialogue visual gate; no previous CH011—CH040 P0/Strong QA PASS may be reused.
