# 拆书任务 5N 固定格式与服务器执行契约

## 1. 唯一任务入口

所有新拆书任务统一写入：

`sample-orchestrations/pending/<TASK_ID>.json`

任务格式固定为 `schema_version: 2.1`，并由以下文件约束：

- Schema：`server-integration/schemas/teardown-5n-task.schema.json`
- 唯一解析器：`scripts/novel_teardown_5n_task.py`
- 父任务执行器：`scripts/novel_git_teardown_5n_orchestrator.py`

普通 `sample-requests/pending/` 文件只能由标准5N父任务生成，不能再把临时字段直接塞进普通下载任务。

## 2. 5N规则的正确含义

5N按**每个方向独立计算**：

- 每个方向声明 `required_effective_books=N`；
- 该方向必须提供恰好 `5×N` 本有序候选；
- 候选按 `rank=1...5N` 顺序尝试；
- 该方向成功获得并完成拆解N本后立即停止；
- 不同方向的N可以不同；
- 其他方向的超额成功不能抵消当前方向缺口；
- 所有方向都达到各自N值，父任务才算完成。

例如：

- 方向A需要3本，必须提供15本候选；
- 方向B需要2本，必须提供10本候选；
- 方向C需要1本，必须提供5本候选；
- 总候选30本，总最低有效拆书6本。

## 3. 有效拆书定义

一本书只有同时满足以下条件才计入方向配额：

1. 书名与作者身份核验通过；
2. 来源合法、公开或已获用户授权；
3. 未绕过付费、登录、验证码、DRM或反爬；
4. 达到方向要求的 `material_scope`；
5. 已生成仓库可读的Packet或授权全文材料；
6. 已完成 `required_teardown_fields` 指定的逐本深度拆解；
7. `quality_status=effective`；
8. `teardown_validation_status=passed`；
9. `kb_merge_eligible=true`；
10. Packet与拆解结果已推送远端且网页端可读取。

只有简介、书单、元数据、网页摘要或“下载成功但未拆解”均不计数。

## 4. 服务器解析命令

校验任务：

```bash
python3 scripts/novel_teardown_5n_task.py \
  sample-orchestrations/pending/<TASK_ID>.json
```

查看各方向N值、5N候选数与总门槛：

```bash
python3 scripts/novel_teardown_5n_task.py \
  sample-orchestrations/pending/<TASK_ID>.json --summary
```

生成某方向的普通下载/拆解子任务：

```bash
python3 scripts/novel_teardown_5n_task.py \
  sample-orchestrations/pending/<TASK_ID>.json \
  --emit-child D01 \
  > sample-requests/pending/<TASK_ID>-D01.json
```

子任务中的：

- `min_effective_samples` = 该方向N；
- `max_attempts` = 该方向5N；
- `books` = 按rank排列的5N本候选。

## 5. 标准执行流程

1. 扫描 `sample-orchestrations/pending/*.json`；
2. 用唯一解析器校验2.1格式及每方向候选数是否等于5N；
3. 按方向数组顺序执行；
4. 为当前方向生成普通子任务；
5. 下载worker按rank顺序合法尝试候选；
6. 每成功一本，生成Packet并完成逐本拆解与校验；
7. 当前方向有效数达到N后停止剩余候选；
8. 进入下一方向；
9. 所有方向达到各自N值后，父任务标记 `completed`；
10. 某方向5N本候选耗尽仍不足N本，父任务标记 `manual_material_required`，并列出该方向缺口及未成功的书名、作者。

## 6. 父任务结果格式

结果统一写入：

`sample-orchestrations/results/<TASK_ID>/status.json`

每个方向至少记录：

```json
{
  "direction_id": "D01",
  "status": "running",
  "required_effective_books": 3,
  "candidate_count": 15,
  "attempted_candidate_count": 7,
  "effective_book_count": 2,
  "remaining_effective_books": 1,
  "effective_books": [
    {
      "title": "书名",
      "author": "作者",
      "packet_path": "...",
      "teardown_path": "..."
    }
  ]
}
```

## 7. 成功公式

```text
DIRECTION_CANDIDATES_i = 5 × REQUIRED_EFFECTIVE_i
TOTAL_CANDIDATES = Σ DIRECTION_CANDIDATES_i
TOTAL_REQUIRED_EFFECTIVE = Σ REQUIRED_EFFECTIVE_i
DIRECTION_PASS_i = EFFECTIVE_i >= REQUIRED_EFFECTIVE_i
TASK_COMPLETED = EVERY_DIRECTION_PASS
```

以下情况不得标记完成：

- 总有效数量达到，但某个方向仍有缺口；
- 下载成功但没有有效拆书；
- 只有简介、元数据或网页摘要；
- 拆书结果未通过校验；
- Packet或拆书结果未推送、网页端不可读；
- 用其他方向样本抵消当前方向；
- 任务不是2.1固定格式；
- 任一方向候选数不等于该方向5N。

## 8. 新任务上传要求

创建任务时必须：

- 先定义若干独立研究方向；
- 为每个方向明确 `required_effective_books`；
- 按该值提供恰好5N本候选；
- 每本写明书名、作者、平台、排序和来源授权状态；
- 明确方向职责、研究问题、材料范围和拆解字段；
- 本地校验通过后再提交远端。

旧格式任务必须迁移成2.1，服务器脚本以后只按固定格式解析。
