# CHLEDGER-CH004

chapter：CH004
formal_version：CH004-R1
title：先走回家，再谈七年前
chapter_function：RECOVERY
checkpoint_id：CP_CH004_R1_20260711
formal_git_blob_sha：76dfe4f60b31e0e14e0f17db20114ae89b50b706
qa_result：PASS
strong_qa_ref：检查点/STRONG_QA_CH004_CH010_R1_20260711.json
holistic_promotion_ref：检查点/HOLISTIC_READY_PROMOTION_CH004_CH010_R1_20260711.json
commit_id：COMMIT_CH004_R1
status：READY_FOR_COMMIT_TRANSACTION

## timeline_delta

start：2026-10-13 00:42
current_end：2026-10-13 约01:56
history_events：
- 林照夜与祁妄从地铁西端应急区步行约4.6公里至望江里9栋2单元602；实名乘车码、实名网约出行、实名共享交通服务均因交通担保复核不可用。
- 两人在602形成真实短期共同居住事实并完成普通物业72小时访客留宿登记；共享地址核验升至80%，缺少被核验者可持续联系节点。
- 17号窗口通过望江里9栋关联地址异常居民受理链合法转入CASE-MED-001未成年紧急医疗识别申请。

## facts

### confirmed

- FACT-CH004-001：祁妄确认其核心身份冲突开始与旧审计链断裂发生在2019-09-17同一夜；他知道旧档案库火灾发生过，但不知道林清和当夜具体做了什么。
- FACT-CH004-002：林照夜将信息披露边界升级为“当前责任相关历史必须提前披露”；祁妄可说明风险，但不能单方面替她删减相关历史。
- FACT-CH004-003：林照夜交通实名公共服务暂停复核已现实改变行动方式；两人步行并避开高密度实名结算节点，祁妄未再次折行。
- FACT-CH004-004：602原始生活证据仅属于林照夜；系统不把“祁妄站进屋里”或一支牙刷直接认定为同住。
- FACT-CH004-005：林照夜主动让祁妄暂住次卧、整理实际空间，并以普通物业留宿登记形成真实、有限的共同居住起始事实。
- FACT-CH004-006：共享地址核验进度为80%，缺失项为“被核验者可持续联系节点”；此时关系仍未完成核验闭合。
- FACT-CH004-007：CASE-MED-001来源为望江里9栋关联地址异常居民受理链；第三医院已按普通急诊接诊，当前问题是同一患者腕带、检验、影像记录无法合并。

### suspected

- ACTOR001：祁妄2019核心冲突、旧审计链断裂与林清和同日死亡/档案库火灾可能处于同一历史责任链；当前仍缺第二独立样本和因果文件。

### disproved

- 共享地址核验可通过临时摆放生活用品或单纯进入房屋自动完成。
- 当前受理链会自动告诉林照夜未成年患者位置、诊断或终极原因。

## state_delta

### runtime

- ACTOR001：location 地铁西端 → 望江里602；交通实名服务复核ACTIVE；short_term_goal由追问2019日期扩展为在04:00前完成共享地址核验并处理合法转入医疗申请。
- ACTOR002：location 地铁西端 → 望江里602；折行后失稳持续，未再次使用折行；短期接受次卧临时共同居住事实。

### relationships_runtime

- ACTOR001-ACTOR002：information_boundary CURRENT_CASE_RULE_BOUNDED → CURRENT_RESPONSIBILITY_HISTORY_BOUNDED；romance_trust保持0/5；co_residence为行政/现实责任事实，不构成恋爱判定。

## knowledge_delta

- ACTOR001新增：祁妄确认“同一夜核心冲突+旧审计链断裂”；不知道林清和当夜具体行为。
- ACTOR001仍未知：白页事故47人真相、祁妄旧编号07、林清和继任凭据来源。

## foreshadowing_delta

- F004：共享地址缺失可持续联系节点，待后续合法现实链闭合。
- F005：祁妄的历史信息控制缺陷进入当前责任披露规则冲突。
- F006：2019同日关联由单一时间戳进入有限口述确认，但仍无第二独立样本。

## unresolved

- 共享地址核验剩余20%。
- CASE-MED-001医疗识别范围、担保责任和患者连续性。
- 2019是否存在非单个核心身份冲突事件。

## state_apply_plan

- apply_once：更新当前时间/位置、交通复核状态、信息披露边界、共享地址80%与CASE-MED-001合法转入。
- do_not_apply：不得把共同居住写成恋爱确认；不得把2019同日口述升级为47人批量删籍结论。
