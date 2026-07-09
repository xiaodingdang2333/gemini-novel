# CHAPTER_LENGTH_CONTRACT

chapter_length_contract_id: LTL_CHAPTER_LENGTH_V2_QUALITY_FIRST
project: 离婚当天，我接手了他的烂尾楼
author: 桃枝醒醒
workflow_version: 2.2-LTS
status: LOCKED
supersedes: LTL_CHAPTER_LENGTH_V1

## Governing principle

QUALITY_FIRST_AFTER_PROSE_ORGANIZATION: true

章节长度服务于章节功能，不得反过来驱动注水。

当正文因P0_PROSE_AUTHENTICITY_GATE、对白页感治理、连续短段合并或场景重组而自然缩短时，禁止为了恢复旧字符数机械扩写。

判断顺序固定为：
1. 先处理对白记录稿、流水账式对白和连续一句一段锯齿页感；
2. 再检查章节功能是否完整；
3. 再检查真实后果、下一步行动、有效阻力/利益分歧、关系或认知变化是否缺失；
4. 只有存在真实功能缺口时才扩写；
5. 若继续扩写只能造成重复解释、虚假阻力、拖场景、术语灌水或无效微表情，则必须保留当前较短版本。

禁止使用“字数不足”作为独立扩写理由。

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

说明：2895只是总字数/规划章数算术均值，不等于章节写作目标。项目正常生产仍应保证足够的场景承载和剧情推进，但不允许为了让单章贴近某一固定数字而拆出重复内容。

## Length guidance and review gate

normal_target_min: 3500
normal_target_max: 4500
strong_length_review_below: 3000
quality_exception_review_below: 2600
pivot_payoff_preferred_min: 4000
pivot_payoff_preferred_max: 5500
soft_max_review_threshold: 5500

解释：
- 3500—4500是正常生产目标，不是硬性晋级门槛；
- 3000以下必须进入强长度复核，但不得直接判FAIL；
- 2600以下进入质量例外专项复核，要求更强的章节功能证据；
- PIVOT/PAYOFF优先4000—5500，但若功能已完整，不得为达到preferred区间机械扩写；
- 超过5500进入软审查，检查是否存在重复解释、拖场景或可拆章问题。

## Quality-first short chapter rule

短章不再要求“正文生成前预申请”。

对于新写章节或旧稿回修章节，只要正文因真实场景组织、P0页感治理或删除冗余而自然缩短，可在完成后进入QUALITY_FIRST_SHORT_CHAPTER_REVIEW。

有效通过条件：
1. P0_PROSE_AUTHENTICITY_GATE通过；
2. 无流水账式对白、聊天记录化页面、连续一句一段锯齿链硬失败；
3. chapter_function完整，章节核心任务已兑现；
4. 本章动作产生真实后果，或明确改变下一步行动；
5. 关键事实、人物动机、专业边界和连续性无缺口；
6. Critic明确确认继续扩写只会造成重复解释、虚假阻力、拖场景、无效微表情、景物堆积或术语灌水；
7. CHAPTER_STRONG_QA通过；
8. 若正文低于2600，必须在审计证据中写明chapter_function、completion_evidence、consequence_or_next_action、why_no_expansion，并由本地10章趋势审计确认没有形成系统性“提前切章”模式。

满足以上条件时，章节可以低于3000字符晋级。

长度本身不再拥有独立一票否决权。

## Function defaults

ADVANCE:
- normal target: 3500-4500
- below 3000: STRONG_LENGTH_REVIEW
- expansion only when real function gap exists

RELATION:
- normal target: 3500-4500
- below 3000: STRONG_LENGTH_REVIEW
- expansion only when relation/cognition payoff is incomplete

PIVOT:
- preferred: 4000-5500
- below preferred range is not automatic FAIL
- must preserve pivot consequence and next-stage redirection

PAYOFF:
- preferred: 4000-5500
- below preferred range is not automatic FAIL
- must preserve earned payoff, visible consequence and new pressure

RECOVERY:
- normal target: 3500-4500
- short version allowed after QUALITY_FIRST_SHORT_CHAPTER_REVIEW

BRIDGE:
- normal target: 3500-4500
- short version allowed after QUALITY_FIRST_SHORT_CHAPTER_REVIEW

## Anti-padding rule

达到字数不是质量替代项。禁止为了过门禁：
- 重复解释同一结论；
- 增加无效微表情；
- 堆景物和气氛；
- 让人物重复已知信息；
- 制造一次性假阻力；
- 用长段项目术语灌水；
- 把已闭环动作重新拆成第二场同功能场景；
- 为达到3000/3500/4000字符人为增加无后果对白。

短章修复优先顺序：
1. 检查章节功能是否真的缺失；
2. 补章节功能产生的真实后果；
3. 补下一步行动；
4. 补有效阻力或利益分歧；
5. 补人物关系/认知变化；
6. 补职场婚恋题材兑现；
7. 若以上均完整，停止扩写并保留较短版本。

## Promotion evidence

凡正文低于3000字符但晋级，审计必须保留：
- input_scope
- check_method
- chapter_function
- completion_evidence
- consequence_or_next_action
- critic_no_padding_finding
- why_no_expansion
- P0_result
- strong_qa_result
- local_10_chapter_trend_result

unsupported PASS invalid.
