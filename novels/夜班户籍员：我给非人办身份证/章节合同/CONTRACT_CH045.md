# CONTRACT_CH045

contract_id：CONTRACT_CH045  
status：ACTIVE  
所属卷：VOL02  
所属ARC：ARC004  
chapter：CH045  
chapter_function：PAYOFF  
entry_snapshot_ref：状态快照/STATE_SNAPSHOT_CH044_R1_WEB_20260713.json  
workflow_base_version：2.2-LTS  
effective_ruleset_id：V2_2_LTS_EFFECTIVE_RULESET_20260713_V5

## 章节目标

- 将CH044有效但高成本的并行执行转为二十四小时有限容量试行，替代“先整体冻结、以后再说”的默认处置。
- 试行容量只按记录引用计算，不按人数计算；同一时点最多两条活动记录，其中一条可为当前生活紧急通道，一条为普通/历史清理通道。
- 只使用已经打开并完成最小事实核验的首批四条记录引用：何振东主记录、旧施工证记录、陈梅关联记录、罗秋白当前失名/关系记录；不得打开其余十六条引用。
- 建立入场前责任席：至少有受理人、当前领域责任岗、独立复核与申诉接收位置；缺任一项只登记等待，不得读取正文事实或自动冻结。
- 建立停止条件：当前责任人缺失、跨域写入无屏障、申诉积压超过活动记录数、稳定主体关联冲突未分离时，停止新入场但不撤销已提交结果。
- 通过真实换班和排队验证容量：下一班试图一次导入剩余引用，系统拒绝；首批四条分两轮完成动作归档。
- 徐景山正式同意以有限容量记录级试行替代当前整体冻结方案，但保留二十四小时复核和可随时停止权。

## 必须继承

- CH044三类结果真实并行执行通过；单包失败不再触发全案回滚。
- 何振东就业正式恢复，旧泵井具体限制带现任责任、期限和申诉；罗秋白旧关系标签退役、历史事件限域保留。
- 陈梅关联记录仍为现实主体未知：工伤补偿继续由财政责任页承接，过期代缴自动后果已停止，下一笔款处于可撤回暂存。
- 五类动作只能在证据达到条件时出现，禁止先选分类再倒推事实。
- 47为记录引用数量；首批四条引用不等于四个人。
- 林照夜设施访问暂停二十四小时；祁妄无当前签署权，只能提供来源与保留史。

## 禁止项

- 不得写成制度条款宣读、会议纪要或表格展示；规则必须通过夜班换班、排队、拒绝入场、申诉接收和两轮归档显形。
- 不得一次导入其余十六条引用，不得展示其姓名、内容或推定人数。
- 不得用自动优先级按字段相似度选择处理对象；紧急通道必须由现实生活后果和当前责任证明。
- 不得因停止新入场而冻结已经完成的就业、住房或关系结果。
- 不得把陈梅记录恢复成在岗人员，也不得停止其有现实责任的工伤补偿。
- 不得把试行成功写成全城永久制度；只允许二十四小时、两条并发、首批四条引用。

## Creative Craft合同

reader_promise：制度不是把所有盒子一起打开，而是知道一次能接住多少；超出容量时宁可让记录排队，也不能先让人的生活冻结。  
emotional_start：天亮前换班人员准备把剩余引用一次导入，旧系统又想以“等待核验”为由先冻结所有相关领域。  
emotional_turn：林照夜让未入场记录只登记等待、不读取内容、不产生后果；首批四条引用分两轮完成，申诉窗口没有被淹没。  
relationship_beat：徐景山不再争论方法是否有效，而要求她亲手写下停止条件；祁妄提出可用旧目录做自动排序，被拒绝后只保留来源定位功能。  
genre_delivery：封存记录盒、两席并发灯、换班排队、申诉计数、暂存款回执、维修工单和关系页归档共同承载城市规则治理。  
scene_texture：清晨前发白的窗、换班人员抱来的记录盒、只亮两盏的受理灯、等待区不显示内容的灰色编号、何振东采购单和陈梅暂存款回执。  
anti_repeat_delta：从CH044单案高潮转入制度余波和容量现实；不再制造新的技术故障，而是处理成功方法怎样不因扩张而变形。

## 正文质感计划

prose_authenticity_priority：P0  
scene_anchor：17号窗口换班区、独立申诉席、东河排水中心与住房暂存账户回执。  
environment_or_background_function：天亮前换班和岗位疲劳制造扩张压力；只亮两盏受理灯与封存盒让容量边界可见。  
third_person_narrative_carrier：贴近林照夜判断“等待是否会继续伤人”，以入场拒绝、两轮归档和现实回执组织规则。  
interiority_target：她承认慢不是美德；真正的底线是慢处理不能等于先冻结，快处理也不能取消责任。  
expression_behavior_detail_target：使用封条、等待编号、受理灯、暂存回执、申诉计数和换班签字等专属动作。  
dialogue_scene_function：对白承担容量争执、停止条件与责任选择，不朗读条款。  
dialogue_density_risk：MEDIUM  
transcript_mode_risk：MEDIUM

## 状态增量

- RECORD_LEVEL_GOVERNANCE_PILOT：ACTIVE_24H_MAX_TWO_CONCURRENT_RECORD_REFERENCES。
- PILOT_SCOPE：FIRST_FOUR_OPENED_REFERENCES_ONLY。
- EMERGENCY_LANE：MAX_ONE_CURRENT_LIFE_IMPACT_RECORD。
- WAITING_RECORD_POLICY：REGISTER_REFERENCE_ONLY_NO_CONTENT_READ_NO_AUTOMATIC_HARM。
- PILOT_STOP_CONDITIONS：CURRENT_OWNER_MISSING_OR_WRITE_BARRIER_MISSING_OR_APPEAL_BACKLOG_GT_ACTIVE_RECORDS_OR_SUBJECT_LINK_CONFLICT。
- GLOBAL_FREEZE_DEFAULT：SUSPENDED_FOR_PILOT_SCOPE。
- ACTOR005_POSITION：ACCEPTS_LIMITED_RECORD_LEVEL_PILOT_WITH_24H_REVIEW_AND_STOP_AUTHORITY。
- CH046_TASK：CLOSE_ARC004_WITH_FIRST_BATCH_FOUR_REFERENCE_CLASSIFICATION_AND_RECORD_COUNT_NOT_PERSON_COUNT_FINDING。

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

hook_type：FIRST_BATCH_CLASSIFICATION_CLOSE  
hook_type_zh：首批分类收口  
hook_source：FOUR_OPENED_RECORD_REFERENCES_COMPLETE_TWO_WAVE_PILOT_ARCHIVE  
hook_source_zh：首批四条已打开记录引用完成两轮试行归档  
hook_target：CH046_ARC004_CLOSE_AND_VOL02_TURN  
hook_target_zh：CH046确认记录不等于人数并完成ARC004收口  
hook_causal_link：试行只有在首批四条引用被准确归入五类动作、且没有把记录数写成人数后，才能成为ARC结论。  
hook_causal_link_zh：下一章必须用首批真实归档证明治理结论，而不是停在试行口号。
