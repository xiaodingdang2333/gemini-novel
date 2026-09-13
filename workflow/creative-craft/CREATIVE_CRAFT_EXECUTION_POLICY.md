# Creative Craft Profile V1

## 目的与边界

本层把“写得像一部作品，而不是一批合格章节”的要求落为项目级可审计产物。它借鉴的是公开创作方法中的功能性思路：类型承诺、读者情绪交付、人物关系节奏、多视角审稿与退化检测；不复制任何外部正文、角色、事件链、命名或原始提示词。

它不是额外 Agent 系统。写作者在同一次写作流程中，按固定顺序完成四个审稿镜头；不得并行虚构多个审稿人格，也不得以“审稿通过”代替实际返修。

## 来源隔离前置门禁

本层的 `source_policy` 只声明创作原则，不能代替来源相似度审计。每个新项目还必须执行
`workflow/source-contamination/SOURCE_CONTAMINATION_POLICY.md`：写第1章前通过项目级基线，READY/上传前通过绑定当前正文 blob 的范围审计。

Creative Craft 回执不得把来源作品的专名、人物关系、标志事件或连续事件链当作“类型兑现”的证据。发现来源污染风险时，按来源隔离政策处理，优先重构承重结构，不能只润色语言。

## 启用和迁移

每个新项目在建书后、写第 1 章前，必须从
`NEW_PROJECT_CREATIVE_CRAFT_PROFILE.template.json` 生成项目文件：

`工程元数据/CREATIVE_CRAFT_PROFILE.json`

同时创建：

`工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json`

旧项目在下一次写作、修订或上传前建立该文件。历史章节可标记为
`DIAGNOSTIC_ONLY`，但从 `applies_from_chapter` 起，缺少本层回执不得进入
READY 或草稿上传。不得为回避门禁把 `applies_from_chapter` 设到未来。

## 合同补充字段

每个启用章节的章节合同必须新增 `creative_craft` 小节，并逐项写出：

```text
reader_promise：本章要让读者获得的具体体验，不是抽象主题。
emotional_start：开章人物/读者的情绪位置。
emotional_turn：由哪一个动作、信息或选择造成情绪转折。
relationship_beat：关系前态 -> 互动压力 -> 后态；不适用时写 NOT_APPLICABLE 与原因。
genre_delivery：本章如何兑现本书题材，而不是泛化地“推进剧情”。
scene_texture：环境压力、可见动作或身体反应至少各一个。
anti_repeat_delta：相较最近三章，本章冲突引擎、选择、情绪曲线或交付方式的差异。
```

字段名必须保留，内容必须是本章具体事实。`待补`、`同上`、`略`、模板占位词或只写“推进主线”均不合格。

## 四点一零：从故事阶段读者体验卡继承

当当前故事阶段存在 `L2_读者体验/<stage_id>.json` 时，Creative Craft 合同不能独立另造一套读者体验：

- `reader_promise` 必须服务于体验卡的 `core_expectation` 或 `stage_payoff`，说明本章具体推进或兑现哪一部分；
- `emotional_turn` 必须对应实际的推进信号、部分兑现、核心兑现或兑现后的余波，不能只写“情绪发生变化”；
- `genre_delivery` 必须同时服从项目 `genre_delivery_card` 与阶段 `expectation_mode`，悬疑阶段不得被通用爽文模板强行改成打脸；
- `anti_repeat_delta` 除比较最近三章外，还要避免连续故事阶段复制同一冲突发动机；
- `architecture` 自审必须说明本章造成的 `reader_state_change_target` 是否真的发生：读者具体多知道、多相信、多担心或重新判断了什么。

这是一条继承关系，不新增第五个审稿镜头，也不增加服务器模型调用。

## 顺序审稿回执

候选稿完成后，先实际阅读正文，再按以下顺序写入
`audits/CREATIVE_CRAFT_CHxxx_Rn.json`：

1. `architecture`：章节功能、因果推进、读者承诺是否兑现，是否只是搬运信息。
2. `character_relationship`：主角是否主动选择；人物关系/边界是否有具体变化或明确不适用理由。
3. `prose_emotion`：情绪是否通过环境、动作、身体反应、内心变化承载，是否沦为对话流水账或结论句。
4. `continuity`：继承事实、状态变化、开放债务和后续钩子是否准确。

每一镜头都要写具体证据。高风险或硬错误必须先修改正文、重新扫描、重新审稿；不允许只改回执。中低风险必须记录处理方式，并在五章/十章/卷末审计中复核。

回执最小结构：

```json
{
  "gate": "CREATIVE_CRAFT_CHAPTER_REVIEW_V1",
  "chapter": "CH023",
  "formal_blob_sha": "<exact current blob>",
  "profile_id": "<profile id>",
  "profile_blob_sha": "<profile blob>",
  "contract_ref": "章节合同/CONTRACT_CH023.md",
  "result": "PASS",
  "review_sequence": [
    {"lens": "architecture", "result": "PASS", "evidence": {}},
    {"lens": "character_relationship", "result": "PASS", "evidence": {}},
    {"lens": "prose_emotion", "result": "PASS", "evidence": {}},
    {"lens": "continuity", "result": "PASS", "evidence": {}}
  ],
  "findings": [],
  "degradation_report_ref": "audits/CREATIVE_CRAFT_DEGRADATION_CH023.json",
  "evidence_complete": true
}
```

质量注册表同一章必须写入 `creative_craft_gate`，并绑定相同的 profile/blob/review ref。该回执是机器可复核证据，不是自由填写的“通过”。

## 风险分级

- `HARD`：提示词/元数据泄漏、完整段落重复、正文损坏等。直接阻断。
- `HIGH`：相邻章节大段复用、明显换皮、关系/因果与合同相悖。必须返修后重审。
- `MEDIUM`、`LOW`：可读性、轻度模板词、节奏或表达趋同。可在当前章修复；未修复的必须登记到五章或十章审计。

最多三轮实质返修。仍有硬/高风险则停在人工处理，不能借由扩大字数、合并段落或改写审稿说明绕过。

## 周期审计与试点判定

- 每 5 个启用章节：轻审，检查承诺交付、人物/关系、模板化和中低风险积压。
- 每 10 个启用章节：深审，检查类型兑现、章节差异、标题/钩子模式、长期情绪曲线。
- 每个 ARC 结束：检查该 ARC 是否真的兑现承诺，而非只完成事件。

审计登记在 `工程元数据/CREATIVE_CRAFT_AUDIT_REGISTRY.json`，并绑定当时所有章节 blob。

首轮试点的结论只能写“自动门禁是否通过”和“人工盲评结果”。人工盲评至少比较一段启用前正文与一段启用后正文的吸引力、人物真实感、情绪停留、继续阅读意愿；没有用户或其指定读者的评分，不得宣称本层已经证明提高质量。
