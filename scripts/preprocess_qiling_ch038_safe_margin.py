from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / "novels" / "七零听声鉴宝：她靠收破烂掀翻全厂" / "正文"
files = list(BODY.glob("CH038_*.md"))
if len(files) != 1:
    raise SystemExit(f"expected one CH038 file, got {files}")

path = files[0]
text = path.read_text(encoding="utf-8")
addition = """运输组随后把两次换装拆成独立节点核对。第一处县站的装卸记录显示，原车只卸下两箱，却在下一站重新封成三箱；第二处站点的值班员记得有人补换过油纸和木楔，但没有重新称重。封条号码虽然连续，铅封压痕却来自两把不同钳口。调查人员据此为每箱轴承建立临时身份，分别登记重量、包装纤维、油纸批号和滚珠数量，再与修配社出库单逐项比对。结果确认其中一箱在途中被拆分，另一箱则混入了不同来源的旧件。这个发现没有把整批轴承归成同一问题，而是把运输换装、零件拼装和材料缺陷分开处理。""".strip()

if addition not in text:
    paras = re.split(r"\n\s*\n", text.rstrip())
    text = "\n\n".join(paras[:-1] + [addition, paras[-1]]) + "\n"
    path.write_text(text, encoding="utf-8")
    print("CH038 safe margin added")
else:
    print("CH038 safe margin already present")
