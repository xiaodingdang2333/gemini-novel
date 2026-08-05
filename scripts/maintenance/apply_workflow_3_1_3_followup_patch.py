#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"FOLLOWUP_PATCH_EXPECTED_EXACTLY_ONCE:{path.relative_to(ROOT)}:{count}:{old[:100]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def replace_between(path: Path, start: str, end: str, replacement: str) -> None:
    text = path.read_text(encoding="utf-8")
    start_index = text.find(start)
    end_index = text.find(end, start_index + len(start))
    if start_index < 0 or end_index < 0:
        raise SystemExit(f"FOLLOWUP_PATCH_BLOCK_NOT_FOUND:{path.relative_to(ROOT)}")
    path.write_text(text[:start_index] + replacement + text[end_index:], encoding="utf-8")


def patch_dispatcher_receipt_atomicity() -> None:
    path = ROOT / "scripts/novel_automation/novel_dispatcher.py"
    start = '        if status["status"] == "PASS":\n'
    end = '        results.append({"project_id": project.identity.project_id, "status": status["status"], "payload": status})\n'
    replacement = '''        if status["status"] == "PASS":
            with rollback_project_on_error(project.root):
                apply_successful_promotion(
                    project_root=project.root,
                    manifest=project.manifest,
                    project_state_path=state_path,
                    status_payload=status,
                )
                finalize_promoted_project(
                    repo_root=repo_root,
                    project_root=project.root,
                    manifest=project.manifest,
                    project_state_path=state_path,
                    status_payload=status,
                )
                write_receipts(
                    receipt_dir=receipt_dir,
                    status_payload=status,
                    run_payload=status,
                    failure_payload=None,
                )
        else:
            failure = status if status["status"] in {"BLOCKED", "NEEDS_OWNER", "INTERNAL_ERROR"} else None
            write_receipts(
                receipt_dir=receipt_dir,
                status_payload=status,
                run_payload=None,
                failure_payload=failure,
            )
'''
    replace_between(path, start, end, replacement)


def patch_promotion_semantic_binding() -> None:
    path = ROOT / "scripts/novel_automation/promotion_finalize.py"
    old = '''    bundle["fast_check"] = {
        "result": "PASS",
        "mode": "PROMOTION_VALIDATED",
        "formal_utf8_sha256": formal_sha,
    }
    bundle["continuity"] = {"result": "PASS", "mode": "PROMOTION_VALIDATED"}
    bundle["creative_craft"] = {"result": "PASS", "mode": "WEB_SEMANTIC_REVIEW_BINDING"}
    bundle["source_contamination"] = {"result": "PASS", "mode": "WEB_SEMANTIC_REVIEW_BINDING"}
'''
    new = '''    bundle["fast_check"] = {
        "result": "PASS",
        "mode": "PROMOTION_VALIDATED",
        "formal_utf8_sha256": formal_sha,
    }
    semantic_review = bundle.get("semantic_review") or {}
    dimensions = semantic_review.get("dimensions") or {}
    if semantic_review.get("status") != "PASS":
        raise PromotionFinalizeError(f"PROMOTION_SEMANTIC_REVIEW_NOT_PASS:{chapter}")
    for dimension in ("continuity", "creative_craft", "source_contamination"):
        if (dimensions.get(dimension) or {}).get("result") != "PASS":
            raise PromotionFinalizeError(f"PROMOTION_SEMANTIC_DIMENSION_NOT_PASS:{chapter}:{dimension}")
    bundle["continuity"] = {"result": "PASS", "mode": "WEB_SEMANTIC_REVIEW_BINDING"}
    bundle["creative_craft"] = {"result": "PASS", "mode": "WEB_SEMANTIC_REVIEW_BINDING"}
    bundle["source_contamination"] = {"result": "PASS", "mode": "WEB_SEMANTIC_REVIEW_BINDING"}
'''
    replace_once(path, old, new)
    replace_once(
        path,
        '''    for script in [
        "scripts/novel_quality_runtime/validate_project_state.py",
        "scripts/novel_quality_runtime/validate_chapter_pipeline.py",
    ]:
''',
        '''    for script in [
        "scripts/novel_quality_runtime/validate_project_state.py",
        "scripts/novel_quality_runtime/validate_chapter_pipeline.py",
        "scripts/novel_quality_runtime/validate_workflow.py",
    ]:
''',
    )


def patch_server_schema_finalizer() -> None:
    path = ROOT / "scripts/maintenance/finalize_workflow_3_1_3.py"
    old = '''    update_schema_enums(ROOT / "workflow/current/PROJECT_STATE.schema.json")
    update_schema_enums(ROOT / "server-integration/schemas/server-write-request.schema.json")

    service_path = ROOT / "server-integration/systemd/novel-production-dispatcher.service"
'''
    new = '''    update_schema_enums(ROOT / "workflow/current/PROJECT_STATE.schema.json")
    update_schema_enums(ROOT / "server-integration/schemas/server-write-request.schema.json")
    server_schema_path = ROOT / "server-integration/schemas/server-write-request.schema.json"
    server_schema = load(server_schema_path)
    server_schema.setdefault("properties", {}).setdefault("workflow_version", {})["const"] = TARGET_VERSION
    server_schema["properties"].setdefault("quality_profile", {})["const"] = f"workflow-{TARGET_VERSION}-current"
    write(server_schema_path, server_schema)

    service_path = ROOT / "server-integration/systemd/novel-production-dispatcher.service"
'''
    replace_once(path, old, new)


def patch_ruleset_additions() -> None:
    path = ROOT / "scripts/novel_quality_runtime/rebuild_effective_ruleset.py"
    replace_once(
        path,
        '    "scripts/maintenance/apply_workflow_3_1_3_source_patch.py": "release_runtime",\n',
        '    "scripts/maintenance/apply_workflow_3_1_3_source_patch.py": "release_runtime",\n    "scripts/maintenance/apply_workflow_3_1_3_followup_patch.py": "release_runtime",\n',
    )


def main() -> int:
    patch_dispatcher_receipt_atomicity()
    patch_promotion_semantic_binding()
    patch_server_schema_finalizer()
    patch_ruleset_additions()
    print("APPLY_WORKFLOW_3_1_3_FOLLOWUP_PATCH:PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
