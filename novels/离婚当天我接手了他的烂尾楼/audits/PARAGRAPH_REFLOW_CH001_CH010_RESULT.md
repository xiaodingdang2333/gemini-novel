# PARAGRAPH_REFLOW CH001—CH010 RESULT

result: PASS_PARAGRAPH_REFLOW
repair_method: SEMANTIC_BLANK_LINE_REFLOW_ONLY
content_character_change: NONE

| CH | file | body_chars | paragraphs | narrative_single_ratio | max_narrative_short_run |
|---|---|---:|---:|---:|---:|
| CH001 | CH001_城南那个项目给我.md | 3501 | 113 | 0.459 | 4 |
| CH002 | CH002_四十七起诉讼.md | 3505 | 165 | 0.420 | 3 |
| CH003 | CH003_门里还有电.md | 3501 | 224 | 0.568 | 3 |
| CH004 | CH004_今天不许任何人进去.md | 3530 | 198 | 0.429 | 2 |
| CH005 | CH005_十七层没有鬼.md | 3588 | 244 | 0.512 | 2 |
| CH006 | CH006_陆总来得正好.md | 3614 | 209 | 0.409 | 2 |
| CH007 | CH007_六月的三个人.md | 3516 | 227 | 0.429 | 1 |
| CH008 | CH008_七十二小时.md | 3570 | 204 | 0.472 | 2 |
| CH009 | CH009_名单上多了十四个人.md | 3734 | 235 | 0.471 | 2 |
| CH010 | CH010_一千八百万去了哪里.md | 3756 | 203 | 0.351 | 5 |

- 对话短段保留。
- 普通连续叙述按语义连续性合并，通常2—4句形成自然段。
- 转场开启新叙述段。
- 关键短强调允许独立成段。
- 未修改任何非空白字符。

blocking_issue: NONE
next_gate: CRITIC_STRONG_QA_AND_LOCAL_10_CHAPTER_AUDIT
