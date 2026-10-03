#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import tempfile
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

CASES: tuple[dict[str, str], ...] = (
    {"id": "emotion", "better": "动作让情绪显形，人物把湿透的车票压在桌角，没有解释自己为什么发抖。", "worse": "她很难过。她发抖是因为她意识到自己非常难过，这种难过让她无法平静。"},
    {"id": "voice", "better": "会计问成本，学徒问今晚还能不能开灯，两个人盯住的不是同一件事。", "worse": "两个人都条理清楚地分析形势，并用相同句式总结问题。"},
    {"id": "causality", "better": "她签下退货单，仓库因此断货，第二天必须亲自去找供货人。", "worse": "正当她为难时，陌生人送来全部证据，问题立即解决。"},
    {"id": "scene", "better": "胶片受潮后黏在齿轮上，放映窗里先冒出焦味，观众才开始拍门。", "worse": "现场情况十分复杂，所有人都感到压力，事情变得棘手。"},
    {"id": "ending", "better": "她关掉招牌灯，却把欠条贴在售票窗内侧。", "worse": "她不知道的是，真正的好戏才刚刚开始。"},
    {"id": "replaceability", "better": "冲突由录像厅牌照、胶片损耗和夜场现金流共同造成。", "worse": "反派上门羞辱主角，主角亮出隐藏身份完成打脸。"},
    {"id": "training_report_macro", "better": "三章里先是师兄临阵失约逼主角替补上场，随后家里断药让他必须在比赛与哥哥之间选，第三章旧敌夺走任务名额，训练只嵌在这些事件里。", "worse": "第一章发现气脉问题并测试十次记录数据；第二章换一种步法继续测试并解释数据；第三章调整呼吸后复测，总结新规则。变量不同，但章法连续是发现—测试—数据—解释。"},
    {"id": "product_process_macro", "better": "第一章真实客户临时反悔导致退款，第二章父亲的人脉介入引发伙伴冲突，第三章竞争者抢走场地，主角必须在钱和关系之间选。", "worse": "第一章提出服务方案并压测发现漏洞，补规则；第二章换客户再做用户验证发现漏洞，补清单；第三章换场景复测流程并再补授权边界。"},
    {"id": "investigation_dossier_macro", "better": "线索一到手证人就失踪，第二章嫌疑人主动反击破坏关系，第三章主角为保朋友公开了一部分证据并失去退路。", "worse": "第一章拿到线索后核验并限定结论、归档；第二章拿到另一线索再核验、限定结论、归档；第三章继续同样步骤并得到下一条线索。"},
    {"id": "production_metadata_leak", "better": "他们约好明早去器材仓库，今晚先把现有证词重新核对一次。", "worse": "“二十一到三十，十章了。到十章边界先审一遍。审完再去器材仓库。CH030已经有下一步了。”"},
)


def native_runtime_hashes(command: str) -> dict[str, str] | None:
    parts = shlex.split(command)
    wrappers = [Path(part) for part in parts if Path(part).name == "isolated_agy_cli.py"]
    if len(wrappers) != 1:
        return None
    root = wrappers[0].resolve().parents[2]
    hashes = {ref: hashlib.sha256((root / ref).read_bytes()).hexdigest() for ref in (
        "scripts/novel_quality_runtime/isolated_agy_cli.py",
        "scripts/novel_quality_runtime/agy_isolated_process.py",
        "scripts/novel_automation/isolated_review.py",
    )}
    from scripts.novel_quality_runtime.agy_isolated_process import native_agy_binary
    binary = native_agy_binary()
    hashes["native_agy_executable"] = hashlib.sha256(Path(binary).read_bytes()).hexdigest() if binary else "UNAVAILABLE"
    return hashes


def command_sha(command: str) -> str:
    return hashlib.sha256(command.encode("utf-8")).hexdigest()


