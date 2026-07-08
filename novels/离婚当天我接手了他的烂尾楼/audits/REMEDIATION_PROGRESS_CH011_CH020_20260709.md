# REMEDIATION_PROGRESS CH011—CH020

status: IN_PROGRESS
workflow_version: v2.2-LTS
window: CH011-CH020_REMEDIATION
authoritative_branch: main

## Completed in this session

### CH016 那张图是我拿给你的

- source_old_body_chars: 2840
- old_length_gate: FAIL / CHAPTER_LENGTH_BELOW_HARD_MIN
- source_sha_before: e98085cb9f18af9c479bfe9af2b03a073549ed9b
- remediation_commit: 2236460a91cb7fa3709e4df19d96d76d2f1234ef
- remediation_type: BODY_LEVEL_EFFECTIVE_REMEDIATION

### Preserved locked continuity

- 陆沉舟承认三年前由自己把十七层图纸拿给许知遥查看。
- 图纸来源仍只记录为陆沉舟口述的林语桐一侧，不直接定性林语桐违法或篡改。
- 许知遥确认“暂缓施工”和速记“知”为自己所写。
- 非正式图纸批注进入QZ-017八十六万元施工签证的形成路径仍为待核事实。
- 许知遥与陆沉舟的关系变化仍停留在“替她判断什么有必要”的婚姻认知校准，不进入追妻、吃醋或资源输送。
- QZ-017继续作为独立专项慢线，不阻断配套楼复工主线。

### P0 prose authenticity remediation

旧稿主要风险：

1. 电话段连续短问短答链密集，存在对白记录稿视觉和节奏风险。
2. 许知遥确认批注来源后，项目后果主要靠解释性对白承担。
3. “怕”和“所以更要查”的人物选择成立，但职业动作承接偏短。
4. 配套楼三十二项拆人过快，团队搭建能力升级缺少具体阻力和选择。

本次修复：

- 将电话核验改为时间线、递图路径、签证形成三段事实核查，保留人物专业边界。
- 补足HIST-QZ017-01事实记录的来源、已知、未知、责任暂不判断与确认接口，避免侦探式定性。
- 增加许知遥对“项目只看留下了什么”的真实风险承担，不替自己预先脱责。
- 增加凯程钱东非工作时间见面的记录口径，继续执行“已确认/待核/不能混”。
- 将配套楼三十二项按设计、检测、现场安全、手续、合同与施工组织拆分；检测负责人缺位时保留空缺，不让许知遥无成本兼任全能专家。
- 保留QZ-017独立专项，并明确配套楼检测单位筛选照常推进。
- 新增三年前四月风险处置专题会附件目录，仅确认目录存在和附件待调取，不新增已证实责任结论。

## Gate status

P0_PROSE_AUTHENTICITY_GATE: REMEDIATED / FINAL_VISUAL_SCAN_PENDING
LTL_CHAPTER_LENGTH_V1: RECOUNT_PENDING
CHAPTER_STRONG_QA: RERUN_PENDING
LOCAL_10_CHAPTER_AUDIT: RERUN_PENDING

说明：不得因正文已明显扩充而无证据直接写PASS。按v2.2-LTS qa_evidence_rule，必须重算NON_WHITESPACE_BODY_CHARACTERS并保留input_scope、check_method、core_metrics、hit_locations和post_fix_recalculation后，才能更新长度与Strong QA结论。

## Next actions

1. 重算CH016正文非空白字符并执行ALL_PARAGRAPH_VISUAL_SCAN。
2. 若CH016达到合同门禁，重跑CHAPTER_STRONG_QA。
3. 继续复核CH013、CH014、CH020低于3500正常目标的章节功能完整性，禁止按字符缺口注水。
4. 对CH011-CH020逐章执行新P0正文真实感门禁。
5. 窗口完成后重跑CRITIC、CHAPTER_STRONG_QA、LOCAL_10_CHAPTER_AUDIT并生成CH011-CH020 SESSION_HANDOFF。
