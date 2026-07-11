# CHAPTER_LENGTH_CONTRACT

chapter_length_contract_id: YB_HJ_CHAPTER_LENGTH_V1
project: 夜班户籍员：我给非人办身份证
author: 桃枝醒醒
workflow_base_version: 2.2-LTS
effective_ruleset_candidate_id: V2_2_LTS_EFFECTIVE_RULESET_CANDIDATE_20260711_V1
status: LOCKED

## Count method

count_method: NON_WHITESPACE_BODY_CHARACTERS

统计口径：
- 去掉章节标题；
- 去掉空格、制表符和换行；
- 统计正文非空白字符；
- 标点计入正文字符；
- 所有长度审计必须记录当前 formal Git Blob SHA；
- `character_count_utf8_decoded` 只能作为诊断字段，不得作为本合同体量判定字段。

## Project evidence

channel: 女频
genre: 现言脑洞 / 都市奇幻 / 规则系关系
pacing_type: FAST_HIGH_CONCEPT_CASE_LOOP_WITH_MAINLINE
source_sample_set: JJWXC-FEMALE-CURRENT-20260710-PARTIAL-CROSS-SAMPLE+KB-FOUNDATION-023
sample_length_evidence_status: EVIDENCE_PARTIAL
project_market_slice_ref: 市场引用/PROJECT_MARKET_SLICE.json#PROJECT_CHAPTER_LENGTH_RECOMMENDATION

当前四本晋江新书证据窗口均完整覆盖开篇至少CH001—CH010，可用于开篇承诺和早期机制观察，但不足以伪造完整生命周期章节长度分位数。共享KB已有女频结构样本可支撑长篇功能与节奏判断，但未保存当前同细分题材完整章节长度percentile。因此本合同依据项目总目标、规划章数、频道/题材、节奏类型与已验证开篇承载范围生成保守合同，明确标记EVIDENCE_PARTIAL。

## Project arithmetic

total_target_count_method: NON_WHITESPACE_BODY_CHARACTERS_APPROX_FOR_PROJECT_PLANNING
target_total_value: 200000
planned_chapter_count: 70
arithmetic_average_target: 2857

2857只是200000/70的算术均值，不是要求每章机械贴同一个数字。

## Locked guidance

normal_target_min: 2800
normal_target_max: 3600
hard_min: 2200
short_exception_min: 1800
short_exception_allowed_functions: [RECOVERY, BRIDGE]
pivot_payoff_preferred_min: 3200
pivot_payoff_preferred_max: 4200
soft_max_review_threshold: 4500

## Function defaults

ADVANCE:
- target: 2800—3600
- <2200: CHAPTER_LENGTH_BELOW_HARD_MIN
- >4500: CHAPTER_LENGTH_OVERLOAD_REVIEW

RELATION:
- target: 2800—3600
- 关系变化必须改变信息共享、责任边界或自愿公共标签选择；不得用重复暧昧对白填长度。
- >4500: CHAPTER_LENGTH_OVERLOAD_REVIEW

PIVOT:
- preferred: 3200—4200
- 超过4500必须审查是否把两个不可逆转折压进一章。
- 若存在自然章尾和后果链可独立承载，优先拆分而不是拖场景。

PAYOFF:
- preferred: 3200—4200
- 必须保留earned payoff、可见后果和新压力。
- >4500必须审查兑现后是否又塞入下一阶段完整启动。

RECOVERY / BRIDGE:
- normal target: 2800—3600
- 可预申请SHORT_CHAPTER_EXCEPTION；必须在正文生成前写明功能理由；不得正文写短后倒补例外。
- exception正文不得低于1800。

## Soft max overload review

正文 >4500 时不自动因长度FAIL，但Critic必须单独回答：

1. 本章承担了几个独立chapter_function级结果？
2. 是否存在两个及以上可各自产生章尾后果的状态变化？
3. 是否重复解释同一权限/规则，只是换问法？
4. 是否因界面字段逐项展示导致信息过载？
5. 是否存在自然拆章点，拆后两章仍各自有动作、阻力和后果？
6. 若不拆，为什么拆分会破坏因果或高潮连续性？

没有可复算的overload review证据，不得Strong QA PASS。

## P0 linkage

章节体量补写/删改后，当前正文Blob变化：
- 旧length gate失效；
- 旧P0 numeric失效；
- 旧P0 semantic review失效；
- 旧surface gate失效；
- 旧Strong QA失效；
- 旧READY receipt失效。

必须完整重跑当前Blob门禁。禁止“只修字数后做人工delta scan”。

## Anti-padding

禁止为了达到2800/3200：
- 增加短问短答；
- 重复解释权限定义；
- 逐项念系统字段；
- 堆无功能微表情；
- 堆天气、灯光、喝水、看窗外；
- 制造一次性假阻力；
- 将已闭环动作重复演一遍。

章节长度服务于功能完整和移动端阅读节奏，不是质量替代项。
