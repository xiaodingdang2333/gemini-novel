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
    37: """公开复核会开始前，县里先把规则写在门口：只展示能够重复核验的材料，不公开与案件无关的个人隐私，不允许围观者把尚未定责的姓名写上黑板。参加复核的工人可以质疑证据，却必须指出具体编号和理由。第一轮有人要求把所有与旧仓库有关的人都列为嫌疑，陆谨行当场拒绝，改为展示车辆、重量、炉次和封存号之间的连接。第二轮，工会代表抽走一份证言，要求其他人重新拼接事实，主链仍能成立。第三轮则故意换上一份存在日期错误的复制件，普通仓库员根据封存目录发现不符，立即停止宣读。苏棠没有站到台前做听声表演，她只负责确认每一项结论是否写明依据、限制和未解决问题。会后，几名曾反对分级表的车间主任承认，公开复核并不是把谁推到人群中央接受审判，而是让任何一条结论都经得起换人、抽证和纠错。县里据此要求以后重大材料事故的复核会同时保留异议记录，不能只留下最后通过的版本。""",

    38: """外地退回的轴承没有红星厂编号，最初看起来反而比借用真炉次号更容易处理。文件组从包装批次、供货日期和运输路线入手，发现其中两箱曾在不同县站换装，封条编号却连续；实物组按重量区间分层抽样，发现同规格轴承被分成三组明显不同的质量分布。检验员没有因为外地货物缺少本厂编号就直接判废，而是先追查生产单位和允许用途。第一组确认为正规旧库存，只是尺寸不适合当前设备；第二组由多个旧零件拼装，不得重新进入高速传动；第三组材料成分接近标准，却存在滚道层状缺陷，只能做破坏分析。苏棠短暂听到一只样品的异常尾音，也没有据此扩大结论，而是把它放入分层抽样结果中等待超声验证。调查还发现，运输联系人故意选择“退回废料”而非“新购零件”渠道，是因为旧制度对退货只核数量、不核原生产身份。新规则于是补上一项：外来退货必须建立临时身份，文件、实物和运输三条线分别验证，缺少本厂编号不能成为降低审查标准的理由。""",

    39: """六十件样品进入考核场后，苏棠被要求在全部编号完成前不得接触实物。样品由县农机站、红星厂和两家修理厂共同提供，来源卡与实物分别封存。十四名考生先做风险分级，再决定哪些项目需要仪器复核。有人为了速度一次选出二十件可复用材料，却在交换复核时被发现其中两件来自起重部位，服役历史不明；另一组只敢放行五件，虽然安全，却无法说明其余材料为何不能降级使用。苏棠的答卷没有写“听起来像什么”，而是逐件列出来源完整性、受力历史、尺寸余量和允许用途。遇到两只声音近似但重量不同的套筒，她没有先敲，而是要求核对加工图和腐蚀介质记录。最终一只可改作定位垫，另一只因曾接触酸液只能报废。考官临时抽走三张文件，观察考生是否为了完成数量继续判断。苏棠和两名普通分拣员都选择将对应样品转入待检。六十件样品结束后，她的正确率不是最高，复核可重复率却排在前列。考核证明真正需要录取的不是一个永远猜对的人，而是知道何时放行、何时降级、何时停下的人。""",

    40: """新规第一次真正触及权力，是一批急需上线的传动轴卡在厂长签字前。采购文件齐全，供货单位也有正式介绍信，生产线只差这批轴便能恢复。仓库员按炉次逻辑核对时，却发现同一编号对应的原始钢坯重量不足以生产现有数量。厂长认为可能只是登记误差，要求先放行一半，后补核查。按照旧习惯，这句话足以成为临时领料依据。新表却规定，涉及传动用途且数量逻辑冲突，任何人都无权用口头承诺越过待检。仓库员把单据退回时手都在抖，仍要求厂长在“暂停放行”栏签字。复核组随后拆分问题：文件组核查钢坯总量和加工损耗，实物组随机测量硬度与金相，运输组确认是否混入其他批次。结果显示，供货方将两批不同热处理状态的轴混用同一证明，其中一批可经重新标识后使用，另一批必须退回。生产线因此晚开一天，却避免了把未经验证的轴装入设备。厂长在全厂会上保留了自己最初要求先放行的记录，没有让秘书改写。新规第一次证明，它不仅能卡住普通工人的空白单，也必须能卡住厂长的签字。""",

    41: """学徒考核通过后，苏棠没有把钢棒重新挂回腰间。医生允许她做短时辨音，但她把钢棒锁进抽屉，只在异常筛查需要且其他证据不足时取用。废料场重新划分岗位：一人核来源，一人复称和编号，一人检查用途风险，争议材料交给轮换复核组。赵师傅故意安排苏棠离开半天，让新流程独立处理一车来源混乱的旧机件。等她回来时，工人已经把承压件、普通护罩和待修复夹具分开，其中一只高价值合金件因文件缺失进入待检，并未被低价卖出。她没有重新逐件检查，只抽查记录和封签。当天另有一名年轻分拣员误把普通铸钢列为耐热合金，复核组根据重量与火花试验纠正，错误卡被保留下来用于培训。苏棠看到后没有责备，而是要求写清误判原因。晚上，她第一次没有带钢棒回宿舍。陆谨行问她是否舍得，她说锁起来不是放弃能力，而是让所有人知道，任何判断都不能因为她在场就省略步骤。抽屉钥匙由她和赵师傅分别保管，取用时必须登记目的和持续时间。""",

    42: """最终复审没有把苏棠评为“听声鉴宝第一人”。县里给出的结论是：红星机械厂建立了一套能够由普通人员执行、允许不确定、保留错误并支持独立复核的再生材料流程。复审组随机选择三段旧案链条，让从未参与调查的人根据封存目录重新验证。锅炉短管由分段压力和材料来源闭合；失败齿轮坯由试验记录、冷却池样块与转仓重量闭合；假炉次轴承由编号逻辑、实物分层和供货时间闭合。三段链条都不需要苏棠重新听一遍。她的能力仍被写入补充筛查工具，但旁边同时注明使用限制、健康状态和必须配套的验证手段。厂里将样块副本分存于工会、厂办和检验科，待检材料也设定复查期限，防止新的灰区形成。沈开山、谢广源等人的责任分别进入对应程序，没有再被压缩成一个方便讲述的总主谋。苏棠正式成为再生材料技术学徒，第一项工作不是挑出最值钱的废钢，而是培训下一批分拣员填写争议卡。结业那天，她打开抽屉看了一眼钢棒，又把它放回去。她知道自己最早靠一双耳朵推开了门，但真正能让这扇门不再关上的，是编号、证据、复核和敢于停下来的每一个普通人。""",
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


