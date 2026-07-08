# P0 PROSE AUTHENTICITY AUDIT CH001—CH010 POST REMEDIATION

result: PASS
scope: CH001-CH010
workflow: v2.2-LTS
gate: P0_PROSE_AUTHENTICITY_GATE（P0正文真实感门禁）
patch_ref: V2_2_PROSE_AUTHENTICITY_REAL_FAILURE_005
branch: remediate-ch002-ch010-prose-authenticity-p0
audited_branch_commit: 538789a2eb501e7e058bbf56d1ed0b49fe76fa38
reference_style: CH001_USER_APPROVED

## QA evidence contract

input_scope:
- CH001作为用户人工确认参考风格。
- CH002—CH010为P0正文级定向回修后的GitHub分支正文。
- 审计输入按章节Git blob SHA锁定，不读取旧上传包、旧缓存或旧导出。

check_method:
- 正文字符：去除章节标题与全部空白后的正文字符数。
- ALL_PARAGRAPH_VISUAL_SCAN（全段落视觉扫描）包含叙述段、对白段、对白+动作段、列举段、短强调段。
- short paragraph代理口径：自然段去空白后不超过40字符。
- dialogue_only：整个自然段仅由中文引号/消息括号中的对白内容构成。
- short_QA_turn_proxy：连续短dialogue_only段中问句/非问句交替的段落轮转代理；代理值达到4必须人工复核，不能直接等同于4个完整问答轮次。
- dialogue_character_ratio：中文对白/消息引号内字符占正文字符比例。
- non_dialogue_narrative_character_ratio：1 - dialogue_character_ratio。
- 数值指标只用于定位风险；最终PASS必须同时完成开头、中段最密集区域、章尾段链人工审阅。

core_metrics:

| CH | body_chars | paragraphs | single_sentence | short_paragraphs | dialogue_only | dialogue_only_short | max_all_short_run | max_dialogue_only_run | max_dialogue_only_short_run | short_QA_turn_proxy | dialogue_ratio | non_dialogue_ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CH001 | 3501 | 113 | 71 | 79 | 47 | 43 | 14 | 8 | 8 | 4 | 0.292 | 0.708 |
| CH002 | 3840 | 107 | 49 | 72 | 25 | 22 | 9 | 5 | 4 | 4 | 0.193 | 0.807 |
| CH003 | 3636 | 116 | 56 | 81 | 29 | 29 | 9 | 4 | 4 | 4 | 0.233 | 0.767 |
| CH004 | 3819 | 104 | 45 | 66 | 34 | 32 | 10 | 4 | 4 | 4 | 0.303 | 0.697 |
| CH005 | 3704 | 101 | 45 | 64 | 33 | 32 | 7 | 4 | 3 | 4 | 0.301 | 0.699 |
| CH006 | 3776 | 118 | 64 | 87 | 47 | 46 | 9 | 4 | 4 | 4 | 0.294 | 0.706 |
| CH007 | 3790 | 119 | 62 | 84 | 45 | 44 | 11 | 4 | 4 | 4 | 0.270 | 0.730 |
| CH008 | 3947 | 133 | 71 | 99 | 41 | 39 | 10 | 3 | 3 | 3 | 0.260 | 0.740 |
| CH009 | 3959 | 128 | 66 | 91 | 37 | 36 | 8 | 4 | 4 | 3 | 0.280 | 0.720 |
| CH010 | 3976 | 124 | 69 | 91 | 35 | 35 | 10 | 5 | 5 | 3 | 0.216 | 0.784 |

## Audited input blob SHAs

- CH001: `744fbee488e39a0d20ef123886688a9010bfc287`
- CH002: `6d5c43c52038e5ade13595463cc0d0b5b47ab88c`
- CH003: `0d9ce26b15c4de47af7c047c44044b09d66a8231`
- CH004: `ef8dfa68d5066e2bbd952e1f0353d622f050a61f`
- CH005: `61cf56d4d5b87593844a12b64f5d3c438ecb52ce`
- CH006: `1cfe7a5f4c1f96b65fa9ee10a8acb8dfdd00656e`
- CH007: `211af0698b9fb0e280fc9d80bb3e7c9415fdb554`
- CH008: `85e9bde2ac0b046b8381f1b5404f120ea383ddb6`
- CH009: `2a13b34fe9fcc5106f09043f359df1b13766ad36`
- CH010: `fd3b698c4af5cc482dc8d2128313e736f488c6d0`

## Old → post-remediation trend

