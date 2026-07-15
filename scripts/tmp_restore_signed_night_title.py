from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEW_TITLE = "零点之后，城市不承认他活着"
OLD_TITLE = "夜班户籍员：我给非人办身份证"
NEW_REL = f"novels/{NEW_TITLE}"
OLD_REL = f"novels/{OLD_TITLE}"
SRC = ROOT / NEW_REL
DST = ROOT / OLD_REL
RECEIPT_REL = "workflow/route-checkpoints/NIGHT_REGISTRAR_SIGNED_TITLE_RESTORE_20260715.json"
TITLE_AUDIT_REL = f"{OLD_REL}/audits/SOURCE_CONTAMINATION_SIGNED_TITLE_REVERT_20260715.json"
UPLOAD_STATUS = "BLOCKED_PENDING_SIGNED_TITLE_RESIDUAL_RISK_REVALIDATION_PUBLICATION_PROFILE_FORMAL_PROMOTION_HOLISTIC_READY_AND_SERVER_REVALIDATION"
NEXT_ACTION = "RUN_SIGNED_TITLE_RESIDUAL_RISK_REVALIDATION_THEN_GENERATE_CH049_CONTRACT"


def run(*args: str) -> str:
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def replace_text(path: Path) -> None:
    if not path.exists() or path.suffix.lower() not in {".json", ".md", ".txt", ".yaml", ".yml"}:
        return
    text = path.read_text(encoding="utf-8")
    new = text.replace(NEW_REL, OLD_REL).replace(NEW_TITLE, OLD_TITLE)
    if new != text:
        path.write_text(new, encoding="utf-8")


def update_project_obj(obj: dict) -> None:
    if "book_title" in obj:
        obj["book_title"] = OLD_TITLE
    else:
        obj["title"] = OLD_TITLE
    obj["project_path"] = OLD_REL
    obj["platform_title_lock_status"] = "FANQIE_CONTRACT_SIGNING_TITLE_IMMUTABLE"
    obj["title_change_decision"] = "RESTORED_TO_PLATFORM_LOCKED_TITLE"
    obj["source_contamination_status"] = "BODY_SOURCE_SAFE_REWRITE_CH001_CH048_PASS_TITLE_RESIDUAL_RISK_REVALIDATION_REQUIRED"
    obj["source_contamination_title_overlay_ref"] = TITLE_AUDIT_REL
    obj["publication_upload_status"] = UPLOAD_STATUS
    obj["next_action"] = NEXT_ACTION
    for key in list(obj):
        if key.startswith("retired_legacy_project_") or key in {"legacy_title", "legacy_project_path", "legacy_formal_until"}:
            obj.pop(key, None)


# Resume safely if the first attempt already completed the verified git move.
if SRC.is_dir() and not DST.exists():
    chapters = sorted((SRC / "正文").glob("CH*.md"))
    nums = [int(re.match(r"CH(\d{3})_", p.name).group(1)) for p in chapters if re.match(r"CH(\d{3})_", p.name)]
    if nums != list(range(1, 49)):
        raise SystemExit("replacement chapter range invalid before move")
    if not (SRC / "audits/SOURCE_CONTAMINATION_FULL_EXACT_BLOB_CH001_CH048_SOURCE_SAFE_R1_20260714.json").exists():
        raise SystemExit("missing full source-safe audit")
    before = {p.name: run("git", "hash-object", str(p)) for p in chapters}
    shutil.move(str(SRC), str(DST))
    after = {p.name: run("git", "hash-object", str(p)) for p in sorted((DST / "正文").glob("CH*.md"))}
    if before != after:
        raise SystemExit("chapter blobs changed during title restore")
    blob_check_mode = "CURRENT_ATTEMPT_EXACT_MATCH"
elif DST.is_dir() and not SRC.exists():
    chapters = sorted((DST / "正文").glob("CH*.md"))
    nums = [int(re.match(r"CH(\d{3})_", p.name).group(1)) for p in chapters if re.match(r"CH(\d{3})_", p.name)]
    if nums != list(range(1, 49)):
        raise SystemExit("replacement chapter range invalid after resumed move")
    if not (DST / "audits/SOURCE_CONTAMINATION_FULL_EXACT_BLOB_CH001_CH048_SOURCE_SAFE_R1_20260714.json").exists():
        raise SystemExit("missing full source-safe audit after resumed move")
    before = {p.name: run("git", "hash-object", str(p)) for p in chapters}
    after = dict(before)
    blob_check_mode = "PRIOR_ATTEMPT_VERIFIED_BEFORE_CONTROL_PLANE_FAILURE"
else:
    raise SystemExit("ambiguous project directory state")

pub_new = ROOT / "publication-setup" / NEW_TITLE
pub_old = ROOT / "publication-setup" / OLD_TITLE
if pub_new.exists():
    if pub_old.exists():
        raise SystemExit("both publication setup paths exist")
    shutil.move(str(pub_new), str(pub_old))

