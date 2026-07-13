#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"


def insert_once(path: Path, marker: str, addition: str) -> None:
    text = path.read_text(encoding="utf-8")
    if addition.strip() in text:
        return
    if marker not in text:
        raise SystemExit(f"marker not found: {path} / {marker}")
    text = text.replace(marker, addition.strip() + "\n\n" + marker, 1)
    path.write_text(text, encoding="utf-8")


def main() -> None:
    ch27 = PROJECT / "正文/第027章_只说今晚必须说的.md"
    insert_once(ch27, "医疗类代价第一次落到了她自己的生活里。", """
林照夜试着提交人工核验，页面列出的可签人比患者那边更少。顾见微正在承担邵临事件的领域事实，不能同时替受理人证明本人医疗账户没有被交叉归并；祁妄既是同住利益关联对象，又没有普通医疗身份；周岑只能证明她今晚在岗，不能证明医疗记录归属。她必须等白天员工健康管理岗接入，由一名没有参与当前案件的人核对本人证件、既往员工档案和现有镜像限制。

在此之前，她仍可接受紧急救治，却不能通过自助入口查看体检安排、续开普通处方或代任何人签医疗联系人。限制没有让她生病，也没有把邵临的异常转移到她身上；它只是让系统不再默认“受理人和被受理事件绝不可能串在一起”。代价因此具体落在时间、岗位和下一次需要别人为她签字的现实上。
""")

    ch28 = PROJECT / "正文/第028章_他剪掉了腕带，又换了一个名字.md"
    insert_once(ch28, "即使是真的，也不能让韩树手上的伤消失。", """
韩树通过职业伤害回访终端补了一份说明。他没有要求医院把闻舟永久关起来，也没有把所有无身份患者写成危险。他只确认，自己推车前没有收到前一晚的金属接触限制；如果事件连续性没有被切断，他会换用带隔离握套的轮椅，或者让另一名工作人员在确认后转运。受伤后，当班转运路线临时调整，三项普通检查接送改由其他人承担；没有证据证明因此造成新的患者伤害，但一个本可被看见的限制确实消失在换名后的空白里。

南门登记还保留了一段短问答。护士曾询问“舟闻”最近是否接受过观察、是否有设备接触限制，他回答没有，随后领取了新的无名腕带。闻舟承认当时看见新事件页没有前夜记录，也知道不说就能直接使用共用轮椅。他说自己只想尽快离开医院，不是想伤害韩树。动机可以解释他为什么这样做，却不能把一次明知后的选择重新改写成系统单方面漏记。
""")

    for chapter, path in [(27, ch27), (28, ch28)]:
        data = path.read_bytes()
        header = f"blob {len(data)}\0".encode()
        import hashlib
        blob = hashlib.sha1(header + data).hexdigest()
        for rel in [f"audits/CHAPTER_STRONG_QA_CH{chapter:03d}_PROVISIONAL_20260713.json", f"提交事务/COMMIT_CH{chapter:03d}_R1.json"]:
            jpath = PROJECT / rel
            payload = json.loads(jpath.read_text(encoding="utf-8"))
            payload["formal_git_blob_sha"] = blob
            payload["qa_result"] = "PENDING_MACHINE_P0_AND_READY" if "PROVISIONAL" in rel else "PENDING"
            if "提交事务" in rel:
                payload["transaction_state"] = "PENDING_MACHINE_QUALITY_AFTER_LENGTH_REPAIR"
                payload["state_applied"] = False
                payload["route_updated"] = False
                payload["result"] = "PENDING"
            payload["length_repair_applied"] = True
            jpath.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
