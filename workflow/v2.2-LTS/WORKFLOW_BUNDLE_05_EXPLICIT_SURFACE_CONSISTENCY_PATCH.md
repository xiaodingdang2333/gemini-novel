# v2.2-LTS 强制补丁：显性表层一致性与低级错误硬门禁

patch_id: V2_2_EXPLICIT_SURFACE_CONSISTENCY_REAL_FAILURE_004
status: MANDATORY_OVERLAY
version_upgrade_reason: REAL_FAILURE_CASE
new_workflow_node: NO

## 真实失败案例

项目：《离婚当天，我接手了他的烂尾楼》CH001—CH010。

在长度、钩子、段落呼吸、CRITIC与CHAPTER_STRONG_QA均曾判PASS后，人工阅读仍发现：
- 引号内明确文本的字符数误报；
- 多个短语被误称为“几个字”；
- 列表/人数差额比较基准不明确；
- 四份合同被后文按三份顺序描述，导致证据编号关系混乱；
- “标题是。《……》”“第一句话是。”等显性标点和句法错误。

failure_class: EXPLICIT_SURFACE_CONSISTENCY_MISS
root_cause: 原强QA偏重剧情、人物、数字大口径、章节功能和AI模式，缺少对正文中“作者自己写出来即可机械核对”的显性表层事实逐项复算。

## 一、CHAPTER_STRONG_QA新增硬门禁

新增错误码：
- EXPLICIT_STRING_COUNT_MISMATCH（显性字符串计数错误）
- ENUMERATION_COUNT_MISMATCH（枚举数量不一致）
- COMPARISON_BASE_AMBIGUITY（比较基准歧义）
- EVIDENCE_SEQUENCE_MISMATCH（证据顺序/编号不一致）
- EXPLICIT_ARITHMETIC_MISMATCH（显性算术不一致）
- LABEL_PUNCTUATION_ERROR（标签引出标点错误）
- SURFACE_GRAMMAR_BREAK（显性句法断裂）

任一命中且未修复，CHAPTER_STRONG_QA直接FAIL。

## 二、强QA必须逐章执行 SURFACE_LITERAL_CHECK（显性文字核对）

### A. 字符计数
正文出现以下表达时必须现场复算：
- “X个字 / 这X个字 / 那X个字”
- “几个字 / 两句话 / 三件事”等对前文明确文本或枚举的计数性回指

若前文对象是明确字符串，直接按中文正文字符核对。
示例：
- “相关经营资料”=6字
- “待核”=2字
- “一千八百万”=5字

禁止凭语感通过。

### B. 枚举与列表
出现“一共X项 / 分成X类 / 三样东西 / 四份合同 / 五行”等表达时：
1. 逐项编号；
2. 核对实际枚举项数量；
3. 核对后文“第一/第二/第三/前三份/最后一项”等顺序引用。

### C. 比较基准
出现“多X个 / 少X项 / 增加X / 减少X”时必须明确比较对象。
若相邻段存在两个以上可比较数字，正文必须写清“与谁相比”。

### D. 算术与金额
正文中可直接计算的金额、人次、案件分类、天数和比例必须现场复算。
平均值或总数正确不能掩盖单项算术错误。

### E. 证据顺序与编号
同一章节出现合同、附件、付款、验收、名单等证据链时：
- 建立临时顺序表；
- 核对“第一份/第二份/第三份/前三份/后一份”是否指向同一对象；
- 同一对象名称、金额和用途必须保持绑定。

### F. 标签引出与显性句法
以下结构必须检查冒号、句号和引号衔接：
- “标题是……”
- “主题是……”
- “第一句话是……”
- “名单如下……”
- “三项分别是……”

禁止出现“标题是。《……》”“第一句话是。”等断裂。

## 三、QA顺序

CHAPTER_STRONG_QA在宣布PASS前必须完成：
1. NUMERIC_CONTINUITY_CHECK（数字连续性检查）
2. SURFACE_LITERAL_CHECK（显性文字核对）
3. EVIDENCE_SEQUENCE_CHECK（证据顺序检查）
4. LABEL_AND_GRAMMAR_CHECK（标签与显性句法检查）
5. 其余人物、章节功能、钩子、段落、AI模式检查

以上4项不能以“读起来通顺”代替逐项核验。

## 四、10章审计新增字段

- explicit_string_count_status: PASS | FAIL
- enumeration_count_status: PASS | FAIL
- comparison_base_status: PASS | FAIL
- evidence_sequence_status: PASS | FAIL
- explicit_arithmetic_status: PASS | FAIL
- label_grammar_status: PASS | FAIL

任一FAIL，上传窗口不得READY。

## 五、英文代码展示规则

用户可见输出继续执行英文代码+中文含义：
`EXPLICIT_STRING_COUNT_MISMATCH（显性字符串计数错误）`。
不得只向用户展示英文错误码。

## 权威声明

本补丁是CHAPTER_STRONG_QA职责具体化，不新增独立审稿流程。后续读取v2.2-LTS时，与章节体量、段落碎片化、钩子类型补丁同时强制生效。
