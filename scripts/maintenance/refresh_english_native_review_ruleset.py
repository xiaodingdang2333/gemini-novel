from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ORIGINAL_RULESET_ID = "NOVEL_WORKFLOW_3_0_1_EFFECTIVE_RULESET_20260724"
MANIFEST_PATH = Path("workflow/current/EFFECTIVE_RULESET.json")

REQUIRED_ADDITIONS = {
    "workflow/current/ENGLISH_NATIVE_REVIEW_POLICY.json": "policy",
    "workflow/current/ENGLISH_NATIVE_REVIEW_POLICY.md": "human_policy",
    "scripts/novel_quality_runtime/validate_english_native_review.py": "runtime",
    "scripts/novel_quality_runtime/test_english_native_review_gate.py": "regression_test",
    "scripts/maintenance/refresh_english_native_review_ruleset.py": "runtime",
    "scripts/novel_quality_runtime/offline_verify_english_native_review.py": "regression_test",
}


def git_blob_sha(path: Path) -> str:
    data = path.read_bytes()
    header = f"blob {len(data)}\0".encode("utf-8")
    return hashlib.sha1(header + data).hexdigest()


def refreshed_manifest(root: Path) -> dict:
    path = root / MANIFEST_PATH
    manifest = json.loads(path.read_text(encoding="utf-8-sig"))

    # This is a compatible 3.0.1 hardening patch. Existing chapter artifacts
    # remain bound to the original ruleset identity.
    manifest["ruleset_id"] = ORIGINAL_RULESET_ID
    manifest["schema_version"] = "5.4"
    manifest["english_native_review_policy"] = (
        "workflow/current/ENGLISH_NATIVE_REVIEW_POLICY.json"
    )
    manifest["supersedes"] = "NOVEL_WORKFLOW_3_0_0_EFFECTIVE_RULESET_20260724"

    records = {
        str(item["path"]): dict(item)
        for item in manifest.get("required_rule_files", [])
        if item.get("path")
    }
    for relative, role in REQUIRED_ADDITIONS.items():
        records.setdefault(relative, {"path": relative, "role": role})
        records[relative]["role"] = role

    missing = [relative for relative in records if not (root / relative).is_file()]
    if missing:
        raise SystemExit(f"required ruleset files are missing: {missing}")

    ordered_paths = [
        str(item["path"])
        for item in manifest.get("required_rule_files", [])
        if item.get("path")
    ]
    for relative in REQUIRED_ADDITIONS:
        if relative not in ordered_paths:
            ordered_paths.append(relative)

    manifest["required_rule_files"] = [
        {
            "path": relative,
            "role": records[relative]["role"],
            "git_blob_sha": git_blob_sha(root / relative),
        }
        for relative in ordered_paths
    ]
    manifest["required_rule_file_count"] = len(manifest["required_rule_files"])

    runtimes = dict(manifest.get("canonical_runtimes") or {})
    runtimes["english_native_review"] = (
        "scripts/novel_quality_runtime/validate_english_native_review.py"
    )
    runtimes["offline_english_native_review"] = (
        "scripts/novel_quality_runtime/offline_verify_english_native_review.py"
    )
    manifest["canonical_runtimes"] = runtimes

    invariants = list(manifest.get("required_invariants") or [])
    for invariant in [
        "ENGLISH_PROJECTS_AUTO_ENABLE_NATIVE_REVIEW",
        "ENGLISH_CHAPTER_FORMAL_PROMOTION_REQUIRES_NATIVE_REVIEW_PASS",
        "ENGLISH_EVERY_FIVE_CHAPTERS_REQUIRES_CROSS_CHAPTER_LANGUAGE_REVIEW",
        "ENGLISH_SENTENCE_BY_SENTENCE_TRANSLATION_FORBIDDEN",
        "MODEL_REVIEW_MUST_NOT_IMPERSONATE_HUMAN_NATIVE_EDITOR_CERTIFICATE",
        "NATIVE_REVIEW_BINDS_EXACT_FORMAL_PROSE_BLOB",
    ]:
        if invariant not in invariants:
            invariants.append(invariant)
    manifest["required_invariants"] = invariants
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    path = root / MANIFEST_PATH
    refreshed = refreshed_manifest(root)
    rendered = json.dumps(refreshed, ensure_ascii=False, indent=2) + "\n"

    if args.check:
        current = path.read_text(encoding="utf-8-sig")
        if current != rendered:
            raise SystemExit("EFFECTIVE_RULESET.json is stale; run without --check first")
        print("PASS: EFFECTIVE_RULESET.json is current and keeps the original 3.0.1 ruleset id")
        return

    path.write_text(rendered, encoding="utf-8")
    print(
        f"UPDATED: {MANIFEST_PATH} ({refreshed['required_rule_file_count']} bound files, "
        f"ruleset_id={refreshed['ruleset_id']})"
    )


if __name__ == "__main__":
    main()
