# PARAGRAPH_REFLOW CH001—CH010 PLAN

status: APPLYING
scope: CH001-CH010
failure_code: PARAGRAPH_FRAGMENTATION_RISK（段落碎片化风险）
source_branch: legacy-length-remediation-ch001-ch010-clean

## Repair rule

- 只调整段落空行，不改正文字符、标点、剧情、数字、人物关系或伏笔。
- 对话短段允许保留。
- 普通连续叙述按语义连续性合并，通常2—4句形成一个自然段。
- 重要台词、情绪/认知转折、证据揭示、阶段结论和章尾主钩子可独立成段。
- 禁止机械每N段合并。

## Pre-repair verification

Latest exported branch content showed narrative single-sentence paragraph fragmentation in CH001-CH010. Narrative-only short single-sentence runs reached 5+ in multiple chapters, triggering the v2.2 paragraph fragmentation gate.

## Post-repair gate

Re-export exact branch content, verify body character counts remain unchanged, then rerun CRITIC, CHAPTER_STRONG_QA and LOCAL_10_CHAPTER_AUDIT.
