from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ID = "night-registrar-001"
TITLE = "夜班户籍员：我给非人办身份证"
PROJECT_REL = f"novels/{TITLE}"
PROJECT = ROOT / PROJECT_REL
AUDIT_REL = f"{PROJECT_REL}/audits/SOURCE_CONTAMINATION_SIGNED_TITLE_RESIDUAL_REVALIDATION_20260715_R1.json"
REPORT_REL = f"{PROJECT_REL}/audits/SOURCE_CONTAMINATION_SIGNED_TITLE_RESIDUAL_REVALIDATION_20260715_R1.md"
STATUS = "BODY_PASS_TITLE_HIGH_RESIDUAL_RISK_CONDITIONAL_PROSE_ONLY"
UPLOAD = "BLOCKED_PENDING_HUMAN_SIGNED_TITLE_RISK_ACCEPTANCE_PUBLICATION_PROFILE_FORMAL_PROMOTION_HOLISTIC_READY_AND_SERVER_REVALIDATION"
NEXT = "GENERATE_CH049_CONTRACT_WITH_SIGNED_TITLE_WATCHLIST"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def git_blob(path: Path) -> str:
    return subprocess.check_output(["git", "hash-object", str(path)], cwd=ROOT, text=True).strip()


def update_project_state(obj: dict) -> None:
    obj["source_contamination_status"] = STATUS
    obj["source_contamination_title_overlay_ref"] = AUDIT_REL
    obj["title_residual_risk_revalidation_result"] = "CONDITIONAL_PASS_FOR_PROSE_ONLY"
    obj["title_residual_risk_level"] = "HIGH"
    obj["title_body_alignment_status"] = "FAIL_HIGH"
    obj["human_signed_title_risk_acceptance_required"] = True
    obj["human_signed_title_risk_accepted"] = False
    obj["publication_upload_status"] = UPLOAD
    obj["next_action"] = NEXT
    obj["prose_production_status"] = "READY_FOR_CH049_CONTRACT_AND_ARC_PREWRITE_WITH_SIGNED_TITLE_WATCHLIST"


if not PROJECT.is_dir():
    raise SystemExit(f"missing project: {PROJECT_REL}")
chapters = sorted((PROJECT / "正文").glob("CH*.md"))
nums = []
for path in chapters:
    m = re.match(r"CH(\d{3})_", path.name)
    if m:
        nums.append(int(m.group(1)))
if nums != list(range(1, 49)):
    raise SystemExit(f"chapter range mismatch: {nums}")
for rel in [AUDIT_REL, REPORT_REL, f"{PROJECT_REL}/audits/SOURCE_CONTAMINATION_FULL_EXACT_BLOB_CH001_CH048_SOURCE_SAFE_R1_20260714.json"]:
    if not (ROOT / rel).is_file():
        raise SystemExit(f"missing evidence: {rel}")

# CURRENT
current_path = ROOT / "CURRENT.json"
current = load_json(current_path)
night = current["novels"][PROJECT_ID]
update_project_state(night)
write_json(current_path, current)

# Project registry
registry_path = ROOT / "workflow/PROJECT_REGISTRY.json"
registry = load_json(registry_path)
entry = next(p for p in registry["projects"] if p["project_id"] == PROJECT_ID)
update_project_state(entry)
entry["title_residual_risk_audit_ref"] = AUDIT_REL
write_json(registry_path, registry)

# Project descriptor
project_path = PROJECT / "00_PROJECT.json"
project = load_json(project_path)
project["project_status"] = STATUS
project["upload_status"] = UPLOAD
project["publication_upload_status"] = UPLOAD
project["next_action"] = NEXT
project["source_contamination_status"] = STATUS
project["source_contamination_title_overlay_ref"] = AUDIT_REL
project["title_residual_risk_revalidation_result"] = "CONDITIONAL_PASS_FOR_PROSE_ONLY"
project["title_residual_risk_level"] = "HIGH"
project["title_body_alignment_status"] = "FAIL_HIGH"
project["human_signed_title_risk_acceptance_required"] = True
project["human_signed_title_risk_accepted"] = False
write_json(project_path, project)

# Publication profile
profile_path = PROJECT / "工程元数据/PUBLICATION_PROFILE.json"
profile = load_json(profile_path)
profile["status"] = "TITLE_HIGH_RESIDUAL_RISK_PROSE_ONLY"
profile["upload_allowed"] = False
profile["upload_status"] = UPLOAD
profile["title_residual_risk_status"] = "HIGH"
profile["title_body_alignment_status"] = "FAIL_HIGH"
profile["title_residual_risk_revalidation_result"] = "CONDITIONAL_PASS_FOR_PROSE_ONLY"
profile["title_risk_audit_ref"] = AUDIT_REL
profile["human_signed_title_risk_acceptance_required"] = True
profile["human_signed_title_risk_accepted"] = False
write_json(profile_path, profile)

