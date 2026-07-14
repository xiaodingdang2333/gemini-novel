# CHLEDGER-CH005

chapter：CH005
formal_version：CH005-R1
title：医院说：三个编号，只有一个孩子
chapter_function：ADVANCE
checkpoint_id：CP_CH005_R1_20260711
formal_git_blob_sha：d1a96809cee4e7acab0e10d727941bf97005975f
qa_result：PASS
strong_qa_ref：检查点/STRONG_QA_CH004_CH010_R1_20260711.json
holistic_promotion_ref：检查点/HOLISTIC_READY_PROMOTION_CH004_CH010_R1_20260711.json
commit_id：COMMIT_CH005_R1
status：READY_FOR_COMMIT_TRANSACTION

## timeline_delta

start：2026-10-13 01:56
current_end：2026-10-13 约02:09
history_events：
- 林照夜通过望江里9栋关联地址受理链接手CASE-MED-001；第三医院普通急诊流程持续运行。
- 她把医疗识别申请限定为第三医院、12小时、急诊诊断识别、血液检验与腹部CT，并关闭历史记录自动合并。
- 在核对腕带、采血、CT申请和现实陪同链后，林照夜主动确认医疗类别担保。

## facts

### confirmed

- FACT-CH005-001：宋小满，女，9岁；01:18由望江里9栋3单元101住户拨打120，01:31急诊预检分诊，01:34腕带，01:42采血，01:47进入影像排队。
- FACT-CH005-002：腕带号E2610130147、检验样本E2610130147-01、CT临时号CT-TEMP-8841存在，但第三医院设备无法确认三条记录属于同一患者。
- FACT-CH005-003：医院从未因异常身份停止普通急诊救治；顾见微需要可连续归属于同一患者的检验与影像资料完成安全诊断。
- FACT-CH005-004：普通人口系统可识别宋小满及其外婆周秀英的祖孙关系；异常问题仅发生在跨设备医疗识别层。
- FACT-CH005-005：医疗识别担保风险为核心身份冲突导致不同患者记录错误合并时，担保人进入医疗公共服务责任复核；不替代医学诊断、治疗结果或医务行为责任。
- FACT-CH005-006：林照夜只开放第三医院/12小时/血液检验+腹部CT的急诊诊断识别，历史自动合并关闭，急诊观察未开放。
- FACT-CH005-007：林照夜核对当前三条记录的现实患者连续性证据后主动刷脸并提交CASE-MED-001临时医疗识别担保。

### disproved

- 医疗权限缺失会让医生肉眼看不见患者或自动停止急救。
- 医疗识别权限等同于自动诊断或治疗。
- 林照夜因急诊压力开放全医疗权限。

## state_delta

- ACTOR001：新增MEDICAL_GUARANTEE_CASE_MED_001_ACTIVE；scope=第三医院/12h/血液检验+腹部CT/历史自动合并否。
- ACTOR004：顾见微正式登场；从完全不知道异常体系进入对“同一现实患者跨设备身份断裂”现象的PARTIAL观察，但不掌握完整隐藏登记体系。
- CASE-MED-001：状态由LEGAL_TRANSFER_RECEIVED → TEMP_MEDICAL_RECOGNITION_GUARANTEE_SUBMITTED。

## relationships_runtime

- ACTOR001-ACTOR004：初始流程冲突；形成“临床负责生命风险与诊断，林照夜负责身份连续受理边界”的明确专业分工起点。

## knowledge_delta

- ACTOR001确认：医疗权限与交通权限作用面不同；医疗场景核心风险之一是错误合并不同患者身份记录。
- ACTOR004仅知道当前设备异常与市民中心存在特殊行政识别协同，不知道异常居民制度历史。

## foreshadowing_delta

- F003：第三方异常居民公共服务权限问题正式进入主线。
- F006：CASE-MED-001如成功恢复当前识别链，可能解锁合法历史医疗索引。

## unresolved

- 血液检验与CT能否稳定接回同一患者身份。
- 是否触发历史身份冲突索引。
- 医疗类别担保是否产生镜像复核后果。

## state_apply_plan

- apply_once：登记ACTOR004、CASE-MED-001、最小医疗识别scope和林照夜主动医疗担保。
- do_not_apply：不得把顾见微提升为完整异常体系知情者；不得把权限写成治疗能力。
