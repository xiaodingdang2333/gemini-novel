#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import importlib.util
import json
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/novel_quality_runtime/check_synopsis_gate.py"
VERSION = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8-sig"))
CONFIG = ROOT / "workflow/current/SYNOPSIS_GATE.json"

spec = importlib.util.spec_from_file_location("synopsis_gate", SCRIPT)
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
config = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
assert config["workflow_version"] == VERSION["canonical_workflow_version"]


def make_profile(text: str, profile_name: str, checks: bool = True) -> dict:
    normalized = unicodedata.normalize("NFC", text).strip()
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return {
        "synopsis": text,
        "synopsis_gate_profile": profile_name,
        "synopsis_text_sha256": digest,
        "synopsis_gate_receipt": {
            "gate_id": config["gate_id"],
            "synopsis_text_sha256": digest,
            "content_checks": {name: checks for name in config["required_content_checks"]},
        },
    }


passing = make_profile("主角在危机中追查真相并承担改变局势的代价。" * 12, "MALE_FAST_PLOT")
assert module.evaluate(passing, config)["result"] == "PASS"
too_long = make_profile("长" * 481, "FEMALE_EMOTION_STORY")
assert module.evaluate(too_long, config)["result"] == "BLOCK"
stale = make_profile("主角在危机中追查真相并承担改变局势的代价。" * 12, "MALE_FAST_PLOT")
stale["synopsis_text_sha256"] = "0" * 64
assert module.evaluate(stale, config)["result"] == "BLOCK"
failed_semantic = make_profile("主角在危机中追查真相并承担改变局势的代价。" * 12, "MALE_FAST_PLOT", checks=False)
assert module.evaluate(failed_semantic, config)["result"] == "BLOCK"
print("synopsis gate selftest: PASS")
