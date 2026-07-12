# 网页女频新书分支集成报告

- 集成分支：`codex/integrate-web-newbook-female-20260712`
- 来源：`origin/web-newbook-female-20260710`
- 基线：最新 `main` 的 `55d132d`
- 合并提交：`8ca75c3`

## 结论

分支中的项目、研究、候选修复和历史证据已完整保留；候选运行时已迁入
`scripts/novel_quality_runtime/`，并由 `workflow/v2.2-LTS/EFFECTIVE_RULESET.json`
作为唯一可执行规则闭包。候选目录仍只保留为审计证据，不再是运行入口。

《夜班户籍员：我给非人办身份证》没有重写任何已存在正文。CH001—CH003 的
精确 blob 和人工批准回执已保留；CH001—CH010 已在 canonical runtime 下重绑并
重新验证通过。项目正文可从 CH011 恢复；番茄建书/草稿上传仍被独立的
`PUBLICATION_SETUP_RECEIPT` 复核门禁阻止。

## 已落地的核心修复

- 有效规则集、协议绑定、质量晋升模型、样本/终稿政策均有机器可读 canonical 文件。
- 规则集闭包包含服务器代写、样本和上传 schema；哈希不符即 fail closed。
- 项目布局由 `工程元数据/PROJECT_LAYOUT.json` 决定，正文目录和文件名不再硬编码为
  `formal/CHxxx`。
- 质量注册表的 length、P0 numeric、P0 semantic、surface、Strong QA 均要求绑定
  exact current blob；holistic READY 不信任 Markdown 的“通过”或自由 boolean。
- 生产预检与发布预检分层：未完成的封面/平台建书回执只阻止上传，不阻止正文修订。
- 服务器代写 schema 增加分支、基线提交、路由、正式章数、规则集、注册表、布局的
  精确 pin；服务器实际 worker 同步加入校验，过期请求拒绝执行。
- 样本来源的 `legal_access_basis` 与 `automation_allowed` 分离，后者不再能充当合法依据。
- sample worker 增加 15 分钟租约恢复和异常终态回写，防止任务中断后长期停在 `running`。
- `CURRENT.json` 中原先无范围的 E2E 写作许可改成按项目限定，避免泄漏到其他书。

## 验证

已通过：

```text
validate_effective_ruleset_preflight.py                    PASS (26 files)
validate_project_production_preflight.py                  PASS
chapter_metrics_gate.py CH001-CH010                       PASS_NUMERIC_ONLY
validate_ready_promotion_holistic.py CH001-CH010          PASS
selftest_canonical.py                                    PASS (6 negative cases)
python -m py_compile (canonical runtime + deployed workers) PASS
```

负向覆盖包括：规则集哈希失配、正文 blob 失配、未受控 forward-risk、标题混入正文字数、
将 automation flag 当作法律依据，以及缺失服务器代写 state pins。

## 当前恢复点

- 项目：`night-registrar-001`
- 正文可信边界：CH001—CH010
- 下一章：CH011
- 正文状态：允许继续，必须按 canonical contract → critic → exact-blob gates → transaction 执行。
- 发布状态：`BLOCKED_PENDING_PUBLICATION_SETUP_RECEIPT_REVALIDATION`
- 默认策略：仅草稿上传，绝不自动发布。

## 未伪造的边界

CH011—CH019 分支正文被保留为后续材料，尚未重新绑定到 canonical quality registry，
不得当作正式可上传章节。服务器 worker 的部署源位于 `/home/admin/ai/scripts/`；本次
已同步其布局、证据 pin、样本合法性和超时恢复逻辑，主仓库只记录协议与 schema。
