# v2.2-LTS 强制补丁：样本章节体量统计与项目级章节字数合同

patch_id: V2_2_CHAPTER_LENGTH_REAL_FAILURE_002
status: MANDATORY_OVERLAY
version_upgrade_reason: REAL_FAILURE_CASE
new_workflow_node: NO

## 真实失败案例

项目：《离婚当天，我接手了他的烂尾楼》
范围：CH001—CH040

失败现象：
- 项目目标110万字，规划约380章，对应长期平均约2895正文字符/章；
- CH001—CH040平均约2871正文非空白字符/章，但分布严重失衡；
- CH001—CH010全部低于3000正文非空白字符；
- 多章仅约1900—2400字符；
- 原CHAPTER_STRONG_QA、LOCAL_10_CHAPTER_AUDIT与上传门禁仍曾判PASS/READY；
- 现有2.2合同模板没有target/min/max字段，错误码没有章节体量不足错误码，10章审计只检查“字数呈批量模板”，无法阻断单章功能提前切章。

failure_class: CHAPTER_LENGTH_GATE_MISSING
root_cause: 章节体量被默认交给章节合同和作者经验，但没有项目级权威字数合同、没有单章可计算门禁、样本拆书知识库也没有沉淀章节长度分布。

## 一、MARKET_SAMPLE_TEARDOWN 增加章节体量统计

对可获得完整章节边界的合法样本文本，拆书时必须增加：

### CHAPTER_LENGTH_PROFILE

字段：
- sample_id
- valid_chapter_count
- count_method: NON_WHITESPACE_BODY_CHARACTERS
- p10
- p25
- median
- mean
- p75
- p90
- min_observed
- max_observed
- early_10_mean
- early_30_mean
- chapter_function_length_notes
- source_quality_status

统计口径：
1. 去掉章节标题；
2. 去掉空格、制表符和换行；
3. 统计正文非空白字符；
4. 网站广告、导航、缺章占位、乱码章、重复章不得计入有效章节；
5. SOURCE_QUALITY_AUDIT未通过的样本不得用于生成项目字数合同。

若当前样本只有部分完整章节或文本质量不足：
- 可以记录 PARTIAL_LENGTH_PROFILE；
- 只作为范围参考；
- 不伪造精确均值、分位数或全书章节统计。

## 二、PROJECT_MARKET_SLICE 必须生成项目级章节体量建议

新增：

### PROJECT_CHAPTER_LENGTH_RECOMMENDATION

字段：
- source_sample_set
- channel
- genre
- pacing_type
- target_total_words
- planned_chapter_count
- arithmetic_average_target
- sample_length_evidence
- normal_target_min
- normal_target_max
- hard_min
- short_exception_min
- pivot_payoff_preferred_min
- pivot_payoff_preferred_max
- soft_max_review_threshold
- rationale

规则：
1. 不允许所有小说统一3000字。
2. 项目合同必须同时考虑：样本章节分布、频道/题材、节奏类型、全书目标字数、规划章数。
3. 样本证据不足时，使用项目目标字数/章数和已验证同频道样本范围生成保守合同，并标记EVIDENCE_PARTIAL。
4. 后续KB获得更完整章节体量数据时，只在卷边界或重大生产问题时重新评估，不因小波动频繁改变项目合同。

## 三、单本小说必须建立 CHAPTER_LENGTH_CONTRACT

项目正式生产前必须保存项目级权威体量合同。

模板：

chapter_length_contract_id:
count_method: NON_WHITESPACE_BODY_CHARACTERS
normal_target_min:
normal_target_max:
hard_min:
short_exception_min:
short_exception_allowed_functions: [RECOVERY, BRIDGE]
pivot_payoff_preferred_min:
pivot_payoff_preferred_max:
soft_max_review_threshold:
exception_rule:
source_evidence:
status: LOCKED

该合同是本项目章节体量唯一权威源。

## 四、章节合同增加体量字段

