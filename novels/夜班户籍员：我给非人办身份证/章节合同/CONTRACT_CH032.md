# CONTRACT_CH032

contract_id：CONTRACT_CH032  
status：ACTIVE  
所属卷：VOL02  
所属ARC：ARC003  
chapter：CH032  
chapter_function：ADVANCE  
workflow_base_version：2.2-LTS  
effective_ruleset_id：V2_2_LTS_EFFECTIVE_RULESET_20260713_V5  
entry_snapshot_ref：PENDING_STATE_SNAPSHOT_CH031

## 章节目标

- 承接三案与林照夜本人核验的岗位负担，建立院内见证+分项医疗担保原型。
- 明确床旁连续、临床必要性、样本/设备归属、必要信息、限制/申诉分别由不同岗位承担；任何岗位不得替整家医院或完整身份签字。
- 患者本人必须拥有自报信息、资料拒绝、必要信息声明、异议和撤回入口。
- 林照夜的个人担保改写为“当前医疗事件和权限范围”，不得承接临床事实、样本真实性或完整身份。
- 原型应支持换班：接班岗位只接受有责任主体的既有事实，可撤签、补签或标记未知，不能无痕覆盖。
- 以章禾、邵临、闻舟三案分别验证基础链、必要信息链和限制申诉链，不生成批量成功或统一患者模板。
- 章尾形成CH033原型验证的四类失败条件：身份锚点漂移、样本归属冲突、必要信息拒绝、岗位撤签。

## 必须继承事实

- CH031证明不同限制组件可分别缩小/保留，林照夜本人医疗身份需无关岗位人工核验。
- 章禾、邵临、闻舟需要不同岗位组合，不能由顾见微或林照夜单人闭合。
- TAI-LJ-2026-1021仍为七十二小时单领域试运行；徐景山拥有独立复核和暂停条件责任。
- 祁妄来源事实可用、规则意见权降级；本章不得由其设计新医疗流程。
- ARC003正式赢法要求院内见证+分项担保原型。

## 必须遵守限制

- 不得写成会议纪要、流程表格或术语说明书；每个字段必须由岗位争议、测试或现实动作产生。
- 不得让医院原型变成完整医疗身份、跨院通行证或其他城市权限入口。
- 不得让医生替护士/检验签字，也不得让林照夜替临床判断。
- 不得取消岗位撤签权或患者申诉权来提高效率。
- 不得因三个案例成功就宣布可批量处理47条记录。
- 不得让祁妄恢复规则顾问权或用旧07权限完成原型。

## 主角主动动作

- 从三案实际签字和撤回记录中抽取最小字段，不从理想流程倒推。
- 让岗位人员亲自指出“不愿替谁负责”，据此拆分责任。
- 将个人担保改为医疗事件范围确认，并增加自动到期与失败条件。
- 保留患者拒绝、异议、撤回及不确定状态。
- 为换班建立事实继承而非结论继承机制。

## 必要状态增量

- HOSPITAL_WITNESS_CHAIN_PROTOTYPE：REQUIREMENTS_DEFINED → DRAFT_ACTIVE。
- BEDSIDE_CONTINUITY_WITNESS：AD_HOC → NURSE_ROLE_FIELD。
- CLINICAL_NECESSITY_WITNESS：AD_HOC → TREATING_CLINICIAN_ROLE_FIELD。
- SAMPLE_DEVICE_ATTRIBUTION_WITNESS：AD_HOC → LAB_OR_DEVICE_ROLE_FIELD。
- NECESSARY_INFORMATION_AND_RESTRICTION：AD_HOC → CONDITIONAL_SPECIALIST_AND_INDEPENDENT_REVIEW_FIELDS。
- ACTOR001_MEDICAL_GUARANTEE：EVENT_SCOPE_ONLY → SEGMENTED_MEDICAL_EVENT_SCOPE_WITH_EXPIRY。
- PATIENT_RIGHTS_FIELDS：SCATTERED → SELF_REPORT_REFUSAL_STATEMENT_APPEAL_WITHDRAWAL_FIXED_SLOTS。
- CH033_FAILURE_TESTS：NONE → FOUR_FAILURE_MODES_LOCKED。

## prose / P0

prose_authenticity_priority：P0  
third_person_narrative_carrier：用空白腕带、样本袋、换班交接和岗位拒签动作生成原型，避免会议纪要。  
dialogue_density_risk：MEDIUM_HIGH  
serial_dialogue_absolute_prohibition：ENABLED  
meeting_minutes_risk：HIGH  
list_page_risk：HIGH

## 长度

length_contract_ref：CHAPTER_LENGTH_CONTRACT.md  
target_body_chars_min：2800  
target_body_chars_max：3600  
hard_min_body_chars：2200  
short_chapter_exception：NONE

## Hook

hook_type：PROTOTYPE_FAILURE_TEST  
hook_source：FOUR_LOCKED_FAILURE_MODES  
hook_target：CH033_THREE_PATIENT_VALIDATION_AND_PREWRITTEN_STOP_CONDITIONS  
hook_causal_link：院内分项见证原型形成→换班和患者权利均有固定位置→原型仍可能因锚点漂移、样本冲突、必要信息拒绝或岗位撤签失败→CH033用三名患者当前材料进行验证并预写停止条件。
