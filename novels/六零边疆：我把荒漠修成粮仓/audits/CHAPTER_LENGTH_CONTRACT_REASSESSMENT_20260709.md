# CHAPTER_LENGTH_CONTRACT_REASSESSMENT_20260709

project: 《六零边疆：我把荒漠修成粮仓》
status: COMPLETE

## Evidence completed

The two current era-female samples were profiled using NON_WHITESPACE_BODY_CHARACTERS and chapter-heading boundaries.

### 《上交系统后，我挺着孕肚在七零搞科研》—作者：妖二凌

- detected chapters: 232
- valid chapters: 231
- invalid/excluded chapters: 1 placeholder/erroneous chapter
- p10: 2020.0
- p25: 2059.0
- median: 2136.0
- mean: 2153.4
- p75: 2227.5
- p90: 2291.0
- early_10_mean: 2159.2
- early_30_mean: 2161.6

### 《七零：科研大佬带飞签到锦鲤躺赢》—作者：归嫣

- detected chapters: 207
- valid chapters: 207
- p10: 2257.4
- p25: 2395.5
- median: 2865.0
- mean: 3095.6
- p75: 3353.0
- p90: 3844.6
- early_10_mean: 2332.1
- early_30_mean: 2311.4

## Combined evidence center

- sample p10 center: 2138.7
- sample p25 center: 2227.2
- sample median center: 2500.5
- sample p75 center: 2790.2
- sample p90 center: 3067.8
- early_30_mean center: 2236.5
- project arithmetic average target: 2777.8

## Decision

KEEP_HARD_MIN_2200.

The completed sample profile does not support raising the absolute failure line to 2400 or 2500.

The project will nevertheless retain the stricter normal production target of 2400-3300 because:

1. the project arithmetic average target is 2777.8;
2. the current first 10 chapters naturally center near 2.9k;
3. normal target is not the same as absolute failure line;
4. lowering the normal target to 2200 would unnecessarily encourage chapters to cluster near the minimum.

## Retroactivity rule confirmed by user

If later evidence raises hard_min or other chapter-length thresholds, a completed Strong QA chapter window is not automatically re-audited.

New stricter values apply prospectively to later unwritten chapter windows unless the user explicitly requests a legacy re-audit.

CH001-CH010 retain READY_AFTER_STRONG_QA.
CH011 and later use CHAPTER_LENGTH_CONTRACT LL-BJ-WATER-002.
