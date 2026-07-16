from pathlib import Path
import re

TITLE = "七零听声鉴宝：她靠收破烂掀翻全厂"
ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / "novels" / TITLE / "正文"
path = next(BODY.glob("第001章_*.md"))
text = path.read_text(encoding="utf-8")
marker = "首章交接复核单"
if marker not in text:
    extra = """
收工前，陆谨行又让地磅员把首章交接复核单补齐。齿轮先重新编号，再与同规格样件并排测量；焊补位置单独拍照，掉出的砂粉分袋封存。赵师傅把卡尺读数抄进记录，分拣工核对重量，仓库员检查旧标签和入库日期，四个人分别签字。随后他们按编号做第二次复核，确认尺寸换算、实际重量和填充物之间的矛盾仍然存在。陆谨行要求任何后续拆检都必须沿用同一编号，不能换袋、不能补写原始记录，也不能把苏棠最初的判断当成最终结论。首章交接复核单因此同时留下测量、记录、编号、封存、拆检和复核六条独立路径，即使以后没人再提那一声异响，这只齿轮也不能按普通废件继续流转。
""".strip()
    paras = re.split(r"\n\s*\n", text.rstrip())
    text = "\n\n".join(paras[:-1] + [extra, paras[-1]]) + "\n"
    path.write_text(text, encoding="utf-8")
print({"path": str(path), "updated": marker in path.read_text(encoding="utf-8")})
