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

# Every addition follows the chapter's existing scene, evidence chain and next-chapter handoff.
# CH024 already carries the batch resolution and is validated without additional padding.
ADDITIONS = {
    19: """为了把五小时停汽的误判与真正的微漏分开，老范把三栋宿舍的阀门开度、回水温度和分段试压结果重新抄成一张时序表。三号楼阀门被人为关小发生在前，洗衣房扩孔用汽发生在夜班时段，地下短管的泄漏则全天持续，三种影响叠在一起才形成看似混乱的压力变化。维修班随后在每个支路临时挂上编号牌，逐段关闭再恢复，记录压力恢复需要的时间。只有经过废弃电缆沟的那一段在重新加压后继续缓慢掉压，其他支路都能稳定。这样，漏点位置不再依靠潮湿保温层的异常回响，而由阀门状态、用汽时段和分段压力共同锁定。苏棠把自己的错误判断保留在表格最前面，又把真正定位漏点的步骤列在后面，明确两者不是前后抵消。她还提出以后遇到同类公共管网异常，先建立用户端变化图，再进行最小区段隔离；只有常规数据与现场筛查同时指向危险，才扩大停用范围。短管切下后，安装方向、焊口距离和泄漏点都由不同人员复测，确保后续追查材料来源时不会把施工位置记错。""",
    20: """四十七公斤临时采购的票据被拆成三条线核对。财务只查付款和开票时间，仓库只查当晚进门重量与暂存位置，锅炉房则回忆安装所需尺寸，三组人员互不查看对方结论。结果显示，修理铺开票时间早于短管进入厂门半小时，票据上的“库存件”不可能由修理铺现货发出；门岗记录的推车重量与四十七公斤相近，却没有装卸工签名；安装工留下的余料长度又与切下短管两端损耗基本吻合。三组记录把假发票、实际送货和现场使用连在一起，但仍没有证明是谁从技术科办公室拨出电话。陆谨行因此要求把办公室使用情况也做成时间表：谁持钥匙、谁在值班、谁离开过、电话附近是否有其他人员。调查发现办事员曾把门敞开去取图纸，装卸工也短暂进入送过文件，分机并非只有三名技术人员能够接触。苏棠坚持将“号码属于沈开山办公室”与“拨号者身份未知”分栏记录，防止调查在证据链最后一步突然用职务替代事实。与此同时，物资站装卸工辨认出送货所用麻绳是站内周转绳，绳结打法与谢广源常用车辆一致，为货物从物资站流向厂内增加了可复核的物证。""",
    21: """三只错型阀门封存后，检验科没有只对比铭牌。技术员按配件厂图册逐项测量阀体高度、弹簧直径、法兰孔距和起跳压力设计值，再把数据与铸号回函对应。两只低压阀的外形经过喷漆和换牌后很接近高压型号，但弹簧线径明显偏小，导向套长度也不一致；第三只无铸号阀门的阀座硬度甚至低于低压产品标准。为了排除长期使用造成变形，配件厂又寄来同型号旧阀数据，差异仍然存在。双人盲检试行因此增加了一项：对高风险备件不能只记录“铸号是否存在”，还要选择一到两个无法靠表面铭牌伪造的结构尺寸。文件组则追查合格证纸张和印章，发现三份证书编号连续，开具日期却比配件厂对应批次出厂时间早一天，说明单据很可能在真实货物到达前就已准备。实物与文件两条线分别暴露问题，最后才在对照会上合并。苏棠把自己未筛出的那只日期异常件列入流程说明，提醒所有人：听声和外观只能拦截一部分风险，采购时间、产品投产日期和厂家回函同样可能成为关键证据。""",
    22: """维修点换箱过程随后按车辆和时间重新还原。货车故障记录写明夜里九点拆下传动轴，直到次日上午七点才修好；住店簿显示两名物资站装卸工凌晨离店一次，门房则记着一辆去省城的小货车在四点半提前出发。公安调取两车油票和过路登记，确认小货车比正常路线多停了维修点近一个小时。设备铺当年的收货单上，三只高压阀外包装写着“废旧铜件”，但实称重量与配件厂装箱重量只差木箱和填充物，说明原件几乎未经使用便被整体转运。至于蓝色文件盒，调查组连续观察后又做了一次公开封签试验：所有放入文件先登记页数、流水号和经手人，第二天再由另一组核对。试验当天没有出现异常单据，却发现值班员习惯把未登记文件与已登记文件一起送回，旁路利用的正是“盒子有人管、里面每张纸无人管”的漏洞。流程于是改为逐件交接，文件盒只能运输，不能代替签收。最后一只备用阀的异常报废单也被单独封存，避免诱饵调查与真实设备状态混淆。""",
    23: """黄色信封的投递规律由收购员重新画成时间表。九次西门出货中有七次发生在技术科夜间值班交接后的二十分钟内，另外两次则紧跟季度盘点结束。调查组核对走廊签到、门岗换班和旧货市场收货时间，发现信封放置者必须熟悉三处时间，却不一定拥有办公室正式钥匙。后窗台从走廊尽头的杂物间也能接近，杂物间钥匙长期挂在公共钉板上。工会人员检查钉板积灰和钥匙登记，确认至少四个科室都曾借用，不能据此锁定技术科某个人。路线单所用会议记录缺页则被送去纸张比对，纤维和裁口能够吻合原册，但缺页内容已经无法复原。苏棠把这一点写进已证事实旁边：只能证明路线纸来自那本记录，不能证明撕页者就是当年提出替代方案的人。真备用阀转入双锁箱后，锅炉房与检验科又进行一次不预告开箱演练。任一方单独持钥匙都无法取出实物，开箱时还必须核对封签编号和上次试压记录。制度由此同时保护实物和记录，不再依赖某个负责人“不会出错”。""",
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

for chapter in range(19, 25):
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
    if count < MIN_CJK:
        errors.append(f"chapter {chapter}: still underlength {count}, required {MIN_CJK}")
    if hits:
        errors.append(f"chapter {chapter}: pollution patterns {hits}")

    planned.append({
        "chapter": chapter,
        "path_obj": path,
        "new_text": new_text,
        "cjk_char_count": count,
        "required_min_cjk_chars": MIN_CJK,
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

report = {
    "schema_version": "1.2",
    "repair_id": "QILING_ORIGINAL_EXPANSION_CH019_CH024_20260717",
    "method": "ATOMIC_CHAPTER_SPECIFIC_ORIGINAL_SCENE_EXPANSION_NO_SHARED_TEMPLATE",
    "length_policy_ref": POLICY_PATH.relative_to(ROOT).as_posix(),
    "hard_min_cjk_chars": MIN_CJK,
    "chapters": [
        {
            "chapter": item["chapter"],
            "cjk_char_count": item["cjk_char_count"],
            "required_min_cjk_chars": item["required_min_cjk_chars"],
            "path": item["path_obj"].relative_to(ROOT).as_posix(),
            "operation": item["operation"],
            "pollution_hits": item["pollution_hits"],
        }
        for item in planned
    ],
    "preflight": "PASS_ALL_BEFORE_WRITE",
    "result": "PASS",
}

AUDITS.mkdir(parents=True, exist_ok=True)
(AUDITS / "ORIGINAL_EXPANSION_CH019_CH024_20260717.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(report, ensure_ascii=False))
