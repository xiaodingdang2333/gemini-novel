# CHAPTER_LENGTH_CONTRACT

chapter_length_contract_id: LL-BJ-WATER-002
count_method: NON_WHITESPACE_BODY_CHARACTERS
normal_target_min: 2400
normal_target_max: 3300
hard_min: 2200
short_exception_min: 1900
short_exception_allowed_functions: [RECOVERY, BRIDGE]
pivot_payoff_preferred_min: 2800
pivot_payoff_preferred_max: 3600
soft_max_review_threshold: 3900
exception_rule: SHORT_CHAPTER_EXCEPTION must be predeclared in chapter contract. No retroactive short-chapter exception may be invented after prose production.
source_evidence: market-kb/staging/ERA-FEMALE-20260708/CHAPTER_LENGTH_PROFILES_AND_PROJECT_RECOMMENDATION_20260709.json; two audited era-female samples; sample p10 center 2138.7, p25 center 2227.2, median center 2500.5, p75 center 2790.2, p90 center 3067.8; target 1,000,000 body chars / approx. 360 chapters / arithmetic average 2777.8.
contract_decision: KEEP_HARD_MIN_2200. Sample distribution does not support raising the absolute failure line to 2400 or 2500. Project keeps a stricter normal target of 2400-3300 rather than lowering normal production target to the automated recommendation's 2200-3100 range.
retroactivity_rule: Any future contract tightening after an already completed Strong QA upload window is NON_RETROACTIVE unless the user explicitly requests legacy re-audit. CH001-CH010 remain governed by their completed Strong QA result. New contract values apply prospectively from the next unwritten chapter window.
effective_scope: CH011_AND_LATER for ongoing production; CH001-CH010 Strong QA status preserved.
status: LOCKED
