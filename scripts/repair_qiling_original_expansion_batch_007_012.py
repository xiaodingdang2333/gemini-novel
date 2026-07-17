from __future__ import annotations

import json
import re
from pathlib import Path

TITLE = "七零听声鉴宝：她靠收破烂掀翻全厂"
ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels" / TITLE
BODY = PROJECT / "正文"
AUDITS = PROJECT / "audits"
LENGTH_POLICY = PROJECT / "工程元数据" / "CHAPTER_LENGTH_POLICY.json"

policy = json.loads(LENGTH_POLICY.read_text(encoding="utf-8"))
MIN_CJK_CHARS = int(policy["hard_min_cjk_chars"])

# Each addition is tied to the chapter's existing action, evidence chain and transition.
# CH012 already exceeds the project P0 threshold and is validated without padding.
ADDITIONS = {
    7: """为核实那枚半圆验收章究竟在什么时候出现，陆谨行让档案员把技术科旧章登记、运输队油票和城东轧钢场门房收条按日期铺开。旧章登记写着三年前报废，之后却有四张油票留下相同缺口；最早一张正好出现在城东小回炉重新点火的月份。四张油票的司机不同，车辆也不同，说明旧章不是周长河临时拿到的个人物件，而是一件被反复使用的验收工具。苏棠又比对盖章位置：印记总落在油票背面右下角，避开财务核销栏，却能让司机相信货物已经由厂方人员接收。调查组据此把“谁开车”与“谁验收”拆开追查，不再让司机供述承担整条路线。周长河随后补充，那晚接货人没有核对管子数量，只先看捆扎铁丝上的黄色漆点，再盖章放行。黄色漆点正是锅炉房按拆卸顺序做的批次标记，能认出它的人至少接触过大修退料记录。这个细节仍不能直接指向某个人，却把接货者的知情范围缩小到厂内技术、材料和锅炉相关人员，而不是城东随便一个穿工作服的人。""",
    8: """封存取样台前，县化验所人员提出再做一次现场盲取。六个凹槽全部用纸板遮住，由街道干部临时抽签决定取样位置，轧钢场负责人不得靠近。第三槽以外抽出的两块钢样，一块夹杂物超限，一块碳含量偏低；负责人平日指定的第三槽样块却恰好达到标准。三份结果并排后，固定位置取样不再只是磨损痕迹推出来的猜测，而成为一次可重复验证的流程偏差。老徐又交代，每逢红星厂验收前，他们会提前把耐热管熔出的好料切下一小块放进第三槽，剩余钢水再掺入普通废钢。苏棠要求把这段口供与煤耗、熔炼时间和钢坯重量分开核算。账册显示所谓同一炉次有时相隔六个小时才出坯，煤耗却只够一次熔炼，进一步说明“同炉”编号下面实际混着不同批次。这样，即便老徐之后翻供，取样台、化验结果和能源记录仍能彼此支撑。""",
    9: """八台车的追踪没有只靠电话确认。调度室把出厂证、油漆检验卡和公社签收回执逐台装袋，县农机站则安排当地人员拍下铅封、机号和变速箱外壳编号，再通过电话逐项复述。两台偏远公社的机器无法当夜运回，陆谨行便要求先拆下启动钥匙，由公社干部、机手和供销员三方在停用记录上签名，防止口头答应后继续使用。第二天清晨，其中一名机手主动报告，封车前曾发现二挡偶尔自行回空挡。这个现象不能直接证明齿轮开裂，却与粮站车辆的故障表现一致，因此被列为优先拆检对象。与此同时，苏棠重新检查那台被额外写入名单的七一零三。她没有把“必须先拆”理解为有人要毁证，也保留另一种可能：写字者也许知道车里藏着证据，担心它按正常流程出厂后再也找不回来。调查组因此同时封存车辆和名单原件，不先按善意或恶意给匿名者定性。这个处理让后续拆车的目的从“寻找坏齿轮”改为“解释异常备注”，也避免所有人只盯着已经熟悉的材料缺陷。""",
    10: """老严的个人记录簿并没有立刻被当作完整证据。调查组随机挑出其中两批“初检不合格、复检合格”的材料，分别回查化验室原始温度记录、样品磨制登记和车间投料时间。第一批的复检样品登记在初检报告出具前就已经磨好，时间顺序不可能成立；第二批的样片重量与原始取样记录相差近一半，却没有重新切样手续。两处矛盾都与老严记录相符，使他的簿子从个人备忘变成可以由外部记录验证的线索。对于藏在七一零三里的纸袋，工会人员又检查了折痕和油浸边界。纸袋被铁片固定后至少随车完成过一次空载试验，油迹已经从底部缓慢爬到封口，不像调查开始后匆忙塞入。由此可以排除老严为自保临时伪造藏证现场的部分可能。苏棠仍要求把老严隐瞒不报的责任单列：保存证据不能抵消他曾允许不合格材料继续复检投产。证据价值与个人责任被分开后，他交出的七批记录才不会因为其自身过错被整体否定。""",
    11: """旧铁柜里的临时领料单随后按纸张批次重新分类。最上面的十六张来自材料科现用表格，底下九张却使用三年前停印的旧版纸，页脚编号与城东轧钢场委托证明属于同一印刷批次。保卫科检查柜底灰尘，发现旧版单据长期压在下面，最近才被整摞翻动，并非调查开始后有人临时塞入。陆谨行让印章管理员逐枚制作对照拓印：部分单据上的技术科章来自现用真章，另一些缺口位置则与城东油票上的报废旧章一致。两种章混在同一柜里，说明这条通道既利用过正式权限，也利用过本应销毁的工具。何万成只能说明自己用过哪些单据，无法解释旧章来源；调查组因此没有把开柜等同于案件查清，而是把空白单据、印章来源和实际使用者拆成三条后续追踪线。""",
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

for chapter in range(7, 13):
    matches = list(BODY.glob(f"CH{chapter:03d}_*.md"))
    if len(matches) != 1:
        errors.append(f"chapter {chapter}: expected one file, got {matches}")
        continue

    path = matches[0]
    text = path.read_text(encoding="utf-8")
    operation = "VALIDATED_EXISTING"
    new_text = text

    if chapter in ADDITIONS:
        addition = ADDITIONS[chapter].strip()
        addition_paragraphs.append(addition)
        if addition not in text:
            paras = re.split(r"\n\s*\n", text.rstrip())
            new_text = "\n\n".join(paras[:-1] + [addition, paras[-1]]) + "\n"
            operation = "EXPANDED"
        else:
            operation = "ALREADY_EXPANDED"

    count = cjk_count(new_text)
    hits = pollution_hits(new_text)
    if count < MIN_CJK_CHARS:
        errors.append(f"chapter {chapter}: still underlength {count}; required {MIN_CJK_CHARS}")
    if hits:
        errors.append(f"chapter {chapter}: pollution patterns {hits}")

    planned.append({
        "chapter": chapter,
        "path_obj": path,
        "new_text": new_text,
        "cjk_char_count": count,
        "required_min_cjk_chars": MIN_CJK_CHARS,
        "operation": operation,
        "pollution_hits": hits,
    })

if len(addition_paragraphs) != len(set(addition_paragraphs)):
    errors.append("duplicate exact addition paragraph detected across chapters")

if errors:
    raise SystemExit("preflight failed:\n- " + "\n- ".join(errors))

for item in planned:
    path = item["path_obj"]
    assert isinstance(path, Path)
    path.write_text(str(item["new_text"]), encoding="utf-8")

report_chapters = [
    {
        "chapter": item["chapter"],
        "cjk_char_count": item["cjk_char_count"],
        "required_min_cjk_chars": item["required_min_cjk_chars"],
        "path": item["path_obj"].relative_to(ROOT).as_posix(),
        "operation": item["operation"],
        "pollution_hits": item["pollution_hits"],
    }
    for item in planned
]

report = {
    "schema_version": "1.2",
    "repair_id": "QILING_ORIGINAL_EXPANSION_CH007_CH012_20260717",
    "method": "ATOMIC_CHAPTER_SPECIFIC_ORIGINAL_SCENE_EXPANSION_NO_SHARED_TEMPLATE",
    "length_policy_ref": LENGTH_POLICY.relative_to(ROOT).as_posix(),
    "hard_min_cjk_chars": MIN_CJK_CHARS,
    "chapters": report_chapters,
    "preflight": "PASS_ALL_BEFORE_WRITE",
    "result": "PASS",
}
AUDITS.mkdir(parents=True, exist_ok=True)
(AUDITS / "ORIGINAL_EXPANSION_CH007_CH012_20260717.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(report, ensure_ascii=False))
