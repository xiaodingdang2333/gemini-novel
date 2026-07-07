# Novels

每本小说一个独立目录。

新书建立工程后，应在根目录 `CURRENT.json` 的 `novels` 注册表登记：

- project path
- workflow version
- formal_until
- current_volume
- current_arc
- current_hot_state
- latest_commit_id/status
- next_action

后续跨会话继续旧小说时，先读 `CURRENT.json` 找到项目，再执行 `LOCAL_PROJECT_RECOVERY` / `COMMIT_RECOVERY` / `MILLION_WORD_RESUME`。
