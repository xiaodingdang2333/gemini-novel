from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path.cwd()
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
TX = PROJECT / "提交事务/COMMIT_CH003_R3.json"
EXPECTED_SHA256 = "4f745078386f034eb04bb895620f06febedbd45a9a0c31830ce0d157bcc340ab"


def run(*args: str) -> None:
    subprocess.run(args, check=True)


def write(rel: str, content: str) -> None:
    path = PROJECT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def read_tx() -> dict:
    return json.loads(TX.read_text(encoding="utf-8"))


def write_tx(status: str, *, state_applied: bool, route_updated: bool, completed_at: str = "") -> None:
    data = read_tx()
    data["status"] = status
    data["formal_written"] = True
    data["state_applied"] = state_applied
    data["route_updated"] = route_updated
    data["completed_at"] = completed_at
    TX.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def verify_source() -> None:
    draft = PROJECT / "草稿/CH003-R3.md"
    formal = PROJECT / "正文/第003章_我给他开了交通权限，然后我被禁行了.md"
    for path in (draft, formal):
        if not path.exists():
            raise RuntimeError(f"missing source: {path}")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != EXPECTED_SHA256:
            raise RuntimeError(f"sha256 mismatch: {path} -> {digest}")
    if draft.read_bytes() != formal.read_bytes():
        raise RuntimeError("candidate/formal bytes differ")


def git_commit(message: str) -> None:
    run("git", "add", "-A")
    changed = subprocess.run(["git", "diff", "--cached", "--quiet"], check=False).returncode != 0
    if not changed:
        return
    run("git", "commit", "-m", message)
    run("git", "push", "origin", "HEAD:web-newbook-female-20260710")


