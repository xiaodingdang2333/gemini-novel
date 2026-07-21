# 短故事拆书与市场研究库

状态：`PILOT RESEARCH`

## 目标

本库用于研究当前短故事的题材、包装、开篇、节拍、情绪、反转、结尾和语言规律，并与用户自己的真实投稿结果交叉验证。

本库不用于保存或复制某一本作品的完整剧情骨架，也不把单书特征直接升级为写作模板。

## 样本类别

- `A_CURRENT_HITS`：当前高表现作品；
- `B_RISING`：近期上升、新上榜或快速增长作品；
- `C_PLATFORM_GUIDANCE`：平台官方指南、征稿和示范案例；
- `D_INTERNAL_RESULTS`：用户自己的原稿、修改稿、签约和推荐结果；
- `E_LOW_SIGNAL_COMPARISON`：公开可见但表现弱或早停的辅助对照，不能标记为签约失败。

## 平台范围

优先：番茄短故事。

辅助：七猫、知乎盐言、小红书作者讨论及其他公开合法可访问渠道。不同平台的结果不得直接混算，必须标记平台语境。

## 目录规划

```text
short-story-research/
├── README.md
├── SAMPLE_SCHEMA.json
├── SOURCE_REGISTRY.json
├── MARKET_SNAPSHOTS/
├── samples/
│   ├── fanqie/
│   ├── qimao/
│   ├── zhihu-yanyan/
│   ├── creator-community/
│   └── internal/
├── analyses/
│   ├── titles-and-leads/
│   ├── openings/
│   ├── beat-maps/
│   ├── emotion-curves/
│   ├── reversals/
│   ├── endings/
│   └── prose/
├── cross-sample-findings/
└── contamination-baselines/
```

Git 不保存空目录；首次写入样本时按上述结构创建。

## 每篇必拆字段

1. 市场与来源信息；
2. 标题和导语承诺；
3. 前100/300/500字功能；
4. 主角欲望、损失、主动选择；
5. 全文百分比节拍；
6. 读者/角色/客观真相的信息差；
7. 每次反转的铺垫、公平性和后果；
8. 情绪曲线与现实状态兑现；
9. 结尾的事件、关系、利益和情绪结算；
10. 句长、对话、叙述距离、模板词和人物声线；
11. 可迁移的跨样本机制；
12. 不得复用的专属元素和来源风险。

## 证据分级

- `E4_INTERNAL_CONTROLLED_RESULT`：内部受控实验；
- `E3_INTERNAL_OBSERVED_RESULT`：内部真实结果但有混杂变量；
- `E2_PLATFORM_OFFICIAL`：平台官方规则、指南或活动；
- `E1_PUBLIC_MARKET_OBSERVATION`：公开榜单、作品和作者社区观察；
- `E0_HYPOTHESIS`：尚无结果支持的假设。

只有跨多篇重复出现且不依赖单书专属剧情的结论，才能写入 `cross-sample-findings`。

## 版权与来源隔离

- 未获授权的作品不保存完整正文；
- 保存链接、元数据、结构化分析、必要的极短引用和内容指纹；
- 不复用专名、承重关系、开篇事件链、独特反转序列或标志性场景；
- 新故事立项前必须对照污染基线。

## 第一阶段任务

1. 纳入三篇原稿与三篇通过稿，做版本差异审计；
2. 建立当前市场快照；
3. 收集约30篇种子样本；
4. 提炼仅供下一批四篇试验使用的临时发现；
5. 等签约和推荐结果回写后再校准。