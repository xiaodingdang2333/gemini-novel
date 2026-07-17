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
    25: """七天试行并没有只统计多填了多少张表。工会把各车间退料减少量、待修复件数量和实际生产节拍并排列出，发现真正耗时最多的不是编号，而是过去无人负责的旧件需要重新确认状态。机修车间那二十多只夹具中，七只当天便被认领并安排修复，五只确认为报废，其余进入限期复查；原先堆在后门的灰区反而缩小了。苏棠要求把每次拒绝登记的理由也留下，区分确有生产困难、记录缺失和故意逃避追溯。技术科旧试验间开封前，设备科还调出三年前的用电曲线和试验排班，发现事故后那台疲劳试验机曾在没有正式任务单的情况下短时启动两次。启动时间都发生在夜班交接后，说明旧房间并非封存后从未使用。这个异常不能证明谁动过第三只齿轮箱，却给后续核对试验记录提供了明确时间窗口。""",
    26: """为区分机器偏载与材料缺陷各自造成的影响，县机械研究室没有直接照搬三年前结论。他们用合格对照齿轮在修复后的试验台上重复低载工况，再用R-17同批残样做金相和硬度分区。对照齿轮在同样载荷下没有出现异常温升，R-17残样却在夹杂密集区呈现明显硬度波动。研究室据此写明：设备问题会放大受力不均，但不足以解释材料在低于规定载荷时提前崩裂。事故前的维修申请也重新核对了流转路径，签收章属于设备科，值班记录证明申请确实送达，并非周永福事后补写。苏棠把“机器缺陷”“材料异常”“继续试验决策”分成三栏，任何一栏都不能替另一栏免责。第三只齿轮箱的称重与旧照片比对还发现，箱内少了一组原装轴承，拆除痕迹早于本次开封，说明事故物料在封存前已经被再次处理。研究室又把第一次崩裂前后的转速曲线与第二次复试记录叠在一起。第二次试验不仅垫平了地脚，还降低了初始载荷增长速度，并更换了取样位置，因此“复试合格”并不是在同一条件下推翻第一次失败。设备科老工程师据此要求把两次试验分别编号，原始曲线、调整项目和批准人都保留，禁止再用一句“设备异常，结果无效”抹掉首轮数据。周永福受伤当天的防护罩照片也被重新测量，飞件凹痕方向与机架右侧下沉一致，却不能排除材料提前崩裂共同造成的影响。调查组最终把事故写成三条并行因果：设备长期失准增加危险，材料夹杂导致低载提前破坏，管理人员在维修未完成时恢复试验扩大了后果。""",
    27: """周永福允许拍照后，县技术人员先做页码连续性检查。笔记中有两页被油污粘住，揭开后仍能看见事故前一周的振动数据和停机建议，墨迹老化程度与相邻页一致。调查组没有把这些记录带回厂里，而是在修理厂现场生成两套照片索引，每张都标明页码、拍摄人和见证人。苏棠又请周永福逐项区分亲历、推断和后来听说：他亲眼看见短斗车、确认未走主地磅；至于车上是否装着全部失败坯，他拒绝判断。这个边界被原样写入记录。回厂后，工会调出当年补偿协议，发现协议只确认工伤待遇，没有技术事故责任结论；后来档案里出现的“本人承认操作失误”来自另一份单独说明。两份文件不再被合并成一个意思，周永福也不再被迫用接受补偿来证明自己认可事故定性。""",
    28: """评比结果复核时，评委没有只看最终选中了多少件材料，而是逐件检查每个用途限制是否能由第二组人员重复判断。废料场小组找回的四件材料中，有一只厚壁套筒在复测时发现内孔偏心，仍可改作定位垫套，却不能按原计划加工衬套。小组主动修改用途，得分没有被扣，反而证明流程允许后续证据改变方案。技术科也补回一件此前放弃的耐热板，但注明只能用于无压隔热位置。两组互相修正后，评比从输赢变成了用途边界验证。黄庆民交出的旧车次记录则经过纸张、日期和地磅班次核对，确认记录确实形成于事故后，而不是停职期间临时伪造。记录中的“技术留样”仍不能说明具体数量，调查组因此只用它证明剩余材料没有正常进入废料场，不把黄庆民的推测当成最终去向。""",
    29: """旧机修仓库的十几批出库记录随后逐项与收货单位的缺料申请比对。八批能找到对应生产需求，另外三批的申请日期却晚于材料出库，像是货先送到、手续之后才补。红星机械厂收到的一批毛坯还使用了已经停用的临时编号，编号格式与三年前事故样件相同。调查组没有据此追认现有零件来源，而是把当年加工任务、领料重量和成品数量重新平衡，确认至少有一百多公斤材料没有进入登记产品。退休司机的油耗账也由运输站旧油票印证：当天多领的柴油数与第二段路程相符。这样，司机记忆不再是孤立口供。对于剩余二十四公斤差额，苏棠坚持保留切割损耗、金相取样和称量误差三个可能项，未取得原始记录前不写成已全部追回，避免新的总数再次掩盖不清楚的部分。""",
    30: """县里随后用新到的轴承样环做了一次不预告复核。文件组确认供货合同、炉次证明、硬度报告和运输记录全部真实，实物组则按随机号抽取六只样环，不提前知道检测结论。六只中只有两只出现细断音，若按过去“抽一只合格即可放行”的习惯，整批很可能直接入库。检验科改用分层抽样，把不同箱位和不同重量区间分别取样，超声结果显示缺陷集中在同一轧制段，并非整批平均分布。苏棠没有把这次异常归入谢广源旧案，因为供应方没有伪造记录，问题来自原有检验方案没有覆盖局部层状缺陷。她把新制度最后补成三道门：文件证明材料是谁、从哪里来；常规检验证明已检查的项目合格；异常筛查负责提示现有项目可能没有问到的问题。三道门任何一道都不能替代另外两道。考试通知也随之修改，学徒不仅要找出异常，还要说明下一步由谁验证、如何保留错误判断，以及何时可以解除待检。这样，制度的终点不再是找到一个永远正确的人，而是让错误能够被发现、被纠正，并且留下可以追溯的过程。""",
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

for chapter in range(25, 31):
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
    "repair_id": "QILING_ORIGINAL_EXPANSION_CH025_CH030_20260717",
    "method": "ATOMIC_CHAPTER_SPECIFIC_ORIGINAL_SCENE_EXPANSION_NO_SHARED_TEMPLATE",
    "length_policy_ref": POLICY_PATH.relative_to(ROOT).as_posix(),
    "hard_min_cjk_chars": MIN_CJK,
    "chapters": [item["receipt"] for item in planned],
    "preflight": "PASS_ALL_BEFORE_WRITE",
    "result": "PASS",
}
AUDITS.mkdir(parents=True, exist_ok=True)
(AUDITS / "ORIGINAL_EXPANSION_CH025_CH030_20260717.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(report, ensure_ascii=False))
