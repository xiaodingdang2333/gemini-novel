#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from pathlib import Path
import hashlib, json

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"novels/夜班户籍员：我给非人办身份证"
PATH=PROJECT/"正文/第030章_这次，她按下的是限制.md"
text=PATH.read_text(encoding="utf-8")

marker1="限制因此第一次显出真实形状。"
addition1="""
护理岗为这条替代路线单独记录了时间和人力。原本一名护士可以完成的转移，现在需要另一名工作人员提前清空通道、准备非金属辅助杆，并在闻舟返回后重新核共用设备。徐景山把这部分成本加入试运行，不允许以后只统计“限制成功、无人受伤”，却把额外岗位负担藏在医院内部。如果某一班次无法提供合法替代路线，限制本身也必须重新评估，不能把机构资源不足自动变成患者无权行动。

闻舟在路线记录后补了一条异议：医院提供替代方案，不代表他认可四小时限制正确。顾见微保留异议，同时要求下一次复核必须同时查看结霜证据和替代方案负担；即使风险仍在，限制方式也可能需要改变。这样一来，停止条件不只取决于闻舟是否“恢复正常”，也取决于机构能否继续用最低侵害方式承担自己的那部分责任。
""".strip()
if addition1 not in text:
    if marker1 not in text: raise SystemExit("marker1 missing")
    text=text.replace(marker1,addition1+"\n\n"+marker1,1)

marker2="林照夜把预约单存入自己的限制档案。"
addition2="""
员工健康管理岗同时发来核验清单：本人证件、入职时留存的原始员工照片、上一份未受异常事件影响的健康档案，以及一名未参与当前医疗受理的工作人员现场确认。缺少任何一项，预约只能改期，不能由系统自动延长旧档案有效性。她上午原定的休息时间因此被切开，结束夜班后还要继续留在市民中心和医院之间完成交叉核验。

她不能把祁妄临时登记成紧急联系人来绕过限制，也不能让顾见微用“我认识她”代替独立验证。人工核验真正增加的是另一个普通岗位的工作和她自己的等待时间。镜像代价没有戏剧化地夺走急救权，却把原本几秒完成的日常医疗入口变成一套需要别人到场、签字和承担责任的流程。
""".strip()
if addition2 not in text:
    if marker2 not in text: raise SystemExit("marker2 missing")
    text=text.replace(marker2,addition2+"\n\n"+marker2,1)

PATH.write_text(text,encoding="utf-8")
data=PATH.read_bytes();blob=hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
for rel in ["audits/CHAPTER_STRONG_QA_CH030_PROVISIONAL_20260713.json","提交事务/COMMIT_CH030_R1.json"]:
    p=PROJECT/rel;payload=json.loads(p.read_text(encoding="utf-8"));payload["formal_git_blob_sha"]=blob;payload["length_repair_applied"]=True
    if "提交事务" in rel:payload.update({"transaction_state":"PENDING_MACHINE_QUALITY_AFTER_LENGTH_REPAIR","qa_result":"PENDING","state_applied":False,"route_updated":False,"result":"PENDING"})
    else:payload["qa_result"]="PENDING_MACHINE_P0_AND_READY"
    p.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
