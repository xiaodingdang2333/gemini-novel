#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels/夜班户籍员：我给非人办身份证"
P0 = PROJECT / "audits/P0_NUMERIC_MANIFEST_CH031_CH034_R1_WEB_CI_20260713.json"
CONFIG = {
31: {
"path":"正文/第031章_限制停下来的时候.md","min":2800,"marker":"顾见微没有要求林照夜再多担保几个患者。","addition":'''人工核验结束后，林照夜还在医院行政窗口排了二十七分钟，才由另一名没有参与昨夜案件的药房人员为她核对一盒普通止痛药的既往处方。药没有变，剂量没有变，变化的是每一次最普通的医疗动作都必须有人说明：这份记录只属于林照夜本人，不属于她昨夜接过的任何异常事件。

她把等待时间、额外岗位和被拒绝的自助入口一并写进镜像代价。系统不能只统计她仍然可以看病，就把多出来的时间和责任当成不存在；同样，也不能因为她亲自承受了限制，便把闻舟、邵临或章禾的处置写成她的私人牺牲。'''},
32: {
"path":"正文/第032章_谁都别替整家医院签字.md","min":2800,"marker":"下午四点四十六分，草案生成第一版。","addition":'''草案生成前，业务合规岗又复制了一次夜间缺岗情形：检验岗位仍在，床旁护理临时去处理普通抢救，新的样本已经到达窗口。系统不得因为仪器空闲就先跑结果，也不能让医生或林照夜代填床旁采样见证。样本进入有时限的待接收区，医院必须选择调回有权岗位、重新采样，或在不影响急救的前提下放弃这次检查。

三种选择都会产生成本。调人会延误其他岗位，重新采样会增加患者负担，放弃检查可能改变临床方案。原型把这些成本写给决定者看，而不是把“流程未启动”归因于患者资料不全。只有当医院真的准备承担其中一种后果，事件链才允许继续。

业务合规岗又把患者已经离开床旁、但检验结果刚刚返回的情形放进草案。结果不能因为患者离开就自动失效，也不能借一次已经结束的事件继续追加新处置。系统只允许原岗位完成结果归属和患者可取回摘要；任何新的临床判断都必须建立新的现实事件。这样既保住已经发生的诊疗责任，也阻止一条院内链在患者离开后悄悄长成长期身份管理。

林照夜要求把“未启动原因”写给患者看。缺少有权岗位、设备链中断、医院选择暂缓或患者拒绝某项非紧急检查，必须分别记录，不能统称资料不全。患者可以据此要求换方案、等待、转院或申诉，而不是只收到一条无法追责的失败提示。'''},
33: {
"path":"正文/第033章_先把失败写在成功前面.md","min":3200,"marker":"晚上六点四十分，隔离副本封存。","addition":'''四项单独测试之后，顾见微要求再做一次组合失败。

测试副本把邵临的床旁转移和一只归属冲突样本同时放进同一事件，又让必要信息声明在新床位交接前到期。旧系统倾向于把三个缺口合成“身份不可信”，随后冻结整页医疗记录；见证链必须证明自己不会在问题变多时退回整体删除。

结果页面被拆成三块。床旁转移缺签，只停止新床位上的处置归属；冲突样本继续停在待归属区；已经到期的信息声明不能支持新的限制，却不影响此前合法完成的观察。顾见微仍能依据不依赖该声明的生命体征作临床判断，患者也仍能查看已成立记录和提出异议。

接着，测试人员故意补上一名不具备权限的“热心证明人”。对方掌握患者姓名、住址和过去就医经历，却没有参与当前床旁、采样或临床处置。系统拒绝了这份签字，没有因为信息看起来完整就把它当成现实责任。知道得多不等于能够证明当前发生了什么。

徐景山要求记录组合失败的处理时长。单项测试平均不到三分钟，三项同时出现后，岗位确认和争议拆分用了十九分钟。这个数字被放进试运行成本：分项责任不是免费答案，真实医院必须知道高峰期能否承受；承受不了时，应缩小可运行范围或增加岗位，而不是恢复整体冻结。

闻舟通过患者端查看了隔离副本的申诉位置。他无法看到章禾和邵临的材料，只看见与自己同类的事件连续性测试。他确认，即使岗位撤签和设备结果冲突同时出现，自己的离院选择、申诉记录和已结束限制仍不会被系统删除。患者权利不是流程成功时才保留的奖励，而是流程失败时仍然存在的边界。

测试区随后切断了受理窗口与医院之间的实时连接。院内岗位仍能保存自己签过的床旁、临床和样本事实，却不能把缺失的事件范围默认为无限延长。原型进入本地保全状态：只允许基本急救、已成立事实和患者取回摘要继续；新的限制、新的跨岗位归属以及任何跨院推送全部暂停，直到事件范围重新由有权受理人确认。

林照夜没有被设置为断线后的默认兜底人。系统只保留她此前签过的期限和对象，超出部分明确显示“无人承担”，并记录医院选择继续、等待或缩小处置的责任。空白被公开出来，会让流程变慢，却比让一个不在现场的人静默承接更容易追查。

最后一项测试针对患者无法操作申诉终端。工作人员关闭闻舟端的自助入口，模拟设备故障和患者暂时无法输入。申诉权没有因此消失，护理岗必须提供纸质记录、口头转录或由患者指定的独立协助人；协助人只能转录，不得替他同意。若医院无法提供替代入口，新的非紧急限制不得生效。

四项失败、组合失败、断线和申诉入口失效分别产生不同停止位置。顾见微把这些位置写进版本说明：原型不是在任何困难下都能继续，而是能清楚说明哪里已经没有资格继续。'''},
34: {
"path":"正文/第034章_医院终于记住了三个人.md","min":3200,"marker":"徐景山提交的是47条历史关联记录引用，47为记录数，不证明47人；批量恢复与批量冻结均被关闭。","addition":'''原型启用回执同时列出当班成本：比普通交接多用了两名岗位人员、四十六分钟复核时间和三次患者端确认。第三医院接受这项成本，只代表它愿意在当前试运行范围内承担，不代表其他医院已经具备同样条件。任何推广都必须重新核岗位、设备、申诉入口和停止能力，不能把“第三医院成功”复制成全市默认许可。

三名患者也分别收到关闭后的可读摘要。摘要不要求他们认可医院所有判断，只标明哪些事实保留、哪些限制结束、哪些申诉仍可继续。院内见证链第一次完成的不是一张更完整的身份，而是一段在治疗结束后仍能被当事人和岗位共同追查的责任历史。

徐景山提交的是47条历史关联记录引用，47为记录数，不证明47人；批量恢复与批量冻结均被关闭。'''}}


