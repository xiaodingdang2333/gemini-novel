# CHAPTER_LENGTH_CONTRACT

chapter_length_contract_id: LTL_CHAPTER_LENGTH_V1
project: 离婚当天，我接手了他的烂尾楼
author: 桃枝醒醒
workflow_version: 2.2-LTS
status: LOCKED

## Count method

count_method: NON_WHITESPACE_BODY_CHARACTERS

统计口径：
- 去掉章标题；
- 去掉空格、制表符和换行；
- 统计正文非空白字符；
- 标点计入正文字符；
- Markdown标题标记不计。

## Project evidence

channel: 女频
genre: 职场婚恋 / 职场商战 / 现代言情
pacing_type: CAREER_HEAVY_MODERN_ROMANCE
source_sample_set: KB-FOUNDATION-023-SATURATED + current female modern-romance sample texts
sample_length_evidence_status: EVIDENCE_PARTIAL

已验证样本方向包括《新婚倒计时》《婚后第二年》《坠落春夜》等完整章节文本。现有知识库此前没有保存逐章长度分位数，因此本合同不伪造样本median/mean；当前依据为完整章节功能承载范围、项目总字数目标、规划章数和同方向样本章节结构。

## Project arithmetic

target_total_words: 1100000
planned_chapter_count: 380
arithmetic_average_target: 2895

说明：2895只是总字数/规划章数算术均值，不等于章节写作目标。为避免大量章节贴着均值下方提前切章，本项目正常生产目标高于算术均值，并允许少量短例外与长关键章自然平衡。

## Locked length gate

normal_target_min: 3500
normal_target_max: 4500
hard_min: 3000
short_exception_min: 2600
short_exception_allowed_functions:
- RECOVERY
- BRIDGE
pivot_payoff_preferred_min: 4000
pivot_payoff_preferred_max: 5500
soft_max_review_threshold: 5500

## Exception rule

SHORT_CHAPTER_EXCEPTION必须在章节合同生成阶段预先申请。

有效条件：
1. chapter_function仅限RECOVERY或BRIDGE；
2. 正文非空白字符不少于2600；
3. 合同提前写明短章功能理由；
4. Critic确认继续扩写只会造成重复解释、虚假阻力或拖场景；
5. CHAPTER_STRONG_QA确认章节功能完整。

正文完成后发现字数不足，不允许倒补SHORT_CHAPTER_EXCEPTION。

## Function defaults

ADVANCE:
- target: 3500-4500
- hard_min: 3000

RELATION:
- target: 3500-4500
- hard_min: 3000

PIVOT:
- preferred: 4000-5500
- hard_min: 3000

PAYOFF:
- preferred: 4000-5500
- hard_min: 3000

RECOVERY:
- target: 3500-4500
- exception: 2600-2999 only if pre-approved

BRIDGE:
- target: 3500-4500
- exception: 2600-2999 only if pre-approved

## Anti-padding rule

达到字数不是质量替代项。禁止为了过门禁：
- 重复解释同一结论；
- 增加无效微表情；
- 堆景物和气氛；
- 让人物重复已知信息；
- 制造一次性假阻力；
- 用长段项目术语灌水。

短章修复优先顺序：
1. 补章节功能产生的真实后果；
2. 补下一步行动；
3. 补有效阻力或利益分歧；
4. 补人物关系/认知变化；
5. 补职场婚恋题材兑现；
6. 仍无有效内容时评估是否章节功能设计本身错误。