# Baseline: restore active title and make title watchlist canonical.
baseline_path = PROJECT / "工程元数据/SOURCE_CONTAMINATION_BASELINE.json"
baseline = load_json(baseline_path)
baseline["status"] = "ACTIVE_SIGNED_TITLE_HIGH_RESIDUAL_RISK_WATCHLIST"
baseline["project_title"] = TITLE
baseline.pop("legacy_title", None)
baseline["abandoned_candidate_title"] = "零点之后，城市不承认他活着"
collision = baseline["source_scope"]["collision_discovery"]
collision["status"] = "BODY_PASS_TITLE_HIGH_RESIDUAL_RISK"
collision["search_terms"] = [
    '"夜班户籍员：我给非人办身份证" 小说',
    '"夜班户籍员" "非人" 身份证 小说',
    '"非人类户籍管理处"',
    '"非人类街道办"'
]
collision["watchlist_status"] = "SIGNED_TITLE_HIGH_SEMANTIC_COLLISION_BODY_DIFFERENTIATED_20260715"
collision["latest_title_review_ref"] = AUDIT_REL
write_json(baseline_path, baseline)

# Audit registry
ar_path = PROJECT / "工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json"
ar = load_json(ar_path)
ar["baseline_blob_sha"] = git_blob(baseline_path)
reviews = ar.setdefault("title_residual_reviews", [])
reviews = [r for r in reviews if r.get("audit_id") != "SOURCE_CONTAMINATION_SIGNED_TITLE_RESIDUAL_REVALIDATION_20260715_R1"]
reviews.append({
    "audit_id": "SOURCE_CONTAMINATION_SIGNED_TITLE_RESIDUAL_REVALIDATION_20260715_R1",
    "review_ref": "audits/SOURCE_CONTAMINATION_SIGNED_TITLE_RESIDUAL_REVALIDATION_20260715_R1.json",
    "title_risk": "HIGH",
    "body_result": "PASS_RETAINED",
    "title_body_alignment": "FAIL_HIGH",
    "overall": "CONDITIONAL_PASS_FOR_PROSE_ONLY",
    "ready_promotion": "BLOCK",
    "draft_upload": "BLOCK"
})
ar["title_residual_reviews"] = reviews
ar["registry_status"] = STATUS
ar["ch049_source_gate"] = "UNBLOCKED_FOR_CONTRACT_AND_PREWRITE_WITH_SIGNED_TITLE_WATCHLIST"
ar["publication_status"] = UPLOAD
write_json(ar_path, ar)

# Human router note.
router_path = PROJECT / "00_作品总控.md"
router = router_path.read_text(encoding="utf-8")
marker = "## 签约书名残余风险复核（2026-07-15）"
section = f'''\n\n{marker}\n\n- 结果：`CONDITIONAL_PASS_FOR_PROSE_ONLY`\n- 正文：CH001—CH048来源安全结果保留。\n- 书名风险：高；书名与正文承诺偏差：`FAIL_HIGH`。\n- CH049合同与写作：允许，但必须绑定签约书名观察清单。\n- READY与草稿上传：继续阻断，需用户明确接受签约书名残余风险，并完成正式正文晋级、Holistic READY和服务器复验。\n- 审计：`audits/SOURCE_CONTAMINATION_SIGNED_TITLE_RESIDUAL_REVALIDATION_20260715_R1.json`\n'''
if marker in router:
    router = router.split(marker)[0].rstrip() + section
else:
    router = router.rstrip() + section
router_path.write_text(router.rstrip() + "\n", encoding="utf-8")

receipt = {
    "schema_version": "1.0",
    "checkpoint_id": "NIGHT_REGISTRAR_SIGNED_TITLE_RESIDUAL_REVALIDATION_FINALIZED_20260715",
    "project_id": PROJECT_ID,
    "title": TITLE,
    "body_range": "CH001-CH048",
    "body_source_safety": "PASS_RETAINED",
    "title_residual_risk": "HIGH",
    "title_body_alignment": "FAIL_HIGH",
    "overall": "CONDITIONAL_PASS_FOR_PROSE_ONLY",
    "ch049_contract_and_writing": "ALLOW_WITH_SIGNED_TITLE_WATCHLIST",
    "ready_promotion": "BLOCK",
    "draft_upload": "BLOCK",
    "human_risk_acceptance_required": True,
    "audit_ref": AUDIT_REL,
    "active_files_updated": [
        "CURRENT.json",
        "workflow/PROJECT_REGISTRY.json",
        f"{PROJECT_REL}/00_PROJECT.json",
        f"{PROJECT_REL}/00_作品总控.md",
        f"{PROJECT_REL}/工程元数据/PUBLICATION_PROFILE.json",
        f"{PROJECT_REL}/工程元数据/SOURCE_CONTAMINATION_BASELINE.json",
        f"{PROJECT_REL}/工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json"
    ],
    "result": "PASS",
    "created_at": "2026-07-15"
}
write_json(ROOT / "workflow/route-checkpoints/NIGHT_REGISTRAR_SIGNED_TITLE_RESIDUAL_REVALIDATION_FINALIZED_20260715.json", receipt)

# Final path validation for active project refs.
for obj in [current["novels"][PROJECT_ID], entry]:
    for key, value in obj.items():
        if key.endswith("_ref") and isinstance(value, str) and value.startswith(PROJECT_REL):
            if not (ROOT / value).exists():
                raise SystemExit(f"missing active ref {key}: {value}")

for rel in [
    ".github/workflows/tmp_finalize_signed_title_residual_revalidation.yml",
    "scripts/tmp_finalize_signed_title_residual_revalidation.py",
    "workflow/TRIGGER_SIGNED_TITLE_RISK_REVALIDATION_20260715.json"
]:
    path = ROOT / rel
    if path.exists():
        path.unlink()
