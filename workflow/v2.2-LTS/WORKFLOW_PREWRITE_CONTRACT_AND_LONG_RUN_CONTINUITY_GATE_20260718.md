# 写前合同与百万字连续性硬门禁

状态：MANDATORY_OVERLAY
生效范围：所有按v2.2-LTS继续生产的新章节；当前项目立即生效，旧项目在下一次续写时接入。

## 一、修复的实际失败

旧路径允许章节合同同时承担“待机器验证的输入”和“已经PASS的写作许可”，会形成循环依赖：机器要求合同先写PASS，合同又要求机器先验证。长篇生产还存在另一类风险：L0—L4、伏笔、认知、账本和周期审计虽已定义，但未在每章写前绑定当前版本，正常会话切换或状态变化后仍可能沿用旧上下文。

## 二、合同两阶段状态机

### 候选验证

新建或实质修改后的合同必须为：

- `status = CANDIDATE_PENDING_MACHINE_VALIDATION`
- `plan_alignment_status = PENDING_MACHINE_VALIDATION`，旧候选兼容值为`PASS_CANDIDATE_REQUIRES_RUNTIME`

运行`validate_prewrite_contract_gate.py`。候选检查PASS时：

- 只允许保存机器回执并晋级合同；
- `write_authorized`必须仍为`false`；
- 禁止生成正文。

### 写作授权

合同晋级后必须为：

- `status = READY_TO_WRITE`
- `plan_alignment_status = PASS`
- 绑定候选机器回执、候选合同Git Blob和内容指纹。

机器再次校验，确认回执PASS、候选Blob一致、当前内容指纹未变化，才可返回`write_authorized = true`。任何正文要求、情节任务、限制、线索或连续性绑定变化都会使旧回执失效。

## 三、每章写前必须绑定的权威状态

合同通过`continuity_bindings`绑定以下文件的精确路径和Git Blob：

1. `CURRENT.json`或项目入口定义的稳定活动路由；
2. 项目状态文件；
3. 作品总控；
4. 人工锁定规划；
5. 当前卷逐章计划；
6. 最新COMMITTED事务；
7. 最新章节事实账本；
8. 最新状态快照；
9. 覆盖目标章节的当前热状态；
10. 伏笔与谜题唯一权威；
11. 人物认知权限唯一权威；
12. 长篇周期证据注册表。

任一绑定Blob变化，旧合同不得继续写作，必须重新生成候选机器回执。

## 四、坑点、伏笔和人物认知

- 上一正式章账本中的`open_debts`必须完整进入下一章合同的`inherited_open_debts`。
- 遗漏任一未结因果、承诺、伤势、资源、关系、调查或伏笔债务时失败关闭。
- 合同引用的谜题/伏笔编号必须已存在于唯一伏笔库。
- `no_new_unregistered_truth`必须为true；禁止临近回收时临时发明唯一关键证据、幕后者、万能口供或新规则。
- 人物知情范围继续以人物认知权限文件为唯一权威；单章强QA负责判断正文是否越权使用信息。

## 五、百万字周期门禁

长篇周期注册表只保存机器证据指针，不复制剧情事实。

- 每5章：`LIGHT_CHECKPOINT`，除非同节点已生成更高等级资产；
- 每10章：`LOCAL_10_CHAPTER_AUDIT + STATE_SNAPSHOT`；
- 每卷末：`VOLUME_CONVERGENCE + FULL_RECOVERY_PACKAGE`；
- 每100章：`GLOBAL_100_CHAPTER_AUDIT + FULL_RECOVERY_PACKAGE`；
- 全书终章：最终读者承诺、开放伏笔、人物终态、世界尺度和因果闭环审计。

到达节点后，缺少当前章节范围的精确证据时，下一章合同禁止获得写作授权。

## 六、机器能防什么，不能假装防什么

机器可可靠阻断：陈旧状态、错误下一章、规划摘要或字数不匹配、漏继承已登记债务、引用不存在的伏笔、热状态窗口不覆盖、周期审计缺失、合同校验后被静默修改。

机器不能仅靠字符串比较保证所有文学语义零幻觉。人物动机、隐含因果、伏笔是否自然兑现、前后情感是否成立，仍由`CHAPTER_STRONG_QA`、ARC审计、10章审计和100章审计结合正文判断。不得把机器PASS宣传为“绝不会乱写”。

## 七、错误码

- `PREWRITE_CONTRACT_CANDIDATE_INVALID`
- `PREWRITE_RECEIPT_MISSING_OR_STALE`
- `CONTINUITY_BINDING_STALE`
- `OPEN_DEBT_INHERITANCE_MISSING`
- `UNREGISTERED_FORESHADOW_REFERENCE`
- `HOT_STATE_WINDOW_MISS`
- `LONG_RUN_CYCLE_EVIDENCE_MISSING`
- `WRITE_AUTHORIZATION_FALSE`

## 八、执行文件

- 配置：`workflow/v2.2-LTS/PREWRITE_CONTRACT_AND_LONG_RUN_GATE.json`
- 运行时：`scripts/novel_quality_runtime/validate_prewrite_contract_gate.py`
- 回归测试：`scripts/novel_quality_runtime/test_prewrite_contract_gate_long_run.py`
- CI：`.github/workflows/prewrite-contract-and-long-run-validation.yml`