def stage_state_applied() -> None:
    if read_tx()["status"] != "FORMAL_WRITTEN":
        raise RuntimeError(f"expected FORMAL_WRITTEN, got {read_tx()['status']}")
    verify_source()

    write("L4_热状态/HOT_CH001_CH010.md", '''# L4 热状态：HOT_CH001_CH010

## 当前时间

current_date：2026-10-13
current_time：00:42
最近10章时间跨度：CH001—CH003已正式发生；2026-10-12 23:42—2026-10-13 00:42

## 人物实时状态

人物：ACTOR001 林照夜
位置：地铁7号线市政中心站西端站务/应急响应区域
伤势：无
体力：LOW；夜班后连续处理异常受理并经历轨行区紧急救援
精神：受真实担保代价后仍保持控制；看到2019-09-17后进入强烈但受控的私人震动与调查触发状态
短期目标：先确认祁妄核心身份冲突日期为何与母亲林清和死亡日相同；04:00共享住址核验时限仍ACTIVE
正在执行：持交通责任详情向祁妄直接询问2019-09-17关联；个人交通实名服务暂停复核
未完成动作：[确认2019-09-17关联信息, 完成共享住址核验闭环, 申请撤回同住关系, 处理个人交通实名服务复核, 下班打卡]
最近承诺：[只承担到地址核验结束；不默认开放其他权限；影响按钮或责任的信息必须在行动前说明，由受理人判断是否相关；本次交通通行仅一次、15分钟、选定A口至K14连续节点]
当前关系温度引用：[ACTOR001-ACTOR002：CO_RESIDENT_PENDING_VERIFICATION / CURRENT_CASE_RULE_BOUNDED / TRAFFIC_GUARANTOR_REVIEW_ACTIVE]

人物：ACTOR002 祁妄
位置：地铁7号线市政中心站西端站务/应急响应区域
伤势：无明确外伤
体力：LOW；完成高风险折行后身体晃动、影子滞后
精神：疲惫且保持警惕；2019日期已成为当前案件决定相关信息，无法继续用“与当前业务无关”简单回避
短期目标：处理多点结算与林照夜交通复核，并回应2019日期对当前案件的新相关性；共享住址核验仍未完成
正在执行：站在林照夜面前，刚完成儿童救援，等待/回应日期质询
未完成动作：[回应2019-09-17当前相关信息, 完成共享住址核验, 处理多点结算记录, 恢复或建立合法交通路径]
最近承诺：[当前案件中影响林照夜按钮/责任的信息提前说明；本次交通路线外不去]
当前关系温度引用：[ACTOR001-ACTOR002：CO_RESIDENT_PENDING_VERIFICATION / CURRENT_CASE_RULE_BOUNDED / TRAFFIC_GUARANTOR_REVIEW_ACTIVE]

## 当前实时动作

- 共享住址核验仍ACTIVE，核验地址望江里9栋2单元602，完成时限2026-10-13 04:00。
- 祁妄临时基础身份卡仍有效；一次性15分钟紧急轨道交通节点通行已被使用并发生多点结算冲突，本次临时交通通行视为已消费/进入复核。
- K13形成三条路径结算分支记录：K13→K14、K13→西端站台、K13→检修侧道；这些是结算记录，不是三个实体祁妄。
- 轨行区儿童已由祁妄救出并交给站务/急救人员；列车确认停在K14前方460米，轨行区断电已完成，普通地铁应急处置继续收尾。
- 林照夜个人交通实名服务处于SUSPENDED_PENDING_REVIEW：实名乘车码、实名网约出行、实名共享交通服务不可用。
- 交通责任详情显示祁妄核心身份冲突关联时间为2019-09-17 02:13:44；林照夜已主动将日期与母亲死亡证明/旧档案库火灾日期对齐并当面发问。
- PROP001异常受理黑色界面仍ACTIVE；17号窗口保持通电。
- 夜班异常事项记录本仍锁在值班抽屉，047保持未知批次尾码待核状态。

## 最近变化引用

最新10章ledger：[CHLEDGER-CH001, CHLEDGER-CH002, CHLEDGER-CH003]
近期认知变化：[ACTOR001对SECRET005获得折行现场证据与连续节点边界, ACTOR001对SECRET003新增2019-09-17关联时间但仍不知道47代表人数, ACTOR001对SECRET002旧体系经历怀疑继续增强]
近期关系变化：[ACTOR001-ACTOR002信息共享维持CURRENT_CASE_RULE_BOUNDED；新增TRAFFIC_GUARANTOR_REVIEW_ACTIVE；情感信任阶段描述仍0/5]

## 关系运行变量

ACTOR001-ACTOR002：
- 制度标签：同住人（待共享地址核验）
- 情感信任：0/5（仅作项目内部阶段描述，不是持久数值评分系统）
- 信息共享：CURRENT_CASE_RULE_BOUNDED
- 责任绑定：ACTIVE_SHARED_ADDRESS_VERIFICATION + TRAFFIC_GUARANTOR_REVIEW_ACTIVE
- 当前核心议题：2019-09-17已经成为当前案件决定相关信息；林照夜要求祁妄说明其身份冲突与母亲同日死亡/档案库火灾为何重合，同时仍须在04:00前完成共享地址核验

## 规则

本HOT已按提交事务顺序应用 `COMMIT_CH001_R2 / CHLEDGER-CH001`、`COMMIT_CH002_R2 / CHLEDGER-CH002` 与 `COMMIT_CH003_R3 / CHLEDGER-CH003` 的state delta。CH010审计后封存并滚动。
''')

    write("03_时间线.md", '''# 历史时间线 / HISTORICAL TIMELINE

## ROUTE-001 交通基准

起点：临江市市民中心
终点：林照夜住处（望江里9栋）
正常方式：地铁7号线两站后换乘公交/步行
正常耗时：约32—45分钟
特殊条件：凌晨地铁停运后步行约58—70分钟；打车约18—25分钟
权威依据：项目地图基准

## ROUTE-002 交通基准

起点：临江市市民中心
终点：临江市第三医院急诊
正常方式：夜间打车
正常耗时：约20—30分钟
特殊条件：交通权限异常个体无法稳定通过部分网约车实名核验和医院系统
权威依据：项目地图基准

## ROUTE-003 交通基准

起点：望江里9栋
终点：地铁7号线望江路站
正常方式：步行
正常耗时：约9—12分钟
特殊条件：无
权威依据：项目地图基准

## TIME-H001 历史事件

剧情日期：1998年
开始：不详
结束：不详
事件：临江市开始试行异常居民隐藏登记制度，将基础身份与少量城市公共服务识别层对接。
涉及人物：[]
地点：[临江市]
来源章节：后台设定
ledger_ref：NONE

## TIME-H002 历史事件

剧情日期：2013年
开始：不详
结束：不详
事件：异常登记系统完成与交通、医疗、城市监控等基础设施的分项权限映射升级。
涉及人物：[]
地点：[临江市]
来源章节：后台设定
ledger_ref：NONE

## TIME-H003 历史事件

剧情日期：2019-09-17
开始：夜间
结束：次日凌晨
事件：旧异常档案库发生火灾；公开记录为设备过载叠加消防缺陷。林清和死亡。异常治理体系内部同日发生47名异常居民批量删籍，即“白页事故”。
涉及人物：[林清和, ACTOR002, ACTOR005]
地点：[临江市旧档案库]
来源章节：后台设定
ledger_ref：NONE

## TIME-H004 历史事件

剧情日期：2023年
开始：不详
结束：不详
事件：林照夜转为临江市市民中心正式窗口工作人员，之后进入综合户籍窗口轮班序列。
涉及人物：[ACTOR001]
地点：[临江市市民中心]
来源章节：人物基线
ledger_ref：NONE

## TIME-E001 历史事件

剧情日期：2026-10-13
开始：00:00
结束：00:07
事件：17号窗口异常居民受理界面对林照夜首次激活；祁妄提交核心身份冲突补录。林照夜在看见多位置实体反馈并限定责任边界后，主动选择“同住人”关系，发起望江里9栋2单元602共享住址核验；本地异常受理资格临时激活。
涉及人物：[ACTOR001, ACTOR002]
地点：[临江市市民中心17号窗口]
来源章节：CH001
ledger_ref：CHLEDGER-CH001

## TIME-E002 历史事件

剧情日期：2026-10-13
开始：00:08
结束：00:27
事件：林照夜确认同住关系撤回需先核验双方基础身份，仅为祁妄办理临时基础身份受理，明确拒绝开放其他六类城市权限。祁妄取得限时临时身份卡。00:27:14，两人从市民中心东侧门离开时，系统同时生成祁妄的东侧门与北侧消防连廊两条离场记录。
涉及人物：[ACTOR001, ACTOR002]
地点：[临江市市民中心17号窗口, 市民中心东侧玻璃门]
来源章节：CH002
ledger_ref：CHLEDGER-CH002

## TIME-E003 历史事件

剧情日期：2026-10-13
开始：00:29
结束：00:42
事件：林照夜与祁妄离开市民中心后，祁妄在下沉连廊出现影子滞后和路线反馈冲突。市政中心站一名儿童因西端检修侧门夜间交接后未完全回锁、追球进入轨行区；地铁已启动紧急停车、断电申请和人员搜索。林照夜在正常救援继续的前提下，为祁妄开放一次、15分钟、A口至K14选定连续节点的紧急生命救助交通通行并主动承担交通担保。祁妄折行救出儿童，但K13产生三条路径结算分支，林照夜个人交通实名服务因此暂停复核。责任详情显示祁妄核心身份冲突关联时间为2019-09-17 02:13:44，林照夜首次主动把该日期与母亲林清和死于旧档案库火灾的日期对齐。
涉及人物：[ACTOR001, ACTOR002]
地点：[市民中心至市政中心站下沉连廊, 地铁7号线市政中心站A口, 西端站台, K12—K14轨行区]
来源章节：CH003
ledger_ref：CHLEDGER-CH003

> 当前剧情时间只维护在当前 L4。正式章节发生后由 CHAPTER_LEDGER 的 history_events 追加本文件。
''')

    write("04_伏笔与谜题库.md", '''# 伏笔与谜题库

## F001

类型：显性悬念
名称：为什么只有林照夜看见17号窗口黑色界面
首次出现章节：CH001
首次表现：普通政务系统维护后，17号窗口切换为“异常居民身份受理”黑色界面并直接显示受理人林照夜及“应急继任凭据核验中”。
读者当前理解：林照夜意外获得异常受理权限，原因未知。
后台真实含义：林清和留下的应急继任凭据被祁妄删籍冲突码激活。
涉及实体：[ACTOR001, WINDOW17, 林清和]
状态：OPEN
最后推进章节：CH001
预计阶段：VOL02
必须回答：[凭据来源, 为什么是林照夜, 为什么此时激活]
禁止回收方式：[林照夜其实是非人血脉, 随机系统选中宿主, 无证据天选]

### 推进记录
- CH001：黑色界面首次出现；显示“应急继任凭据核验中”，提交同住字段后本地受理资格临时激活。

## F002

类型：显性悬念
名称：祁妄为什么“死了七年”却站在窗口前
首次出现章节：CH001
首次表现：普通人口系统显示祁妄死亡注销，注销日期2019-09-17；异常界面显示其核心身份“已删除”，真人同时存在并产生有效实体反馈。
读者当前理解：祁妄身份被人为处理或系统发生不同层级冲突。
后台真实含义：2019白页事故中祁妄因阻断第二批删籍被删除身份。
涉及实体：[ACTOR002, MAINLINE]
状态：OPEN
最后推进章节：CH001
预计阶段：VOL02
必须回答：[谁删籍, 祁妄旧职责, 他为何被列入]
禁止回收方式：[单纯失忆, 男主主动假死只为隐婚式身份梗]

### 推进记录
- CH001：死亡注销、异常核心身份已删除与真人实体反馈同时成立。

## F003

类型：隐性伏笔
名称：冲突码末尾的“47”
首次出现章节：CH002
首次表现：祁妄身份冲突码`LJ-CID/DEL-RF-047`出现未知尾码047；祁妄称其为系统批次尾码，声称不知道对应哪一批，却熟悉“原始审计链”与冲突复核。
读者当前理解：可能是批次尾码或历史冲突索引，不知道代表人数。
后台真实含义：2019批量删籍人数及白页事故索引。
涉及实体：[MAINLINE, ACTOR002]
状态：OPEN
最后推进章节：CH002
预计阶段：VOL01末至VOL02
必须回答：[47指什么, 其他46人状态]
禁止回收方式：[纯彩蛋数字, 无后续解释]

### 推进记录
- CH002：047首次留下正式证据；林照夜只把它记为待核问题，未形成批量删籍结论。

## F004

类型：显性悬念
名称：林照夜住址为什么能被异常系统直接写入关系状态
首次出现章节：CH001
首次表现：林照夜主动选择“同住人”作为可见责任边界后，系统生成望江里9栋2单元602共享住址核验；活跃责任存在时关系编辑和直接撤回不可执行。
读者当前理解：异常系统拥有独立关系字段，“同住人”会产生现实闭环义务；关系不是永久不可解除，但撤回需要先核验双方基础身份。
后台真实含义：应急继任凭据赋予林照夜临时受理资格，但也继承旧版“受理人现场担保”机制。
涉及实体：[ACTOR001, CIVIC_REGISTRY]
状态：OPEN
最后推进章节：CH002
预计阶段：VOL01
必须回答：[同住标签的权限与责任, 如何解除]
禁止回收方式：[强制恋爱契约, 系统认定命定情侣]

### 推进记录
- CH001：共享住址核验生成；明确04:00时限和两种地址闭环方式；祁妄无有效登记地址，当前只能进入林照夜有效地址完成核验。
- CH002：林照夜测试多种撤回原因，确认撤回申请先要求核验关系双方基础身份；因此先为祁妄办理最低限度基础身份受理。

## F005

类型：隐性伏笔
名称：祁妄看得懂旧审计码
首次出现章节：CH001
首次表现：祁妄知道异常窗口开启时间、使用“旧系统”表述，并熟悉同住字段、无法定位申请人的路线后果和申请人不能代替受理人确认责任。
读者当前理解：他长期接触异常体系，系统经验明显超过普通申请人。
后台真实含义：祁妄是前异常居民稽核官07。
涉及实体：[ACTOR002]
状态：OPEN
最后推进章节：CH003
预计阶段：ARC003
必须回答：[旧编号07, 旧职责, 对冻结条款的责任]
禁止回收方式：[仅因活得久所以什么都懂]

### 推进记录
- CH001：第一次以“旧系统”表述和字段后果知识暴露系统经历；林照夜已高度怀疑。
- CH002：祁妄知道原始审计链、冲突复核、路径结算，并试图自行判断哪些信息“不影响当前业务”；林照夜建立“影响责任的信息由受理人判断”的规则。
- CH003：祁妄在真实交通责任场景中使用“路径节点间实体折行”等正式旧式定义，并能解释交通登记与路径结算关系；仍未揭晓旧编号07。

## F006

类型：隐性伏笔
名称：林清和的火灾日期与祁妄删籍日期相同
首次出现章节：CH003
首次表现：交通担保责任详情显示祁妄核心身份冲突关联时间为2019-09-17 02:13:44。林照夜确认2019-09-17与母亲林清和死于旧档案库火灾的死亡证明日期相同，并当面询问祁妄原因。
读者当前理解：祁妄身份冲突和林清和死亡/档案库火灾高度可疑地发生在同一天，但当前只有日期关联，不能证明因果。
后台真实含义：均属于白页事故同一责任链。
涉及实体：[ACTOR001, ACTOR002, 林清和]
状态：OPEN / FIRST_EVIDENCE
最后推进章节：CH003
预计阶段：VOL02
必须回答：[母亲具体职责, 火灾与删籍的因果, 谁事后封存]
禁止回收方式：[祁妄亲手害死母亲的狗血误会作为终极真相]

### 推进记录
- CH003：2019-09-17 02:13:44作为祁妄核心身份冲突关联时间进入林照夜当前交通担保责任详情；林照夜主动与母亲死亡证明/旧档案库火灾日期对齐并直接质询祁妄。当前只建立疑似同源关联，不提升为已证实因果。
''')

    write("05_物品流转表.md", '''# 物品流转表 / PROP AUTHORITY

## PROP001

物品名：17号窗口异常受理终端
唯一性：固定终端实例唯一；后台系统并非仅此一台
外观固定特征：普通状态为灰白政务界面；异常受理状态切换为低亮黑底、白字、极少红色风险字段
能力/用途：读取合法异常登记数据、提交受理、生成权限申请与审计冲突码
当前持有人：临江市市民中心
当前位置：一楼综合户籍区17号窗口
当前状态：异常受理黑色界面 ACTIVE；祁妄核心身份冲突补录业务进行中；共享住址核验责任活跃；已完成最低限度基础身份临时受理
可访问人物：[ACTOR001（本地临时受理资格已激活）, ACTOR002（只能作为申请人查看有限字段）]
最近变更章节：CH002

### 流转链
| 章节 | 持有人 | 位置 | 事件 | 状态变化 | ledger_ref |
|---|---|---|---|---|---|
| CH001 | 临江市市民中心 | 17号窗口 | 00:00切换异常受理；识别林照夜；受理祁妄核心身份冲突并生成共享住址核验 | 普通维护页→异常受理ACTIVE | CHLEDGER-CH001 |
| CH002 | 临江市市民中心 | 17号窗口 | 林照夜仅提交祁妄临时基础身份受理，未申请其他六类权限 | 当前业务增加TEMP_BASE_ID受理状态 | CHLEDGER-CH002 |

### 使用限制
- 系统非全知，不能读取思想或预知未来。
- 申请人不能代替受理人确认人类担保责任。
- 普通工作人员看到的是维护/普通政务界面。

---

## PROP002

物品名：林照夜工作证
唯一性：个人唯一
外观固定特征：白底蓝边市民中心工作人员卡，照片为林照夜入职照，卡套右下角有一道浅划痕
能力/用途：普通办公区门禁与工作人员身份识别；异常受理资格激活后可作为本地受理人身份载体
当前持有人：ACTOR001
当前位置：ACTOR001随身
当前状态：普通办公权限有效；承载 `STAGE-A_TEMP_LOCAL_ACCEPTANCE` 本地异常临时受理资格
可访问人物：[ACTOR001]
最近变更章节：CH001

### 流转链
| 章节 | 持有人 | 位置 | 事件 | 状态变化 | ledger_ref |
|---|---|---|---|---|---|
| CH001 | ACTOR001 | 17号窗口 | 同住字段二次确认后工作证震动，界面显示“本地受理资格：临时激活” | 异常资格休眠→本地临时受理资格激活 | CHLEDGER-CH001 |

### 使用限制
- 工作证本身不是超自然法器；权限来自登记资格。
- 当前仅为本地单案临时受理资格，不代表批量授权或全类别权限。

---

## PROP003

物品名：祁妄临时身份卡
唯一性：个人唯一临时证件
外观固定特征：黑灰色临时卡面，普通身份证尺寸；照片位只有模糊人形轮廓；姓名祁妄；状态“核心身份冲突受理中”；右下角有动态银色路径核验纹
能力/用途：证明祁妄已进入异常核心身份冲突受理，并承载当前临时基础身份及分项临时权限记录
当前持有人：ACTOR002
当前位置：ACTOR002随身口袋
当前状态：TEMP_BASE_ID_ACTIVE；一次性15分钟紧急轨道交通节点通行已被使用并发生MULTI_POINT_SETTLEMENT_CONFLICT，本次交通通行已消费/进入复核；仍不拥有常态居住、医疗、交通、通信、就业、财产权限
可访问人物：[ACTOR002, ACTOR001（受理查询）]
最近变更章节：CH003

### 流转链
| 章节 | 持有人 | 位置 | 事件 | 状态变化 | ledger_ref |
|---|---|---|---|---|---|
| CH001 | NONE | 未生成 | 仅建立核心身份冲突受理与共享住址核验，未完成基础身份受理 | PENDING_CREATION维持 | CHLEDGER-CH001 |
| CH002 | NONE→ACTOR002 | 17号窗口→ACTOR002随身 | 林照夜仅提交临时基础身份受理；终端打印；祁妄电子签收 | PENDING_CREATION→TEMP_BASE_ID_ACTIVE | CHLEDGER-CH002 |
| CH003 | ACTOR002 | 市政中心站A口至K14连续节点 | 一次性紧急生命救助交通节点通行生效，银色路径核验纹延展；K13发生三路路径结算冲突 | TEMP_BASE_ID_ACTIVE + ONE_TIME_TRAFFIC_PASS_USED → TRAFFIC_PASS_CONSUMED / SETTLEMENT_REVIEW | CHLEDGER-CH003 |

### 使用限制
- 临时卡不等于完整身份证，不自动开放交通/医疗等权限。
- 被删籍者的临时卡会保留冲突审计标记。
- 基础身份当前有效期仍受共享住址核验终止或2026-10-13 04:00自动复核约束，以先到者为准。
- CH003的一次性交通通行不是常态交通权限；已使用并进入多点结算复核，不得在后续章节无新申请重复使用。
''')

    write("06_人物认知权限.md", '''# 人物认知权限 / KNOWLEDGE AUTHORITY

## SECRET001

命题/秘密：临江市存在异常居民隐藏登记体系，权限状态会影响城市公共系统识别。
客观真实性：TRUE，见 CANON-L0-001 至 CANON-L0-006
来源：异常受理体系

### 完全知道
- ACTOR002：项目开篇前 / 旧异常居民稽核官经历 / 后台基线
- ACTOR005：项目开篇前 / 联合办公室协调成员 / 后台基线

### 部分知道
- ACTOR001：
  - 已知：CH001确认17号窗口存在“异常居民身份受理”黑色界面；CH002确认基础身份、居住、医疗、交通、通信、就业、财产属于分项权限，基础身份临时受理不自动开放其他城市权限；CH003亲自执行一次性交通节点通行并承担同类别公共交通责任复核，确认权限申请可限定用途、节点、次数和有效时间。
  - 未知：制度历史、完整担保后果、白页事故、各权限全部申请标准与终局治理结构。
  - 当前错误理解：NONE；已高置信确认权限会改变基础设施识别与担保人公共责任。

### 不知道
- ACTOR003
- ACTOR004（开篇前）

### 允许传播路径
- ACTOR002 → ACTOR001
  - 条件：只可解释与当前申请直接相关且不泄露其旧编号的规则
  - 最早章节：CH001
- 系统合法界面 → ACTOR001
  - 条件：受理资格激活、字段在当前案件权限内
  - 最早章节：CH001

### 禁止泄露条件
- 不得让普通工作人员无触发直接看懂异常界面。
- 林照夜在CH001—CH003不得凭几条字段推断完整制度历史。

---

## SECRET002

命题/秘密：祁妄曾是异常居民稽核官07，并参与设计高危失联个体紧急冻结条款。
客观真实性：TRUE，见 TRUTH-L0-003
来源：旧异常治理体系

### 完全知道
- ACTOR002：项目开篇前 / 亲历
- ACTOR005：项目开篇前 / 旧系统同僚与档案

### 部分知道
- ACTOR001：
  - 已知：CH001高置信判断祁妄长期熟悉异常受理系统；CH002确认他知道“原始审计链、冲突复核、路径结算”等字段与后果；CH003又确认他能使用“路径节点间实体折行”等正式旧式定义并理解交通登记/结算关系。
  - 未知：旧编号07、稽核官身份、冻结条款责任。
  - 当前错误理解：尚未形成确定职业判断；倾向认为祁妄过去是异常登记/审计体系的深度使用者或相关人员。

### 不知道
- ACTOR003
- ACTOR004

### 允许传播路径
- ACTOR002 → ACTOR001
  - 条件：祁妄主动承认或旧编号形成不可回避证据
  - 最早章节：ARC003计划节点

### 禁止泄露条件
- CH001—CH003禁止直接揭晓“前稽核官07”。

---

## SECRET003

命题/秘密：2019年9月17日发生47名异常居民批量删籍，即白页事故。
客观真实性：TRUE，见 TRUTH-L0-001
来源：旧审计记录

### 完全知道
- ACTOR005：知道发生批量删籍及封存，但不掌握全部47人现状

### 部分知道
- ACTOR002：
  - 已知：至少一批人被删除、自己的删籍与第二批名单阻断有关、数字47与事故相关
  - 未知：事故后所有责任链和林清和应急继任凭据细节
  - 当前错误理解：怀疑现任协调层仍在持续执行同一批量删籍计划，但证据不足
- ACTOR001：
  - 已知：CH002看到冲突码`LJ-CID/DEL-RF-047`并听祁妄称047为“系统批次尾码”，只将047记为待核问题；CH003交通责任详情显示祁妄核心身份冲突关联时间`2019-09-17 02:13:44`，她已确认该日期与母亲林清和死亡证明/旧档案库火灾日期相同。
  - 未知：47代表人数、批量删籍、白页事故名称、具体批次内容、两件事是否确属同一责任链。
  - 当前错误理解：没有把同日直接当成因果；当前只形成高度可疑的日期关联。

### 不知道
- ACTOR003
- ACTOR004

### 允许传播路径
- 审计记录 → ACTOR001
  - 条件：合法案件查询逐层解锁
  - 最早章节：ARC001
- ACTOR002 → ACTOR001
  - 条件：获得至少两条独立证据后，祁妄可确认“不是单个错误”
  - 最早章节：ARC001后段

### 禁止泄露条件
- 简介和前10章不得直接公开完整白页事故责任链。

---

## SECRET004

命题/秘密：林清和留下应急继任凭据，林照夜因此能进入异常受理体系。
客观真实性：TRUE，见 TRUTH-L0-004
来源：旧制度继任链

### 完全知道
- NONE（项目开篇时无人掌握全部事实）

### 部分知道
- ACTOR005：
  - 已知：林清和曾复制审计索引、旧系统存在应急继任机制
  - 未知：最终绑定人是否成功、何时激活
  - 当前错误理解：倾向认为继任凭据已随火灾损毁
- ACTOR002：
  - 已知：林照夜出现的受理界面符合旧式应急凭据特征
  - 未知：凭据由谁留下、为何绑定她
  - 当前错误理解：初期怀疑林照夜被现监管体系故意放在窗口做诱饵
- ACTOR001：
  - 已知：CH001明确看见“资格状态：应急继任凭据核验中”与“本地受理资格：临时激活”；CH002—CH003实际使用该资格完成单案基础身份与一次性交通分项临时受理。
  - 未知：凭据来源、林清和角色、为何由祁妄冲突触发、资格长期边界。
  - 当前错误理解：尚未排除旧接口/内部遗留机制意外激活等技术解释；CH003同日关联尚不足以改变这一判断为事实。

### 不知道
- ACTOR003
- ACTOR004

### 允许传播路径
- 旧审计索引 → ACTOR001
  - 条件：进入VOL02对应合法证据窗口
  - 最早章节：VOL02

### 禁止泄露条件
- 不得通过“母亲托梦”“系统自动解释背景”直接揭晓。

---

## SECRET005

命题/秘密：祁妄的折行依赖真实路线节点，失籍状态会造成路径重影与失稳。
客观真实性：TRUE，见 CANON-L0-013 至 CANON-L0-016
来源：种属能力与交通登记

### 完全知道
- ACTOR002：项目开篇前
- ACTOR005：旧档案层面知道

### 部分知道
- ACTOR001：
  - 已知：CH001看见三处实体反馈；CH002听祁妄说明身份完整时交通登记会把路线记录收束为一条、失籍后不同节点各自结算并见到同秒双离场记录；CH003在影子滞后和路线反馈2→3→4后听到当前机制术语“路径节点间实体折行/折行”，并现场确认折行必须沿真实连续登记节点、不能穿墙或直接从A口到目标身边。一次性交通登记让路线进入节点结算，但核心身份冲突仍造成K13三条结算分支；折行后祁妄出现身体晃动和影子滞后。
  - 未知：完整种属历史、能力全部上限、旧稽核用途、其他折行者的标准行为。
  - 当前错误理解：NONE；但不能由单案推断所有折行者。

### 不知道
- ACTOR003
- ACTOR004（初始）

### 允许传播路径
- ACTOR002 → ACTOR001
  - 条件：当前折行风险直接影响她的担保责任
  - 最早章节：CH003

### 禁止泄露条件
- 不得把K13三条结算记录写成三个真实祁妄。
- 不得让林照夜凭CH003推断完整种属规则或旧稽核职责。
''')

    write("尺度账本/SCALE_PERMISSION_AND_FOLD.md", '''# 能力与资源尺度账本

## SCALE-001

类型：权限
当前阶段：STAGE-A_TEMP_LOCAL_ACCEPTANCE
主角尺度：林照夜拥有17号窗口本地单案临时异常受理资格；只能处理当前案件可见字段，不能批量授权或修改底层规则
同阶标准：普通市民中心工作人员无法看见或操作异常受理界面；林照夜当前仅比普通工作人员多出本地单案临时受理能力
世界上限：城市级异常登记规则设计、跨部门分项权限复核和申诉审计
越级范围：NONE
能力代价：签署分项担保会承担对应公共权限镜像限制与审查成本；当前存在共享地址核验责任和TRAFFIC_GUARANTOR_REVIEW_ACTIVE，个人实名乘车码、实名网约出行、实名共享交通服务暂停复核
主要克制：权限分项、证据要求、担保责任、旧系统复核、部门间权力边界
升级条件：通过真实案件获得合法受理资格确认；不得靠系统经验值或无来源权限包
最近变更章节：CH003

### 阶段预设边界
- STAGE-A：单案临时受理；只能逐字段提交，不能批量授权。当前。
- STAGE-B：异常受理人；可处理多权限案件，但仍需逐案证据和担保/见证。
- STAGE-C：调查与复核参与者；获得审计读取范围，不等于修改底层规则。
- STAGE-D：制度设计参与者；必须通过多方机制改变规则，不能单人点按钮重写全城。

### 变更记录
- CH001 / CHLEDGER-CH001 / COMMIT_CH001_R2：`PRE-ACTIVATION → STAGE-A_TEMP_LOCAL_ACCEPTANCE`。林照夜主动确认同住字段后，本地临时受理资格激活；不包含全类别权限。
- CH002 / CHLEDGER-CH002 / COMMIT_CH002_R2：阶段维持STAGE-A；首次完整执行最小授权策略，仅受理祁妄临时基础身份，其他六类权限全部不开放。
- CH003 / CHLEDGER-CH003 / COMMIT_CH003_R3：阶段维持STAGE-A；首次执行交通分项一次性授权。用途=紧急生命救助，节点=A口至K14人工选定连续节点，次数=一次，有效期=15分钟。K13多点结算后林照夜承担同类别公共交通责任复核，个人实名交通服务暂停。该代价证明权限扩大与责任同步，不构成权限等级升级。

---

## SCALE-002

类型：能力
当前阶段：失籍折行者 / PATH_UNSTABLE
主角尺度：祁妄可在短距离真实路线节点间折行；连续复杂折行会显著失稳
同阶标准：同种属有效登记者在交通权限正常时可将路径记录收束为单一合法轨迹
世界上限：城市级路线审计与跨节点异常定位；不提供城市毁灭级战力
越级范围：失籍状态下偶尔能利用旧经验完成高风险折行，但会产生路径重影和肉身失稳
能力代价：体力下降、影子与身体不同步、多个路径记录叠压；严重时无法确认落点
主要克制：无连续路线、封闭无节点空间、交通权限冻结、复杂多岔节点、连续使用
升级条件：恢复对应交通权限/稳定身份；对路线体系的理解升级不能突破CANON-L0-014
最近变更章节：CH003（现场证据扩展；阶段未升级）

### 当前证据边界
- CH001：三处实体反馈。
- CH002：东侧门/北侧消防连廊同秒双离场记录；祁妄说明交通登记会影响路线记录收束。
- CH003：下沉连廊影子滞后、路线反馈冲突2→3→4；当前术语“路径节点间实体折行”。林照夜人工选择A口连廊→公共区→闸机→西端站台→端门→检修侧道→K12—K14连续节点。祁妄明确不能穿墙或直接传送，核心规则“折的是这条路，不是把路删掉”。K13产生三条路径结算分支，完成救援后身体晃动、影子滞后。
- 三条路径是结算记录，不是三个物理实体。

### 禁止通胀
- 不得突然穿墙、跨城瞬移、无限分身。
- 不得用折行解决所有追逐、救人和调查。
- 重大PAYOFF后下一阶段问题类型应从“能不能走”变化为“谁允许走、路线记录承担什么责任、跨城权限如何复核”。
''')

    write("L1_全书主状态.md", '''# 全书主状态 / L1

作品：夜班户籍员：我给非人办身份证
formal_until：2
当前卷：VOL01
当前ARC：ARC001
全书主线阶段：STAGE-0 / NIGHT_WINDOW_ACTIVATED

## 主角全局状态

核心身份：普通人类；临江市市民中心综合户籍窗口工作人员
公开身份：政务窗口工作人员
核心能力阶段：STAGE-A_TEMP_LOCAL_ACCEPTANCE；17号窗口本地单案临时异常受理资格已激活；无超自然能力
核心长期目标：初始稳定生活目标仍在；CH003后，祁妄2019-09-17核心身份冲突时间与母亲林清和同日死亡/旧档案库火灾形成可核验日期关联，林照夜出现明确个人调查动机；尚未形成完整制度改革目标

## 世界格局

主要势力：
- 临江市隐藏异常居民登记体系
- 城市数据治理中心 / 异常治理联合办公室
- 未登记或被删籍异常居民松散网络

当前平衡：异常治理长期隐藏在普通基础设施之下，城市表面稳定；旧制度责任链被封存。林照夜已进入隐藏受理层、完成最低限度基础身份受理并执行第一次交通分项担保；其个人交通实名服务因被担保者多点结算暂停复核，但外部格局尚未公开变化。
公开冲突：NONE
隐藏冲突：风险模型优先治理与异常居民身份权/程序权之间的长期冲突；2019批量删籍责任未清。

## 大主线

MAIN-001：白页事故与异常居民身份治理
状态：PERSONAL_INVESTIGATION_TRIGGERED_BY_2019_DATE_LINK
当前阶段：祁妄核心身份已删除与普通人口死亡注销形成双重冲突；林照夜已为其完成最低限度临时基础身份受理。未知批次尾码047仍未解释。第一次交通分项担保造成K13三路结算与林照夜交通实名服务暂停，责任详情暴露祁妄核心身份冲突关联时间2019-09-17 02:13:44；林照夜已主动确认该日期与母亲林清和死亡证明/旧档案库火灾日期相同并当面质询祁妄。
最近推进：CH003 / CHLEDGER-CH003——一次性、15分钟、选定A口至K14连续节点的紧急交通通行救出轨行区儿童；K13多点结算使担保代价真实落地；2019日期正式进入林照夜个人调查视野
下一阶段门槛：CH004处理交通冻结、祁妄折行失稳和2019日期当前相关信息，同时仍须在04:00前完成共享住址核验；CH005—CH007通过第二个独立异常居民医疗案件判断“同日身份冲突”是否超出祁妄单案

## 核心长期对手

- ACTOR005 徐景山：风险治理优先于程序权利的制度立场对手；开篇尚未进入林照夜认知。
- OLD_REGISTRY_LOGIC：把预测风险直接转化为黑箱冻结/删籍的旧制度路径。

## 全书开放大伏笔引用

- F001 为什么只有林照夜看见黑色界面
- F002 祁妄为什么死了七年却站在窗口前
- F003 冲突码末尾47
- F004 为什么同住地址责任不能直接撤销
- F005 祁妄为什么熟悉旧系统
- F006 林清和火灾日期与祁妄删籍日期相同 / CH003 FIRST_EVIDENCE

## 全书不可逆事件引用

- CH001 / IRREV-001：林照夜首次激活17号窗口本地临时异常受理资格并留下异常居民受理审计痕迹。
- CH001 / IRREV-002：林照夜与祁妄建立待核验同住关系及活跃共享地址责任；后续即使合法解除，首次受理事实不能抹除。
- CH002 / IRREV-003：祁妄首次获得可验证的异常核心身份冲突临时基础身份载体并完成电子签收。
- CH002 / IRREV-004：夜班异常事项记录本留下047待核问题，形成后续合法复核入口；当前不代表已知结论。
- CH003 / IRREV-005：林照夜主动确认第一笔交通分项担保并进入公共交通责任复核；K13多点结算成为正式基础设施审计记录。
- CH003 / IRREV-006：林照夜首次把祁妄2019-09-17身份冲突时间与母亲同日死亡/档案库火灾主动连接，MAIN-001获得个人调查动机。

## 百章风险引用

- 本书目标约70章、20万字；若实际扩展超过100章，按TRIGGER_DISPATCH执行GLOBAL_100_CHAPTER_AUDIT。
- 核心长期风险：单元案件任务流水线、权限规则按钮化、感情线退化为强制同居甜宠、徐景山脸谱化、林照夜万能担保人通胀。

## 更新规则

卷末重建；单章仅在发生全书级变化时由COMMITTED ledger更新。formal_until与00路由在提交事务闭合时保持一致。
''')

    write("L3_ARC状态/ARC001.md", '''# L3 ARC状态：ARC001

ARC ID：ARC001
名称：查无此人
章节计划：CH001—CH010
当前进度：CH001—CH003已完成结构功能；第一次交通权限真实代价落地；当前进入CH004 RECOVERY条件，但前三章人工检阅门禁优先于CH004开写
起点状态：林照夜是普通夜班户籍窗口工作人员，不知道异常受理体系；祁妄无有效身份，普通人口系统显示死亡注销。
核心问题：林照夜是否愿意在完全不理解异常体系的情况下，为一个“死了七年”的人承担第一笔身份责任；祁妄的删籍到底是单个错误还是更大事故的一部分。
目标：完成祁妄第一层临时身份受理；让林照夜理解“身份即分项行动权限+担保义务”的基本机制；获得批量删籍的第一组独立证据。
核心阻力：黑箱字段、凌晨自动复核时限、祁妄隐瞒旧身份、分项权限限制、林照夜自身公共权限被镜像冻结。
主要对手：旧登记体系自动流程与两人的信息不对称；不存在必须连续降智的真人反派。
主要冲突引擎：CIVIC_PERMISSION_GUARANTOR_RULE——开权限同时创造担保责任和下一步限制。
次级冲突引擎：祁妄的折行路径在失籍状态下无法收束；林照夜只愿按可验证信息签字。
主角主动策略：林照夜逐项拆字段、拒绝一键全授权，利用合法的临时受理/紧急见证条款最小化责任；每次信息增量都调整授权范围。
真实后果/代价：CH003已发生第一次明确镜像公共限制——林照夜因祁妄交通权限内的K13多点路径结算进入公共交通责任复核，个人实名乘车码、实名网约出行、实名共享交通服务暂停。
题材兑现：CH001黑色夜窗与非人身份补录；CH001同住关系产生现实住址责任；CH002解释分项权限并完成仅基础身份的最低受理；CH003交通权限首次兑现并反噬担保人；CH004—CH010计划处理第一例第三方异常居民医疗身份窗口，形成“给非人办身份证”的扩展承诺。
情绪曲线：职业荒诞感 → 警惕与不信任 → 被制度逼出主动选择 → 交通担保代价落地后的受控震动 → 两人第一次专业互补 → 小范围救人成就感与2019私人钩子并存 → 47人问题压上来。
必须推进伏笔：[F001, F002, F003, F004, F005, F006]
新增伏笔策略：最多新增2个，必须服务白页事故问题树。
结束状态：祁妄拥有受限临时基础身份；林照夜成为系统确认的应急受理人并主动保留案件索引；两人从陌生/互疑转为有条件共同行动；47名删籍者成为MAIN-001明确调查对象。
必须产生的有意义状态变化：
- 林照夜：普通窗口人员 → 主动异常受理人；目标从“把错误退回”变为“确认谁在删人”。
- 祁妄：完全失籍 → 有限临时身份；必须承认至少一部分系统知识来源。
- 关系：同住标签的制度绑定 → 有条件的调查合作；情感不提前确定。
- 主线：单一身份冲突 → 批量删籍问题。

## 当前ARC状态 delta

### CH001 / CHLEDGER-CH001
- 林照夜首次看见异常受理黑色界面，确认祁妄“真人存在/普通系统死亡注销/异常核心身份已删除”的身份冲突。
- 她在三处实体反馈已经出现、退回后果不可见的情况下，主动选择责任边界更可见的“同住人”共享地址核验，并明确不默认开放其他权限。
- 本地临时异常受理资格激活。
- 当前问题由“这个人是谁”推进为“04:00前如何闭合共享住址核验，并完成最低限度身份受理”。
- 关系：NOT_MET → 同住人待核验 / CURRENT_CASE_MINIMAL / ACTIVE_SHARED_ADDRESS_VERIFICATION。
- 主线：MAIN-001 opening triggered；仍无批量删籍证据。

### CH002 / CHLEDGER-CH002
- 林照夜通过多种撤回原因确认：同住关系存在合法撤回路径，但需先核验双方基础身份；祁妄被删除的核心身份使当前撤回条件不满足。
- 她建立当前案件信息披露边界，并只受理祁妄临时基础身份，拒绝开放其他六类城市权限。
- 祁妄获得限时临时身份卡。
- 冲突码尾码047首次出现，只作为未知批次尾码进入待核问题。
- 祁妄承认移动方式与普通人不同、身份/交通登记会影响路径记录收束；林照夜仍不知道折行者正式种属规则。
- 00:27:14东侧门/北侧消防连廊同秒生成祁妄双离场记录，CH003交通权限现实问题成立。
- 关系信息共享：CURRENT_CASE_MINIMAL → CURRENT_CASE_RULE_BOUNDED；情感信任未升级。

### CH003 / CHLEDGER-CH003
- 林照夜在下沉连廊见到祁妄影子滞后和路线反馈冲突2→3→4，第一次在当前责任风险中听到“路径节点间实体折行/折行”的局部机制术语。
- 她第一次打开交通申请时因自动带入自己为担保人且未读完责任说明，主动退出并拒绝开放。
- 市政中心站儿童因未完全回锁的检修侧门追球进入轨行区；地铁紧急停车、断电和人员搜索始终独立继续。
- 林照夜人工选择A口连廊、公共区、闸机、西端站台、端门、检修侧道及K12—K14连续节点；确认祁妄不能穿墙或直接传送；阅读多点结算等交通担保责任。
- 她主动只开放紧急生命救助、一次、15分钟、选定节点范围的临时交通通行。
- 祁妄沿真实节点折行救出儿童；K13产生K14/西端站台/检修侧道三条路径结算分支；折行后身体晃动、影子滞后。
- 林照夜个人实名交通服务暂停复核，第一次交通类镜像担保代价落地；她承认自己的主动签字责任，不将已知风险全部甩给祁妄。
- 交通责任详情显示祁妄核心身份冲突关联时间2019-09-17 02:13:44；林照夜主动把日期与母亲林清和死亡/旧档案库火灾日期对齐并直接质询祁妄。F006 FIRST_EVIDENCE。
- 关系信息共享维持CURRENT_CASE_RULE_BOUNDED；新增TRAFFIC_GUARANTOR_REVIEW_ACTIVE；情感信任阶段描述维持0/5。

## 结构功能规划

- CH001 起势/PIVOT：状态COMPLETED_BY_CHLEDGER-CH001。
- CH002 升级/ADVANCE：状态COMPLETED_BY_CHLEDGER-CH002。
- CH003 第一次受阻+代价/PIVOT：状态COMPLETED_BY_CHLEDGER-CH003。
- CH004 RECOVERY：两人处理交通冻结、折行失稳和2019日期当前相关信息；继续步行回望江里，04:00地址核验时限仍存在；建立“你说规则，我核字段”的合作边界的新一层实际含义。必须等FIRST_3_CHAPTER_MANUAL_REVIEW通过后开写。
- CH005 ARC任务展开/ADVANCE：夜窗出现无医疗权限的异常儿童紧急申请。
- CH006 PAYOFF：医疗权限成功让检查设备稳定识别患儿；第一次不同类型兑现。
- CH007 中点变化/PIVOT：患儿记录显示同样的2019删籍冲突，且监护异常与城市排水节点联动。
- CH008 RELATION+ADVANCE：祁妄暴露旧审计术语；林照夜拒绝替他隐瞒对当前病例有影响的信息，关系边界重估。
- CH009 高潮准备/ADVANCE：医院凌晨批量复核将23个旧记录推入清退队列；林照夜找到“持续观察见证”临时受理条款。
- CH010 高潮/PAYOFF：林照夜用逐案见证而非一键担保阻止错误清退；祁妄提交旧审计码作证，触发47人索引；ARC闭环并进入更大主线。
''')

    write_tx("STATE_APPLIED", state_applied=True, route_updated=False)
    git_commit("state: apply CH003 ledger to authoritative sources")


