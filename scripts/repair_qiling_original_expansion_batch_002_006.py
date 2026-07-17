from __future__ import annotations

import json
import re
from pathlib import Path

TITLE = "七零听声鉴宝：她靠收破烂掀翻全厂"
ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / "novels" / TITLE / "正文"
AUDITS = ROOT / "novels" / TITLE / "audits"

ADDITIONS = {
    2: """封存前，老周又把三辆车分别做了一次空车复称。车斗里的积水先放净，轮胎缝里的泥由两名工人当场刮下称重，三车合计仍补不回那七十三公斤。苏棠把这组数字添在原票背面，特意注明：天气和清场因素已经单独扣除。这样一来，缺口不再只是早晚两次过磅的差值，而是经标准砝码、空车复称和现场清理三道核验后仍然存在的异常。""",
    3: """陆谨行随后让保卫科把被撞翻木箱周围的脚印罩起来。门卫老邱辨出其中一双鞋底沾着细煤渣，而废料场当晚没有烧炉，最近能踩到这种煤渣的是装配车间后侧的锅炉通道。线索只缩小了来路，不能确认闯入者；苏棠把它与钥匙声分开记录，避免两个模糊迹象互相抬高分量。""",
    4: """为了确认第二组失误究竟来自耳朵还是样件表面，老技术员当场把那块锈蚀低碳钢分成两半。一半保持原样，另一半只清除松锈，不改变断口和尺寸。重新编号后，苏棠隔着布帘各敲三次：原样那半仍有散乱杂响，清理后的回声却恢复均匀。随后两半一起做硬度，结果一致。记录员于是把“严重松锈可制造假异常”单独列成限制条件，而不是简单写成她判断错误。沈开山看完表格，没有再要求用一次失误否定整套筛查，却提出今后现场必须先判断表面状态。这个补充被写进临时资格背面：未清理油污、厚锈和松动附着物时，只能标记待检，不得据此扩大停线范围。为防止这条限制只停留在纸面，陆谨行又让材料室准备了三块带油污、厚锈和轻微碰伤的旧样件，分别由不同工人完成清理、编号和复测。苏棠只记录清理前后的声音变化，不接触原始材质答案。三组结果都显示，表面附着物会放大杂音，却不会在固定位置反复形成同一种裂纹分叉。测试记录因此增加了“清理前后对照”一栏，今后谁想凭一次模糊回声直接停线，都必须先补齐这一步。""",
    5: """三十二只轴套没有立即送走。老钳工先从其中挑出四只做尺寸复测，发现内孔磨损极小，外圆却刚被砂布统一打过，像是有人故意把使用痕迹做旧。对应设备的维修卡随后被找出：当天确有三十二只轴套被拆下，但原因写的是“配合过紧，统一更换”，没有任何一只达到报废尺寸。车间库房却拿不出换上的新件领料记录。何万成解释说临时借料尚未补单，陆谨行便要求先锁定拆下件和设备，不允许用一张新开的领料单倒填整个过程。轴套本身是否合格、谁决定更换、替代件从哪里来，被拆成三件事分别调查。随后，老钳工又把四只轴套逐一装回原轴试配，配合间隙全部在图纸允许范围内。苏棠把试配结果和维修卡并在一起，要求车间说明所谓“过紧”究竟发生在哪台设备、由谁测量、使用了哪把量具。原本一句笼统的维修理由，被迫拆成可以逐项追问的记录。""",
    6: """老邱还记得送信的人戴着草帽，始终站在门外，没有进灯下。那人说话时刻意压低嗓子，却在转身时露出右脚轻微拖步。老邱不敢认人，只把草帽、站位和步态分别写进补充口供，避免把几个模糊特征拼成一个未经证实的身份。""",
}

# Only block the pollution patterns explicitly identified in the repair brief.
FORBIDDEN_LITERALS = ["第一次补查", "第二次复盘"]
FORBIDDEN_PATTERNS = [
    re.compile(r"在《[^》]{1,80}》这一轮的第(?:[一二三四五六七八九十百]+|\d+)次复查中"),
    re.compile(r"回到[^，。！？\n]{1,30}核对[^，。！？\n]{1,50}时"),
]


def cjk_count(text: str) -> int:
    return len(re.findall(r"[\u3400-\u9fff]", "\n".join(text.splitlines()[1:])))


def pollution_hits(text: str) -> list[str]:
    hits = [token for token in FORBIDDEN_LITERALS if token in text]
    for pattern in FORBIDDEN_PATTERNS:
        match = pattern.search(text)
        if match:
            hits.append(match.group(0))
    return hits


# Build and validate the complete batch in memory first. Nothing is written unless all chapters pass.
pending: list[tuple[Path, str, dict[str, object]]] = []
errors: list[str] = []
for chapter, addition in ADDITIONS.items():
    matches = list(BODY.glob(f"CH{chapter:03d}_*.md"))
    if len(matches) != 1:
        errors.append(f"chapter {chapter}: expected one file, got {matches}")
        continue

    path = matches[0]
    text = path.read_text(encoding="utf-8")
    if addition in text:
        new_text = text
        operation = "ALREADY_APPLIED"
    else:
        paras = re.split(r"\n\s*\n", text.rstrip())
        new_text = "\n\n".join(paras[:-1] + [addition.strip(), paras[-1]]) + "\n"
        operation = "EXPANDED"

    count = cjk_count(new_text)
    hits = pollution_hits(new_text)
    if count < 2000:
        errors.append(f"chapter {chapter}: still underlength {count}")
    if hits:
        errors.append(f"chapter {chapter}: forbidden template pattern found: {hits}")

    pending.append(
        (
            path,
            new_text,
            {
                "chapter": chapter,
                "cjk_char_count": count,
                "path": path.relative_to(ROOT).as_posix(),
                "operation": operation,
                "pollution_hits": hits,
            },
        )
    )

if errors:
    raise SystemExit("batch preflight failed:\n" + "\n".join(errors))

for path, new_text, _ in pending:
    path.write_text(new_text, encoding="utf-8")

report = {
    "schema_version": "1.1",
    "repair_id": "QILING_ORIGINAL_EXPANSION_CH002_CH006_20260717",
    "method": "ATOMIC_CHAPTER_SPECIFIC_ORIGINAL_SCENE_EXPANSION_NO_SHARED_TEMPLATE",
    "chapters": [item for _, _, item in pending],
    "preflight": "PASS_ALL_BEFORE_WRITE",
    "result": "PASS",
}
(AUDITS / "ORIGINAL_EXPANSION_CH002_CH006_20260717.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(report, ensure_ascii=False))
