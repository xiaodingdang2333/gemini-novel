# CONTRACT_CH026

contract_id：CONTRACT_CH026  
status：ACTIVE  
所属卷：VOL02  
所属ARC：ARC003  
chapter：CH026  
chapter_function：ADVANCE  
workflow_base_version：2.2-LTS  
effective_ruleset_id：V2_2_LTS_EFFECTIVE_RULESET_20260713_V5  
entry_snapshot_ref：状态快照/STATE_SNAPSHOT_CH025_R1_WEB_20260713.json

## 章节目标

- 承接七号床五张无名急诊回执，逐份回到原始班次、岗位记录和事件材料核验，不以笔迹、患者口头承认或当前相貌单独合并。
- 七号床患者自报姓名邵临；允许他声明五张回执均与自己有关，但该声明只作为当前调查入口，不自动成为历史病历归属结论。
- 将五次事件分成高置信同一主体、仅患者自认和无法归属三类，保留不确定性。
- 发现至少一次历史事件曾建议继续观察，并记录一种架空异常现象；患者当时离开且下一次以不同自报姓名进入，形成可能主动切断连续性的证据入口，但不得在本章确认恶意逃避。
- 由顾见微判断哪项历史信息会直接影响当前观察、检查或隔离范围；林照夜不得把全部旧记录作为恢复身份的前提。
- 章尾锁定“只披露影响当前治疗的异常特征”问题，进入CH027隐私与必要信息边界。

## 必须继承事实

- CH025已为章禾建立九十分钟院内治疗事件连续性锚点，未恢复完整身份。
- 七号床持有过去七天五张无名急诊回执，事件编号、床号和自报姓名不完全一致，归属与意图均待查。
- 顾见微负责临床紧迫性与医疗必要性；曹宁和原班次岗位只签自己掌握的事实。
- TAI-LJ-2026-1021仍为七十二小时单领域试运行；徐景山只负责独立复核与暂停条件。
- 林照夜不得单人合并历史病历；祁妄不得使用07旧权限修复记录。

## 必须遵守限制

- 不得因五张签名相似或邵临承认就判定五次事件全部属于同一人。
- 不得将架空异常现象写成真实医学诊断、传染病结论或药理事实；只能记录现场可观察现象与临床未知。
- 不得在本章确认邵临主动逃避隔离或造成他人伤害；只形成待查责任链。
- 不得一次解决十一号床患者。
- 不得让徐景山整体冻结三名患者或干预临床处置。
- 不得扩大章禾锚点或把首案成功自动复制到七号床。
- 不得连续五项表格式轮读回执；每一份材料必须改变归属判断或当前行动。

## 主角主动动作

- 为五份回执建立独立证据袋和原班次核验顺序，禁止先写总归属。
- 要求每个原岗位只确认照片、腕带、交接、拒绝记录等现有材料，不做跨事件推定。
- 将邵临的“都是我”拆成当前自认与历史原始证据两层。
- 保留两份无法闭合的回执，不为完成故事强行归档。
- 只把直接影响当前医疗判断的历史观察项提交顾见微评估。

## 必要状态增量

- SEVEN_BED_PATIENT：UNNAMED → SELF_REPORTED_SHAO_LIN_CURRENT_EVENT_ONLY。
- FIVE_ANONYMOUS_RECEIPTS：PENDING_ATTRIBUTION → THREE_HIGH_CONFIDENCE_ONE_SELF_CLAIM_ONLY_ONE_UNRESOLVED。
- CROSS_SHIFT_MEDICAL_EVENT_SPLIT：SUSPECTED → CONFIRMED_AT_LEAST_THREE_EVENTS_SAME_REALITY_SUBJECT。
- HISTORICAL_OBSERVATION_CONTINUATION：UNKNOWN → ONE_EVENT_RECOMMENDED_AND_DECLINED_OR_LEFT_BEFORE_COMPLETION。
- NECESSARY_INFORMATION_DUTY：UNDEFINED → CURRENT_RELEVANCE_REVIEW_REQUIRED_FOR_GREY_FILAMENT_PHENOMENON。
- MALICIOUS_EVASION：NOT_PROVEN。

## prose / P0

prose_authenticity_priority：P0  
third_person_narrative_carrier：用五只证据袋、原班次岗位回放、患者当前确认和历史观察记录推进；禁止表格念数。  
dialogue_density_risk：MEDIUM  
serial_dialogue_absolute_prohibition：ENABLED  
list_page_risk：HIGH  
medical_fact_overclaim_risk：HIGH

## 长度

length_contract_ref：CHAPTER_LENGTH_CONTRACT.md  
target_body_chars_min：2800  
target_body_chars_max：3600  
hard_min_body_chars：2200  
short_chapter_exception：NONE

## Hook

hook_type：PRIVACY_NECESSARY_DISCLOSURE_CONFLICT  
hook_source：GREY_FILAMENT_OBSERVATION_CURRENT_RELEVANCE  
hook_target：CH027_DOMAIN_LIMITED_NECESSARY_INFORMATION_STATEMENT  
hook_causal_link：五次无名事件部分闭合为同一现实主体→其中一次留下未完成观察与架空灰丝现象→顾见微认为该现象可能改变当前观察范围→邵临愿意承认事件归属，却拒绝向整个系统公开异常特征→进入只披露当前治疗必要信息的边界设计。
