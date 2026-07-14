# CHLEDGER-CH012

chapter：CH012  
formal_version：CH012-R2  
title：系统说他进了站，可没有人替这句话签字  
chapter_function：ADVANCE  
formal_git_blob_sha：`0267b5f4c75b8be92f0db2e3324719501ccf6fc6`  
contract_ref：`章节合同/CONTRACT_CH012.md`  
contract_correction_ref：`章节合同/CONTRACT_CH012_ACTOR_ID_CORRECTION_20260711.json`  
qa_result：PASS  
strong_qa_ref：`检查点/STRONG_QA_CH012_R2_20260711.json`  
holistic_promotion_ref：`检查点/HOLISTIC_READY_PROMOTION_CH012_R2_20260711.json`  
commit_id：COMMIT_CH012_R2  
status：READY_FOR_COMMIT_TRANSACTION

## timeline_delta

start：2026-10-16 11:47  
end：2026-10-16 约13:50  
location：临江东站运营控制室

## confirmed facts

1. 林照夜的个人实名交通服务仍处于暂停复核；她乘出租车到临江东，未使用实名公共交通服务。
2. 祁妄通过运营协查访客通道登记进入办公区；其一次性15分钟交通权限早已消费，本章没有新增交通权限，也没有发生新的折行。
3. 第一晚临江东17台在线闸机均无祁妄姓名、临时身份载体或旧权限回执关联记录。
4. 两台离线闸机分别于第一晚后的04:27与04:31完成责任组签字回补；回补后同样无祁妄相关进站记录。因此`仅因离线设备尚未回补`解释已关闭。
5. 23:56存在一条周荃签字的人工通道记录：一名成年、高、偏瘦、深色外套男性持无法读取的灰黑色旧式介质，现金补票后被人工放行。
6. 周荃拒绝把该男子直接识别为祁妄；当前记录只能标记为匿名实体进入候选，不能绑定祁妄身份。
7. 23:57:12人工通道已通过对讲向站台C岗交接“一名介质异常男性已人工放行，末班北行”；责任交接存在，但仍无姓名。
8. 第一晚三个独立责任节点按时间连续关联祁妄视觉身份：00:02:18临江东C17、00:09:41车厢T07281-06、00:31:06北城N04。
9. 三个节点不属于同一责任组，任何原始摘要均未证明人工通道匿名男性就是祁妄，也未证明三次视觉关联属于同一现实乘客。
10. 统一交通服务把第一晚结算为祁妄完整北行路线，但来源至少由两个不同上游片段组成：临江东—07281行程片段，以及07281—北城公共路线归并片段。
11. 后一片段包含不可展开的`历史路线关联来源`标签。该标签目前只证明存在历史来源参与结算，不证明旧路线重放、2019因果或幕后责任人。
12. 吴建成登记为ACTOR006，身份为46岁地铁7号线末班巡乘员；原合同ACTOR005编号冲突已在状态应用前更正。
13. 吴建成为三次目击分别标记并签字：六号车门右侧00:08—00:10、二号车厢后连接处00:15—00:17、N04入口前约五米00:31前后。
14. 吴建成以左耳后浅痕作为其判断“同一男子”的具体依据；该陈述仍可被复核，不自动等于祁妄官方身份确认。
15. 系统将三次陈述标记为连续目击矛盾，并建议疲劳/操作异常复核。
16. 吴建成前一日休息、上岗酒测正常、连续工时7小时40分钟、两次规定休息签到存在。这些证据不支持立即删除三次陈述，但不能证明他绝不疲劳或绝不记错。
17. 吴建成补充：第一次与第二次目击高个男子时，同一名老人均在附近；北城终点该老人未完成下车。
18. 07281终点清车记录显示一名滞留乘客无法完成下车身份结算并转站内人工处理；处理结果、姓名和身份证明均为空，记录已空置三天。
19. 老人自称姓常，并称自己已经坐这趟末班车七年。

## current interpretations

- `FIRST_NIGHT_ENTITY_ENTRY`：ONE_ANONYMOUS_MANUAL_CHANNEL_ENTRY_CANDIDATE / NOT_LINKED_TO_QI。
- `OFFLINE_GATE_DELAY_EXPLANATION`：CLOSED_FOR_NIGHT1。
- `FIRST_NIGHT_ROUTE_NODE_OBSERVATION`：THREE_NODES_PRESERVED / REAL-PASSENGER-IDENTITY-NOT-PROVEN。
- `FIRST_NIGHT_SETTLEMENT`：AT_LEAST_TWO_UPSTREAM_SOURCE_FRAGMENTS_COMBINED。
- `ROUTE_DATA_LAYER_MODEL`：EVIDENCE_SPLIT_CONFIRMED_FOR_NIGHT1 / WORKING_MODEL_ONLY。
- `OLD_ROUTE_INDEX_REPLAY`：UNKNOWN。

## disproved or forbidden conclusions

- 未证明人工通道匿名男性就是祁妄。
- 未证明祁妄本人在第一晚真实乘坐07281。
- 未证明三个视觉节点是三个真实祁妄。
- 未证明`历史路线关联来源`等于2019旧路线索引重放。
- 未证明吴建成绝对没有疲劳或记忆错误。
- 未揭晓祁妄完整旧编号职级或冻结条款责任。

## relationship delta

林照夜因同住事实知道祁妄左耳后确有浅痕，但拒绝把私人熟悉直接写成官方身份确认。双方合作仍为`CONDITIONAL_INVESTIGATION_COOPERATION`，情感信任阶段仍为0/5，无恋爱升级。

## next action

CH013：从07281终点清车记录和吴建成的两次具体目击进入姓常老人案件，核实其为何无法完成下车身份结算、人工处理为何空置三天，以及“坐了七年”指向现实连续乘车还是历史路线记录；不得简单重复CH012三层标题结构。
