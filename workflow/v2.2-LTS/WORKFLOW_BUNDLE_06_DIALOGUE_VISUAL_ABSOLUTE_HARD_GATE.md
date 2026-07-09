# v2.2-LTS 强制补丁：流水账式对白绝对禁止与当前Blob晋级硬锁

patch_id: V2_2_DIALOGUE_VISUAL_ABSOLUTE_HARD_GATE_REAL_FAILURE_007
status: MANDATORY_OVERLAY
version_upgrade_reason: REAL_FAILURE_CASE
priority: P0_ABSOLUTE_BLOCKER
supersedes_looser_interpretation: YES

## 一、绝对禁止

从本补丁生效起：

**流水账式对白、聊天记录化对白、问卷式对白、一句一段对白长期占领页面，属于绝对禁止的不可上传级正文失败。**

不得以以下理由放行：
- “有一些非对白叙事载体”；
- “剧情功能完整”；
- “项目动作成立”；
- “角色语言有区分”；
- “对白场景本来就密集”；
- “字数达标”；
- “CRITIC认为可读”；
- “人工扫过感觉问题不大”。

只要整章或长场景仍呈明显聊天记录/会议纪要/客服问答/审讯问卷式页面，P0直接FAIL。

错误码：
- SERIAL_DIALOGUE_ABSOLUTE_FAIL（流水账式对白绝对失败）
- CHAT_LOG_PAGE_TEXTURE（聊天记录化页面）
- DIALOGUE_PAGE_DOMINANCE（对白页面占领）
- SAWTOOTH_SHORT_PARAGRAPH_PAGE（锯齿式短段页面）
- STALE_P0_EVIDENCE（P0证据对应旧Blob）
- P0_METRIC_MANIFEST_MISSING（P0量化清单缺失）
- READY_PROMOTION_WITHOUT_CURRENT_P0_MANIFEST（无当前P0清单晋级）

## 二、前十章参考带不可被解释为“仅供审美参考”

对存在用户人工认可参考章/参考窗口的项目，必须建立 `PROSE_REFERENCE_BAND`。

《离婚当天，我接手了他的烂尾楼》当前参考窗口：CH001—CH010，CH001为用户人工确认参考风格，CH002—CH010为P0正文级回修后窗口。

参考窗口实测对白字符比例约0.193—0.303，非对白叙事比例约0.697—0.807；回修后普通章节最长连续纯对白短段主要为3—5，页面短段连续链已从旧稿24—77压至7—11。

参考带用于识别生产模式漂移。

规则：
1. 新章/回修章不得仅声明“参考CH001风格”，必须和当前参考窗口做量化偏移比较。
2. 极端偏离参考带时，人工判断不能直接覆盖硬失败；必须先正文级返修。
3. CH001的8段高速条款确认仅是位置级 `KEEP_FUNCTIONAL_EXCEPTION`，不得继承为章节级、窗口级或全书级对白模板。

## 三、机器硬门禁

P0执行器必须对当前章节Blob逐章计算至少：

- blob_sha
- total_body_chars
- total_paragraphs
- single_sentence_paragraph_count / ratio
- short_paragraph_le20_count / ratio
- short_paragraph_le40_count / ratio
- dialogue_only_paragraph_count / ratio
- dialogue_led_paragraph_count / ratio
- dialogue_character_ratio
- non_dialogue_narrative_character_ratio
- max_dialogue_only_run
- max_short_paragraph_le20_run
- max_short_paragraph_le40_run
- max_sawtooth_run

### 3.1 绝对硬失败上限

任一命中即P0 FAIL，不允许普通人工豁免：

1. `dialogue_character_ratio > 0.45`
2. `dialogue_only_paragraph_ratio > 0.55`
3. `max_dialogue_only_run >= 10`
4. `short_paragraph_le20_ratio > 0.90` 且 `single_sentence_paragraph_ratio > 0.60`
5. `max_short_paragraph_le40_run >= 24`
6. `max_sawtooth_run >= 20`
7. 删除引号后长场景近似采访/客服/会议纪要，且对白承担主要事实搬运——人工语义硬失败 `SERIAL_DIALOGUE_ABSOLUTE_FAIL`

这些是“不可上传级上限”，不是写作目标。低于上限仍可能FAIL。

### 3.2 参考带漂移失败

若项目存在PROSE_REFERENCE_BAND，同时满足以下任一组合，进入强制正文级复核，不能仅写人工PASS：

- 对白字符比例高于参考窗口最大值+0.08；
- 纯对白段比例高于参考窗口最大值+0.10；
- 短段比例高于参考窗口最大值+0.12；
- 连续纯对白链超过参考窗口普通章最大值+2；
- 连续锯齿短段链超过参考窗口最大值+4。