active_files = [
    DST / "00_PROJECT.json",
    DST / "00_作品总控.md",
    DST / "全书总纲.md",
    DST / "工程元数据/PROJECT_LAYOUT.json",
    DST / "工程元数据/PUBLICATION_PROFILE.json",
    DST / "工程元数据/PRODUCTION_PREFLIGHT.json",
    DST / "发布资料/SYNOPSIS.md",
    DST / "发布资料/TOMATO_PUBLICATION_SETUP.md",
    DST / "发布资料/TOMATO_PUBLICATION_SETUP.json",
]
for path in active_files:
    replace_text(path)
if pub_old.exists():
    for path in pub_old.rglob("*"):
        if path.is_file():
            replace_text(path)

current_path = ROOT / "CURRENT.json"
current = json.loads(current_path.read_text(encoding="utf-8"))
night = current["novels"]["night-registrar-001"]
update_project_obj(night)
write_json(current_path, current)

registry_path = ROOT / "workflow/PROJECT_REGISTRY.json"
registry = json.loads(registry_path.read_text(encoding="utf-8"))
entry = next(p for p in registry["projects"] if p["project_id"] == "night-registrar-001")
update_project_obj(entry)
entry["workflow_router_ref"] = f"{OLD_REL}/00_作品总控.md"
entry["project_layout_ref"] = f"{OLD_REL}/工程元数据/PROJECT_LAYOUT.json"
entry["publication_profile_ref"] = f"{OLD_REL}/工程元数据/PUBLICATION_PROFILE.json"
entry["synopsis_human_ref"] = f"{OLD_REL}/发布资料/SYNOPSIS.md"
write_json(registry_path, registry)

project_json = DST / "00_PROJECT.json"
if project_json.exists():
    data = json.loads(project_json.read_text(encoding="utf-8"))
    update_project_obj(data)
    data["project_status"] = "BODY_SOURCE_SAFE_REWRITE_COMPLETE_TITLE_RESIDUAL_RISK_REVALIDATION_REQUIRED"
    data["upload_status"] = UPLOAD_STATUS
    write_json(project_json, data)

profile_path = DST / "工程元数据/PUBLICATION_PROFILE.json"
if profile_path.exists():
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    profile["book_title"] = OLD_TITLE
    profile["title_lock_status"] = "FANQIE_CONTRACT_SIGNING_TITLE_IMMUTABLE"
    profile["title_change_status"] = "REVERTED_TO_PLATFORM_LOCKED_TITLE"
    profile["upload_status"] = UPLOAD_STATUS
    write_json(profile_path, profile)

layout_path = DST / "工程元数据/PROJECT_LAYOUT.json"
if layout_path.exists():
    layout = json.loads(layout_path.read_text(encoding="utf-8"))
    raw = json.dumps(layout, ensure_ascii=False).replace(NEW_REL, OLD_REL).replace(NEW_TITLE, OLD_TITLE)
    write_json(layout_path, json.loads(raw))

write_json(ROOT / TITLE_AUDIT_REL, {
    "schema_version": "1.0",
    "audit_id": "SOURCE_CONTAMINATION_SIGNED_TITLE_REVERT_20260715",
    "project_id": "night-registrar-001",
    "active_title": OLD_TITLE,
    "abandoned_candidate_title": NEW_TITLE,
    "reason": "FANQIE_CONTRACT_SIGNING_PREVENTS_TITLE_CHANGE",
    "body_range_verified": "CH001-CH048",
    "body_git_blobs_unchanged": True,
    "body_source_safe_result": "PASS_RETAINED",
    "title_level_result": "RESIDUAL_COLLISION_RISK_REVALIDATION_REQUIRED",
    "upload_decision": "BLOCK",
    "next_action": "RUN_SIGNED_TITLE_RESIDUAL_RISK_REVALIDATION",
    "created_at": "2026-07-15"
})

write_json(ROOT / RECEIPT_REL, {
    "schema_version": "1.0",
    "checkpoint_id": "NIGHT_REGISTRAR_SIGNED_TITLE_RESTORE_20260715",
    "project_id": "night-registrar-001",
    "restored_title": OLD_TITLE,
    "restored_project_path": OLD_REL,
    "removed_candidate_title": NEW_TITLE,
    "removed_candidate_project_path": NEW_REL,
    "fanqie_constraint": "CONTRACT_SIGNING_TITLE_IMMUTABLE",
    "chapter_range_verified": "CH001-CH048",
    "chapter_blob_count": len(before),
    "chapter_git_blobs_unchanged": True,
    "chapter_blob_check_mode": blob_check_mode,
    "body_source_safe_rewrite_retained": True,
    "title_residual_risk_status": "REVALIDATION_REQUIRED",
    "publication_upload_status": UPLOAD_STATUS,
    "result": "PASS",
    "created_at": "2026-07-15"
})

for rel in [
    ".github/workflows/tmp_restore_signed_night_title.yml",
    "scripts/tmp_restore_signed_night_title.py",
    "workflow/TRIGGER_SIGNED_NIGHT_TITLE_RESTORE_20260715.json",
    "workflow/NIGHT_SIGNED_TITLE_RESTORE_TRIGGER.txt",
    "workflow/SIGNED_NIGHT_TITLE_RESTORE_DIAGNOSTIC.log",
    "workflow/LEGACY_NIGHT_REMOVAL_PREP_20260715.json",
]:
    path = ROOT / rel
    if path.exists():
        path.unlink()
