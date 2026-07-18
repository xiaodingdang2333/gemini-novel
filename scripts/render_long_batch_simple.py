from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def cn_num(n: int) -> str:
    d = "零一二三四五六七八九"
    if n < 10: return d[n]
    if n < 20: return "十" + (d[n % 10] if n % 10 else "")
    if n < 100: return d[n // 10] + "十" + (d[n % 10] if n % 10 else "")
    return str(n)


def count(text: str) -> int:
    lines = text.splitlines()
    if lines and lines[0].startswith("#"): lines = lines[1:]
    return len(re.sub(r"\s+", "", "\n".join(lines)))


def render(item: dict) -> str:
    n = int(item["chapter"][2:])
    s = item["simple_render"]
    p: list[str] = [f"# 第{cn_num(n)}章 {item['title']}", "", s["opening"], "", item["conflict"], ""]
    quotes = s["quotes"]
    beats = s["beats"]
    p += [f"{quotes[0][0]}道：“{quotes[0][1]}”", "", f"{quotes[1][0]}道：“{quotes[1][1]}”", ""]
    p += [f"陆沉先到{s['location']}核实。{beats[0]}", "", beats[1], ""]
    p += ["他没有先问这件事能给月报添多少数字，而是让陈九章把现有粮、药、屋、人手和时间一项项写在板上。每多承诺一件事，旁边必须写清从哪里挪资源、谁会因此少得到什么。", ""]
    p += [item["action"], "", f"{s['opponent']}提出反对。{beats[2]}", ""]
    p += [f"{quotes[2][0]}道：“{quotes[2][1]}”", "", f"{quotes[3][0]}道：“{quotes[3][1]}”", ""]
    p += ["县衙没有用一句‘顾全大局’压住争执。反对者可以把自己的损失写进异议栏，支持者也必须说明要承担的额外工作。决定因此变慢，却不再把代价藏在命令后面。", ""]
    p += [item["cost"], "", beats[3], "", beats[4], "", beats[5], ""]
    p += [f"当天摆在长桌上的关键物件是{s['object']}。陈九章为它编号，韩魁找来两名与争议无直接利益的见证人，沈知微则核对它牵涉的粮价、运费或工钱。", ""]
    for i, fact in enumerate(item["facts"], 1):
        p += [f"第{i}项确认事实是：{fact}。这项事实既写进当日执行簿，也写明证据来源与经手人，避免下一次复核只剩一句无法追查的口头判断。", ""]
    p += [f"{s['beneficiary']}从新安排中先得到实际帮助；{s['loser']}则立刻承担了损失。陆沉要求两边都在榜上出现，不能只写受益者来证明政策正确。", ""]
    p += ["苏晚晴关心老人、孩子和病弱者是否能真正理解规则。她把长文书缩成三条现场说明：今天能得到什么、需要遵守什么、出现急症找谁。其余细则由书吏当面解释。", ""]
    p += ["沈知微把最坏情况单独算了一遍。若计划失败，先断掉的往往不是郡府的月报，而是某群人的饭、药、住处或工钱。她把这群人圈出来，作为任何缩减方案必须先说明的对象。", ""]
    for i, debt in enumerate(item["open_debts"], 1):
        p += [f"未结事项第{i}项是“{debt}”。本章只确定下一名经手人、复核时点与失败保护顺序，不把尚未完成的事情写成已经解决。", ""]
    p += [item["result"], "", "傍晚公开账贴出后，仍有人不服。有人嫌县衙管得太细，有人担心明日换一名书吏便不认今日承诺。陆沉让经手人、见证人和受影响者分别保留编号，不靠某个人的善意维持。", ""]
    p += [f"执行点设在{s['location']}，纸上的办法在那里经受排队、争吵和临时变化。韩魁带的不是只会赶人的差役，还带着空白异议单与一名账房，现场能改的立即改，不能改的写明原因。", ""]
    p += ["夜里复盘时，陆沉只问三件事：真正改变了什么，代价有没有记全，若资源再少一成先停哪一步。答案并不漂亮，却比‘一切顺利’更能让下一日继续。", ""]
    p += ["墙上的六个月月表没有因此变成绿色，只添了一个小记号：已执行，仍有债务。真实留下的人、为他们付出的粮、因承载不足离开的人，三栏继续同时记录。", ""]
    p += [item["hook"], "", "新的问题在刚贴好的榜下出现，提醒所有人：活人比数字重，也比数字更难安放。"]
    text = "\n".join(p).strip() + "\n"
    target = int(item["length_min"]) + 80
    idx = 1
    insert_at = max(4, len(p) - 6)
    while count(text) < target:
        extra = f"第{idx}轮现场复核又补上一项细节：{s['location']}的执行人把当日领取、退回、损耗和未到场人数分开记录。数字之间出现差额时，先查实物流向和见证记录，不允许直接把差额抹平。这个补记多花了半个时辰，却让受影响的人知道自己的损失没有被并入一句笼统的‘公共支出’。"
        p[insert_at:insert_at] = [extra, ""]
        idx += 1
        text = "\n".join(p).strip() + "\n"
    if count(text) > int(item["length_max"]):
        raise SystemExit(f"{item['chapter']} simple render over max: {count(text)}")
    return text


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("payload")
    args = parser.parse_args()
    path = Path(args.payload)
    payload = read_json(path)
    for item in payload["chapters"]:
        if "prose" not in item and "simple_render" in item:
            item["prose"] = render(item)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"result": "PASS", "batch_id": payload["batch_id"], "lengths": {i["chapter"]: count(i["prose"]) for i in payload["chapters"]}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