| CH | paragraphs | dialogue_only | max_dialogue_only_run | max_all_short_run | dialogue_ratio |
|---|---|---|---|---|---|
| CH002 | 165 → 107 | 93 → 25 | 6 → 5 | 66 → 9 | 0.295 → 0.193 |
| CH003 | 224 → 116 | 140 → 29 | 6 → 4 | 62 → 9 | 0.371 → 0.233 |
| CH004 | 198 → 104 | 120 → 34 | 11 → 4 | 28 → 10 | 0.365 → 0.303 |
| CH005 | 244 → 101 | 162 → 33 | 9 → 4 | 77 → 7 | 0.456 → 0.301 |
| CH006 | 209 → 118 | 138 → 47 | 8 → 4 | 63 → 9 | 0.401 → 0.294 |
| CH007 | 227 → 119 | 162 → 45 | 13 → 4 | 66 → 11 | 0.479 → 0.270 |
| CH008 | 204 → 133 | 121 → 41 | 8 → 3 | 24 → 10 | 0.357 → 0.260 |
| CH009 | 235 → 128 | 143 → 37 | 7 → 4 | 59 → 8 | 0.362 → 0.280 |
| CH010 | 202 → 124 | 100 → 35 | 11 → 5 | 66 → 10 | 0.274 → 0.216 |

## P0 category decisions

### DIALOGUE_FRAGMENTATION（对白碎片化）

result: PASS

CH002—CH010的连续纯对白短段最长为3—5段，均低于“连续6个对白独立短段必须复核”的默认阈值。

CH001参考章存在8段连续短对白，位置为离婚项目控制权条款确认：
- “你要的是控制权？”
- “对。”
- “不是项目资产里某一部分？”
- “对。”
- “股东借款不免。”
- “按协议冻结追偿期。”
- “后续新增债务和经营责任，由你承担。”
- “可以。”

该位置已执行人工复核。它属于高压离婚/项目控制权条款逐项确认，连续对白直接产生控制权、股东借款和新增责任三项法律/经营后果；用户已人工确认CH001为参考风格。结论：KEEP_FUNCTIONAL，不作为CH002—CH010批量对白模板依据。

### DIALOGUE_TRANSCRIPT_MODE（对白记录稿模式）

result: PASS

人工删除引号后复核CH002—CH010最密集场景，正文不再近似采访、客服聊天或会议纪要。

- CH002：诉讼分类由便利店清晨、咖啡/热牛奶、胃部状态和许知遥的复工判断承载；林语桐电话与门口讨薪由人物关系和现场门岗/锁具状态承载。
- CH003：异常带电由雨后箱体、供电检测、断电动作、视频三次查看和周衍进入场景承载。
- CH004：外围夜查由泥地、围挡破口、塑料水枪、北侧小路、配套楼和媒体镜头承载。
- CH005：六月九日事项由蓝皮手账、发电机、电话背景、纸页状态、钥匙金属声和隐私边界承载。
- CH006：陆沉舟到场后“谁看向谁、谁等待谁决定”构成关系权力变化；临时安保服务事实与付款审批分离形成实际项目动作。
- CH007：刘小满/张梅段落由赵忠海的记忆、遗属联系边界和许知遥的项目判断承载；陈晓芸通话不再逐项问卷式审讯。
- CH008：共同事实层/决策分析层由林语桐的项目处置经验与多版本背景语境承载。
- CH009：十四人名单通过马成林等实际电话核验与赵忠海位置变化展开，不是“问一个问题得到一个答案”的名单采访。
- CH010：一千八百万由账户系统、白板时间线、合同/付款申请、邮件和临时项目部空间共同承载。

关键判定：读者看到的是人物身处具体项目现场处理问题，而不是作者借角色嘴搬运资料。

### SHORT_QA_CHAIN（短问短答链）

result: PASS_AFTER_MANUAL_REVIEW

CH002—CH007的short_QA paragraph-turn proxy=4，均已触发人工复核；CH008—CH010 proxy=3。

人工复核未发现连续4个完整问答轮次长期脱离场景状态、人物意图、认知变化或动作结果；未发现连续6轮问卷式信息获取。

保留的短问答集中于：
- 条款/边界确认；
- 高压现场争执；
- 安全指令；
- 人物态度转折。

这些位置均在数轮内被第三人称叙事、动作后果或人物认知打断。

### VISUAL_PAGE_FRAGMENTATION（页面视觉碎片化）

result: PASS

CH002—CH010旧稿max_all_short_run为24—77段；回修后为7—11段。

人工检查：
- 开头连续屏幕感；
- 中段最密集区域；
- 章尾最后一段链。

未发现整章长期“一行—空行—一行—空行—短对白—短对白”的锯齿式页面形态。