def stage_route_updated() -> None:
    if read_tx()["status"] != "STATE_APPLIED":
        raise RuntimeError(f"expected STATE_APPLIED, got {read_tx()['status']}")
    verify_source()

    write("00_作品总控.md", '''# 作品总控 / ROUTER ONLY

## 基本信息

作品名：夜班户籍员：我给非人办身份证
作者名：桃枝醒醒
平台：番茄小说
频道：女频
workflow_version：2.2

## 工程路由

formal_until：3
candidate_chapters：[]
current_volume_id：VOL01
current_arc_id：ARC001
current_hot_state_id：HOT_CH001_CH010
current_contract_id：FIRST_3_MANUAL_REVIEW_GATE
next_action：FIRST_3_CHAPTER_MANUAL_REVIEW_REQUIRED

## 最新证据指针

latest_checkpoint：CP_CH003_R3_20260711
latest_chapter_ledger：CHLEDGER-CH003
latest_commit_id：COMMIT_CH003_R3
latest_commit_status：ROUTE_UPDATED_PENDING_COMMIT_CLOSE
latest_light_checkpoint：NONE
latest_state_snapshot：NONE
latest_full_recovery_package：NONE

## 市场知识库引用

market_kb_version：1.1
market_kb_snapshot_id：KB-FOUNDATION-023-SATURATED
market_sample_set_id：JJWXC-FEMALE-CURRENT-20260710-PARTIAL-CROSS-SAMPLE+KB-FOUNDATION-023
market_trope_base_id：STRUCTURAL_TROPE_LIBRARY-v1.1

## 当前高风险引用

risk_refs：[ARC审计/PLOT_NOVELTY_REVIEW_ARC001_PREWRITE.md#RISK-ARC001-01, ARC审计/PLOT_NOVELTY_REVIEW_ARC001_PREWRITE.md#RISK-ARC001-02, ARC审计/PLOT_NOVELTY_REVIEW_ARC001_PREWRITE.md#RISK-ARC001-03, ARC审计/PLOT_NOVELTY_REVIEW_ARC001_PREWRITE.md#RISK-ARC001-04]

## 发布创建信息

publication_account_or_author：桃枝醒醒
publication_setup_status：PUBLICATION_SETUP_READY
publication_setup_ref：publication-setup/夜班户籍员：我给非人办身份证/TOMATO_PUBLICATION_SETUP.json

## 生产目标引用

production_goal_ref：工程元数据/GOAL_200K_20260711.json
architecture_ref：全书总纲.md

## 规则

1. 00 只保存指针、状态机位置和证据引用。
2. next_action 必须是可执行动作。
3. 提交事务未 COMMITTED 时，不得把 formal_until 指向该章。
4. 恢复时先检查 latest_commit_id，再执行 MILLION_WORD_RESUME。
5. 前三章全部COMMITTED后必须停在FIRST_3_CHAPTER_MANUAL_REVIEW_REQUIRED；未经用户明确人工批准不得写CH004。
6. 本工程仅存在于 `web-newbook-female-20260710` 隔离分支；服务器 Codex 完成 LTS 优化前禁止改写 main/CURRENT.json/共享 market-kb mutable core。
''')

    write("08_章节事实账本.md", '''# 章节事实账本 / CHAPTER_LEDGER INDEX

> 本文件是章节事实账本唯一总索引。CH001原内嵌账本已按原内容外置到 `章节账本/CHLEDGER-CH001.md`；自CH002起每章使用独立不可变账本资产，避免20万字工程单文件无限膨胀。事实权威仍是本索引指向的唯一章节账本，不产生第二事实源。

formal_until：3
latest_ledger：CHLEDGER-CH003
latest_ledger_ref：章节账本/CHLEDGER-CH003.md

## 已提交账本索引

- CHLEDGER-CH001：COMMITTED / COMMIT_CH001_R2 / `章节账本/CHLEDGER-CH001.md`
- CHLEDGER-CH002：COMMITTED / COMMIT_CH002_R2 / `章节账本/CHLEDGER-CH002.md`
- CHLEDGER-CH003：ROUTE_UPDATED_PENDING_COMMIT_CLOSE / COMMIT_CH003_R3 / `章节账本/CHLEDGER-CH003.md`

## 索引规则

1. 只有 `CHAPTER_STRONG_QA PASS` 的章节才能生成独立 CHLEDGER。
2. `formal_until` 只在对应提交事务进入 `ROUTE_UPDATED` 后推进。
3. 每个 CHLEDGER 的 `state_apply_plan` 只允许应用一次；恢复时以 `提交事务/<commit_id>.json` 判断阶段。
4. 独立账本资产不得在后续章节中改写历史事实；真实RETCON必须走正式RETCON协议。
''')

    l1 = (PROJECT / "L1_全书主状态.md").read_text(encoding="utf-8")
    if "formal_until：2" not in l1:
        raise RuntimeError("L1 expected formal_until 2 before CH003 route update")
    (PROJECT / "L1_全书主状态.md").write_text(l1.replace("formal_until：2", "formal_until：3", 1), encoding="utf-8")

    write_tx("ROUTE_UPDATED", state_applied=True, route_updated=True)
    git_commit("route: advance night registrar to formal CH003 manual-review gate")


