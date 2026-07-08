# CHAPTER_LENGTH_AUDIT CH001—CH040

result: FAIL
scope: CH001-CH040
length_contract_ref: LTL_CHAPTER_LENGTH_V1
count_method: NON_WHITESPACE_BODY_CHARACTERS

## Contract

normal_target: 3500-4500
hard_min: 3000
short_exception_min: 2600
short_exception_allowed_functions: RECOVERY, BRIDGE
pivot_payoff_preferred: 4000-5500
soft_max_review_threshold: 5500

说明：现有CH001—CH040均未在章节合同生成阶段预先申请SHORT_CHAPTER_EXCEPTION，因此本次旧稿审计不得倒补例外。低于3000统一按CHAPTER_LENGTH_BELOW_HARD_MIN处理。

## Per chapter

| CH | title | body_chars | gate |
|---|---|---:|---|
| CH001 | 城南那个项目给我 | 1888 | FAIL |
| CH002 | 四十七起诉讼 | 2329 | FAIL |
| CH003 | 门里还有电 | 2458 | FAIL |
| CH004 | 今天不许任何人进去 | 2308 | FAIL |
| CH005 | 十七层没有鬼 | 2203 | FAIL |
| CH006 | 陆总来得正好 | 2329 | FAIL |
| CH007 | 六月的三个人 | 2279 | FAIL |
| CH008 | 七十二小时 | 2095 | FAIL |
| CH009 | 名单上多了十四个人 | 2607 | FAIL |
| CH010 | 一千八百万去了哪里 | 2611 | FAIL |
| CH011 | 一页空白付款凭证 | 3874 | PASS_NORMAL |
| CH012 | 红色停工告知 | 3725 | PASS_NORMAL |
| CH013 | 不求通融 | 3227 | PASS_HARD_MIN_BELOW_NORMAL_TARGET |
| CH014 | 九千六百万 | 3450 | PASS_HARD_MIN_BELOW_NORMAL_TARGET |
| CH015 | 她自己的字 | 3760 | PASS_NORMAL |
| CH016 | 那张图是我拿给你的 | 2840 | FAIL |
| CH017 | 她先否掉自己的方案 | 3378 | PASS_HARD_MIN_BELOW_NORMAL_TARGET |
| CH018 | 旧厂东门 | 3755 | PASS_NORMAL |
| CH019 | 账上只够十九天 | 3627 | PASS_NORMAL |
| CH020 | 四十分钟 | 3166 | PASS_HARD_MIN_BELOW_NORMAL_TARGET |
| CH021 | 三百万不到账 | 2654 | FAIL |
| CH022 | 第一笔钱先还旧账 | 2651 | FAIL |
| CH023 | 南嘉想回来 | 2345 | FAIL |
| CH024 | 同一张总图 | 3584 | PASS_NORMAL |
| CH025 | 不做样板间 | 3169 | PASS_HARD_MIN_BELOW_NORMAL_TARGET |
| CH026 | 她带着孩子闯进来 | 2914 | FAIL |
| CH027 | 两年前的视频 | 2953 | FAIL |
| CH028 | 问题清单公开了 | 3357 | PASS_HARD_MIN_BELOW_NORMAL_TARGET |
| CH029 | 第一批人重新进场 | 2289 | FAIL |
| CH030 | 十章以后 | 2647 | FAIL |
| CH031 | 同一批钢筋，两个结果 | 2705 | FAIL |
| CH032 | 第三方说不一样 | 3295 | PASS_HARD_MIN_BELOW_NORMAL_TARGET |
| CH033 | 十七号变更单 | 2898 | FAIL |
| CH034 | 三年前那句批注 | 2962 | FAIL |
| CH035 | 原来她三年前已经来过 | 2615 | FAIL |
| CH036 | 谁改了那句话 | 3007 | PASS_HARD_MIN_BELOW_NORMAL_TARGET |
| CH037 | 不是所有人都在撒谎 | 3127 | PASS_HARD_MIN_BELOW_NORMAL_TARGET |
| CH038 | 先把活干完 | 2319 | FAIL |
| CH039 | 二次闭水 | 2830 | FAIL |
| CH040 | 第一笔真正的回款 | 2619 | FAIL |

## Distribution

total_chapters: 40
total_body_chars: 114849
mean_body_chars: 2871.225
below_hard_min_chapters: 25
hard_min_pass_chapters: 15
normal_target_hit_chapters: 7
below_normal_target_but_above_hard_min: 8
over_soft_max_review_threshold: 0
normal_range_hit_rate: 17.5%
hard_min_pass_rate: 37.5%

## Hard failures

CHAPTER_LENGTH_BELOW_HARD_MIN:
- CH001
- CH002
- CH003
- CH004
- CH005
- CH006
- CH007
- CH008
- CH009
- CH010
- CH016
- CH021
- CH022
- CH023
- CH026
- CH027
- CH029
- CH030
- CH031
- CH033
- CH034
- CH035
- CH038
- CH039
- CH040

count: 25

## Quality interpretation

平均2871不能掩盖逐章门禁失败。

当前问题不是“总字数不够”，而是大量章节在核心功能完成后过早切章：没有继续写该功能产生的真实后果、下一步动作、有效阻力、人物关系变化或职业题材兑现。

旧稿修复禁止按缺口字符机械补写。必须逐章执行LEGACY_TEXT_V2_2_AUDIT的定向体量修复：
1. 保留锁定剧情事实和后续承接；
2. 判断当前章节功能在哪一步提前切断；
3. 只补有效内容；
4. 达到hard_min后仍需Critic判断是否存在明显“贴线过关”和功能不足；
5. 修后重跑CHAPTER_STRONG_QA；
6. 每10章重跑LOCAL_10_CHAPTER_AUDIT。

## Gate

chapter_length_contract_status: LOCKED
length_distribution_status: FAIL
blocking_issue: CHAPTER_LENGTH_BELOW_HARD_MIN
upload_status: NOT_READY
next_action: LEGACY_LENGTH_REMEDIATION_CH001_CH040
