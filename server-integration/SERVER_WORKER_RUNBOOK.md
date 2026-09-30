# agy 本地操作手册（4.2.0）

从仓库根目录操作，先完成 [当前流程](../workflow/current/当前流程.md) 的立项与规划门禁。没有已批准项目和规划不得写候选章。

```bash
python3 -m scripts.novel_automation.agy_batch_intake calibrate
python3 -m scripts.novel_automation.agy_batch_intake prepare --project-id PROJECT_ID
python3 -m scripts.novel_automation.agy_author_session --project-id PROJECT_ID
```

作者命令每次生成一章，本批五次调用保持同一会话。失败稿和原始响应保存在仓库外恢复日志，不能进入正式 Git。完成五章后：

```bash
python3 -m scripts.novel_automation.agy_batch_intake review --project-id PROJECT_ID
python3 -m scripts.novel_automation.agy_batch_intake status --project-id PROJECT_ID
```

有审核问题时用原 findings 定向修订实际候选章，保持作者会话，再复审：

```bash
python3 -m scripts.novel_automation.agy_author_session --project-id PROJECT_ID --revise-chapter CH001 --instruction '对应审核问题和修订要求'
```

只观察已确认存在的运行句柄或状态；观察超时不等于模型失败，不得重复启动审核。最多三轮复审未通过需人工裁决；保留完整失败记录，不能改成 PASS。

PASS 后先展示三部分人审包（前情、五章逐章简介和实际字数、后五章规划），PushPlus 通知用户。取得明确批准后按批准请求格式记录原始批准及精确 SHA，再执行：

```bash
python3 -m scripts.novel_automation.agy_batch_intake approve --project-id PROJECT_ID
```

远端精确 blob 验证成功才允许下一批 prepare。没有明确批准不能创建批准记录。平台上传或发布另需授权。校准命令和 wrapper 字节变化时重新执行校准；修改质量政策后重建有效规则清单并重新验证。
