# CHLEDGER-CH002

chapter：CH002
formal_version：CH002-R2
title：这个“同住人”，删不掉
chapter_function：ADVANCE
checkpoint_id：CP_CH002_R2_20260711
qa_result：PASS
commit_id：COMMIT_CH002_R2
status：READY_FOR_COMMIT_TRANSACTION

## timeline_delta

start：2026-10-13 00:08
current_end：2026-10-13 00:27
history_events：
- event_id：TIME-E002
  summary：林照夜确认同住关系撤回需先核验双方基础身份，随后仅为祁妄办理临时基础身份受理，拒绝开放居住、医疗、交通、通信、就业、财产权限；祁妄获得限时临时身份卡。两人离开市民中心时，东侧门与北侧消防连廊在00:27:14同时生成祁妄离场记录。

## facts

### confirmed

- fact_id：FACT-CH002-001
  proposition：同住关系当前并非永久不可解除；撤回申请需要先核验关系双方基础身份。祁妄核心身份已删除，因此解除同住关系的当前前置条件之一是先让祁妄进入最低限度基础身份受理状态。
  evidence：林照夜依次测试“现场误选、关系信息错误、申请人拒绝核验”等撤回原因，系统均要求核验双方基础身份。

- fact_id：FACT-CH002-002
  proposition：异常受理界面将基础身份、居住、医疗、交通、通信、就业、财产列为独立权限分类；当前只有基础身份属于正在处理的业务，其他六项均未申请。
  evidence：CH002权限分类页面与林照夜逐项确认。

- fact_id：FACT-CH002-003
  proposition：祁妄当前身份冲突码为`LJ-CID/DEL-RF-047`；祁妄称047是“系统批次尾码”，声称不知道对应哪一批，但知道使用该码调取“原始审计链”会触发冲突复核。
  evidence：窗口问答与夜班异常事项记录本。

- fact_id：FACT-CH002-004
  proposition：林照夜明确建立当前案件信息边界：只要某信息会影响她点击哪个字段或承担什么责任，祁妄必须在她行动前说明；是否影响由受理人林照夜判断。祁妄同意。
  evidence：17号窗口双方对话。

- fact_id：FACT-CH002-005
  proposition：祁妄承认自己的移动方式与普通人不同；身份完整时交通登记会把行动记录收束为一条，身份被删除后不同节点可能各自结算；严重冲突可能使他“找不到唯一落点”。
  evidence：祁妄对当前交通风险的有限解释。

- fact_id：FACT-CH002-006
  proposition：林照夜在知道祁妄存在交通风险后仍拒绝立即开放交通权限，理由是当前只处理基础身份且她没有核完其他权限责任说明。
  evidence：林照夜明确说“因为我现在只办基础身份”，并未勾选其他六项。

- fact_id：FACT-CH002-007
  proposition：祁妄临时基础身份受理依赖现场实体见证、历史身份弱匹配和正在进行的本地关系地址；系统允许在共享住址核验进行中先生成临时基础身份载体，有效期至共享住址核验终止或04:00自动复核，以先到者为准；临时载体不附带其他城市权限。
  evidence：基础身份受理须知与提交确认。

- fact_id：FACT-CH002-008
  proposition：PROP003祁妄临时身份卡已生成并由祁妄电子签收。卡面显示姓名祁妄、核心身份冲突受理中、限时有效；照片位只有模糊人形轮廓；右下角有银色路径核验纹。
  evidence：17号窗口打印与签收。

- fact_id：FACT-CH002-009
  proposition：林照夜决定带祁妄进入望江里602完成共享地址核验，再返回申请撤回同住关系；这是解除活跃责任的当前业务路径，不代表情感接受或永久共同居住。
  evidence：林照夜对祁妄说明“我改变的是业务路径”。

- fact_id：FACT-CH002-010
  proposition：2026-10-13 00:27:14，祁妄从市民中心东侧玻璃门离开时，统一身份服务APP同时生成“东侧门”和“北侧消防连廊”两条离场记录；林照夜肉眼确认祁妄本人站在东侧门外，北侧门禁灯同时亮绿。
  evidence：章尾现场与APP双记录。

### suspected

- actor：ACTOR001
  proposition：047并非普通随机错误码，可能对应一组或一批历史身份冲突记录。
  confidence：MEDIUM
  evidence：祁妄称其为批次尾码且对“原始审计链”字段过度熟悉。

- actor：ACTOR001
  proposition：祁妄过去在异常登记或审计体系中拥有比普通申请人更深入的系统经验。
  confidence：HIGH
  evidence：其知道旧系统撤回逻辑、原始审计链、交通路径结算风险。

- actor：ACTOR001
  proposition：祁妄的多位置记录不是单纯门禁故障，至少与其身份被删除和移动方式异常共同相关。
  confidence：HIGH
  evidence：CH001三处实体反馈+CH002双离场记录+祁妄事先说明。

### disproved

- proposition：给祁妄完成基础身份临时受理会自动开放交通、医疗等其他权限。
  evidence：系统明示临时基础身份载体不附带其他城市权限；林照夜未勾选六类权限。

- proposition：同住关系只能永久维持、没有合法撤回路径。
  evidence：系统存在撤回申请，只是当前因祁妄基础身份不可核验而未满足前置条件。

