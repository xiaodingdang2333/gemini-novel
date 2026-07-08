# v2.2-LTS 强制补丁：段落碎片化与AI短句模式检测

patch_id: V2_2_PARAGRAPH_FRAGMENTATION_REAL_FAILURE_001
status: MANDATORY_OVERLAY
applies_to: FILE46_去AI味分层审查协议 + FILE47_旧文按v2.2迁移与定向优化协议 + LOCAL_10_CHAPTER_AUDIT
new_workflow_node: NO
version_upgrade_reason: REAL_FAILURE_CASE

## 真实失败案例

项目：《离婚当天，我接手了他的烂尾楼》
范围：CH001—CH040

复现现象：
- 正文存在高比例单句自然段；
- 大量普通动作、普通叙述、短问短答被逐句拆段；
- 连续多个自然段仅1句、数个字或一个短问答；
- 章节在剧情、因果、数字、人物一致性上通过强QA；
- 原LOCAL_10_CHAPTER_AUDIT亦曾PASS或CONDITIONAL_PASS；
- 但移动端连续阅读呈现明显碎片化、空页感和AI批量短句模式。

failure_class: SYSTEMIC_PARAGRAPH_FRAGMENTATION
root_cause: 原FILE46仅写“每段同长度”“分段/句式批量模板”，概念正确但缺乏对“高比例单句成段、连续短段链、短问短答逐行拆分”的明确执行门槛，导致上游CRITIC漏检；下游CHAPTER_STRONG_QA按职责仅拦不可上传级硬问题，未补检自然度趋势。

## 对 FILE46 / 单章 CRITIC_LITE-DEEP 的强制覆盖

在原“每段同长度、每个反应都被解释”之后，强制增加以下检测：

### PARAGRAPH_FRAGMENTATION_RISK

CRITIC必须检查：

1. 连续5个及以上自然段均为单句短段时，必须判断其是否具有明确的高速动作、强冲突、情绪重音、悬念压迫或关键证据逐层揭示功能。
2. 若连续短段只是普通动作、常规叙述、人物视线/停顿、普通问答、资料罗列的机械拆分，则标记 `PARAGRAPH_FRAGMENTATION_RISK`。
3. 同一轮对话出现“一问一段—一答一段—动作一段—再问一段”连续链，且没有节奏强化必要时，必须按语义句群重组。
4. 普通连续动作属于同一人物、同一空间、同一动作目标时，优先合并为自然段，不得为了“手机阅读呼吸感”机械逐句换行。
5. 普通背景信息、项目资料、数字列举可在需要强调个别数字时单独落段；不得把每个名词、每个金额、每个短语普遍拆成独立自然段。
6. 关键台词、反转、身份压迫、证据落点、情绪骤变、章尾钩子允许且鼓励单独成段。
7. 已自然的短句和单句段允许保留；检测目标是“系统性碎片化”，不是消灭短段。

单章处理结论：
- 个别合理短段：KEEP
- 局部无功能连续短段：TARGETED_PARAGRAPH_REVISION
- 全章持续碎片化：CRITIC_REVISION_REQUIRED

禁止修法：
- 禁止机械“每3段合并一次”；
- 禁止仅按字数阈值硬拼段落；
- 禁止为了拉长段落增加比喻、微表情、空泛心理或解释性废话；
- 禁止改变事实、剧情、人物认知来解决纯分段问题。

正确修法：
- 按语义句群重组；
- 同一人物连续动作与其直接结果可并段；
- 同一轮普通对话可将动作标签与台词合入同段；
- 同一背景说明、资料解释、观察结论可形成2—5句自然段；
- 保留真正承担重音功能的单句段。

## 对 LOCAL_10_CHAPTER_AUDIT 的强制覆盖

原“章节字数/分段/句式呈明显批量模板”必须执行以下趋势检查，不得只凭阅读印象写PASS：

### SYSTEMIC_PARAGRAPH_FRAGMENTATION

每10章至少检查：

1. 单句自然段比例趋势；
2. 连续5段以上短段链出现频率；
3. 连续10段以上“一句一段”是否跨多章重复；
4. 短问短答逐行拆分密度；
5. 普通动作是否频繁独立成段；
6. 各章段落长度分布是否呈相同批量模板；
7. 分段是否真正随场景、情绪、信息密度变化。

判定规则：
- 单章偶发且有节奏功能：不判FAIL；
- 多章重复出现普通叙述碎片化：`SYSTEMIC_PARAGRAPH_FRAGMENTATION`；
- 一整个10章窗口持续出现“一句一段+短问短答逐行拆分”：不得判无风险PASS，必须进入 `SYSTEMIC_PATTERN_REMEDIATION`。

LOCAL_10_CHAPTER_AUDIT报告必须新增字段：

paragraph_breathing_status: PASS | MINOR_RISK | FAIL
single_sentence_paragraph_trend: LOW | MODERATE | HIGH
short_paragraph_chain_risk: NONE | LOCAL | SYSTEMIC
semantic_grouping_quality: PASS | NEEDS_REVISION

若 `short_paragraph_chain_risk: SYSTEMIC` 或 `semantic_grouping_quality: NEEDS_REVISION`：

upload_status不得为READY，除非受影响章节完成定向回修并重新审计。

## 对 FILE47 / LEGACY_TEXT_V2_2_AUDIT 的强制覆盖

当旧文已出现本补丁真实失败模式：

- 允许按 `SYSTEMIC_PATTERN_REMEDIATION` 对受影响窗口执行“段落呼吸与语义句群定向回修”；
- 这不是全书文学化精修；
- 不重新走candidate；
- 不改变已锁剧情、人物认知、数字和伏笔；
- 只处理分段、句群、短问短答拆分、普通动作碎片化及必要的极少量衔接；
- 修后必须重跑对应10章趋势审计。

## 上传门禁补充

出现以下任一情况时，CHAPTER_STRONG_QA即使硬一致性全部PASS，也不得单独据此宣称整窗“上传就绪”：

- 当前10章审计存在 `SYSTEMIC_PARAGRAPH_FRAGMENTATION`；
- paragraph_breathing_status = FAIL；
- semantic_grouping_quality = NEEDS_REVISION。

原因：单章自然度由CRITIC主责、10章模板趋势由LOCAL_10_CHAPTER_AUDIT主责。强QA不重复完整审计，但最终上传判断必须读取上游自然度与趋势审计状态。

## 标准样例

错误模式：

“为什么？”

“不知道。”

“那就查。”

周衍皱眉。

“怎么查？”

若无特殊压迫/高速节奏功能，优先改为：

“为什么？”

“不知道，那就查。”

周衍皱了皱眉：“怎么查？”

原则：不是追求长段，而是让段落对应一个自然的动作、对话或叙述句群。

## 权威声明

本文件是v2.2-LTS对FILE46、FILE47及LOCAL_10_CHAPTER_AUDIT的强制执行补丁。

它不新增工作流节点，不建立独立“全文去AI审稿流程”，不改变职责矩阵；仅把原协议已经要求检查的“分段/句式批量模板”具体化为可执行门禁。

后续读取v2.2-LTS时，本补丁与WORKFLOW_BUNDLE_05同时生效；若原FILE46/47的概念性表述与本补丁的具体检测规则存在粒度差异，以本补丁的具体执行标准为准。
