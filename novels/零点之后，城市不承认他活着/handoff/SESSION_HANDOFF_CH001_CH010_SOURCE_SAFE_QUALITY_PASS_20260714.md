# 会话交接：CH001—CH010 来源安全与质量通过

- 项目：《零点之后，城市不承认他活着》
- 旧书名：《夜班户籍员：我给非人办身份证》
- 分支：`chatgpt/night-record-erasure-rewrite-20260714`
- 完成范围：CH001—CH010
- 结果：`SOURCE_SAFE_QUALITY_PASS`

## 已通过门禁

1. exact-blob 来源污染审计：PASS。
2. 章节体量：十章均不少于 3200 个非空白正文字符。
3. P0 正文真实感、对白与视觉硬门禁：PASS。
4. 数字与口径连续性：PASS。
5. Creative Craft 架构、人物关系、情绪与连续性复核：PASS。
6. Strong QA：PASS。
7. 本地十章趋势审计：PASS。

## 强制边界

- 本范围通过不等于整本可上传。
- CH011—CH048 旧正文继续隔离，必须按新核心逐章重写。
- CH049 及后续新章节继续阻断。
- 旧书全部 READY、QA 和上传凭据不得复用。

## 下一会话动作

新会话先读取 `CURRENT.json`，再执行：

`OPEN_NEW_CHAT_AND_REWRITE_CH011_CH020_FROM_SOURCE_SAFE_CONTRACT`

完成 CH011—CH020 全部质量门禁后再次要求会话轮换。