def stage_committed() -> None:
    if read_tx()["status"] != "ROUTE_UPDATED":
        raise RuntimeError(f"expected ROUTE_UPDATED, got {read_tx()['status']}")
    verify_source()

    write("QA/QA_CH001.md", '''# QA / CRITIC AUDIT — CH001

chapter：CH001
formal_version：CH001-R2
title：凌晨零点，17号窗口来了个死人
contract：CONTRACT_CH001_CH003#CH001
critic_mode：DEEP
checkpoint：CP_CH001_R2_20260711
sha256：29ff9f39a52845acb8cb2007653db81b421fd17f1a73876ac736a6b0ea9058a3
character_count_utf8_decoded：4714
result：STRONG_QA_PASS
commit_id：COMMIT_CH001_R2
commit_status：COMMITTED

## Critic issues and repairs

1. `AI类型自觉泄露`：R1出现“没有奖励、没有倒计时弹窗”，林照夜无系统文类型意识。R2删除元类型比较，只保留人物真实可读字段。VERIFY PASS。
2. `人物决策边界不足`：R1选择“同住人”前风险权衡不足，可能像剧情强迫手滑。R2明确她知道“可申请撤回不等于立即撤销”，在三处实体反馈已出现、退回后果不可见与共享地址责任边界可见之间主动选择后者，并口头限定不开放其他权限。VERIFY PASS。

## Strong QA

PASS：合同核心、时间23:42→00:07、17号窗口地点、PROP001/PROP002、折行未越界、夜间闭馆社会约束、人物限知、林照夜职业基线、因果链、2019日期数值、L0锁、标题匹配、基础文风。

state_apply_result：L4/03/04/05/06/尺度账本/L1/L3 APPLIED_ONCE
formal_ref：正文/第001章_凌晨零点，17号窗口来了个死人.md
''')

    write("QA/QA_CH002.md", '''# QA / CRITIC AUDIT — CH002

chapter：CH002
formal_version：CH002-R2
title：这个“同住人”，删不掉
contract：CONTRACT_CH001_CH003#CH002
critic_mode：DEEP
checkpoint：CP_CH002_R2_20260711
sha256：b09d14225a37a28011acbb3395361dfaef9a5e8150ffaec74180815a5be147c8
character_count_utf8_decoded：4841
result：STRONG_QA_PASS
commit_id：COMMIT_CH002_R2
commit_status：COMMITTED

## Critic issues and repairs

1. `伏笔越权`：R1冲突码含20190917，提前削弱CH003日期钩子。R2改为`LJ-CID/DEL-RF-047`，只保留未知尾码。VERIFY PASS。
2. `职业数据处理`：R1把敏感尾码写在作废补正告知书背面。R2改为夜班异常事项记录本并锁回值班抽屉。VERIFY PASS。
3. `知识节奏提前`：R1直接显示种属字段“折行”。R2改为【受理权限不足】锁定，只允许祁妄解释当前路线记录风险。VERIFY PASS。

## Strong QA

PASS：撤回前置条件、04:00时限、分项权限、基础身份最小受理、PROP003生成、00:08→00:27连续、17号窗口→东侧门连续、无任意瞬移、普通安保限知、047未知、祁妄#07未泄露、林照夜先测试撤回路径再建立信息边界、临时卡不自动附带六类权限、标题“删不掉”存在合法解除路径说明。

state_apply_result：L4/03/04/05/06/尺度账本/L1/L3 APPLIED_ONCE
formal_ref：正文/第002章_这个“同住人”，删不掉.md
''')

    write("09_QA问题与修复记录.md", '''# QA、Critic 与返修记录 / INDEX

> 本文件只保存章节QA路由和最新状态。每章详细Critic、返修、Candidate Verify、Strong QA证据保存到 `QA/QA_CHxxx.md`；checkpoint保存正文哈希与冻结版本；提交权威仍是`提交事务/<commit_id>.json`。不建立第二事实源。

## 索引

- CH001：STRONG_QA_PASS / COMMITTED / `QA/QA_CH001.md` / CP_CH001_R2_20260711 / COMMIT_CH001_R2
- CH002：STRONG_QA_PASS / COMMITTED / `QA/QA_CH002.md` / CP_CH002_R2_20260711 / COMMIT_CH002_R2
- CH003：STRONG_QA_PASS / ROUTE_UPDATED_PENDING_COMMIT_CLOSE / `QA/QA_CH003.md` / CP_CH003_R3_20260711 / COMMIT_CH003_R3

## 当前门禁

formal_until：3
first_three_critic_mode：DEEP
first_three_strong_qa：PASS x3
next_gate：FIRST_3_CHAPTER_MANUAL_REVIEW_REQUIRED
CH004_write_allowed：false

## 索引规则

1. CHAPTER_STRONG_QA FAIL不得生成正式章节账本或提交事务推进。
2. Critic问题必须有定位、证据、影响和修复要求；无问题可PASS，不机械返修。
3. Candidate Verify只复核Critic指出的问题。
4. 详细QA资产按章保存，避免70章工程让单一QA文件无限膨胀。
5. QA资产记录审查证据，不替代CHAPTER_LEDGER事实权威。
''')

    write("handoff/FIRST_3_CHAPTER_MANUAL_REVIEW_20260711.md", '''# 《夜班户籍员：我给非人办身份证》前三章人工检阅包

status：FIRST_3_CHAPTER_MANUAL_REVIEW_REQUIRED
branch：web-newbook-female-20260710
workflow：2.2-LTS
project：夜班户籍员：我给非人办身份证
author：桃枝醒醒
formal_until：3
CH004_write_allowed：false

## 门禁说明

根据新书标准流程，前三章必须分别完成 Critic、Candidate Verify、checkpoint、CHAPTER_STRONG_QA、CHAPTER_LEDGER、CHAPTER_COMMIT_TRANSACTION 并进入 COMMITTED。三章全部完成后必须停下来交用户人工检阅；未经明确批准，不得写CH004或继续批量生产到20万字。

## CH001

标题：第1章 凌晨零点，17号窗口来了个死人
formal_ref：正文/第001章_凌晨零点，17号窗口来了个死人.md
version：CH001-R2
character_count_utf8_decoded：4714
sha256：29ff9f39a52845acb8cb2007653db81b421fd17f1a73876ac736a6b0ea9058a3
critic_mode：DEEP
critic_result：ISSUE_FOUND_THEN_REVISED
candidate_verify：PASS
strong_qa：PASS
ledger：CHLEDGER-CH001
commit_id：COMMIT_CH001_R2
commit_status：COMMITTED

核心结果：00:00异常夜窗开启；普通系统显示祁妄死亡注销、异常核心身份已删除；林照夜在明确责任边界后主动选择“同住人”共享地址核验，本地临时异常受理资格激活。

## CH002

标题：第2章 这个“同住人”，删不掉
formal_ref：正文/第002章_这个“同住人”，删不掉.md
version：CH002-R2
character_count_utf8_decoded：4841
sha256：b09d14225a37a28011acbb3395361dfaef9a5e8150ffaec74180815a5be147c8
critic_mode：DEEP
critic_result：ISSUE_FOUND_THEN_REVISED
candidate_verify：PASS
strong_qa：PASS
ledger：CHLEDGER-CH002
commit_id：COMMIT_CH002_R2
commit_status：COMMITTED

核心结果：合法撤回同住关系需先核验双方基础身份；林照夜只为祁妄开放临时基础身份，其他六类权限全部不碰；047作为未知批次尾码出现；祁妄获限时临时卡；同秒双离场记录证明交通识别冲突真实存在。

## CH003

标题：第3章 我给他开了交通权限，然后我被禁行了
formal_ref：正文/第003章_我给他开了交通权限，然后我被禁行了.md
version：CH003-R3
character_count_utf8_decoded：6179
sha256：4f745078386f034eb04bb895620f06febedbd45a9a0c31830ce0d157bcc340ab
critic_mode：DEEP
critic_result：ISSUE_FOUND_THEN_REVISED
candidate_verify：PASS
strong_qa：PASS
ledger：CHLEDGER-CH003
commit_id：COMMIT_CH003_R3
commit_status：COMMITTED

核心结果：林照夜先拒绝未读责任的交通权限；轨行区儿童危机中，普通地铁救援持续，她人工限定紧急生命救助、一次、15分钟、A口至K14连续节点并主动担保；祁妄沿真实节点折行救人，K13三路结算失败；林照夜实名交通服务暂停复核；责任详情显示2019-09-17 02:13:44，她首次把祁妄身份冲突日期与母亲死亡/旧档案库火灾日期对齐。

## 三章合计

character_count_utf8_decoded_total：15734
critic_deep：3/3
candidate_verify：PASS 3/3
strong_qa：PASS 3/3
commit_status：COMMITTED 3/3

## 人工检阅重点

1. CH001书名承诺与夜窗钩子是否足够强，是否愿意自然点下一章？
2. 林照夜是否表现为“能力强但不是全知/不为剧情降智”，尤其同住选择、最小基础身份和CH003交通担保三个决定是否成立？
3. 祁妄是否有吸引力但没有变成神秘万能男、瞬间宠妻或无代价超能力工具？
4. 权限/担保/折行规则是否能看懂，是否过于技术化或说明书化？
5. CH003轨道救援是否同时兑现了能力、救人、代价和主线日期钩子，还是显得人为安排？
6. 三章标题、分段、对话和章尾是否存在明显AI批量模板感？
7. 是否批准进入CH004，并继续按既定70章/约20万字目标生产？

## 下一动作

等待用户明确人工结论：
- `前三章通过，继续写到20万字`：解除CH004写作门禁，执行MILLION_WORD_RESUME并从CH004继续。
- 用户给具体问题：只按问题做定向返修、重新Critic/Strong QA/提交，再回到人工检阅门禁。
''')

    write_tx("COMMITTED", state_applied=True, route_updated=True, completed_at="2026-07-11T00:05:00+08:00")

    ctrl = (PROJECT / "00_作品总控.md").read_text(encoding="utf-8")
    ctrl = ctrl.replace("latest_commit_status：ROUTE_UPDATED_PENDING_COMMIT_CLOSE", "latest_commit_status：COMMITTED", 1)
    (PROJECT / "00_作品总控.md").write_text(ctrl, encoding="utf-8")

    ledger_index = (PROJECT / "08_章节事实账本.md").read_text(encoding="utf-8")
    ledger_index = ledger_index.replace("CHLEDGER-CH003：ROUTE_UPDATED_PENDING_COMMIT_CLOSE", "CHLEDGER-CH003：COMMITTED", 1)
    (PROJECT / "08_章节事实账本.md").write_text(ledger_index, encoding="utf-8")

    workflow = ROOT / ".github/workflows/ch003-state-apply-temp.yml"
    helper = ROOT / "tools/tmp_apply_ch003_state_20260711.py"
    if workflow.exists():
        workflow.unlink()
    if helper.exists():
        helper.unlink()

    git_commit("commit: close CH003 and enter first-three manual review gate")


def main() -> None:
    verify_source()
    status = read_tx()["status"]
    if status == "FORMAL_WRITTEN":
        stage_state_applied()
        status = read_tx()["status"]
    if status == "STATE_APPLIED":
        stage_route_updated()
        status = read_tx()["status"]
    if status == "ROUTE_UPDATED":
        stage_committed()
        status = read_tx()["status"]
    if status != "COMMITTED":
        raise RuntimeError(f"unexpected terminal transaction status: {status}")
    print("CH003 transaction terminal state: COMMITTED")


if __name__ == "__main__":
    main()
