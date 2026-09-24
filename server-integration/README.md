# 服务器集成说明（4.2.0）

本目录定义服务器侧运行、审核与历史兼容契约。

## 当前章节生产入口

4.2.0 不再使用 Git production branch 作为网页到服务器的候选正文传输，也不再用 Git polling/autowatch 触发章节审核。

当前唯一正常 Web-origin 章节路径：

**Web ChatGPT → Remote Desktop Commander 直接上传五章 → 服务器本地 review workspace → 确定性检查 → context-isolated GPT-6 Luna/max → PASS 后正式化 → commit/push origin/main → 精确 blob 校验。**

当前入口：

`scripts/novel_automation/server_batch_intake.py`

当前策略：

`workflow/current/WEB_SERVER_BATCH_POLICY.json`

## Web-origin 执行权

用户在网页 ChatGPT 启动或续写小说时：

- 网页负责故事规划、正文创作和正文修改；
- 网页每写完一章先完成轻量自检，PASS 后才进入下一章；
- 五章必须在同一网页生产上下文中连续完成；
- 第五章自检 PASS 后，网页一次性通过 DRC 写入服务器 review workspace；
- 网页不能在服务器 PASS 前把候选正文写入 Git；
- 服务器没有故事方向决策权，也不得自行修改正文。

项目动态状态唯一权威仍是 `工程元数据/PROJECT_STATE.json`。
## 五章服务器批次

`prepare` 从当前 `origin/main` 建立该小说唯一受管 review workspace，并记录：

- 项目 ID；
- 项目路径；
- `base_main_commit`；
- 当前 `server_approved_until`；
- 本批精确期望的五章范围。

网页随后上传五章草稿和 `工程元数据/WEB_BATCH_PACKAGE.json`。每章包必须包含：

- chapter；
- draft_ref；
- title；
- `web_self_check.result=PASS`；
- `web_self_check.completed_before_advance=true`；
- fact_delta。

网页自检声明只证明网页按顺序完成了作者侧检查；它不是正式质量 PASS，不替代服务器审核。

## 服务器审核

`review` 先做确定性检查。任何机器 HARD 问题都在模型调用前返回。

机器检查通过后，每五章调用一次 context-isolated GPT-6 Luna，reasoning effort = max。审核器只读，不得修改正文。

如果结果为 `REVISION_REQUIRED`：

- Git 不写入候选正文；
- 网页根据 findings 在同一 review workspace 定点修改；
- 服务器重新计算精确正文哈希并复查；
- targeted recheck 最多三轮，随后转人工裁决。
## PASS 与 Git 原子收口

服务器强审 PASS 后才允许：

1. 把五章候选复制为正式正文；
2. 合并五章 fact_delta 到长期记忆；
3. 更新 PROJECT_STATE；
4. 为每章写 `evidence/CHxxx/SERVER_CHAPTER_REVIEW_RESULT.json`；
5. 写批次审核证据；
6. 将该项目本批改动作为一个 commit；
7. push `HEAD:main`；
8. fetch `origin/main` 并确认远端就是批准 commit；
9. 对五章正式正文逐一验证 Git blob 与审核时 SHA256 完全一致。

成功结果必须同时满足：

- 五份章节结果全部 `PASS`；
- 批次状态 `PASS_AND_PUSHED`；
- `origin_main_verified=true`；
- 每章最终 Git blob 与服务器审核字节一致。

缺任何一项，网页都不能继续下一批。

## 已停用的旧控制平面

以下旧架构只为历史解释保留，不是当前生产入口：

- registered production branch candidate transport；
- GitHub Git Data API Web batch upload；
- novel production branch polling/autowatch；
- parallel branch supervisor；
- Web semantic review queue / WEB_REVIEW_QUEUE；
- candidate branch 与服务器 branch 的批次 SHA 对账。
旧 systemd 单元必须保持 disabled/inactive。可使用：

`python3 server-integration/runtime/verify_parallel_control_plane.py`

验证停用状态。历史安装脚本 `server-integration/install_parallel_control_plane.sh` 现在是单向 deactivation 命令，不能重新启用旧拓扑。

## 其他服务器能力

样本资料处理、平台草稿箱上传等能力与章节五章审核是不同授权域。它们不得借章节审核授权自动执行。

草稿箱上传仍必须满足对应账号、作者身份、书籍 ID、精确正式 blob 集和上传授权；上传草稿箱不等于公开发布。

## 安全与真实性

服务器不得：

- 在审核 PASS 前提交候选正文；
- 强推 Git；
- 伪造模型、服务器、真人或平台执行证据；
- 将 Web 自检声明冒充服务器强审；
- 在 Web-origin 会话自行改写正文或决定故事方向；
- 将状态卡、回执或 registry 当成独立动态项目状态；
- 未经授权公开发布小说。

正文或标题一旦作为正式字节进入 `origin/main`，后续任何修改都必须重新经过 exact-byte 服务器检查和独立审核。
