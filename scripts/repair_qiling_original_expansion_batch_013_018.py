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
    14: """县里没有立刻批准把样块盒推广到所有单位，而是要求先证明不同班组在没有苏棠提示时也能得到相近结果。陆谨行把二十四块样块拆成三套轮换测试，每套混入两块外观相似但成分不同的干扰件。三组分拣员分别在废料场、农机站修理棚和县物资站院内操作，台面、钢棒和记录表都由当地人员自行准备。第一轮结果差异很大：农机站使用木桌，尾音普遍变短；物资站的钢条间距过宽，薄样块发生颤动；废料场则有人先看编号再下判断。苏棠没有重新示范答案，只让各组把环境条件写进记录，再按统一支撑间距、敲击高度和盲编号重做。第二轮中，三组对明显材料类别的判断趋于一致，仍有分歧的四块全部进入待检，没有被强行压成低价普通钢。县里据此把样块盒定位为“统一初筛动作和暴露冲突”的工具，而不是一套保证人人都能直接认出材质的答案册。与此同时，二百零八公斤双孔边角的追溯又推进一步。红星厂齿轮车间找出当月切边日报，按坯料尺寸推算出的余料重量为二百一十二公斤；其中四公斤曾按取样和清扫损耗登记。账面余量正好与竞价现场实称吻合。这个计算不能单独证明运输途中是谁换货，却让“只是碰巧长得相似”的说法失去空间。为了防止样块数据本身再次被人偷偷改写，四个保管点各自保存一份抄件，每次更换样块必须同时核对旧块去向、新块来源和见证人。任何一处数据不一致，整套样块暂停使用。县物资站还提出给每块样块增加复核日期，超过期限或表面状态明显变化时重新验证，不能把一次确认永久当成正确。三地测试的原始表格全部保留，既记录判断结果，也记录台面、支撑间距和操作人。以后出现争议时，可以先检查条件是否一致，而不是把差异都归咎于个人水平。""",
    15: """调查组随后复原了样块被调换的时间窗口。昨日下午样块盒封存后，材料室门口共出现过四个人：管理员送账本，保卫科检查消防栓，两名分拣工搬钢条。四人的签到时间都能由别处记录印证，唯独楼梯间钥匙在夜里被登记借出十五分钟。登记纸上的“老吴”签名虽然是假，但复写联背面留下了一道窄长油印。维修台丢失的窄口改锥手柄上恰好缠着同类黑胶布，胶面常会渗出这种油。保卫科沿着工具借用记录查到，改锥在黄庆民停职前曾被何万成借去调整料架，之后没有归还签字。何万成承认借过，却说工具后来放在材料科公用箱，谁都能拿。线索因此只能证明工具流入过材料楼，不能证明换样块的人。苏棠把这条未闭合的链单独标注，避免一把改锥再次变成替所有人定责的捷径。更重要的是，他们用透明柜和公开数据做了一次反向测试：赵师傅故意把两块样块位置调换，但不改重量、尺寸和拓印卡。早班分拣员在操作前核对公开数据，当场发现编号与断口不符，没有开始训练。新标准第一次证明，即使没有苏棠在场，普通使用者也能阻止错误样块进入流程。透明柜安装后，管理员还把开柜过程改成双人记录：一人取放，一人逐项复述编号，结束后双方交换核对。柜底螺钉也被纳入检查，不再只盯着正面封条。这样一来，之前利用大家只看封条的漏洞就被封住了。调查组将这次换样块定义为对新规则的破坏尝试，而不是简单的工具失窃。样块室门口因此增加了出入目的栏，不能只写“检查”或“送材料”。借用工具也必须登记归还时间和实际存放位置，防止工具在不同科室之间流转后无人负责。赵师傅建议每月随机抽一套样块送县化验所复核，结果与公开卡片对照，发现偏差立即停用整盒并追查变更记录。保卫科又把楼梯间钥匙的齿纹拓在纸上，与备用钥匙逐一核对，发现登记借出的并非管理员日常使用的那把，而是早已报失的旧钥匙复制件。复制件从何处流出仍无结论，却说明有人提前了解门锁和样块柜的结构，调换并非临时起意。""",
    16: """为了验证抢修流程不是只在白班和调查组到场时才有效，厂里当晚安排了一次不预告的夜间演练。值班调度只告诉锅炉房“备用支路法兰疑似渗漏”，不说明材料是否真的有问题。夜班仓库员按新表查到备件来源，发现两只同规格法兰中一只来自正式采购，另一只只有试验项目编号。检验员不在厂内，值班维修工便按替代验证栏完成尺寸、外观和便携硬度检查，同时电话通知检验员确认最低项目。来源不明的法兰没有因为“只是演练”被默认可用，而是挂红牌隔离；正式备件完成编号后才进入抢修区。全程用了二十六分钟，比过去四处找人签字更快。演练暴露的新问题是电话确认没有原始记录，第二天容易变成各说各话。苏棠建议值班室使用带编号的口头授权单，由接话人复述项目、结论和时间，次日再由授权人补签确认，不允许补写新的内容。锅炉班长又提出，真正泄漏时可能连二十六分钟都等不起。陆谨行便把“立即停机隔离”和“材料允许使用”分成两项：前者由现场负责人先执行，后者仍必须完成最低验证。这样，紧急不再成为取消追溯的理由，也不会让等待材料检查妨碍先控制危险。演练记录还显示，旧流程最耗时间的并不是检验，而是所有人都不知道谁可以先做什么。新表把停机、隔离、取样、最低检验和临时批准分开后，每个人能立即开始自己的部分。厂长据此同意建立夜班备件清单，提前标明哪些材料具备完整来源，哪些只能用于非关键部位，减少真正抢修时临时翻账。最低检验项目也被印在夜班值守表背面，避免临时靠记忆决定。""",
    17: """县里继续追查举报材料的流转路径。十页原件最初由锅炉房装订，送到厂办时页角盖有连续骑缝章；举报副本却使用另一台油印机，第四页前后的墨色和纸张纤维均发生变化。文书员回忆，有人以“县里只看关键页”为由借走材料半小时，但借阅簿只写了技术科，没有具体姓名。调查组没有凭部门名称推定沈开山，而是核对当天所有技术科人员去向。两人在车间，一人在县里开会，仍有三人无法由独立记录排除。被删页事件因此保留为单独调查事项，不与锅炉管责任混在一起。苏棠则把演示中三组分拣员的原始错判全部保留：一块铸铁被高估、两块锈蚀件进入待检、一箱铜套因重量冲突被拦下。规则的有效性不再用“全部认对”证明，而是用错误有没有被下一道独立检查截住来衡量。恢复的三页副本随后分别封存，页码、签字和取得来源写入附表。县里要求以后举报或审查材料必须说明是否为完整件；只提交节选时，要列出省略页码和理由。任何人都可以提出质疑，但不能再通过剪掉责任签字，把协同决策改写成某一个人的擅自结论。这项要求也写入样块演示记录，确保任何结论都能追溯到完整材料，而不是只看被挑选出来的几页。""",
    18: """砖厂清点结束后，公安没有立即把十七捆材料全部运回红星厂。每捆先挂上现场编号，原标签残片、捆扎方式、加工痕迹和实称重量分别拍照登记，再由可能的原单位逐项提出认领依据。两家单位同时认领一捆高强度轴料时，调查组没有按谁先开口决定，而是比对车床夹持痕和退料照片，最终确认其中一半来自红星厂，另一半来自县泵站。原来谢广源曾把不同单位的同类材料重新并捆，方便以后按买家需要拆卖。这个发现说明“找回一捆”并不等于厘清一笔损失。那三公斤差额也没有被简单抹平。锅炉房查出大修时留过两块化验样和一段切口试焊料，折算约二点六公斤；剩余误差被列为待核销，而不是改写成全部追回。苏棠要求最终清单同时保留账面数、现场数和合理损耗依据，让每个差值都有去处。谢广源的账本则只作为资金和车次线索使用，任何人名都必须再由收条、见证或货物流向印证，不能因为他认罪就替其他环节省掉证明。现场封条由公安、物资部门和原单位代表共同签署，运输回程每到一处都核对编号，避免追回途中再次发生拼货或换捆。""",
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

for chapter in range(13, 19):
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
    "repair_id": "QILING_ORIGINAL_EXPANSION_CH013_CH018_20260717",
    "method": "ATOMIC_CHAPTER_SPECIFIC_ORIGINAL_SCENE_EXPANSION_NO_SHARED_TEMPLATE",
    "length_policy_ref": POLICY_PATH.relative_to(ROOT).as_posix(),
    "hard_min_cjk_chars": MIN_CJK,
    "chapters": report_chapters,
    "preflight": "PASS_ALL_BEFORE_WRITE",
    "result": "PASS",
}
AUDITS.mkdir(parents=True, exist_ok=True)
(AUDITS / "ORIGINAL_EXPANSION_CH013_CH018_20260717.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(report, ensure_ascii=False))
