# 样本候选池5N机器门禁补丁（2026-07-23）

协议名：`SAMPLE_SELECTION_5N_MACHINE_GATE`

状态：`MANDATORY_OVERLAY / FAIL_CLOSED`

## 目标

防止执行者只记住最终所需样本数，却遗漏每个方向必须提供 `5 × N` 个候选的硬规则；防止用文字声明“已按流程”代替可验证证据。

## 唯一适用位置

`SAMPLE_COVERAGE_CHECK → SAMPLE_SELECTION_REQUEST → SAMPLE_SELECTION_5N_MACHINE_GATE → 向用户展示候选书单 → BLOCKED_PENDING_HUMAN_SAMPLE_UPLOAD`

未取得 `SAMPLE_SELECTION_GATE_RECEIPT.status=PASS` 时：

- 不得向用户展示正式下载清单；
- 不得进入 `BLOCKED_PENDING_HUMAN_SAMPLE_UPLOAD`；
- 不得以“主推荐+少量替换”代替5N候选池；
- 不得用聊天文字、Markdown表格或人工自称通过代替机器回执。

## 输入产物

结构化文件必须符合 `SAMPLE_SELECTION_5N_GATE.schema.json`，至少包含：

- workflow_version；
- protocol_id；
- ruleset_load_receipt；
- candidate_multiplier，固定为5；
- directions[]；
- 每个方向的 required_samples、required_candidate_count、candidates[]；
- 每本候选的 title、author、selection_reason、dedup_status；
- declared_total_required_samples；
- declared_total_required_candidates。

## 硬门禁

对每个方向分别计算，不允许只校验总数：

`required_candidate_count = required_samples × 5`

并检查：

1. 每个方向唯一候选数不少于 required_candidate_count；
2. 同一方向内书名+作者去重后仍满足5N；
3. 跨方向重复样本直接失败，不得重复计数；
4. title、author、selection_reason 均非空；
5. dedup_status 必须为 CHECKED 或 PASS；
6. ruleset_load_receipt.status 必须为 PASS；
7. ruleset_load_receipt.loaded_rules 必须包含本协议；
8. 声明总数必须等于逐方向计算结果；
9. 回执必须绑定输入文件 SHA256。

任一失败返回 `SAMPLE_SELECTION_CANDIDATE_POOL_INSUFFICIENT` 或对应错误码，并保持流程阻断。

## 机器回执

输出 `SAMPLE_SELECTION_GATE_RECEIPT.json`：

- status：PASS / FAIL；
- protocol_id；
- input_path；
- input_sha256；
- expected_total_candidates；
- actual_total_candidates；
- actual_global_unique_candidates；
- direction_results[]；
- errors[]；
- validated_at。

只有 PASS 回执可授权向用户展示书单。

## 执行前规则加载回执

每次任务必须先生成或引用规则加载回执，至少记录：

- workflow_version；
- status=PASS；
- loaded_rules[]；
- ruleset_files[]及其SHA256；
- task_scope；
- generated_at。

未加载本协议、基础 `SAMPLE_SELECTION_REQUEST`、当前 `PROTOCOL_INDEX.json` 和 `EFFECTIVE_RULESET.json` 时，5N门禁直接失败。

## 本地验证为权威执行方式

本门禁不要求 GitHub Actions 才能授权合并。标准验证方式为：

`python scripts/novel_quality_runtime/run_sample_selection_5n_local_gate.py --receipt <LOCAL_RECEIPT_PATH>`

本地验证必须同时完成：

1. 7组正反回归测试；
2. Python 编译与导入检查；
3. 协议索引、有效规则集、Schema、绑定Overlay的JSON解析；
4. 校验器、测试和本地入口文件指纹记录；
5. 若存在正式候选请求，则对该精确请求生成 SHA256 绑定回执；
6. 保存 `SAMPLE_SELECTION_5N_LOCAL_VALIDATION_RECEIPT.json`。

只有本地回执 `status=PASS` 且人工 diff 审查确认未覆盖或回退其他规则时，才允许合并。GitHub Actions 可作为额外独立复核，但不得因免费额度、付款、预算或运行器不可用而成为唯一授权来源。

## 与现有流程去重

- `SAMPLE_COVERAGE_CHECK` 继续决定每个方向需要补多少本N；
- `SAMPLE_SELECTION_REQUEST` 继续负责选书质量、相关性和用户上传说明；
- 本补丁只验证候选数量、字段完整性、去重状态、规则加载证据和内容指纹；
- `SAMPLE_DEDUP_CHECK` 在上传后继续执行正文指纹级去重，本门禁不替代上传后去重；
- `MARKET_SAMPLE_TEARDOWN` 职责不变。

## 回归测试最低集合

1. N=3，仅5个候选 → FAIL；
2. 总数满足但某方向不足 → FAIL；
3. 同方向重复导致唯一候选不足 → FAIL；
4. 跨方向重复 → FAIL；
5. 缺作者或入选理由 → FAIL；
6. 缺规则加载回执 → FAIL；
7. 15+10+5且字段完整 → PASS。
