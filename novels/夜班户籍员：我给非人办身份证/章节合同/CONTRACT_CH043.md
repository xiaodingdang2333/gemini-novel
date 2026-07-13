# CONTRACT_CH043

contract_id：CONTRACT_CH043  
status：ACTIVE  
所属卷：VOL02  
所属ARC：ARC004  
chapter：CH043  
chapter_function：CLIMAX_PREP  
entry_snapshot_ref：状态快照/STATE_SNAPSHOT_CH042_R1_WEB_20260713.json  
workflow_base_version：2.2-LTS  
effective_ruleset_id：V2_2_LTS_EFFECTIVE_RULESET_20260713_V5

## 章节目标

- 在监控领域下一次夜间同步前，建立就业、住房、监控三域同步复核机制，防止任一领域异步回写覆盖当前主体状态。
- 设计并实际演练同一时点快照、跨域写入屏障、领域事实分栏、动作分离、期限/申诉绑定和失败回滚，不写成会议投票。
- 使用已有已知个案进行演练，不新增批量名单：何振东就业恢复、罗秋白住房关系退出、罗秋白监控旧共同活动标签。
- 明确三个领域只能签自己掌握的事实：就业不能确认住房关系；住房不能删除监控事件；监控不能把历史共同活动推成当前共同居住。
- 将监控旧标签拆为“历史事件证据是否保留”与“当前关系标签是否退役”两个动作，为CH044并行产生应恢复、应限制、应退役/合并候选三类结果做准备。
- 证明同步机制不是让所有领域得出同一结论，而是让相互矛盾的当前事实在同一时间窗内不互相覆盖。

## 必须继承

- 罗秋白姓名已多源核验恢复，前配偶/共同居住关系保持解除；监控旧共同活动标签的异步回写已冻结。
- 林清和退出边界V1只对罗秋白单案生效，不得批量处理其余十六条引用。
- 何振东现岗位、工资、住房报修和普通岗位名誉已恢复；旧泵井第二道门、地下联络廊和双向闸控的具体限制继续。
- 林照夜设施访问暂停二十四小时，交通和医疗镜像持续；技术执行必须由独立岗位完成。
- 祁妄只提供07旧写入顺序和来源事实，不得决定当前三域优先级。

## 禁止项

- 不得把三域同步复核写成轮流发言、字段清单或会议纪要。
- 不得用多数票决定身份、关系或风险，不得要求三域得出同一答案。
- 不得让就业事实自动恢复住房/监控状态，不得让监控历史事件自动恢复当前关系。
- 不得删除真实历史事件以追求页面干净；也不得把历史事件永久挂成当前主体关系。
- 不得打开其余十六条引用或构造批量演练名单。
- 不得让林照夜绕开设施暂停直接操作写入屏障。
- 不得在CH043提前完成CH044三类结果的正式落地；本章只完成机制、演练和可执行准备。

## Creative Craft合同

reader_promise：真正危险的不是三个系统意见不同，而是谁先写入就能把别人变成错误；林照夜要让它们同时停笔、各自举证，再把冲突拆成不同动作。  
emotional_start：监控领域将在凌晨两点自动同步，罗秋白刚恢复的姓名和关系状态可能再次被旧标签覆盖。  
emotional_turn：三域演练证明“同步”不是求一致——就业可以恢复、监控事件可以保留、住房关系可以退出，三个结果能够同时成立。  
relationship_beat：祁妄承认旧07入口默认“第一写入者赢”，林照夜要求他只提交旧顺序证据；他不再用解释替她做取舍。  
genre_delivery：夜间同步倒计时、写入屏障、同一时点快照、门禁事件图像、排班与租赁事实、失败回滚共同承载城市规则异闻。  
scene_texture：凌晨两点前不断缩短的倒计时、三块不同延迟的屏幕、玻璃外的只读席、旧门禁截图、写入屏障亮起的灰色锁标。  
anti_repeat_delta：从CH042单案规则部署转为跨域并发治理；不再解决姓名本身，而是解决多个真相如何不互相覆盖。

## 正文质感计划

prose_authenticity_priority：P0  
scene_anchor：17号窗口独立责任席、城市数据治理中心远程观察屏、东河公交一场与住房责任岗现场镜像。  
environment_or_background_function：凌晨两点同步倒计时构成真实行动压力；屏幕延迟、远程只读限制和历史门禁图像迫使各岗位用可复核事实行动。  
third_person_narrative_carrier：以林照夜识别“事实冲突”和“写入冲突”的差别组织场景，机制通过实际演练、失败和回滚显形。  
interiority_target：她意识到制度公平不等于消灭冲突，而是阻止权力最大的字段抢先变成唯一真相。  
expression_behavior_detail_target：使用倒计时、锁标、同步快照、纸面责任签、远程日志和事件图像等专属动作，不使用模板微表情。  
dialogue_scene_function：对白只承担写入争议、责任拒绝和人物边界，不逐项朗读规则字段。  
dialogue_density_risk：MEDIUM  
transcript_mode_risk：MEDIUM

## 状态增量

- THREE_DOMAIN_SYNC_REVIEW_V1：DESIGNED_AND_SHADOW_DRILL_PASSED。
- COMMON_TIMESTAMP_SNAPSHOT：REQUIRED_BEFORE_DOMAIN_DECISION。
- CROSS_DOMAIN_WRITE_BARRIER：ACTIVE_UNTIL_ALL_DOMAIN_ACTIONS_SIGNED_OR_ROLLED_BACK。
- DOMAIN_FACT_SEPARATION：EMPLOYMENT_HOUSING_MONITORING_CANNOT_SIGN_FOR_EACH_OTHER。
- MONITORING_OLD_TAG：SPLIT_TO_EVENT_EVIDENCE_AND_CURRENT_RELATION_TAG_ACTIONS。
- FIRST_WRITER_WINS：DISABLED_FOR_PILOT_SCOPE。
- CH044_READY_SET：RESTORE_EMPLOYMENT_LIMIT_SPECIFIC_RISK_RETIRE_CURRENT_RELATION_TAG。

## 长度与P0

length_contract_ref：工程元数据/CHAPTER_LENGTH_CONTRACT.json  
target_body_chars_min：3200  
target_body_chars_max：4300  
hard_min_body_chars：2200  
short_chapter_exception：NONE  
serial_dialogue_absolute_prohibition：ENABLED  
operational_tension_required：YES  
procedure_over_exposition_risk：HIGH

## Hook

hook_type：THREE_RESULT_SIMULTANEOUS_EXECUTION  
hook_type_zh：三类结果同步执行  
hook_source：SYNC_DRILL_PRODUCES_THREE_NON_EXCLUSIVE_ACTION_PACKETS  
hook_source_zh：同步演练生成互不排斥的恢复、限制、退役动作包  
hook_target：CH044_RESTORE_LIMIT_RETIRE_PARALLEL_CLIMAX  
hook_target_zh：CH044应恢复、应限制、应退役并行高潮  
hook_causal_link：写入屏障与领域事实分离通过演练后，三类动作首次能够在不互相覆盖的条件下同时落地。  
hook_causal_link_zh：机制准备完成，下一章必须证明三个不同结果能同时执行。
