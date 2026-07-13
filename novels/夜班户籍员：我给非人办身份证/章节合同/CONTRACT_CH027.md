# CONTRACT_CH027

contract_id：CONTRACT_CH027  
status：ACTIVE  
所属卷：VOL02  
所属ARC：ARC003  
chapter：CH027  
chapter_function：CASE+ADVANCE  
workflow_base_version：2.2-LTS  
effective_ruleset_id：V2_2_LTS_EFFECTIVE_RULESET_20260713_V5  
entry_snapshot_ref：状态快照/STATE_SNAPSHOT_CH026_R1_WEB_20260713.json

## 章节目标

- 聚焦愿意配合但担心隐私扩散的邵临，建立“只披露当前治疗与接触范围必须知道的信息”机制。
- 邵临无需公开完整异常种属、历史身份或院外记录，只回答灰丝现象与今晚腕带、样本、衣物和床位安排直接相关的问题。
- 顾见微负责判断必要性；感染控制岗位只评估当前接触范围，不得把架空灰丝现象套为真实传染病。
- 建立有访问角色、有效期限、审计记录和自动到期的医疗必要信息声明。
- 当前限制应落在衣物封存、腕带/标签双重核验和多人区转入条件上，不得整体隔离邵临或冻结其他医疗权利。
- 首次兑现林照夜医疗类镜像后果：她的个人自助医疗身份进入人工核验，不得只写抽象代价。
- 章尾转向十一号床：患者否认既往观察，但其随身物品中出现一枚与旧事件对应的观察腕带，形成CH028核实入口。

## 必须继承事实

- CH026确认五张回执中三次高置信关联、一次仅本人自认、一次无法归属。
- 第四次事件曾出现架空灰丝现象，建议十二小时观察，邵临第三小时后离开；是否充分知情及是否恶意逃避未证明。
- 当前七号床无可见灰丝，外套已留在原物袋，邵临拒绝回答离院后是否再次出现。
- 顾见微只按当前临床与接触必要性判断；徐景山只负责独立复核和暂停条件。
- 林照夜不得恢复邵临完整身份或将信息共享给交通、居住、就业系统。

## 必须遵守限制

- 不得要求邵临公开种属、全部异常能力、七年前身份或无关历史。
- 不得把灰丝写成真实病原、传染病、药物禁忌或医学诊断。
- 不得用一次袋内现象证明对所有人有害；限制必须对应已观察到的标签/物品归属风险。
- 不得因邵临曾离开观察就取消急诊处置或所有医疗权利。
- 医疗镜像限制必须有现实影响，但不得用随机重病惩罚林照夜。
- 十一号床冲突只能作为章尾入口，不在本章完成其责任认定。

## 主角主动动作

- 将顾见微的三个问题拆成当前必要字段，删除完整异常资料要求。
- 设定声明只向当前主治、当班护理和指定感染控制岗位可见，六小时到期，任何跨用途访问留痕。
- 对邵临外套与腕带进行最低风险观察，不主动诱发异常。
- 把限制写到物品、标签与区域条件，不写成“异常居民隔离”。
- 接受自己个人医疗身份转入人工核验的镜像后果，不把它转嫁给患者。

## 必要状态增量

- NECESSARY_INFORMATION_DUTY：CURRENT_RELEVANCE_REVIEW_REQUIRED → DOMAIN_LIMITED_STATEMENT_ACTIVE。
- SHAO_LIN_DISCLOSURE：REFUSES_FULL_DISCLOSURE → DISCLOSES_CURRENT_LABEL_AND_TEXTILE_RISK_ONLY。
- GREY_FILAMENT_CURRENT_FINDING：NONE_VISIBLE_AT_BEDSIDE → SEALED_COAT_BAG_INTERNAL_REAPPEARANCE_AND_LABEL_DEGRADATION_OBSERVED。
- SHAO_LIN_CURRENT_RESTRICTION：OUTERWEAR_NOT_MOVED_MULTI_PATIENT_AREA_PENDING → ITEM_SEAL_DOUBLE_LABEL_CHECK_LIMITED_AREA_WITH_REVIEW。
- ACTOR001_MEDICAL_MIRROR_LIMIT：NONE_AT_ENTRY → SELF_SERVICE_MEDICAL_IDENTITY_MANUAL_VERIFICATION_REQUIRED。
- ELEVEN_BED_PRIOR_EVENT_CONFLICT：NONE → OLD_OBSERVATION_WRISTBAND_FOUND_PATIENT_DENIAL_ACTIVE。

## prose / P0

prose_authenticity_priority：P0  
third_person_narrative_carrier：通过访问权限页、密封物袋、标签对照、岗位观察和林照夜个人健康终端后果推进。  
dialogue_density_risk：MEDIUM  
serial_dialogue_absolute_prohibition：ENABLED  
medical_fact_overclaim_risk：HIGH  
privacy_exposition_risk：HIGH

## 长度

length_contract_ref：CHAPTER_LENGTH_CONTRACT.md  
target_body_chars_min：2800  
target_body_chars_max：3600  
hard_min_body_chars：2200  
short_chapter_exception：NONE

## Hook

hook_type：PRIOR_RESTRICTION_DENIAL_EVIDENCE_CONFLICT  
hook_source：ELEVEN_BED_OLD_OBSERVATION_WRISTBAND  
hook_target：CH028_ACTIVE_CONTINUITY_EVASION_PROOF  
hook_causal_link：邵临完成有限必要信息声明并获得非整体限制→医院转向十一号床→患者否认近期观察史→随身物品中发现与旧无名事件对应的观察腕带→必须核原始告知、离开与再次入院链。
