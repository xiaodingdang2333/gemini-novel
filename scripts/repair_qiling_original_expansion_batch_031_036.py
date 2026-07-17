from __future__ import annotations

import json
import re
from pathlib import Path

TITLE = "七零听声鉴宝：她靠收破烂掀翻全厂"
ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels" / TITLE
BODY = PROJECT / "正文"
AUDITS = PROJECT / "audits"
POLICY_PATH = PROJECT / "工程元数据" / "CHAPTER_LENGTH_POLICY.json"

policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
MIN_CJK = int(policy["hard_min_cjk_chars"])

ADDITIONS = {
    31: """样块柜被破坏后的第一轮现场复原没有只围着那截钢丝打转。保卫科把停电前后二十分钟内经过废料场的人员、工具借用和配电房操作分别列成三张表，再由工会单独核对。结果显示，窄口改锥当天共有四把被借出，两把已按时归还，一把留在热处理车间，另一把登记为检查旧试验间漏水。假检修条使用的纸张来自值班室公用便笺，任何夜班人员都可能取得，不能凭纸张来源锁定电工。维修工还复原了通风孔插销的开启动作，确认破坏者必须熟悉柜内结构，并提前准备带弯钩的细钢丝，不是临时起意。赵师傅把二十四袋碎片的称重结果与三处副本逐一核对，发现总重量少了二百多克。缺失部分集中在两块耐热合金样块，说明砸柜不仅为了毁坏记录，也可能有人取走了特定碎片。苏棠此时已听不清众人说话，只用纸笔要求把“破坏标准”和“取走材料”作为两条待查目的分别记录，避免过早假定只有一个动机。""",
    32: """验收结束后，县检查员没有只保留最终正确率，而是抽查三组的原始判断卡。第一组曾把一块铸钢写成低碳钢，第二组随后根据断口和重量纠正；第三组对锈蚀旧轴始终无法达成一致，最终进入待检。错误、修正和未决状态都被完整保留，没有为了让验收数字好看而只抄最终答案。检查员又临时调换两块外观相近的样品位置，观察值守人员是否只背编号。仓库员先核重量卡，发现位置与数据不符，当场暂停测试并要求重新封签。这个动作证明新流程依赖的是可交叉核对的数据，而不是对柜中位置的记忆。苏棠没有参与任何提示，只在最后审核记录是否写清“谁提出异议、依据是什么、如何复核”。县里据此要求其他单位推广时必须保留争议卡和待检去向，不能只上报一次分类正确率。样块库恢复工作也改成轮换制，任何人连续操作超过一小时便换手，既防止疲劳误判，也避免某个人重新成为唯一掌握全部样块的人。""",
    33: """旧试验炉的开启记录随后与配电房用电曲线相互核对。事故后半年内，炉体曾出现三次短时升温，每次都没有正式试验任务，却伴随清灰工具和耐火泥领用。两次发生在旧铸造仓转料前，一次发生在固定位置取样制度开始后。调查组不能据此证明炉内每次烧过什么，但足以说明“封存后从未启用”的说法不成立。老钱笔记中那句“转旧铸造仓”也由家属现场见证拍照，纸张页码与前后清炉记录连续，墨迹和油污状态一致。为了防止私人笔记承担过重证明责任，县技术人员又查到一张旧工具领用单：同日借出的长柄铁钩直到两个月后才归还，归还地点正是旧铸造仓。排料沟凿开后，沟壁不同位置分别取样，蓝色纤维只集中在连接试验炉的一段，靠近冷却池处则混有金属氧化皮和蜡纸残留。物证分布与“样块从炉底盒移出、经排料沟处理”的路径相符，却仍不能替代具体经手人证据。苏棠要求时间线中每一项都标注来源等级：实物、正式记录、私人记录或人员陈述，任何较弱材料都不得单独支撑最终责任。""",
    34: """七块金属的平行化验完成后，三家机构又交换了盲编号结果。县化验所不知道红星厂的初判，第三方研究室也不知道样块来自冷却池，三方仍分别发现夹杂、偏析和层状缺陷。调查组随后把冷却池位置图、周永福笔记中的取样孔位和两块样件的锯口方向叠在一起，确认至少两块确属三年前原始取样，而非后来投入的普通废渣。旧值守员承认砸柜后，公安没有直接用口供闭案，而是让他带路复现停电、取螺钉、勾插销和倒入炉渣的顺序。复现中只有熟悉柜顶通风孔的人能在十分钟停电窗口内完成，工具袋中的改锥尺寸也与缺失螺钉吻合。他供述取走两块耐热合金碎片，是担心上面残留的旧炉渣会与冷却池材料对应。失踪重量由此与现场称重差额闭合。沈开山的责任仍未与砸柜行为混同：他的隐瞒造成原始材料失去身份，值守员则为掩盖个人搬运责任实施了新的破坏。两条责任链分别形成收据和封存清单。""",
    35: """联合复核会结束前，检查组又做了一轮反向压力测试。他们分别假设三种争议成立：周永福笔记不可采、老钱家属不同意继续使用记录、旧值守员撤回口供。每撤掉一项，剩余的炉次重量、冷却池样块、转仓记录、车辆路线和产品缺陷仍能支撑主要事实，只是个别经手细节回到待查。反过来，如果拿走冷却池平行化验和转仓重量两项核心物证，仅靠个人陈述便无法证明失败材料已在出炉时不合格。检查组据此给证据分层：核心物证必须能独立复核，辅助记录用于连接时间和地点，口供只解释本人行为，不替他人定责。全厂炉次清查也先做了小范围演练。锅炉房、起重车间和齿轮车间各随机抽一批旧库存，普通仓库员依照用途风险、来源完整性和炉次逻辑筛选。三批中有一批文件齐全却材料类别矛盾，另一批来源缺失但用途低风险，处理结果分别是停用复核和隔离待检，而不是一律报废。苏棠只审核分类依据，没有听任何样件。演练证明新清查能够在控制生产影响的同时优先拦住高风险矛盾。""",
}