def body_chars(text: str) -> int:
    lines = text.splitlines()
    if lines and lines[0].strip().startswith("第") and "章" in lines[0]:
        lines = lines[1:]
    return len("".join("".join(lines).split()))


def blob_sha(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def main() -> None:
    old = json.loads(P0.read_text(encoding="utf-8"))
    metrics = {int(row["chapter"][2:]): int(row["total_body_chars"]) for row in old.get("chapters", [])}
    report = {"schema_version":"1.0","pre_repair_metrics":metrics,"repairs":{}}
    for n, cfg in CONFIG.items():
        path = PROJECT / cfg["path"]
        current = body_chars(path.read_text(encoding="utf-8"))
        changed = False
        if current < cfg["min"]:
            text = path.read_text(encoding="utf-8")
            if cfg["addition"].strip() not in text:
                if cfg["marker"] not in text:
                    raise SystemExit(f"CH{n:03d} marker missing")
                text = text.replace(cfg["marker"], cfg["addition"].strip() + "\n\n" + cfg["marker"], 1)
                path.write_text(text, encoding="utf-8")
                changed = True
        new_blob = blob_sha(path)
        new_chars = body_chars(path.read_text(encoding="utf-8"))
        if new_chars < cfg["min"]:
            raise SystemExit(f"CH{n:03d} repair insufficient: {new_chars}<{cfg['min']}")
        report["repairs"][f"CH{n:03d}"] = {"required_min":cfg["min"],"pre_chars":current,"post_estimated_chars":new_chars,"changed":changed,"blob_sha":new_blob}
        for rel in [f"audits/CHAPTER_STRONG_QA_CH{n:03d}_PROVISIONAL_20260713.json", f"提交事务/COMMIT_CH{n:03d}_R1.json"]:
            p = PROJECT / rel
            payload = json.loads(p.read_text(encoding="utf-8"))
            payload["formal_git_blob_sha"] = new_blob
            payload["contract_repair_checked"] = True
            if "提交事务" in rel:
                payload.update({"transaction_state":"PENDING_MACHINE_QUALITY_AFTER_CONTRACT_CHECK","qa_result":"PENDING","state_applied":False,"route_updated":False,"result":"PENDING"})
            else:
                payload["qa_result"] = "PENDING_MACHINE_P0_AND_READY"
            p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (PROJECT / "audits/CH031_CH034_CONTRACT_REPAIR_REPORT_20260713.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