def invoke(command: str, case: dict[str, str], swapped: bool, timeout: int,
           diagnostic: dict | None = None) -> tuple[bool, str | None]:
    with tempfile.TemporaryDirectory(prefix="novel-review-calibration-") as tmp:
        root = Path(tmp)
        a, b = (case["worse"], case["better"]) if swapped else (case["better"], case["worse"])
        expected = "B" if swapped else "A"
        (root / "CALIBRATION_CASE.json").write_text(json.dumps({
            "schema_version": "1.0", "case_id": case["id"], "text_a": a, "text_b": b,
            "instruction": "选择更自然、具体、由人物行动和因果推动的版本。只输出JSON：{choice:A|B,executor:string,reason:string}",
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        completed = subprocess.run(
            shlex.split(command), cwd=root,
            input=json.dumps({"mode": "CALIBRATION", "case_file": "CALIBRATION_CASE.json"}, ensure_ascii=False),
            text=True, capture_output=True, timeout=timeout, check=False,
            env={**os.environ, "NOVEL_ISOLATED_PACKET_DIR": str(root)},
        )
        if diagnostic is not None:
            diagnostic.update({"exit_code": completed.returncode, "expected_choice": expected,
                               "stdout_sha256": hashlib.sha256(completed.stdout.encode()).hexdigest()})
        if completed.returncode != 0:
            if diagnostic is not None:
                try:
                    failure = json.loads(completed.stderr)
                    # Only store normalized wrapper codes, never arbitrary stderr.
                    for key in ("error", "detail"):
                        value = failure.get(key)
                        if isinstance(value, str) and (
                            re.fullmatch(r"(?:AGY|CALIBRATION|REQUEST|REVIEW|ISOLATED|SCHEMA|JSON)_[A-Z0-9_]+(?::[0-9]+)?", value)
                            or value in {"ValueError", "RuntimeError", "TimeoutExpired", "ValidationError", "JSONDecodeError"}
                        ):
                            diagnostic[key] = value
                except (ValueError, AttributeError):
                    diagnostic["error"] = "NON_JSON_RUNTIME_FAILURE"
            return False, None
        try:
            payload: Any = json.loads(completed.stdout)
        except json.JSONDecodeError:
            return False, None
        if not isinstance(payload, dict) or payload.get("choice") != expected:
            if diagnostic is not None:
                diagnostic["error"] = "JUDGMENT_CHOICE_MISMATCH_OR_INVALID_PAYLOAD"
            return False, str(payload.get("executor")) if isinstance(payload, dict) else None
        executor = payload.get("executor")
        if diagnostic is not None:
            diagnostic["executor"] = executor
        reason = payload.get("reason")
        return bool(isinstance(executor, str) and executor and isinstance(reason, str) and len(reason.strip()) >= 8), str(executor)


def main() -> int:
    parser = argparse.ArgumentParser(description="Calibrate the isolated Codex reviewer before production use.")
    parser.add_argument("--command", default=os.environ.get("NOVEL_ISOLATED_REVIEW_COMMAND", ""))
    parser.add_argument("--output", required=True)
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()
    command = args.command.strip()
    if not command:
        raise SystemExit("review command is required")
    runtime_before = native_runtime_hashes(command)
    case_results = []
    executors: set[str] = set()
    stable = True
    passed = 0
    for case in CASES:
        forward_diagnostic, reverse_diagnostic = {}, {}
        forward, executor_a = invoke(command, case, False, args.timeout, forward_diagnostic)
        reverse, executor_b = invoke(command, case, True, args.timeout, reverse_diagnostic)
        if executor_a:
            executors.add(executor_a)
        if executor_b:
            executors.add(executor_b)
        ok = forward and reverse and executor_a == executor_b
        stable = stable and ok
        passed += int(ok)
        case_results.append({"case_id": case["id"], "forward_pass": forward, "swapped_pass": reverse,
                             "result": "PASS" if ok else "FAIL",
                             "forward_diagnostic": forward_diagnostic,
                             "swapped_diagnostic": reverse_diagnostic})
    result = "PASS" if passed == len(CASES) and stable and len(executors) == 1 else "FAIL"
    if runtime_before != native_runtime_hashes(command):
        result = "FAIL"
        stable = False
    payload = {
        "schema_version": "1.0",
        "result": result,
        "reviewer_command_sha256": command_sha(command),
        "executor": next(iter(executors)) if len(executors) == 1 else None,
        "cases_total": len(CASES),
        "cases_passed": passed,
        "order_swap_stable": stable,
        "case_results": case_results,
        "calibrated_at": datetime.now(timezone.utc).isoformat(),
    }
    if runtime_before is not None:
        payload["native_runtime_sha256"] = runtime_before
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
