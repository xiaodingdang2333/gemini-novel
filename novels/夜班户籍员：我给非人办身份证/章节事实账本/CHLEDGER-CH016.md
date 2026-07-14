# CHLEDGER-CH016

chapter：CH016  
formal_version：CH016-R1  
title：这个没有镜头的旧节点，拍到了今天的人  
chapter_function：ADVANCE  
formal_git_blob_sha：`8b8ce8f7182cf7a4659d35fc136427c8594b3534`  
contract_ref：`章节合同/CONTRACT_CH016.md`  
strong_qa_ref：`检查点/STRONG_QA_CH016_R1_20260711.json`  
holistic_promotion_ref：`检查点/HOLISTIC_READY_PROMOTION_CH016_R1_20260711.json`  
commit_id：COMMIT_CH016_R1  
status：READY_FOR_COMMIT_TRANSACTION

## timeline_delta

start：2026-10-18 00:18  
current_end：2026-10-18 约00:43  
location：老城门站西端地下二层封存维护间RW-04

## confirmed facts

1. 老城门西端封闭支线与地下二层维护间由现行维护安全组合法隔离；主线因南行末班晚点尚未完全收车。
2. 梁峥、谢朋两名现行维护人员承担安全、封条、开柜、只读接入和双人复核；祁妄仅为旧来源见证人，无线路通行权限且未折行。
3. RW-04封条编号、五日前检查签名和柜门状态一致，无新开柜迹象。
4. M04无摄像头、无人脸采集模块、无完整照片存储能力；其物理能力为维护路线触点、落点时间和来源签名见证。
5. 第三晚交通页面的祁妄视觉关联不是M04在02:26现场新拍的当前人像。
6. 只读适配器写入线物理断开，接入前后RW-04存储校验值一致，写入计数为零。
7. M04最后有效见证位于2019年，路线审查来源为`AUD-LJ-07/M04-R`，并引用退役节点`L7-LXG-M11`。
8. `L7-LXG-M11`为柳巷维护乘降点北侧旧坡道见证节点；M04与M11之间曾存在连续非公众检修路径。
9. M04-M11节点连接与常守义柳巷历史目的地形成证据交叉，但不证明同一人、同一事故或完整机制。
10. 最后有效见证为双端见证；本次只读取M11与该次见证对应摘要，不展开其他历史。
11. M04原始第三晚调用仅为读取最后有效见证；原始返回含路线落点与来源签名，不含姓名、人像或身份相似度。
12. 当前界面如何将原始见证解释为祁妄视觉身份仍属于结算层待查问题。
13. 第三晚请求通过无现行账号/工单的`历史见证桥`进入；调用者、程序与意图未知。
14. 00:41，M11经独立旧线再次向M04请求路线完整性；只读适配器无出站请求，断开后外部请求继续，现场检查未触发调用。
15. 同时，当夜南行末班07194在南浦—江桥现行主线触发路线位置冲突；司机与前后轨道电路一致确认真实主线位置。
16. 统一交通服务新增柳巷维护支线位置，将07194结算为沿M11进入停用路线；列车实体未进入柳巷。
17. 现行调度按真实位置命令安全停车、封锁前后区间、安抚乘客并派江桥维护组；普通处置持续。
18. 第四节车厢紧急停车后辅助电源未恢复，应急照明正常、通风转备用模式。
19. 维护接近系统因现行主线与旧M04-M11路线同时占用，无法自动签发最近路径；调度人工冻结柳巷入口，江桥队伍预计17分钟到达列车尾端。
20. 实时外部调用与07194旧路线附件时间差不足1秒，来源均指向M11历史见证桥；仍不证明幕后调用者或完整重放机制。
21. M04-M11真实检修路径比江桥绕行近，但两个节点均无现行授权。
22. 祁妄明确：无节点限定通行会产生新的多点结算并继续落到林照夜交通责任；他未越权行动。
23. 林照夜确认普通处置继续后，才进入第二次交通担保决策准备；本章未提交新权限或担保。

## state variables

- M04_PHYSICAL_CAPABILITY：NO_CURRENT_PUBLIC_CAMERA_OR_FACE_RECOGNITION / ROUTE_LANDING_WITNESS_ONLY。
- THIRD_NIGHT_VISUAL_ASSOCIATION_CURRENT_CAPTURE：DISPROVED。
- M04_LAST_VALID_WITNESS：M04_M11_LINK_CONFIRMED / QI_ROUTE_REVIEW_SOURCE_PRESENT。
- HISTORICAL_WITNESS_BRIDGE：EXTERNAL_READ_REQUEST_ACCEPTED / CALLER_PROGRAM_INTENT_UNKNOWN。
- OLD_ROUTE_INDEX_REPLAY：UNKNOWN_EVIDENCE_STRENGTH_INCREASED。
- CURRENT_LAST_TRAIN_07194：SAFE_STOPPED_ON_REAL_MAINLINE / LEGACY_LIUXIANG_ROUTE_ATTACHMENT_ACTIVE。
- ORDINARY_RESPONSE：ACTIVE_JIANGQIAO_TEAM_CONTINUING。
- SECOND_TRAFFIC_GUARANTEE：NOT_YET_SUBMITTED / FULLY_INFORMED_DECISION_PENDING。

## forbidden conclusions

- 不得恢复为M04或M11拍摄了当前祁妄人像。
- 不得恢复为所有交通画面均为假。
- 不得恢复为现场检查触发07194风险。
- 不得恢复为历史见证桥已确认恶意远程程序或幕后主体。
- 不得恢复为07194实体进入柳巷支线。
- 不得恢复为常守义已确认属于M04-M11同一事故链。
- 不得恢复为CH017担保已经提交。

## next action

CH017：在普通调度与江桥维护组持续行动的前提下，林照夜完整读取限定M04/M11维护节点通行的用途、路线、时限与第二次镜像代价，主动决定是否签署；祁妄只能沿真实连续维护路径接近07194，帮助现行维护人员恢复辅助电源/接近许可，不替代司机和调度。
