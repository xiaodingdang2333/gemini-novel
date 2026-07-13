# CONTRACT_CH034

contract_id：CONTRACT_CH034  
status：ACTIVE  
所属卷：VOL02  
所属ARC：ARC003  
chapter：CH034  
chapter_function：PAYOFF+CLOSE  
workflow_base_version：2.2-LTS  
effective_ruleset_id：V2_2_LTS_EFFECTIVE_RULESET_20260713_V5  
entry_snapshot_ref：PENDING_STATE_SNAPSHOT_CH033

## 章节目标

- 在真实换班窗口中验证院内见证+分项医疗担保原型，完成ARC003闭环。
- 章禾、邵临、闻舟必须得到三种不同可执行结果：当前治疗归属闭合、隐私边界与物品/标签限制、特定限制与申诉/事件连续性。
- 接班岗位不能依赖顾见微、曹宁或林照夜口头记忆；必须从有责任签字的事实继续、缩小或关闭。
- 证明原型可以在未知完整身份的情况下保证急救、结果归属、必要限制与申诉，同时不生成完整医疗身份或跨院权限。
- 林照夜个人医疗镜像限制继续存在，不得用原型成功自动恢复。
- 祁妄07与紧急冻结条款责任公开到ARC允许边界，专业信任重大裂缝保留；共同案件合作不归零。
- ARC闭合后自然进入ARC004：徐景山提交47条历史关联记录的分项治理请求，但必须坚持47为记录数、不证明47人，逐案进入而非批量导入。

## 必须继承事实

- CH033已完成四类失败测试并形成真实换班窗口。
- 章禾当前事件可关闭但身份仍未核验；邵临当前限制已缩小；闻舟设备接触限制结束但事件连续性和申诉仍需正式闭合。
- 院内见证链字段、撤签、患者权利和限制停止条件已经预写。
- 林照夜医疗身份人工核验仍在，唯一医疗联系人资格暂停。
- 祁妄来源事实可用、规则意见权降级，已公开其医疗冻结接口设计责任。

## 必须遵守限制

- 不得用一个总勾选替代三案各自结果。
- 不得宣布完整身份恢复、全市推广或47条记录批量可处理。
- 不得让原班人员远程补签替接班岗位完成换班。
- 不得因原型成功自动撤销林照夜个人镜像限制。
- 不得用感情和解覆盖祁妄信息删减责任；专业信任裂缝继续影响后续合作。
- 47条记录只作为ARC004入口，不能在章尾展开队列表格或证明人数。
- 章尾不使用随机红字事故，使用徐景山正式治理请求和分项字段缺口。

## 主角主动动作

- 退出原班口头说明，要求接班岗位只读原始事实并独立决定接手范围。
- 对三案分别确认关闭、缩小、保留/申诉结果。
- 将原型限定为第三医院当前治疗事件，设置版本、审计和暂停条件。
- 记录祁妄来源事实的使用与意见权限制，避免原型依赖其个人存在。
- 接收ARC004请求时删除批量恢复/批量冻结选项，只保留记录级风险、当前事实、权限字段和申诉状态。

## 必要状态增量

- IN_HOSPITAL_WITNESS_SEGMENTED_GUARANTEE：PROTOTYPE_READY → PROTOTYPE_ACTIVE_THIRD_HOSPITAL_ONLY。
- ZHANG_HE_EVENT：HANDOFF_COMPLETED → FORMALLY_CLOSED_WITH_EVENT_SUMMARY_IDENTITY_UNVERIFIED。
- SHAO_LIN_EVENT：LIMITED → CURRENT_EVENT_CLOSED_PRIVACY_STATEMENT_EXPIRED_ITEM_HANDOFF_RECORDED。
- WEN_ZHOU_EVENT：CONTINUITY_AND_APPEAL_ACTIVE → CURRENT_EVENT_CLOSED_RESTRICTION_AUDITED_APPEAL_PRESERVED。
- ACTOR001_MEDICAL_MIRROR_LIMIT：ACTIVE_CONTINUES。
- ACTOR002_07_FREEZE_CLAUSE_LINK：CURRENT_JUDGMENT_RELEVANT_RESPONSIBILITY_DISCLOSED。
- ACTOR001_ACTOR002_PROFESSIONAL_TRUST：MAJOR_FRACTURE_WITH_CONTINUED_CASE_COOPERATION。
- ARC003：CLOSED。
- ARC004_ENTRY：47_RECORD_REFERENCES_REQUIRE_RECORD_LEVEL_CLASSIFICATION_NOT_BATCH_ACTION。

## prose / P0

prose_authenticity_priority：P0  
third_person_narrative_carrier：用真实换班、岗位接手、事件关闭回执和徐景山治理请求推进，避免总结报告。  
dialogue_density_risk：LOW_MEDIUM  
serial_dialogue_absolute_prohibition：ENABLED  
list_page_risk：HIGH  
arc_close_summary_risk：HIGH

## 长度

length_contract_ref：CHAPTER_LENGTH_CONTRACT.md  
target_body_chars_min：3200  
target_body_chars_max：4200  
hard_min_body_chars：2200  
short_chapter_exception：NONE

## Hook

hook_type：CITY_BLACKLIST_RECORD_LEVEL_ENTRY  
hook_source：THIRD_HOSPITAL_PROTOTYPE_ACTIVE_X_47_RECORD_REFERENCES  
hook_target：ARC004_CH035_FIRST_RECORD_CLASSIFICATION  
hook_causal_link：医疗领域证明分项恢复/限制可以共存→徐景山要求处理历史关联记录→林照夜拒绝批量恢复或批量冻结→47条记录被拆为记录级当前事实、风险、权限与申诉状态→进入ARC004。
