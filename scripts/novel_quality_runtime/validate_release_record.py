from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def validate_release_record(root: Path) -> dict[str, object]:
    version = json.loads((root / "VERSION.json").read_text(encoding="utf-8-sig"))
    canonical = version.get("canonical_workflow_version")
    ref = version.get("release_record_ref")
    reasons: list[str] = []
    if not isinstance(canonical, str) or not re.fullmatch(r"\d+\.\d+\.\d+", canonical):
        reasons.append("RELEASE_VERSION_INVALID")
    if not isinstance(ref, str) or ref != f"workflow/releases/{canonical}/CHANGELOG.md":
        reasons.append("RELEASE_RECORD_REF_VERSION_MISMATCH")
    if not reasons:
        target = (root / ref).resolve()
        if not target.is_relative_to(root.resolve()) or not target.is_file():
            reasons.append("RELEASE_RECORD_MISSING")
        else:
            body = target.read_text(encoding="utf-8-sig")
            required = (
                f"# 小说生产流程 {canonical}", "## 目标与根因", "## 变更内容",
                "## 历史兼容与回滚", "## 校验与验收", "## 源码变更范围"
            )
            for heading in required:
                if heading not in body:
                    reasons.append(f"RELEASE_RECORD_SECTION_MISSING:{heading}")
            for anchor in ("4.2.0", "4.2.1", "小夫", "胖虎", "SHA256"):
                if anchor not in body:
                    reasons.append(f"RELEASE_RECORD_COMPATIBILITY_ANCHOR_MISSING:{anchor}")
    return {"result": "PASS" if not reasons else "BLOCKED", "version": canonical, "blocking_reasons": reasons}


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    result = validate_release_record(root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["result"] == "PASS" else 1)
