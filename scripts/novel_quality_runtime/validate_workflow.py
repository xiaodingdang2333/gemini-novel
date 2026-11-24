from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from workflow_common import (
    active_project_record, compatible_project_workflow_versions, load_registry, load_version,
    project_is_created_under_current, project_workflow_version, read_json,
)

PHASE_RANK = {
    "P1_PROJECT_BRIEF":1,"PROJECT_BRIEF":1,"P2_RESEARCH":2,"RESEARCH":2,
    "P3_BOOK_DIRECTION":3,"BOOK_DIRECTION":3,"P4_MASTER_PLAN":4,"MASTER_PLAN":4,
    "P5_STORY_STAGE":5,"STORY_STAGE":5,"P6_PUBLICATION_PACKAGE":6,"PUBLICATION_PACKAGE":6,
    "P6_CHAPTER_PRODUCTION":7,"P6_PUBLICATION_LOCKED":7,"P6_READY_FOR_WRITING":7,"P7_CHAPTER_PRODUCTION":7,"CURRENT_VOLUME_READY":7,
    "CHAPTER_PRODUCTION":7,"READY_TO_WRITE":7,"PUBLICATION_READY":7,"COMPLETED":9,
    "P8_ROLLING_DETAIL":8,"P9_UPLOAD_AND_FINISH":9,
}

def fail(code: str, detail: object = None) -> None:
    payload={"result":"BLOCKED","code":code}
    if detail is not None: payload["detail"]=detail
    print(json.dumps(payload,ensure_ascii=False,indent=2)); raise SystemExit(1)

def run(command: list[str], root: Path, *, env: dict[str, str] | None = None) -> None:
    completed=subprocess.run(command,cwd=root,text=True,env=env)
    if completed.returncode != 0: fail("CHILD_VALIDATION_FAILED", {"command":command,"exit_code":completed.returncode})

