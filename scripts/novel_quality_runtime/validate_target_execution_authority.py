from __future__ import annotations

import json
import sys
from pathlib import Path


def validate(root: Path) -> list[str]:
    def read(ref: str) -> dict:
        return json.loads((root / ref).read_text(encoding="utf-8-sig"))

    authority = read("workflow/current/TARGET_EXECUTION_AUTHORITY.json")
    current = read("CURRENT.json")
    version = read("VERSION.json")
    errors: list[str] = []
    expected = {
        "execution_origin": "antigravity",
        "execution_owner": "antigravity",
        "author_executor": "ANTIGRAVITY_AUTHOR_SESSION",
        "isolated_reviewer": "SERVER_AGY_CONTEXT_ISOLATED",
        "author_runtime": "scripts/novel_automation/agy_author_session.py",
        "batch_runtime": "scripts/novel_automation/agy_batch_intake.py",
        "review_runtime": "scripts/novel_quality_runtime/isolated_agy_cli.py",
        "review_model": "gemini-3.1-pro-high",
        "review_reasoning": "high",
        "legacy_web_production": "DISABLED",
        "legacy_codex_review": "DISABLED",
        "candidate_transport": "SERVER_LOCAL_WORKSPACE_ONLY",
        "chapter_minimum_user_chinese_hanzi": 2500,
        "original_minimum_non_whitespace_chars": 2000,
        "human_decisions_and_five_chapter_approvals": "EXPLICIT_USER_ONLY",
        "platform_upload_and_publication": "SEPARATE_AUTHORIZATION_REQUIRED",
        "calibration_required": True,
    }
    for key, value in expected.items():
        if authority.get(key) != value:
            errors.append(f"TARGET_AUTHORITY_INVALID:{key}")
    if authority.get("workflow_version") != version.get("canonical_workflow_version"):
        errors.append("TARGET_AUTHORITY_VERSION_MISMATCH")
    for key in ("execution_origin", "execution_owner"):
        if (current.get("current_task") or {}).get(key) != "antigravity":
            errors.append(f"CURRENT_TARGET_ACTOR_INVALID:{key}")
    for key in ("author_runtime", "batch_runtime", "review_runtime"):
        if not (root / expected[key]).is_file():
            errors.append(f"TARGET_RUNTIME_MISSING:{key}")
    registry = read("workflow/PROJECT_REGISTRY.json")
    for project in registry.get("projects", []):
        if not isinstance(project, dict) or project.get("project_status") != "ACTIVE_PRODUCTION":
            continue
        ref = project.get("project_state_ref")
        if not isinstance(ref, str) or not ref:
            errors.append("ACTIVE_PROJECT_STATE_REF_REQUIRED")
            continue
        state = read(ref)
        for key in ("execution_origin", "execution_owner"):
            if state.get(key) != "antigravity":
                errors.append(f"PROJECT_TARGET_ACTOR_INVALID:{project.get('project_id')}:{key}")
    return errors


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    errors = validate(root)
    print(json.dumps({"result": "BLOCKED" if errors else "PASS", "errors": errors}, ensure_ascii=False))
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