## state_delta

### runtime

- actor：ACTOR001
  fields_changed：
    location：市民中心17号窗口 → 市民中心东侧玻璃门外
    injury：无
    stamina：MEDIUM_LOW → LOW_MEDIUM
    mental_state：高度警觉、恼怒 → 专业戒备；已建立当前案件信息边界，对祁妄的信息控制更加敏感
    short_term_goal：关闭/完成共享住址核验 → 带祁妄进入望江里602完成共享地址核验，再申请撤回同住关系
    active_action：与祁妄离开市民中心，准备前往望江里602

- actor：ACTOR002
  fields_changed：
    location：17号窗口外 → 市民中心东侧玻璃门外
    injury：无明确外伤
    stamina：LOW_MEDIUM
    mental_state：高度警惕 → 保持警惕；接受林照夜对当前案件信息披露的受理人判断权
    short_term_goal：最低限度身份受理 → 完成共享住址核验并处理交通记录冲突
    active_action：持临时身份卡跟随林照夜前往望江里602

### relationships_runtime

- pair：ACTOR001-ACTOR002
  change：信息共享 `CURRENT_CASE_MINIMAL → CURRENT_CASE_RULE_BOUNDED`；制度标签和共享地址责任维持
  trigger：林照夜要求“影响按钮/责任的信息必须提前说，由受理人判断是否相关”，祁妄同意
  note：情感信任仍为0/5阶段描述；本章不是恋爱确认

### props

- prop：PROP003
  holder：NONE → ACTOR002
  location：未生成 → ACTOR002随身口袋
  status：PENDING_CREATION → TEMP_BASE_ID_ACTIVE_UNTIL_SHARED_ADDRESS_END_OR_0400_REVIEW

### knowledge

- secret_or_knowledge：SECRET001
  actor：ACTOR001
  change：PARTIAL_EXPANDED
  detail：确认基础身份、居住、医疗、交通、通信、就业、财产为分项权限；基础身份受理不自动开放其他城市权限。

- secret_or_knowledge：SECRET002
  actor：ACTOR001
  change：PARTIAL_EXPANDED
  detail：确认祁妄知道原始审计链、冲突复核和旧系统字段；仍不知道旧编号07或稽核官身份。

- secret_or_knowledge：SECRET003
  actor：ACTOR001
  change：PARTIAL_SEED
  detail：只看见未知冲突码尾码047，并听祁妄称其为批次尾码；不知道47代表人数、白页事故或任何具体批次内容。

- secret_or_knowledge：SECRET005
  actor：ACTOR001
  change：PARTIAL_EXPANDED
  detail：知道祁妄移动方式与普通人不同、身份/交通登记会影响行动记录收束，严重时可能无法找到唯一落点；种属字段仍锁定，不知道“折行者”正式规则。

### foreshadowing

- id：F003
  change：FIRST_EVIDENCE
  detail：冲突码尾码047首次出现；当前只可理解为未知批次尾码。

- id：F004
  change：ADVANCED
  detail：同住关系合法撤回存在，但需先核验双方基础身份；当前关系不是永久强制绑定。

- id：F005
  change：ADVANCED
  detail：祁妄暴露对原始审计链、冲突复核、路径结算的系统知识；仍未揭示#07。

### scale

- scale_id：SCALE-001
  delta：STAGE-A_TEMP_LOCAL_ACCEPTANCE维持；首次完整执行“只受理基础身份、不开放其他六类权限”的最小授权策略
  cost：共享地址责任维持；尚未产生其他类别镜像限制

- scale_id：SCALE-002
  delta：PATH_UNSTABLE维持；正文出现东侧门/北侧连廊双记录现场证据，但未发生正式交通权限开放
  cost：多节点各自记录已影响城市基础设施识别

### global_or_volume_or_arc

- domain：L1
  ref：MAIN-001
  delta：完成第一层最低限度身份受理；新增047批次尾码疑点，但尚不足以确认批量删籍

- domain：L3
  ref：ARC001
  delta：当前行动问题由“最低限度身份受理”推进为“完成共享地址核验+处理真实交通记录冲突”；CH003交通权限选择条件成立

## irreversible_events

- 祁妄首次获得可验证的异常核心身份冲突临时基础身份载体，系统留下电子签收记录。
- 林照夜在夜班异常事项记录本中留下047待核问题；该记录不是结论，但形成后续合法复核问题入口。

## state_apply_plan

- target：L4
  delta_ref：CHLEDGER-CH002#runtime+relationships_runtime+timeline_delta.current_end
- target：03
  delta_ref：CHLEDGER-CH002#timeline_delta.history_events
- target：04
  delta_ref：CHLEDGER-CH002#foreshadowing
- target：05
  delta_ref：CHLEDGER-CH002#props
- target：06
  delta_ref：CHLEDGER-CH002#knowledge
- target：尺度账本
  delta_ref：CHLEDGER-CH002#scale
- target：L1
  delta_ref：CHLEDGER-CH002#global_or_volume_or_arc[L1]
- target：L3
  delta_ref：CHLEDGER-CH002#global_or_volume_or_arc[L3]