强制复核后必须得到新的量化结果；若仍有明显聊天记录页感，FAIL。

## 四、例外只能位置级声明

8—9段连续纯对白默认FAIL候选。

仅允许以下场景提出位置级例外：
- 高速争吵；
- 抢险口令；
- 极短审讯爆发；
- 高压交易逐项确认；
- 明确喜剧节拍。

例外必须保存：
- chapter
- start_paragraph / end_paragraph
- exact_scene_function
- why_each_turn_changes_power_or_action
- why_narrative_insertion_would_damage_scene
- approved_exception_id

例外仅覆盖该段位置。

**不得出现“CH001有过8段，所以以后8段都可保留”的继承。**

10段及以上连续纯对白为强FAIL，不接受普通场景例外。

## 五、当前Blob证据绑定

P0 PASS必须生成机器证据清单，逐章绑定 `blob_sha`。

任何正式正文Blob改变后：
- 该章P0状态立即视为STALE；
- 旧P0 PASS不可继承；
- 旧10章段落/对白趋势证据不可继承到该章；
- 必须重新执行机器P0量化门禁；
- 若正文改动发生在Strong QA后，READY状态自动失效，直到该章P0和受影响窗口趋势复算。

禁止以“仅补长度”“只加有效后果”“只是delta rescan”为由跳过完整量化P0重算。

## 六、Strong QA晋级硬锁

CHAPTER_STRONG_QA不得读取Markdown里的 `P0: PASS` 文本作为晋级依据。

晋级READY必须同时验证：

1. 当前章节文件Blob SHA与P0机器清单逐章一致；
2. `p0_manifest_result == PASS`；
3. `absolute_failures == []`；
4. `stale_blob_chapters == []`；
5. `missing_metric_chapters == []`；
6. 位置级例外均有合法exception_id且未越界复用；
7. 当前10章窗口趋势清单对应同一批Blob；
8. 长度修复后已重新跑P0，而不是只做人工delta scan。

任一不满足：

`READY_AFTER_STRONG_QA = NO`

`upload_status = NOT_READY`

错误码：`READY_PROMOTION_WITHOUT_CURRENT_P0_MANIFEST`。

## 七、10章趋势不能继承旧段落PASS

LOCAL_10_CHAPTER_AUDIT必须从当前10章Blob重新计算对白和页面指标。

禁止：
- 从“未改章节”继承旧paragraph PASS，而旧审计统计曾排除对白；
- 用章节功能完整替代对白页面检查；
- 用平均段长替代短段链；
- 用有少量叙事载体替代对白占领检查。

10章窗口必须额外输出：
- dialogue_character_ratio_by_chapter
- dialogue_only_ratio_by_chapter
- dialogue_led_ratio_by_chapter
- short20_ratio_by_chapter
- short40_ratio_by_chapter
- one_sentence_ratio_by_chapter
- max_dialogue_only_run_by_chapter
- max_sawtooth_run_by_chapter
- reference_band_deviation_by_chapter
- serial_dialogue_fail_chapters

任一 `serial_dialogue_fail_chapters` 非空：窗口FAIL。

## 八、长度门禁与P0的联锁

章节体量门禁不得独立导致“多写对白最便宜”的错误激励。

任何为了补足字数而修改正文：
1. 先通过长度复算；
2. 再强制重跑该章完整机器P0；
3. 再复算受影响10章窗口趋势；
4. 然后才能回Strong QA。

禁止“长度补强后只做人工delta P0”。

## 九、自动段落重排限制

自动reflow只能作为候选修复工具，不能作为P0 PASS证据。

禁止：
- 只删空行；
- 把不同说话人的台词机械拼段；
- 把短句改成逗号链；
- 为降低对白比例批量塞天气、喝水、看窗外、指尖微顿、呼吸一滞等填充物。

正确修复是恢复原本被对白压扁的：
- 场景状态；
- 人物判断来源；
- 第三人称组织；
- 背景语境；
- 信息代价；
- 动作结果；
- 关系位置变化。

## 十、权威优先级

本补丁是对 `V2_2_PROSE_AUTHENTICITY_REAL_FAILURE_005` 和 `V2_2_BASE_SYNC_REAL_FAILURE_006` 的真实失败二次收口。

若旧规则允许“人工扫过即可PASS”、允许缺少段落量化指标、允许旧Blob证据继承、允许Strong QA读取Markdown PASS字符串晋级，以本补丁为准。

核心硬规则：

**流水账式对白绝对禁止。机器量化不能被省略。当前Blob没有P0证据，绝不能READY。**
