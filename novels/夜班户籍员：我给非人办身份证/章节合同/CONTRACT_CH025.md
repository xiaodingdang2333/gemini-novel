# CONTRACT_CH025

contract_id：CONTRACT_CH025  
status：ACTIVE  
所属卷：VOL02  
所属ARC：ARC003  
chapter：CH025  
chapter_function：INCITING+CASE  
workflow_base_version：2.2-LTS  
effective_ruleset_id：V2_2_LTS_EFFECTIVE_RULESET_20260713_V5  
entry_snapshot_ref：状态快照/STATE_SNAPSHOT_CH024_R1_WEB_20260713.json  
arc_prewrite_ref：ARC审计/PLOT_NOVELTY_REVIEW_ARC003_PREWRITE.md

## 章节目标

- 承接顾见微急诊来电，三名患者现实存在但病历、样本与设备结果无法稳定归属。
- 患者优先顺序必须由顾见微按临床紧迫性决定，林照夜不得按系统记录或叙事便利选人。
- 首案只处理出血患者章禾，建立九十分钟、第三医院急诊内部的院内连续性锚点，不恢复完整身份。
- 用床旁腕带、临床连续观察、样本封签、检验设备会话和岗位签字闭合一次治疗事件。
- 保留章禾自报姓名、拒绝跨院资料调用和只确认已发生处置的选择权。
- 林照夜只承担锚点范围与期限；顾见微、分诊护士、检验岗位分别承担医疗事实，不得折算为个人全医疗担保。
- 章尾推进七号床过去七天存在五张无名急诊回执，表明问题可能跨班次持续，但不得直接推定主动逃避。

## 必须继承事实

- CH001—CH024 canonical READY，VOL01已闭合。
- ARC003 PREWRITE_NOVELTY PASS，医疗四层模型与固定赢法已锁定。
- TAI-LJ-2026-1021为七十二小时单领域试运行，每案须有领域见证、独立复核、失败条件、期限和申诉入口。
- 徐景山仅为独立复核与暂停条件责任人，不能成为医疗事实见证人。
- 顾见微决定临床紧迫性并可先急救，但不会伪造长期病历。
- 林照夜交通镜像限制仍在；祁妄无交通权限，不能用07旧权限修病历。

## 必须遵守限制

- 不得同时处理三名患者或生成“批量成功”记录。
- 不得恢复章禾完整医疗身份、跨院病历、费用结算或其他城市权限。
- 不得用顾见微个人记忆作为跨班次正式归属。
- 不得虚构真实药理、疾病或检验结论；本章只处理架空身份/记录机制。
- 不得让徐景山干预急救排序或替顾见微签临床事实。
- 不得让祁妄成为术语讲师、旧权限修复者或决定人。
- 五张无名回执只能证明重复空白事件待查，不能直接证明恶意或属于47条记录。
- 章尾不得使用系统红字名单，使用患者主动提交的纸质回执与岗位核验入口。

## 主角主动动作

- 先询问医院当前需要什么，再按顾见微的紧迫性选择首案。
- 删除完整医疗权限包，只保留本次院内治疗事件连续性。
- 要求各岗位分别签床旁、采样、交接与设备事实。
- 设置九十分钟、院内、当前伤口相关处置范围及撤签失败条件。
- 保留患者拒绝跨院搜索的记录，并明确身份争议继续存在。

## 必要状态增量

- MEDICAL_RECORD_RECOGNITION_CONFLICT：ACTIVE_THREE_PATIENTS → FIRST_PATIENT_EVENT_CONTINUITY_ESTABLISHED_TWO_PENDING。
- MEDICAL_CONTINUITY_MODEL：UNKNOWN → BEDSIDE_WRISTBAND_SAMPLE_DEVICE_SESSION_WORKING_MODEL。
- CHAPTER_FIRST_PATIENT：ZHANG_HE_SELF_REPORTED_NAME_CURRENT_EVENT_ONLY。
- ACTOR001_MEDICAL_GUARANTEE：NONE → EVENT_SCOPE_ONLY_NOT_PERSONAL_FULL_GUARANTEE。
- IN_HOSPITAL_DOMAIN_WITNESSES：NONE → GU_JIANWEI_CAO_NING_LAB_DUTY_LIMITED_SIGNATURES。
- SEVEN_BED_HISTORY：UNKNOWN → FIVE_ANONYMOUS_ER_RECEIPTS_PENDING_ATTRIBUTION。

## prose / P0

prose_authenticity_priority：P0  
third_person_narrative_carrier：用三格床旁画面、腕带、样本、设备会话、护理交接和岗位签字推进，禁止术语问答。  
dialogue_density_risk：LOW_MEDIUM  
serial_dialogue_absolute_prohibition：ENABLED  
list_page_risk：MEDIUM  
medical_fact_overclaim_risk：HIGH

## 长度

length_contract_ref：CHAPTER_LENGTH_CONTRACT.md  
target_body_chars_min：2800  
target_body_chars_max：3600  
hard_min_body_chars：2200  
short_chapter_exception：NONE

## Hook

hook_type：REPEATED_ANONYMOUS_MEDICAL_EVENT  
hook_source：SEVEN_BED_FIVE_PAPER_RECEIPTS  
hook_target：CH026_CROSS_SHIFT_EVENT_ATTRIBUTION_INVESTIGATION  
hook_causal_link：首名患者证明一次治疗事件可被连续锚定→医院准备处理下一人→七号床主动提交五张不同编号无名急诊回执→同一现实患者可能被医院连续多次当作首次就诊，进入跨班次归属审查。
