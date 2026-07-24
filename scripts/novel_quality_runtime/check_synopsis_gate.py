#!/usr/bin/env python3
"""Validate a project's canonical synopsis against the current gate."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def default_config() -> Path:
    version = load_json(ROOT / "VERSION.json")
    current = load_json(ROOT / version["machine_entry"])
    ruleset = load_json(ROOT / version["effective_ruleset_manifest"])
    configured = ruleset.get("synopsis_gate") or "workflow/current/SYNOPSIS_GATE.json"
    if current.get("workflow_version") != version.get("canonical_workflow_version"):
        raise SystemExit("Machine entry and VERSION.json disagree")
    return ROOT / configured


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n")).strip()


def evaluate(profile: dict, config: dict) -> dict:
    synopsis = profile.get("synopsis")
    gate_profile = profile.get("synopsis_gate_profile")
    if not isinstance(synopsis, str) or not synopsis.strip():
        return {"result": "BLOCK", "errors": ["MISSING_SYNOPSIS"]}
    if gate_profile not in config["profiles"]:
        return {"result": "BLOCK", "errors": ["UNKNOWN_SYNOPSIS_GATE_PROFILE"]}

    normalized = normalize(synopsis)
    character_count = len(normalized)
    non_whitespace_count = len(re.sub(r"\s", "", normalized))
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    rules = config["profiles"][gate_profile]
    universal = config["universal_gate"]
    errors: list[str] = []
    review_reasons: list[str] = []

    if not universal["hard_min_characters"] <= character_count <= universal["hard_max_characters"]:
        errors.append("UNIVERSAL_CHARACTER_RANGE_FAIL")
    if not rules["allowed_min"] <= character_count <= rules["allowed_max"]:
        errors.append("PROFILE_ALLOWED_RANGE_FAIL")
    if not rules["recommended_min"] <= character_count <= rules["recommended_max"]:
        review_reasons.append("OUTSIDE_PROFILE_RECOMMENDED_RANGE")
    if profile.get("synopsis_text_sha256") != digest:
        errors.append("SYNOPSIS_TEXT_SHA256_MISMATCH")

    receipt = profile.get("synopsis_gate_receipt")
    if not isinstance(receipt, dict):
        errors.append("MISSING_SYNOPSIS_GATE_RECEIPT")
    else:
        if receipt.get("gate_id") != config["gate_id"]:
            errors.append("STALE_OR_WRONG_GATE_ID")
        if receipt.get("synopsis_text_sha256") != digest:
            errors.append("RECEIPT_TEXT_SHA256_MISMATCH")
        checks = receipt.get("content_checks", {})
        for name in config["required_content_checks"]:
            if checks.get(name) is not True:
                errors.append(f"CONTENT_CHECK_FAIL:{name}")

    result = "BLOCK" if errors else ("REVIEW" if review_reasons else "PASS")
    return {
        "result": result,
        "gate_id": config["gate_id"],
        "profile": gate_profile,
        "character_count": character_count,
        "non_whitespace_character_count": non_whitespace_count,
        "synopsis_text_sha256": digest,
        "recommended_range": [rules["recommended_min"], rules["recommended_max"]],
        "allowed_range": [rules["allowed_min"], rules["allowed_max"]],
        "errors": errors,
        "review_reasons": review_reasons,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("publication_profile", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    config_path = args.config or default_config()
    result = evaluate(load_json(args.publication_profile), load_json(config_path))
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0 if result["result"] == "PASS" else (2 if result["result"] == "REVIEW" else 1)


if __name__ == "__main__":
    raise SystemExit(main())
