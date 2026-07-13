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
"path":"正文/第031章_限制停下来的时候.md","min":2800,"marker":"专业信任没有因此回到原位。","addition":'''林照夜把这条协议同步给业务合规岗，不允许它只存在于两个人的口头约定里。索引必须保存提交时间、风险类别、由谁决定不展开，以及后来是否证明判断错误。祁妄若只提交“可能相关”却不说明会影响恢复、限制、期限还是申诉，同样不能算完成披露。合规岗保留抽查权，避免新的协议再次变成只有07本人理解的黑箱。\n\n祁妄没有要求用过去的专业等级换取更高权重。他把此前由自己单独维护的两条风险索引转入共同案卷，接受以后每一次“不展开”也要有当前责任人签字。这个变化没有恢复信任，却第一次让信息删减本身成为可以审计的决定，而不是掌握旧知识的人天然拥有的权力。'''},
32: {
"path":"正文/第032章_谁都别替整家医院签字.md","min":2800,"marker":"下午四点四十六分，草案生成第一版。","addition":'''原型还加入了一个最容易被忽略的位置：未知状态。岗位人员可以明确写“未观察到”“材料不足”或“当前不负责”，不能为了让页面完整把空白自动填成正常。顾见微用章禾的既往史演示：医院不知道她过去用过什么药，页面便保留未知；未知会改变当前处置方式，却不等于患者隐瞒，也不允许系统生成一份没有证据的无异常历史。\n\n业务合规岗随后测试权限到期。九十分钟事件结束后，林照夜只能读取自己签过的范围和审计结果，不能继续追加新的医疗事实；医院岗位仍可依法保存本次诊疗记录，但不能借异常受理资格把事件延长成长期身份。原型因此把“谁能继续写”与“谁能继续保存”拆开，防止一次夜间受理悄悄变成永久管理权。'''},
33: {
"path":"正文/第033章_先把失败写在成功前面.md","min":3200,"marker":"四类失败完成后，原型又增加了一层停止范围。","addition":'''测试区又加入一项组合失败：样本归属冲突发生时，原床旁护士同时结束班次。旧系统会把两个缺口合并成一个“等待上级处理”，看不出究竟缺采样责任还是缺接班见证。原型把它们分开显示：冲突样本继续留在待归属区，床旁后续记录等待新护士；其中任何一项恢复，都不能自动解除另一项。\n\n徐景山要求记录组合失败的最长等待。若医院在合同规定时间内找不到新岗位，当前事件可以降级为只保留基本急救和已成立事实，不能继续增加依赖缺失见证的非紧急处置。患者仍可选择转院或申诉，医院必须提供事件摘要，而不是因为原型无法闭环就把人重新变成无记录对象。'''},
34: {
"path":"正文/第034章_医院终于记住了三个人.md","min":3200,"marker":"徐景山却没有离开。","addition":'''版本启用后，业务合规岗给三份关闭回执分别生成审计编号。编号只证明某次院内事件按当前版本闭合，不是新的居民号码。任何后续系统引用时，必须同时显示版本范围和原始岗位；如果未来原型被修改，旧事件不能被新规则静默重算。\n\n第三医院还保留了暂停开关，但开关只能阻止新事件进入原型，不能抹除已经形成的床旁、样本、异议和申诉记录。林照夜把这一条列为版本不可删除条件。制度可以停止继续试验，却不能因为试验失败，让已经承担责任的人重新失去证据。'''}}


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
        current = metrics.get(n, body_chars(path.read_text(encoding="utf-8")))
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
