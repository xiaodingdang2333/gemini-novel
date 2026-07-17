from pathlib import Path
import re

TITLE = "七零听声鉴宝：她靠收破烂掀翻全厂"
ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / "novels" / TITLE / "正文"

matches = list(BODY.glob("CH032_*.md"))
if len(matches) != 1:
    raise SystemExit(f"expected one CH032 file, got {matches}")

path = matches[0]
text = path.read_text(encoding="utf-8")
addition = """验收记录封存前，赵师傅又让三组人员各自挑一张别组的争议卡，重新说明为什么停下、需要补什么证据、谁有权恢复判断。三组给出的路径不同，却都没有绕过待检程序。县检查员据此确认，新办法不要求所有人第一次就答对，而是要求任何错误和不确定都能被下一名操作者看见、复核并修正。苏棠把这项结果写进验收附件：换人以后流程仍能继续，才算真正通过。"""

if addition not in text:
    paras = re.split(r"\n\s*\n", text.rstrip())
    text = "\n\n".join(paras[:-1] + [addition, paras[-1]]) + "\n"
    path.write_text(text, encoding="utf-8")

count = len(re.findall(r"[\u3400-\u9fff]", "\n".join(text.splitlines()[1:])))
print(f"CH032 CJK count after safe-margin preprocessing: {count}")
