#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CASES: tuple[dict[str, str], ...] = (
    {"id": "emotion", "better": "动作让情绪显形，人物把湿透的车票压在桌角，没有解释自己为什么发抖。", "worse": "她很难过。她发抖是因为她意识到自己非常难过，这种难过让她无法平静。"},
    {"id": "voice", "better": "会计问成本，学徒问今晚还能不能开灯，两个人盯住的不是同一件事。", "worse": "两个人都条理清楚地分析形势，并用相同句式总结问题。"},
    {"id": "causality", "better": "她签下退货单，仓库因此断货，第二天必须亲自去找供货人。", "worse": "正当她为难时，陌生人送来全部证据，问题立即解决。"},
    {"id": "scene", "better": "胶片受潮后黏在齿轮上，放映窗里先冒出焦味，观众才开始拍门。", "worse": "现场情况十分复杂，所有人都感到压力，事情变得棘手。"},
    {"id": "ending", "better": "她关掉招牌灯，却把欠条贴在售票窗内侧。", "worse": "她不知道的是，真正的好戏才刚刚开始。"},
    {"id": "replaceability", "better": "冲突由录像厅牌照、胶片损耗和夜场现金流共同造成。", "worse": "反派上门羞辱主角，主角亮出隐藏身份完成打脸。"},
)


def command_sha(command: str) -> str:
    return hashlib.sha256(command.encode("utf-8")).hexdigest()


def invoke(command: str, case: dict[str, str], swapped: bool, timeout: int) -> tuple[bool, str | None]:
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
        if completed.returncode != 0:
            return False, None
        try:
            payload: Any = json.loads(completed.stdout)
        except json.JSONDecodeError:
            return False, None
        if not isinstance(payload, dict) or payload.get("choice") != expected:
            return False, str(payload.get("executor")) if isinstance(payload, dict) else None
        executor = payload.get("executor")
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
    case_results = []
    executors: set[str] = set()
    stable = True
    passed = 0
    for case in CASES:
        forward, executor_a = invoke(command, case, False, args.timeout)
        reverse, executor_b = invoke(command, case, True, args.timeout)
        if executor_a:
            executors.add(executor_a)
        if executor_b:
            executors.add(executor_b)
        ok = forward and reverse and executor_a == executor_b
        stable = stable and ok
        passed += int(ok)
        case_results.append({"case_id": case["id"], "forward_pass": forward, "swapped_pass": reverse, "result": "PASS" if ok else "FAIL"})
    result = "PASS" if passed >= 5 and stable and len(executors) == 1 else "FAIL"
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
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if result == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
