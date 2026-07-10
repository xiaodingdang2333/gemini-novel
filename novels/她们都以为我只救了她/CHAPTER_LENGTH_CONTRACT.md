# 章节体量合同

chapter_length_contract_id：LENGTH-MH-E2E-001
status：LOCKED
effective_from：CH002
authority_basis：用户明确要求每章正文至少 2500 个中文汉字、目标约 3000 字；`PROJECT_MARKET_SLICE` 的外部样本只具备结构元数据资格，不覆盖本次明确生产要求。

## 计数口径

- primary_count_method：CHINESE_HANZI_BODY_COUNT_EXCLUDING_TITLE
- supporting_count_method：NON_WHITESPACE_BODY_CHARACTERS_EXCLUDING_TITLE
- 标题、Markdown 标记、空格、制表符和换行不计入正文汉字硬门禁。

## 合同区间

- normal_target_min_hanzi：2800
- normal_target_max_hanzi：3600
- hard_min_hanzi：2500
- short_exception_min_hanzi：2200
- short_exception_allowed_functions：[RECOVERY, BRIDGE]
- pivot_payoff_preferred_min_hanzi：3000
- pivot_payoff_preferred_max_hanzi：3900
- soft_max_review_threshold_hanzi：4500
- exception_rule：短章例外必须在正文生成前写入章节合同；ADVANCE、RELATION、PIVOT、PAYOFF 不得申请低于 2500 汉字的例外。

## 参考与约束

- source_evidence：[REQUEST-write-20260710-e2e-ch002, 市场引用/PROJECT_MARKET_SLICE.json]
- CH001 为历史已提交正文，不因本合同建立而静默改写。
- 字数达标不得用对白搬运、同义解释、模板微表情或无功能景物注水完成。
