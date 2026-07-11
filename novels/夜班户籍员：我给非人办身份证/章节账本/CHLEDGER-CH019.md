# CHLEDGER-CH019

chapter：CH019  
formal_version：CH019-R1  
title：他坐在窗口前，地铁里还是出现了他  
chapter_function：ADVANCE+EVIDENCE_PIVOT  
formal_git_blob_sha：`5ac9f613e6b995364c3f6836c0478a1a3505c075`  
contract_ref：`章节合同/CONTRACT_CH019.md`  
strong_qa_ref：`检查点/STRONG_QA_CH019_R1_20260711.json`  
holistic_promotion_ref：`检查点/HOLISTIC_READY_PROMOTION_CH019_R1_20260711.json`  
commit_id：COMMIT_CH019_R1  
status：READY_FOR_COMMIT_TRANSACTION

## timeline_delta

start：2026-10-19 23:50  
observation_end：2026-10-20 00:35  
cross_read：00:43  
locations：市民中心17号窗口 / 正常07281 / RW-04外部监听

## confirmed facts

1. 三方结果单A-1901/B-1901/C-1901在窗口前封存，窗口结束前互不可见。
2. 祁妄观察自愿、可退出；期间无交通权限、无折行、无旧来源主动提交。
3. 23:50—00:35，候办区双摄像、普通巡查、访客牌和出入口责任记录支持祁妄现实位置流有效。
4. 祁妄00:15曾考虑去洗手间，周岑明确离开只使本轮无效，不作不利推断；祁妄自愿继续。
5. 07281按正常线路运行，未因观察改站、减速或增加乘客操作。
6. 吴建成本轮只记录本职巡乘、折叠伞和车厢位置，没有提交祁妄目击；疲劳/操作异常复核仍开放。
7. 00:09:38，M11方向通过旧见证桥请求M04—M11最后有效见证；RW-04不开柜、监听零写入。
8. 00:09:40，07281六号车厢生成正常在途摘要，原始摘要没有祁妄姓名。
9. 00:27，M11再次请求M04来源摘要，露出路由令牌后缀`0917-3A`。
10. 00:31:06，07281正常到达北城，司机、轨道电路和运行图对现实路线一致。
11. 00:33，当前结算生成与祁妄临时身份关联的C17—07281六号车厢—N04北行片段，并挂入M04—M11历史见证摘要。
12. 当前原始入口和在途记录没有具名祁妄实体进入；系统关联发生于归并层。
13. 三方各自在00:35后填写结果：A现实位置有效；B正常列车有效且产生身份路线关联、无具名实体进入；C历史桥两次调用、维护零写入。
14. 三份结果全部提交后才在00:43开放交叉阅读；林照夜先判有效性，再读取路线结论。
15. 第一轮同步观察有效：在无当前实体进入、无交通权限、无旧来源主动提交时，历史见证桥调用参与生成与祁妄身份关联的当前路线片段。
16. 该结果证明祁妄不必亲自进入每一条路线，系统也能产生关联；不证明所有旧记录同一机制、调用者、意图或完整自动重放程序。
17. 第一晚07281、第三晚M04、CH017受控路线和本轮请求出现同一历史路由令牌族；前缀指向七号线历史路线集合，日期栏固定2019-09-17，后缀不同。
18. 路由令牌族不是调用者身份，只构成CH020跨三路线同步取证依据。

## state variables

- SYNCHRONIZED_OBSERVATION_ROUND1：VALID_COMPLETE。
- QI_REALITY_POSITION：23_50_TO_00_35_MUNICIPAL_CENTER_SUPPORTED。
- 07281_CURRENT_OPERATION：NORMAL_REAL_ROUTE_CONFIRMED。
- HISTORICAL_BRIDGE_CALL：PASSIVE_EXTERNAL_CALL_DURING_WINDOW_CONFIRMED。
- CURRENT_QI_ROUTE_ASSOCIATION_WITHOUT_ENTITY_ENTRY：CONFIRMED_FOR_ROUND1。
- OLD_ROUTE_BRIDGE_REPEATABILITY：HIGH_CONFIDENCE / CALLER_PROGRAM_INTENT_UNKNOWN。
- WU_JIANCHENG：NO_NEW_QI_SIGHTING / FATIGUE_REVIEW_OPEN。
- HISTORICAL_ROUTE_TOKEN_FAMILY：CROSS_NIGHT_CROSS_ROUTE_MATCH / NOT_CALLER_IDENTITY。
- OLD_ROUTE_INDEX_REPLAY：NOT_FULLY_CONFIRMED。

## forbidden conclusions

- 不得恢复为祁妄全案清白或第一晚匿名男性已排除。
- 不得恢复为吴建成历史三次目击全部正确。
- 不得恢复为一次正轮次已证明完整自动重放程序。
- 不得把`0917-3A`或令牌族恢复为调用者身份。
- 不得恢复为所有历史桥调用均选择07281或同一对象。

## next action

CH020：建立覆盖三条现行末班路线的同步窗口，验证同一历史令牌族如何分配不同旧路线片段；完成CH011—CH020本地十章审计并继续ABSOLUTE_ONLY_BOOTSTRAP或有证据地决定参考带。
