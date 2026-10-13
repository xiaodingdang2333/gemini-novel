#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cross_window_gate.py:
硬门禁：强制在每累计20章（CH020, CH040, CH060...）或分卷结束节点时，
校验是否已完成独立的跨窗口结构强审（ISOLATED_AGY_CROSS_WINDOW_REVIEW_*.json）。
未通过跨窗口独立强审前，硬拦截禁止晋级、推送与呈报！
"""

import argparse
import glob
import json
import os
import re
import sys


def check_cross_window_gate(novel_dir: str, end_chapter: int, is_volume_end: bool = False) -> bool:
    is_milestone_20 = (end_chapter % 20 == 0)
    
    if not (is_milestone_20 or is_volume_end):
        print(f"[CROSS_WINDOW_GATE_OK] CH{end_chapter:03d} 不是跨窗口节点（无需触发20章/分卷强审）。")
        return True

    reason = "每20章周期强审" if is_milestone_20 else "分卷大结局收官强审"
    print(f"[CROSS_WINDOW_GATE_CHECK] 触发跨窗口强审硬门禁检测：CH{end_chapter:03d} 属于【{reason}】。")

    audits_dir = os.path.join(novel_dir, "audits")
    if not os.path.isdir(audits_dir):
        print(f"[CROSS_WINDOW_GATE_FAILED] 缺少 audits 目录: {audits_dir}")
        return False

    pattern = os.path.join(audits_dir, f"ISOLATED_AGY_CROSS_WINDOW_REVIEW_*_CH{end_chapter:03d}.json")
    matching_receipts = glob.glob(pattern)

    # 同时也检查包含该范围的跨窗口凭证（如涵盖最近20章）
    if not matching_receipts:
        all_cw_receipts = glob.glob(os.path.join(audits_dir, "ISOLATED_AGY_CROSS_WINDOW_REVIEW_*.json"))
        for r in all_cw_receipts:
            fname = os.path.basename(r)
            m = re.search(r"CH(\d{3})_CH(\d{3})", fname)
            if m:
                start_c = int(m.group(1))
                end_c = int(m.group(2))
                if start_c <= end_chapter <= end_c or end_c == end_chapter:
                    matching_receipts.append(r)

    if not matching_receipts:
        print(f"[CROSS_WINDOW_GATE_FAILED] 硬拦截！CH{end_chapter:03d} 必须执行跨窗口结构强审（调取最近最多20章整体宏观结构），但未在 {audits_dir} 发现合法的 ISOLATED_AGY_CROSS_WINDOW_REVIEW 凭证！")
        return False

    # 校验凭证内部状态
    for receipt_path in matching_receipts:
        try:
            with open(receipt_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            status = data.get("status") or data.get("decision")
            if status in ["PASS", "APPROVED"]:
                print(f"[CROSS_WINDOW_GATE_PASSED] 跨窗口结构强审凭证通过：{os.path.basename(receipt_path)} (状态: {status})")
                return True
            else:
                print(f"[CROSS_WINDOW_GATE_FAILED] 跨窗口凭证未达到通过状态：{receipt_path} (状态: {status})")
                return False
        except Exception as e:
            print(f"[CROSS_WINDOW_GATE_FAILED] 凭证解析失败 {receipt_path}: {e}")
            return False

    return False


def main():
    parser = argparse.ArgumentParser(description="Novel Cross-Window Review Hard Gate")
    parser.add_argument("--novel-dir", required=True, help="Path to novel root directory")
    parser.add_argument("--end-chapter", type=int, required=True, help="Ending chapter number of current batch")
    parser.add_argument("--is-volume-end", action="store_true", help="Flag if this batch concludes a volume")
    args = parser.parse_args()

    passed = check_cross_window_gate(args.novel_dir, args.end_chapter, args.is_volume_end)
    if not passed:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
