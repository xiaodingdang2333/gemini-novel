# CHLEDGER-CH013

chapter：CH013  
formal_version：CH013-R2  
title：他每晚都到终点，系统却说还在路上  
chapter_function：CASE+ADVANCE  
formal_git_blob_sha：`9e91c1bfa3a03ce6ac395222536ee59da0b387a5`  
contract_ref：`章节合同/CONTRACT_CH013.md`  
strong_qa_ref：`检查点/STRONG_QA_CH013_R2_20260711.json`  
holistic_promotion_ref：`检查点/HOLISTIC_READY_PROMOTION_CH013_R2_20260711.json`  
commit_id：COMMIT_CH013_R2  
status：READY_FOR_COMMIT_TRANSACTION

## timeline_delta

start：2026-10-16 14:26  
end：2026-10-17 约00:48  
locations：北城站值班室→江桥站→07281→北城站西侧员工通道

## confirmed facts

1. 三天前北城站纸质处理单背面记录：00:48蒋秋平经西侧员工通道陪同灰衣老人离站；门禁、同行人数与30秒摘要相互支持。
2. 当时电子人工离站提交失败，因为老人无可绑定身份且07281行程持续显示进行中；空白结果不等于无人处理。
3. 蒋秋平近两个月14次末班值守中至少9次见过老人；这只证明有限见证范围，不证明每天出现。
4. 江桥站近半年存在32张符合灰衣老人描述的旧介质读取失败/现金补票存根，分属5个班组。
5. 老人自报姓名常守义；其姓名仍为本人陈述，不等于完整身份核验。
6. 常守义持有跨多个年份的纸票、人工放行条和旧月票封套；其中11张存根编号与当年纸票领用册可核，另有2张印章模糊未计证据。
7. 可核纸证横跨6个自然年度，最早一张接近7年前并写有柳巷乘降点；未形成每日连续链，不能证明七年每夜乘车。
8. 柳巷为7号线早期维护支线职工乘降点，2019线路改造后停止使用，不属于当前公众车站和票务结算节点。
9. 2026-10-16 23:58，常守义现金补票并由江桥人工通道进入；2026-10-17 00:11乘07281北行；00:33到达北城；当前站务、随车记录和现场观察证明同一现实老人完成这一趟乘车。
10. 当前江桥—北城票据被接在一条七年前未结束的历史行程后；历史目的节点为柳巷，系统因此把当前状态保持为`继续`。
11. 林照夜未使用强制结束，因为责任说明显示可能删除仍有效的历史路线见证；本章未新增交通担保或完整交通权限。
12. 00:41，站务、随车人员、门外保安与林照夜分别承担各自责任，建立常守义已从北城员工通道现实离站的纸质见证。
13. 常守义现实离站后电子行程仍显示继续；人工见证只证明现实动作，不等于身份或系统状态恢复。
14. 常守义案件与祁妄案件异常形态不同，但历史来源栏采用同类责任结构并要求来源见证保留。
15. `历史路线关联来源`已确认不只出现于祁妄一人；OLD_ROUTE_INDEX_REPLAY仍为UNKNOWN。
16. 回查第三晚祁妄老城门02:26视觉投影时，系统提示同一身份在关联时段有市民中心23:51已签纸质进入记录；离场时间仍待核。
17. 林照夜已申请保全市民中心当夜安保交接、门禁责任摘要和公共区监控，以核祁妄在02:26是否仍在楼内。

## state variables

- STRANDED_ELDER：REAL_ENTITY_CONFIRMED / SELF_REPORTED_CHANG_SHOUYI / CURRENT_EXIT_SETTLEMENT_FAILURE。
- TERMINAL_MANUAL_PROCESSING_BLANK：RESPONSIBILITY_CHAIN_RECOVERED。
- ELDER_ROUTE_PATTERN：LONG_TERM_REPEATED_TRAVEL_PARTIALLY_SUPPORTED / DAILY_SEVEN_YEAR_CONTINUITY_NOT_PROVEN。
- HISTORICAL_LIUXIANG_DESTINATION：ATTACHED_TO_CURRENT_SETTLEMENT。
- OLD_ROUTE_SOURCE_FAMILY：SECOND_RESIDENT_CONFIRMED_SAME_RESPONSIBILITY_STRUCTURE。
- OLD_ROUTE_INDEX_REPLAY：UNKNOWN。
- THIRD_NIGHT_QI_REALITY_ANCHOR：MUNICIPAL_CENTER_ENTRY_SIGNED / CONTINUOUS_PRESENCE_PENDING.

## forbidden conclusions

- 不得恢复为常守义七年每晚连续乘车。
- 不得恢复为常守义身份已恢复或行程已结算。
- 不得恢复为历史来源结构已证明旧路线重放。
- 不得恢复为祁妄02:26必然在市民中心；离场与连续位置证据尚未闭合。

## next action

CH014：核市民中心23:51至02:41的独立安保/门禁/监控责任链，与老城门02:26投影做同秒现实位置冲突；同时继续审查吴建成疲劳标签，形成“不是三个真实祁妄、至少一次投影无实体进入”的高置信PIVOT。