planned = []
errors = []
addition_paragraphs = []

for chapter in range(37, 43):
    matches = list(BODY.glob(f"CH{chapter:03d}_*.md"))
    if len(matches) != 1:
        errors.append(f"chapter {chapter}: expected one file, got {matches}")
        continue
    path = matches[0]
    text = path.read_text(encoding="utf-8")
    addition = ADDITIONS[chapter].strip()
    addition_paragraphs.append(addition)
    if addition in text:
        new_text = text
        operation = "ALREADY_APPLIED"
    else:
        paras = re.split(r"\n\s*\n", text.rstrip())
        new_text = "\n\n".join(paras[:-1] + [addition, paras[-1]]) + "\n"
        operation = "EXPANDED"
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
        if len(left_set & right_set) > 8:
            errors.append("cross-chapter addition overlap too high")

if errors:
    raise SystemExit("batch preflight failed:\n" + "\n".join(errors))

for item in planned:
    item["path_obj"].write_text(item["new_text"], encoding="utf-8")

report = {
    "schema_version": "1.2",
    "repair_id": "QILING_ORIGINAL_EXPANSION_CH037_CH042_20260717",
    "method": "ATOMIC_CHAPTER_SPECIFIC_ORIGINAL_SCENE_EXPANSION_NO_SHARED_TEMPLATE",
    "length_policy_ref": POLICY_PATH.relative_to(ROOT).as_posix(),
    "hard_min_cjk_chars": MIN_CJK,
    "chapters": [item["receipt"] for item in planned],
    "preflight": "PASS_ALL_BEFORE_WRITE",
    "result": "PASS",
}
AUDITS.mkdir(parents=True, exist_ok=True)
(AUDITS / "ORIGINAL_EXPANSION_CH037_CH042_20260717.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(report, ensure_ascii=False))
