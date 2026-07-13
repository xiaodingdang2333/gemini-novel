# CONTRACT_CH033

contract_id：CONTRACT_CH033  
status：ACTIVE  
所属卷：VOL02  
所属ARC：ARC003  
chapter：CH033  
chapter_function：CLIMAX_PREP  
workflow_base_version：2.2-LTS  
effective_ruleset_id：V2_2_LTS_EFFECTIVE_RULESET_20260713_V5  
entry_snapshot_ref：PENDING_STATE_SNAPSHOT_CH032

## 章节目标

- 用章禾、邵临、闻舟现有材料对院内见证链进行失败优先验证，不新增随机患者或人为制造临床风险。
- 分别验证床旁锚点漂移、样本归属冲突、必要信息拒绝、岗位撤签四类失败；至少两项必须真实触发停止，不能全部模拟成功。
- 证明原型失败时只停止受影响的记录追加或限制组件，不自动取消基本急救、其他患者事件或全部医疗权限。
- 换班事实只能继承有责任签字的原始材料，不能继承“患者已核实/风险已解除”等综合结论。
- 徐景山保留暂停权，但必须对应预写失败条件；不得以效率为由删除岗位或患者权利字段。
- 祁妄只能提交旧规则索引风险，不得参与原型适用判断或单人闭环。
- 章尾开启三案真实换班窗口，进入CH034 PAYOFF。

## 必须继承事实

- CH032院内治疗事件见证链草案已建立：床旁连续、临床必要、样本/设备归属、必要信息、限制/申诉、事件范围分别签字。
- 患者拥有自报、拒绝、必要信息声明、异议和撤回固定位置。
- 四类失败条件已锁定。
- 章禾当前事件已交接；邵临限制缩小；闻舟共享金属限制提前结束但事件连续性与申诉仍在。
- 林照夜个人医疗自助权限仍处于人工核验；祁妄规则意见权降级。

## 必须遵守限制

- 不得为测试故意采血、诱发灰丝、诱发结霜或让患者承担新增风险。
- 不得把历史材料复制错误写成真实病历污染；测试必须在隔离副本中进行。
- 不得让四类失败全部靠系统报错自动识别；岗位人员必须拥有停止决定权。
- 不得以换班效率为由取消撤签、申诉或未知状态。
- 不得生成批量患者表格页或按三人机械轮流总结。
- 不得提前宣布原型成熟或可推广全市。

## 主角主动动作

- 将测试分为隔离副本与真实交接，明确不改变患者当前记录。
- 故意撤去一项责任签字，验证系统是否会把缺口转给受理人。
- 用冲突样本副本验证待归属区而非错误挂载。
- 让患者拒绝字段只阻断对应限制判断，不阻断基本医疗。
- 将每次失败的停止范围、恢复条件和责任人写入CH034 live window。

## 必要状态增量

- PROTOTYPE_FAILURE_TESTS：DEFINED → EXECUTED。
- BEDSIDE_ANCHOR_DRIFT：TESTED_STOP_APPEND_PASS。
- SAMPLE_ATTRIBUTION_CONFLICT：TESTED_QUARANTINE_RESULT_PASS。
- NECESSARY_INFORMATION_REFUSAL：TESTED_DOMAIN_LIMITED_BLOCK_PASS。
- WITNESS_WITHDRAWAL：TESTED_NO_SILENT_TRANSFER_PASS。
- PROTOTYPE_STATUS：DRAFT_ACTIVE → LIVE_HANDOFF_WINDOW_READY。
- LIVE_VALIDATION_SCOPE：NONE → ZHANG_HE_SHAO_LIN_WEN_ZHOU_CURRENT_EVENT_HANDOFF。

## prose / P0

prose_authenticity_priority：P0  
third_person_narrative_carrier：通过隔离副本、撤签动作、待归属区和真实换班准备推进；规则必须由失败结果显现。  
dialogue_density_risk：LOW_MEDIUM  
serial_dialogue_absolute_prohibition：ENABLED  
list_page_risk：HIGH  
test_scene_abstraction_risk：HIGH

## 长度

length_contract_ref：CHAPTER_LENGTH_CONTRACT.md  
target_body_chars_min：3200  
target_body_chars_max：4200  
hard_min_body_chars：2200  
short_chapter_exception：NONE

## Hook

hook_type：LIVE_SHIFT_HANDOFF_WINDOW  
hook_source：FOUR_FAILURE_TESTS_PASS_WITH_LIMITED_STOP_SCOPE  
hook_target：CH034_LIVE_THREE_CASE_PAYOFF_AND_ARC_CLOSE  
hook_causal_link：原型在四类失败下均能停止受影响组件而不吞掉全部医疗权利→三案当前材料进入真实换班窗口→接班岗位必须在不依赖原班人员口头记忆的条件下继续或关闭各自事件。