POLLUTION_PATTERNS = {
    "FIRST_SUPPLEMENT_CHECK": re.compile(r"第一次补查"),
    "SECOND_REVIEW": re.compile(r"第二次复盘"),
    "NAMED_CHAPTER_NUMBERED_RECHECK": re.compile(r"在《[^》]+》这一轮的第.{0,12}次复查中"),
    "RETURN_TO_PLACE_CHECK_OBJECT": re.compile(r"回到[^，。！？\n]{1,20}(?:核对|复核)[^，。！？\n]{1,24}时"),
}


def cjk_count(text: str) -> int:
    return len(re.findall(r"[\u3400-\u9fff]", "\n".join(text.splitlines()[1:])))


def pollution_hits(text: str) -> list[str]:
    return [name for name, pattern in POLLUTION_PATTERNS.items() if pattern.search(text)]


planned: list[dict[str, object]] = []
errors: list[str] = []
addition_paragraphs: list[str] = []

for chapter in range(31, 37):
    matches = list(BODY.glob(f"CH{chapter:03d}_*.md"))
    if len(matches) != 1:
        errors.append(f"chapter {chapter}: expected one file, got {matches}")
        continue

    path = matches[0]
    text = path.read_text(encoding="utf-8")
    addition = ADDITIONS.get(chapter)
    if addition:
        addition_paragraphs.append(addition.strip())
        if addition.strip() in text:
            new_text = text
            operation = "ALREADY_APPLIED"
        else:
            paras = re.split(r"\n\s*\n", text.rstrip())
            new_text = "\n\n".join(paras[:-1] + [addition.strip(), paras[-1]]) + "\n"
            operation = "EXPANDED"
    else:
        new_text = text
        operation = "VALIDATED_EXISTING"

    count = cjk_count(new_text)
    hits = pollution_hits(new_text)
    if count < MIN_CJK:
        errors.append(f"chapter {chapter}: still underlength {count}, required {MIN_CJK}")
    if hits:
        errors.append(f"chapter {chapter}: forbidden template pattern found: {hits}")

    planned.append({
        "chapter": chapter,
        "path_obj": path,
        "new_text": new_text,
        "receipt": {
            "chapter": chapter,
            "cjk_char_count": count,
            "required_min_cjk_chars": MIN_CJK,
            "path": path.relative_to(ROOT).as_posix(),
            "operation": operation,
            "pollution_hits": hits,
        },
    })

for i, left in enumerate(addition_paragraphs):
    for right in addition_paragraphs[i + 1:]:
        left_set = set(re.findall(r"[\u3400-\u9fff]{2,}", left))
        right_set = set(re.findall(r"[\u3400-\u9fff]{2,}", right))
        overlap = left_set & right_set
        if len(overlap) > 8:
            errors.append(f"cross-chapter addition overlap too high: {sorted(overlap)[:12]}")

if errors:
    raise SystemExit("batch preflight failed:\n" + "\n".join(errors))

for item in planned:
    item["path_obj"].write_text(item["new_text"], encoding="utf-8")

report = {
    "schema_version": "1.2",
    "repair_id": "QILING_ORIGINAL_EXPANSION_CH031_CH036_20260717",
    "method": "ATOMIC_CHAPTER_SPECIFIC_ORIGINAL_SCENE_EXPANSION_NO_SHARED_TEMPLATE",
    "length_policy_ref": POLICY_PATH.relative_to(ROOT).as_posix(),
    "hard_min_cjk_chars": MIN_CJK,
    "chapters": [item["receipt"] for item in planned],
    "preflight": "PASS_ALL_BEFORE_WRITE",
    "result": "PASS",
}
AUDITS.mkdir(parents=True, exist_ok=True)
(AUDITS / "ORIGINAL_EXPANSION_CH031_CH036_20260717.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(report, ensure_ascii=False))