在CHAPTER_FUNCTION_AND_CONTRACT合同模板中强制增加：

- length_contract_ref
- target_body_chars_min
- target_body_chars_max
- hard_min_body_chars
- short_chapter_exception: NONE | REQUESTED
- short_exception_reason

生成章节合同时：
- ADVANCE / RELATION默认继承normal_target区间；
- PIVOT / PAYOFF优先继承pivot_payoff_preferred区间；
- RECOVERY / BRIDGE允许申请SHORT_CHAPTER_EXCEPTION，但必须在写正文前写明理由；
- 不允许正文写短后再倒补例外。

## 五、CHAPTER_STRONG_QA 增加硬门禁

新增错误码：
- CHAPTER_LENGTH_BELOW_HARD_MIN
- CHAPTER_LENGTH_CONTRACT_MISS
- INVALID_SHORT_CHAPTER_EXCEPTION
- CHAPTER_LENGTH_OVERLOAD_REVIEW

QA顺序增加：
1. 按项目count_method现场计算正文字符数；
2. 无length_contract_ref → CHAPTER_LENGTH_CONTRACT_MISS；
3. 正文字符 < hard_min → CHAPTER_LENGTH_BELOW_HARD_MIN，直接FAIL；
4. short_exception为REQUESTED时：
   - chapter_function必须属于允许类型；
   - 字符数必须 >= short_exception_min；
   - 合同中必须有预先记录的功能理由；
   - 否则INVALID_SHORT_CHAPTER_EXCEPTION；
5. 超过soft_max_review_threshold不自动FAIL，但Critic必须检查信息过载、拖场景、可拆章性；
6. 字数达标不能代替功能达标，禁止注水、重复解释、增加无效微表情或景物描写凑数。

## 六、LOCAL_10_CHAPTER_AUDIT 增加长度分布字段

必须增加：
- chapter_length_contract_ref
- chapter_body_chars: {CHxxx: n}
- below_hard_min_chapters
- exception_chapters
- normal_range_hit_rate
- mean_body_chars
- median_body_chars
- length_distribution_status: PASS | UNSTABLE | FAIL

规则：
- 任一below_hard_min_chapters未修复 → 上传窗口不得READY；
- 多章集中贴近hard_min，虽单章PASS但功能有提前切章趋势 → UNSTABLE；
- 平均值正常不能掩盖大量短章；
- 不允许用“40章平均达标”替代逐章门禁。

## 七、上传门禁

正式上传包生成前必须读取：
- 项目CHAPTER_LENGTH_CONTRACT；
- 最近覆盖上传范围的章节长度审计；
- 所有章节Strong QA结果。

任一章节存在：
- CHAPTER_LENGTH_BELOW_HARD_MIN
- CHAPTER_LENGTH_CONTRACT_MISS
- INVALID_SHORT_CHAPTER_EXCEPTION

则上传包状态为NOT_READY。

## 八、旧文迁移

LEGACY_TEXT_V2_2_AUDIT遇到旧文体量不足：
- 不按字数机械灌水；
- 先判断是否“章节功能提前切断”；
- 优先补真实后果、下一步动作、有效阻力、人物关系变化、职业/题材兑现；
- 必须保持既有时间线、数字、人物认知和后续承接；
- 若相邻章节本质上被错误切开，可评估合章，但正式编号已发布或用户准备逐章上传时优先定向补写，不轻易重编号；
- 修后重跑Critic、CHAPTER_STRONG_QA和对应10章审计。

## 权威声明

本补丁不新增独立工作流节点，而是具体化现有MARKET_SAMPLE_TEARDOWN、PROJECT_MARKET_SLICE、CHAPTER_FUNCTION_AND_CONTRACT、CHAPTER_STRONG_QA、LOCAL_10_CHAPTER_AUDIT和上传门禁职责。

后续读取v2.2-LTS时，本补丁与WORKFLOW_BUNDLE_01、02、05及段落碎片化补丁同时生效。
