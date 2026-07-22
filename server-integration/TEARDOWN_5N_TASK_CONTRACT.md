# 拆书任务 5N 固定格式与服务器执行契约

## 1. 唯一任务入口

以后所有新拆书任务统一写入：

`sample-orchestrations/pending/<TASK_ID>.json`

任务文件必须通过：

`server-integration/schemas/teardown-5n-task.schema.json`

服务器脚本不得自行猜测字段、兼容临时字段或直接解析旧式 `sample-requests/pending/` 父任务。普通 `sample-requests` 只能由5N编排器从标准父任务生成。

## 2. 5N规则

5N的固定含义：

- N = 本次拆书研究方向数量，由 `directions` 数组长度决定；
- 每个方向必须恰好提供5本候选书；
- 5本候选按 `rank=1..5` 顺序尝试；
- 每个方向只要求成功1本有效拆书；
- 某方向成功后立即停止尝试该方向剩余候选；
- 方向之间完全独立，其他方向的超额成功不能抵消当前方向失败；
- 所有N个方向均成功1本，父任务才可标记 `completed`；
- 因此总候选数固定为 `5 × N`，总最低有效拆书数固定为 `N`。

## 3. 有效拆书定义

一本候选书只有同时满足以下条件，才算该方向成功：

1. 书名与作者身份核验通过；
2. 来源合法、公开或已获用户授权；
3. 未绕过付费、登录、验证码、DRM或反爬；
4. 达到方向要求的 `material_scope`；
5. 已生成仓库可读的Packet或授权全文材料；
6. 已完成方向要求的逐本深度拆解字段；
7. `teardown_validation_status=passed`；
8. `kb_merge_eligible=true`；
9. Packet和拆书结果已推送到远端；
10. 网页端可以读取。只有简介、书单、元数据或网页摘要不算有效拆书。

## 4. 服务器统一解析器

所有监听器、编排器和拆书执行脚本必须调用：

`scripts/novel_teardown_5n_task.py`

不得在不同脚本中复制一套独立JSON解析逻辑。

### 校验任务

```bash
python3 scripts/novel_teardown_5n_task.py \
  sample-orchestrations/pending/<TASK_ID>.json
```

通过时输出：

```text
PASS <TASK_ID>: N directions, 5N candidates, require N effective teardowns
```

格式错误退出码为2，服务器必须停止该任务，不得带病执行。

### 查看归一化摘要

```bash
python3 scripts/novel_teardown_5n_task.py \
  sample-orchestrations/pending/<TASK_ID>.json \
  --summary
```

### 为某方向生成普通下载/拆书子任务

```bash
python3 scripts/novel_teardown_5n_task.py \
  sample-orchestrations/pending/<TASK_ID>.json \
  --emit-child D01 \
  > sample-requests/pending/<TASK_ID>-D01.json
```

生成的子任务保持现有 `sample-request.schema.json` 1.2格式，因此现有下载worker可以继续执行。

## 5. 标准服务器执行流程

服务器监听器每轮按以下顺序执行：

1. 扫描 `sample-orchestrations/pending/*.json`；
2. 使用统一解析器校验任务；
3. 读取 `directions`，按数组顺序逐方向处理；
4. 每个方向按候选 `rank=1..5` 顺序尝试；
5. 生成普通子任务到 `sample-requests/pending/<TASK_ID>-<DIRECTION_ID>.json`；
6. 下载worker合法获取材料并生成Packet；
7. 拆书worker按 `required_teardown_fields` 输出逐本拆解；
8. 校验拆解结果；
9. 当前方向出现第一本有效样本后，标记该方向完成并停止剩余候选；
10. 进入下一方向；
11. 所有方向完成后，父任务才写 `completed`；
12. 任一方向5本全部失败，父任务写 `manual_material_required`，并列出该方向5本书名和作者。

## 6. 父任务结果位置

统一写入：

`sample-orchestrations/results/<TASK_ID>/status.json`

父状态至少包含：

```json
{
  "schema_version": "2.0",
  "task_type": "novel_teardown_5n_result",
  "task_id": "...",
  "status": "running",
  "direction_count": 3,
  "candidate_count": 15,
  "required_effective_count": 3,
  "completed_direction_count": 1,
  "directions": [
    {
      "direction_id": "D01",
      "status": "completed",
      "attempted_candidate_count": 2,
      "effective_book_count": 1,
      "effective_title": "...",
      "effective_author": "...",
      "packet_path": "...",
      "teardown_path": "..."
    }
  ]
}
```

## 7. 任务成功公式

```text
TOTAL_CANDIDATES = DIRECTION_COUNT × 5
REQUIRED_EFFECTIVE = DIRECTION_COUNT
TASK_COMPLETED = EVERY_DIRECTION_HAS_EXACTLY_ONE_EFFECTIVE_TEARDOWN
```

以下情况不得标记完成：

- 总成功数量够了，但有方向为0；
- 只下载成功，未完成拆书；
- 只有简介或元数据；
- 拆书结果未通过校验；
- 结果未推送或网页端不可读；
- 某方向用其他方向样本代替；
- 任务文件不是2.0固定格式。

## 8. 新任务上传要求

Web ChatGPT或Server Codex创建拆书任务时，必须：

- 先确定N个独立研究方向；
- 每方向提供5本候选；
- 每本都写成明确的书名和作者；
- 明确每个方向的功能职责和拆解字段；
- 使用示例模板：`sample-orchestrations/examples/teardown-5n-task.example.json`；
- 校验通过后才提交远端。

旧格式任务需要迁移成2.0后再继续执行，不允许继续扩展旧格式。
