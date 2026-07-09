# v2.2-LTS 强制同步：007对白页面硬门禁中央注册

patch_id: V2_2_DIALOGUE_VISUAL_GATE_REGISTRY_SYNC_008
status: MANDATORY_OVERLAY
version_upgrade_reason: BASE_OVERLAY_SYNC_GAP_PREVENTION
priority: SAME_AS_007
paired_patch: V2_2_DIALOGUE_VISUAL_ABSOLUTE_HARD_GATE_REAL_FAILURE_007

## 一、章节合同字段增量

`CHAPTER_FUNCTION_AND_CONTRACT` 合并模板强制新增：

```yaml
# P0对白/页面质感硬门禁计划
prose_reference_band_ref:
serial_dialogue_absolute_prohibition: true
dialogue_density_risk: LOW | MEDIUM | HIGH
transcript_mode_risk: LOW | MEDIUM | HIGH
expected_dialogue_scene_function:
dense_dialogue_exception: NONE | REQUESTED
exception_scope_chapter:
exception_scope_paragraph_start:
exception_scope_paragraph_end:
exception_scene_function:
exception_power_or_action_change_reason:
```

规则：
- `serial_dialogue_absolute_prohibition` 必须为true；不存在关闭选项。
- `dense_dialogue_exception`只能覆盖8—9段连续纯对白的位置级候选，不得覆盖10段以上绝对失败。
- 例外不得继承其他章节、参考章或前一ARC。

## 二、中央章节级错误码新增

必须注册：

- SERIAL_DIALOGUE_ABSOLUTE_FAIL（流水账式对白绝对失败）
- CHAT_LOG_PAGE_TEXTURE（聊天记录化页面）
- DIALOGUE_PAGE_DOMINANCE（对白页面占领）
- SAWTOOTH_SHORT_PARAGRAPH_PAGE（锯齿式短段页面）
- STALE_P0_EVIDENCE（P0证据对应旧Blob）
- P0_METRIC_MANIFEST_MISSING（P0量化清单缺失）
- READY_PROMOTION_WITHOUT_CURRENT_P0_MANIFEST（无当前P0清单晋级）
- DENSE_DIALOGUE_EXCEPTION_SCOPE_INVALID（密集对白例外范围无效）
- POST_P0_BODY_EDIT_INVALIDATION_REQUIRED（P0后正文改动未失效重算）

## 三、中央10章趋势错误码新增

必须注册：

- SERIAL_DIALOGUE_CLUSTER（流水账式对白集群）
- CHAT_LOG_TEXTURE_DRIFT（聊天记录页感漂移）
- PROSE_REFERENCE_BAND_DRIFT（正文参考带漂移）
- SAWTOOTH_PAGE_CLUSTER（锯齿式短段页面集群）
- STALE_WINDOW_PROSE_EVIDENCE（窗口正文证据过期）

## 四、职责矩阵同步

`单章正文真实感`：
- CRITIC：主责语义诊断、正文级返修；
- MACHINE_P0_DIALOGUE_VISUAL_GATE：主责可计算对白占领、短段链、锯齿页、参考带偏移、Blob证据；
- CHAPTER_STRONG_QA：不得重复猜测指标，必须验证机器P0清单当前有效；
- READY_PROMOTION_VALIDATOR：主责当前Blob与P0 manifest绑定，阻止人工PASS文本晋级。

`10章正文趋势`：
- LOCAL_10_CHAPTER_AUDIT：语义/风格趋势判断；
- MACHINE_P0_WINDOW_METRICS：当前Blob量化趋势；
- 两者必须同时PASS。

## 五、上传/晋级门禁同步

中央上传门禁新增不可缺省前置：

```yaml
p0_machine_manifest_ref:
p0_manifest_result: PASS
p0_manifest_blob_coverage: CURRENT_COMPLETE
p0_absolute_failures: []
p0_mandatory_body_review_chapters: []
p0_stale_blob_chapters: []
p0_missing_metric_chapters: []
ready_promotion_validator_result: PASS
```

任一字段缺失，不解释为默认PASS，而解释为：

`P0_METRIC_MANIFEST_MISSING`

上传状态：

`NOT_READY`

## 六、正文改动失效规则

任何formal正文Blob SHA变化：

1. 该章旧P0 machine manifest记录失效；
2. 该章旧Strong QA P0结果失效；
3. 受影响LOCAL_10_CHAPTER_AUDIT的正文趋势量化证据失效；
4. 若项目已READY，则相关READY窗口撤销；
5. 必须完整重跑机器P0，不允许只做人工delta review恢复。

这条规则适用于：
- 补字；
- 改标题以外的正文修改；
- 段落重排；
- 对白合并；
- 新增有效后果；
- 去AI味改写；
- 旧稿回修。

## 七、LTS自审新增必答问题

MATERIAL_GAP_CHECK / LTS自审必须回答：

1. 当前P0 PASS是否存在逐章current blob SHA机器清单？
2. 是否有任何Markdown PASS没有对应机器证据？
3. 是否有正文改动发生在P0之后但未完整重跑机器P0？
4. 是否存在位置级例外被当作章节/窗口/全书模板继承？
5. 是否只统计dialogue_only而未统计dialogue_led和sawtooth run？
6. READY是否经过current-blob promotion validator，而非直接修改状态字段？

任一YES/NO答案暴露缺口，不得输出 `NO_MATERIAL_OPTIMIZATION_FOUND`。

## 八、权威声明

007与008是一对不可拆分mandatory overlays：
- 007定义绝对失败、量化门禁、Blob绑定和晋级锁；
- 008同步基础合同字段、中央错误码、职责矩阵、10章趋势和上传门禁。

读取v2.2-LTS时必须同时加载005、006、007、008；若基础Bundle或旧audit模板与之冲突，以007/008为准。