CH004/CH008/CH010曾在第二轮回修后仍有视觉短段链偏长，已执行第三轮人工语义收束：
- CH004最终paragraphs=104，max_all_short_run=10；
- CH008最终paragraphs=133，max_all_short_run=10；
- CH010最终paragraphs=124，max_all_short_run=10。

保留的短强调段用于数字落点、证据状态或章尾重音；普通列表、同一观察和同一轮交流已重组为语义段。

### NARRATIVE_CARRIER_DEFICIT（非对白叙事载体不足）

result: PASS

CH002—CH010非对白叙事字符比例为0.697—0.807。该比例不单独作为PASS依据，但与人工审阅一致：九章均有持续的环境/空间、背景语境、第三人称叙事、人物认知或人物专属行为承载。

未使用“眸光一闪/指尖微顿/呼吸一滞”等模板微表情批量填充。

新增细节均承担功能：
- 显示现场安全或项目真实状态；
- 解释人物判断来源；
- 表现关系权力位置；
- 连接职业经验与当前决策；
- 形成对话潜台词。

## Opening / dense-region / ending manual review

### CH002
opening: 便利店清晨和诉讼分类建立职业思维。
dense_region: 门口讨薪冲突，短对白后持续由门锁、门岗、手机镜头和人群行为打断。
ending: 售楼部新脚印形成现场问题，不依赖连环对白。

### CH003
opening: 带电箱体与雨水形成安全锚点。
dense_region: 供电检测和视频审阅由专业动作、视觉判断承载。
ending: 赵忠海要求安全路线后参与，灰楼视觉收束。

### CH004
opening: 房产号镜头与登记结果并置。
dense_region: 夜间外围巡查有泥地、破口、水枪、北侧小路、配套楼。
ending: “任何人都不许进去，也包括许知遥自己”来自整章安全规则后果。

### CH005
opening: 视频争议后立即落到临时电和欠薪材料。
dense_region: 蓝皮手账、六月九日电话、刘小满信息分层。
ending: 一千八百万与“待核”来自历史资料，不靠故意问答吊悬念。

### CH006
opening: 陆沉舟进入灰尘售楼部，所有人视线形成权力场。
dense_region: 安保延长单和历史股东方说明均有项目动作。
ending: 周衍接空表，关系移动来自整章互动。

### CH007
opening: U盘只读拷贝与发电机建立工作现场。
dense_region: 刘小满/张梅由赵忠海记忆和遗属边界承载。
ending: 周衍主动找安全顾问，目标转向来自动作。

### CH008
opening: 林语桐先看白墙而非握手，进入她的观察视角。
dense_region: 共同事实层/决策分析层有项目处置背景。
ending: 72小时倒计时成为资源时钟，不是空喊口号。

### CH009
opening: 17人与31人的差额直接形成工作冲突。
dense_region: 名单错误类型由真实电话与人员反应展开。
ending: 赵忠海拿走空表，关系位置变化可见。

### CH010
opening: 借阅登记与1800万元摘要并置。
dense_region: 四笔付款、三家公司、四份合同和付款申请以系统/白板/邮件/文件为叙事载体。
ending: “已确认/待核/不能混”形成策略规则。

## hit_locations

- CH001 paragraphs 38—45: max dialogue-only run 8 → FUNCTIONAL_REVIEWED / KEEP.
- CH002—CH010: no dialogue-only run >=6.
- CH002—CH007: short_QA turn proxy=4 → MANUAL_REVIEWED; no 4 complete questionnaire-style Q&A rounds.
- CH004/CH008/CH010 second-round dense visual runs → REVISED_IN_THIRD_ROUND.
- current unresolved P0 hit: NONE.

## post_fix_recalculation

- CH002—CH010 dialogue_only paragraphs reduced from 93—162/章（CH010旧100）to 25—47/章。
- CH002—CH010 max_dialogue_only_run reduced from 6—13 to 3—5。
- CH002—CH010 max_all_short_run reduced from 24—77 to 7—11。
- CH002—CH010 dialogue_character_ratio reduced to 0.193—0.303。
- nine chapters remain within project normal chapter body target 3500—4500 chars.

## Final P0 decision

DIALOGUE_FRAGMENTATION（对白碎片化）: PASS
DIALOGUE_TRANSCRIPT_MODE（对白记录稿模式）: PASS
SHORT_QA_CHAIN（短问短答链）: PASS
VISUAL_PAGE_FRAGMENTATION（页面视觉碎片化）: PASS
NARRATIVE_CARRIER_DEFICIT（非对白叙事载体不足）: PASS
QA_EVIDENCE_MISSING（QA证据缺失）: NONE

prose_authenticity_status: PASS
blocking_issue: NONE
next_gate: CRITIC_CH002_CH010_P0_POST_REMEDIATION
