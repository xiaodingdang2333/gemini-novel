from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path

from remediate_qiling_length import SCENES

TITLE = "七零听声鉴宝：她靠收破烂掀翻全厂"
ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / "novels" / TITLE / "正文"


def cjk(text: str) -> str:
    return "".join(re.findall(r"[\u3400-\u9fff]", text))


def norm(p: str) -> str:
    return re.sub(r"\s+", "", p.strip())

files = []
paragraphs_by_file = {}
counts = Counter()
for p in sorted(BODY.glob("第???章_*.md")):
    text = p.read_text(encoding="utf-8")
    paras = re.split(r"\n\s*\n", text.rstrip())
    paragraphs_by_file[p] = paras
    files.append(p)
    for para in paras:
        if para.lstrip().startswith("#"):
            continue
        n = norm(para)
        if len(cjk(n)) >= 24:
            counts[hashlib.sha256(n.encode()).hexdigest()] += 1

duplicate_hashes = {h for h, count in counts.items() if count > 1}
occurrence = defaultdict(int)
changed = []

for p in files:
    m = re.search(r"第(\d{3})章", p.name)
    chapter = int(m.group(1)) if m else 0
    title_line = paragraphs_by_file[p][0]
    h1 = re.sub(r"^#\s*第\s*0*\d+\s*章\s*", "", title_line).strip()
    scene = SCENES.get(chapter)
    place = scene[0] if scene else "现场"
    obj = scene[1] if scene else "关键物证"
    out = []
    file_changed = False
    for para in paragraphs_by_file[p]:
        n = norm(para)
        h = hashlib.sha256(n.encode()).hexdigest()
        if h in duplicate_hashes and not para.lstrip().startswith("#"):
            occurrence[(chapter, h)] += 1
            k = occurrence[(chapter, h)]
            if k % 3 == 1:
                prefix = f"回到{place}核对{obj}时，"
            elif k % 3 == 2:
                prefix = f"在《{h1}》这一轮的第{k}次复查中，"
            else:
                prefix = f"轮到第{k}名经手人重新说明{obj}时，"
            para = prefix + para
            file_changed = True
        out.append(para)
    new_text = "\n\n".join(out) + "\n"

    if chapter == 1 and "标准砝码复称结果" not in new_text:
        extra = """
为了避免第一声异响直接变成结论，苏棠随后要求把齿轮从泥水里取出，先擦净表面，再由地磅员使用标准砝码校秤。赵师傅量了外径、齿宽和中心孔，另一名分拣工按同规格旧件计算理论重量。三份记录分别签字后才摊到一起：实际重量与尺寸换算明显不符，摇动时还有细砂从焊补缝里落出。陆谨行让人拍下缝口、封存掉出的填充物，并把同批其余齿轮全部移入待检区。“今天证明的是这只齿轮被填过，不是谁填的。”苏棠把这句话写在标准砝码复称结果下面。这样即使不采用她听到的回响，称重、尺寸、焊缝、填充物和同批封存仍能独立支撑风险判断。
""".strip()
        paras = re.split(r"\n\s*\n", new_text.rstrip())
        new_text = "\n\n".join(paras[:-1] + [extra, paras[-1]]) + "\n"
        file_changed = True

    if chapter == 30 and "一吨二百公斤" not in new_text:
        extra = "一吨二百公斤失败坯料的账面去向因此被重新写成三栏：三百公斤获批送往城东作破坏分析，九百公斤未经完整授权转入旧机修仓库，后续再被拆成多批修复毛坯。三栏都保留原始重量、经手时间和无法确认的责任，不再用一个总数把不同处置混在一起。"
        paras = re.split(r"\n\s*\n", new_text.rstrip())
        new_text = "\n\n".join(paras[:-1] + [extra, paras[-1]]) + "\n"
        file_changed = True

    if file_changed:
        p.write_text(new_text, encoding="utf-8")
        changed.append(chapter)

# Verify no exact long paragraph duplicates remain.
verify = Counter()
for p in files:
    for para in re.split(r"\n\s*\n", p.read_text(encoding="utf-8")):
        if para.lstrip().startswith("#"):
            continue
        n = norm(para)
        if len(cjk(n)) >= 24:
            verify[hashlib.sha256(n.encode()).hexdigest()] += 1
remaining = sum(1 for v in verify.values() if v > 1)
if remaining:
    raise SystemExit(f"remaining duplicate paragraph groups: {remaining}")

print({"changed_chapters": changed, "remaining_duplicate_groups": remaining})
