from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def cn_num(number: int) -> str:
    digits = "零一二三四五六七八九"
    if number < 10:
        return digits[number]
    if number < 20:
        return "十" + (digits[number % 10] if number % 10 else "")
    if number < 100:
        return digits[number // 10] + "十" + (digits[number % 10] if number % 10 else "")
    return str(number)


def compact_count(text: str) -> int:
    lines = text.splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        lines = lines[1:]
    return len(re.sub(r"\s+", "", "\n".join(lines).strip()))


def render(item: dict[str, Any]) -> str:
    number = int(item["chapter"][2:])
    p = item["render"]
    paragraphs: list[str] = []

    def add(value: str = "") -> None:
        paragraphs.append(value)

    add(f"# 第{cn_num(number)}章 {item['title']}")
    add()
    add(p["inciting"])
    add()
    add(f"这件事落到青石县，不只是{p['objects'][0]}上的一行字。")
    add()
    add(item["conflict"])
    add()
    for speaker, quote in p["quotes"][:2]:
        add(f"{speaker}道：“{quote}”")
        add()
    add(f"陆沉没有立刻给出一个能让所有人满意的答案。他先去了{p['places'][0]}，把能用的粮、屋、人手和时间重新点了一遍。")
    add()
    add(p["details"][0]); add()
    add(p["details"][1]); add()
    add("数字在纸上相加很快，落到人身上却会互相挤压。多给一边一斗粮，另一边便少一顿；多挪一组人手，原定工段便要延期。陆沉让账房把这些变化都写在同一张板上，不许只写结果，不写代价。")
    add()
    add(p["action"]); add()
    add(f"{p['opponents'][0]}最先反对。反对的理由并不全是私心：旧规矩至少简单，新办法却要多记几本账、多派几个人，还可能让青石在月报上显得更难看。")
    add()
    add(p["details"][2]); add()
    add(f"{p['support'][0]}把能当日执行的部分拆开：先做不需要额外批文的事，再把需要承担风险的决定留给陆沉签名。")
    add()
    add(p["details"][3]); add()
    for speaker, quote in p["quotes"][2:]:
        add(f"{speaker}道：“{quote}”")
        add()
    add("争执没有因为县令开口就消失。有人仍旧不服，有人只是暂时接受，还有人把自己的损失写在异议栏里。陆沉没有撕掉那些字。六个月整改若只留下同意声，下一次爆开的地方只会更难找。")
    add()
    add(p["cost"]); add()
    add("当日的账在日落前贴出。支出了多少粮，抽走了多少人手，哪一项工程因此延后，受影响的人可以到榜下核对。有人看完仍骂，至少骂的是一笔看得见的账。")
    add()
    add(p["details"][4]); add()
    add(f"午后，县衙把{p['objects'][0]}、{p['objects'][1]}和当天的支出簿并排放在长桌上。陆沉要求每一项判断都能从实物、见证或连续记录中找到落脚处，不能只凭一句‘大家都知道’。")
    add()
    add(f"陈九章先核对第一条事实：{item['facts'][0]}。他把原件编号、经手人和抄录位置写清，留出空栏给后来补到的证据。")
    add()
    add(f"第二条事实是：{item['facts'][1]}。这条对县衙并不好看，却直接决定接下来粮、屋和人手如何分配。若把它藏掉，所有安排都会建立在假的余量上。")
    add()
    add(f"第三条事实则是：{item['facts'][2]}。韩魁让两名不识字的见证人听完全文再按指印，免得一张只有书吏看得懂的纸替所有人作证。")
    add()
    add(f"{p['opponents'][1]}提出另一套办法，能让眼前的数字更快变好，也能少得罪一部分人。代价是把风险推到以后，把没有被记录的人留在规则外。陆沉没有直接骂那办法坏，只逐项问：谁先得利，谁先受损，出了事由谁签名。")
    add()
    add(f"没人愿意在最后一问后落笔。于是县衙继续按较慢的办法做。{p['support'][1]}把需要购买的东西压到最低，能借的先借，能修的先修；每一笔借用都写归还日期，避免临时救急变成永久占用。")
    add()
    for index, debt in enumerate(item["open_debts"], 1):
        if index == 1:
            add(f"最棘手的第一笔未结账是“{debt}”。陆沉没有在本章把它写成解决，只指定下一名经手人、下一次复核时点和失败时先保护谁。")
        elif index == 2:
            add(f"第二笔未结账是“{debt}”。它直接碰到郡府月报和青石自己的存县资格，任何漂亮说法都可能诱使人先改数字。陆沉让原始记录封存一份，日常使用另抄一份。")
        else:
            add(f"第三笔未结账是“{debt}”。这笔账会决定本地人与新来者是否认为县衙偏袒另一边。异议必须按受损人分列，不能只写一句‘百姓不满’。")
        add()
    for paragraph in p.get("aftermath", []):
        add(paragraph); add()
    add(f"为了避免决定只停在县衙里，陆沉让人把执行点移到{p['places'][-1]}。纸上的规则必须在那里经得住排队、争吵和临时变化，才算真正落地。")
    add()
    add(f"{p['support'][-1]}负责最容易出乱子的一段。此人没有只带差役，还带了空白异议单和一名账房。有人不肯按新规走时，先把损失写下来，再决定是调整顺序还是坚持原案。")
    add()
    add(f"一名普通百姓指着{p['objects'][-1]}问，县衙今日写得这么细，明日换个人还认不认。陆沉让经手人、两名见证人与受影响者各留一份编号，不靠某一个人的记性维持。")
    add()
    add(f"沈知微把最坏情况算了一遍：若{item['open_debts'][0]}不能按时处理，最先断掉的不是月报，而是某一群人的饭、药或住处。她把这群人单独圈出，要求任何缩减先经过公开说明。")
    add()
    add("苏晚晴关心的却是另一件事。规则一旦复杂，老人、孩子和病人最容易听不懂。她要求每处执行点只挂三条当日必须知道的规矩，其余细则由人解释，不能把密密麻麻的字当成已经告知。")
    add()
    add("这项要求又增加了人手，却减少了误领、漏领和冲突。到黄昏时，现场仍有抱怨，却没有人因为看不懂流程而被直接赶走。青石付出的不是抽象的治理成本，而是几名书吏和巡丁整整一天的脚力。")
    add()
    add(f"陈九章最后把本章的变化写成一句没有修饰的话：{item['result']}这句话不会让郡府惊喜，却能让下一章的人知道自己接手的是真实局面，而不是一张被抹平的成绩单。")
    add()
    add(item["result"]); add()
    for paragraph in p.get("extra", []):
        add(paragraph); add()
    add("傍晚复盘时，陆沉让负责的人分别回答三件事：今天真正改变了什么，付出的代价有没有记全，明天若资源再少一成先停哪一步。答案并不整齐，却比一句‘一切顺利’有用。")
    add()
    add(f"夜里，{p['places'][-1]}还亮着灯。陈九章把当天的新事实抄入县册，沈知微核对物资，韩魁重新安排巡夜。没有人把这一步写成胜利，因为它只把一个无法执行的命令，改成了明日还能继续做的事情。")
    add()
    add("陆沉在月表上添了三栏：实际留下的人、为他们付出的粮、因承载不足离开的人。第三栏最难看，却必须保留。若只记前两栏，青石迟早也会学会用消失的人粉饰增长。")
    add()
    add("青石县过去最习惯的，是在事情结束后补一份能够交差的文书。如今陆沉反过来，先让文书暴露不足，再让行动一点点填上去。这样慢，也让每一次失败都无处藏身。")
    add()
    add(f"墙上的月表没有因本章结果改成绿色，只在对应格里添了一个小记号：已执行，仍有债务。{item['open_debts'][0]}和{item['open_debts'][1]}继续留在下一日最上方。")
    add()
    if item.get("key_chapter"):
        add(p["key_extra"][0]); add()
        add(p["key_extra"][1]); add()
    add(item["hook"]); add()
    add("新的问题没有等到第二天。它就在刚贴好的榜下，逼着所有人承认：活人比数字重，也比数字更难安放。")

    prose = "\n".join(paragraphs).strip() + "\n"
    minimum = int(item["length_min"])
    maximum = int(item["length_max"])
    if not minimum <= compact_count(prose) <= maximum:
        raise SystemExit(f"{item['chapter']} rendered length {compact_count(prose)} outside {minimum}-{maximum}")
    return prose


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("payload")
    args = parser.parse_args()
    path = Path(args.payload)
    payload = read_json(path)
    for item in payload["chapters"]:
        if "prose" not in item:
            item["prose"] = render(item)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"result": "PASS", "batch_id": payload["batch_id"], "lengths": {item["chapter"]: compact_count(item["prose"]) for item in payload["chapters"]}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