def run_migration_check(root: Path, runtime_dir: Path) -> None:
    command=[sys.executable,str(runtime_dir/"workflow_migration_check.py"),str(root)]
    completed=subprocess.run(command,cwd=root,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if completed.stdout:
        print(completed.stdout,end="" if completed.stdout.endswith("\n") else "\n")
    if completed.stderr:
        print(completed.stderr,file=sys.stderr,end="" if completed.stderr.endswith("\n") else "\n")
    if completed.returncode == 2:
        fail("WORKFLOW_MIGRATION_REQUIRED", {"command":command,"exit_code":completed.returncode})
    if completed.returncode != 0:
        fail("WORKFLOW_MIGRATION_CHECK_FAILED", {"command":command,"exit_code":completed.returncode})

def main() -> None:
    parser=argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--project-path", default=None)
    args=parser.parse_args()
    root=Path(args.root).resolve()
    version=load_version(root); workflow_version=version.get("canonical_workflow_version")
    if not workflow_version: fail("WORKFLOW_VERSION_MISSING")
    if args.project_path:
        current=read_json(root/"CURRENT.json")
        registry=load_registry(root,current)
        wanted=Path(str(args.project_path)).as_posix().strip("/")
        matches=[
            row for row in registry.get("projects", [])
            if Path(str(row.get("project_path") or "")).as_posix().strip("/") == wanted
        ]
        if len(matches)!=1:
            fail("VALIDATION_PROJECT_REGISTRY_COUNT", {"project_path":wanted,"count":len(matches)})
        active=matches[0]
    else:
        current,_,active=active_project_record(root)
    project_path=str(active["project_path"]); project=root/project_path
    project_env={**os.environ,"NOVEL_VALIDATION_PROJECT_PATH":project_path}
    state=read_json(root/active["project_state_ref"]); static=read_json(project/"00_PROJECT.json")
    phase=str(state.get("phase") or ""); rank=PHASE_RANK.get(phase)
    if rank is None: fail("UNKNOWN_PROJECT_PHASE", phase)
    project_version=project_workflow_version(static=static,state=state)
    if project_version not in compatible_project_workflow_versions(version): fail("PROJECT_WORKFLOW_VERSION_INCOMPATIBLE",project_version)
    new_project_quality_family=project_is_created_under_current(version=version,static=static)
    migrated_420_ref = project / "工程元数据/WORKFLOW_4_2_0_MIGRATION.json"
    forward_only_421 = False
    if workflow_version == "4.2.1" and migrated_420_ref.is_file():
        migrated_420 = read_json(migrated_420_ref)
        forward_only_421 = (
            migrated_420.get("project_id") == active.get("project_id")
            and migrated_420.get("workflow_version") == "4.2.0"
            and migrated_420.get("result") == "PASS"
            and state.get("workflow_migration_version") == "4.2.0"
        )
    runtime_dir=Path(__file__).resolve().parent; validated=[]; compatibility_skips=[]
    for command,label in [
        ([sys.executable,str(runtime_dir/"validate_release_record.py"),str(root)],"canonical_release_record"),
        ([sys.executable,str(runtime_dir/"validate_target_execution_authority.py"),str(root)],"target_native_agy_execution_authority"),
        ([sys.executable,str(runtime_dir/"validate_active_workflow_allowlist.py"),str(root)],"active_github_actions_allowlist"),
        ([sys.executable,str(runtime_dir/"validate_workflow_structure.py"),str(root)],"routing_and_ruleset_closure"),
        ([sys.executable,str(runtime_dir/"validate_quality_authority.py"),str(root)],"quality_authority_consistency"),
        ([sys.executable,str(runtime_dir/"validate_long_batch_execution_policy.py"),str(root)],"long_batch_execution_policy"),
        ([sys.executable,str(root/"scripts/validate_server_integration_contracts.py")],"server_integration_contracts"),
    ]:
        run(command,root); validated.append(label)
    run_migration_check(root,runtime_dir); validated.append("workflow_migration_precheck")
    for command,label in [
        ([sys.executable,str(root/"scripts/validate_novel_project_layout.py"),"--project-dir",project_path],"layout"),
        ([sys.executable,str(runtime_dir/"validate_project_phase_gate.py"),str(root),"--project-path",project_path],"phase_gates"),
        ([sys.executable,str(runtime_dir/"validate_project_state.py"),str(root)],"project_state"),
    ]:
        run(command,root,env=project_env); validated.append(label)
    character_decision_exists=(project/"工程元数据/CHARACTER_NAME_DECISION.json").is_file()
    if rank>=4 or character_decision_exists:
        run([sys.executable,str(runtime_dir/"validate_character_name_gate.py"),str(root),"--project-path",project_path],root)
        validated.append("character_name_registry_and_diversity_gate")
    if new_project_quality_family and not forward_only_421:
        run([sys.executable,str(runtime_dir/"validate_longform_opening_traction.py"),str(root)],root,env=project_env); validated.append("longform_opening_traction")
        migration=bool(state.get("migration_boundary"))
        if rank>=5 or migration or (project/"工程元数据/MASTER_PLAN_LOCK.json").is_file():
            run([sys.executable,str(runtime_dir/"validate_master_plan_lock.py"),"--project-dir",project_path],root); validated.append("rolling_plan")
        if int(state.get("formal_until",0) or 0)>0:
            run([sys.executable,str(runtime_dir/"validate_chapter_pipeline.py"),str(root)],root,env=project_env); validated.append("chapter_evidence_chain")
            run([sys.executable,str(runtime_dir/"validate_english_native_review.py"),str(root)],root,env=project_env); validated.append("english_native_review_gate")
    else:
        compatibility_skips.extend(["historical_opening_retroactive_revalidation","historical_master_plan_rebinding","historical_chapter_evidence_rebinding","historical_language_review_rebinding"])
        if forward_only_421:
            compatibility_skips.append("approved_420_history_and_compressed_plan_preserved_421_forward_only")
    ruleset=read_json(root/version["effective_ruleset_manifest"])
    print(json.dumps({
        "result":"PASS","workflow_version":workflow_version,"ruleset_id":ruleset.get("ruleset_id"),
        "entry_model":"VERSION_TO_WORKFLOW_CURRENT","active_project_id":active.get("project_id"),
        "project_phase":phase,"project_workflow_version":project_version,"new_project_quality_family":new_project_quality_family,
        "validated_components":validated,"compatibility_skips":compatibility_skips,
        "compatibility_note":str(version.get("project_compatibility_policy") or "Compatible project evidence remains governed by VERSION.json.")
    },ensure_ascii=False,indent=2))

if __name__=="__main__": main()
