from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TITLE = "夜班户籍员：我给非人办身份证"
PROJECT_ID = "night-registrar-001"
PROJECT_REL = f"novels/{TITLE}"
ACCEPTANCE_REL = f"{PROJECT_REL}/audits/HUMAN_SIGNED_TITLE_RISK_ACCEPTANCE_20260715.json"
CHECKPOINT_REL = "workflow/route-checkpoints/NIGHT_REGISTRAR_SIGNED_TITLE_RISK_ACCEPTANCE_20260715.json"
UPLOAD_STATUS = "BLOCKED_PENDING_PUBLICATION_PROFILE_FORMAL_PROMOTION_HOLISTIC_READY_AND_SERVER_REVALIDATION"
SOURCE_STATUS = "BODY_PASS_TITLE_HIGH_RESIDUAL_RISK_HUMAN_ACCEPTED_PROSE_ALLOWED_UPLOAD_STILL_BLOCKED"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def apply(obj: dict):
    if obj.get("title") not in (None, TITLE) and obj.get("book_title") not in (None, TITLE):
        raise SystemExit("active title mismatch")
    if obj.get("title_residual_risk_level") not in (None, "HIGH"):
        raise SystemExit("unexpected title risk level")
    obj["human_signed_title_risk_acceptance_required"] = True
    obj["human_signed_title_risk_accepted"] = True
    obj["human_signed_title_risk_accepted_at"] = "2026-07-15"
    obj["human_signed_title_risk_acceptance_ref"] = ACCEPTANCE_REL
    obj["human_signed_title_risk_acceptance_scope"] = "ACCEPT_TITLE_COLLISION_AND_TITLE_BODY_ALIGNMENT_RISK_ONLY;NO_WAIVER_OF_FORMAL_READY_PUBLICATION_OR_SERVER_GATES"
    obj["publication_upload_status"] = UPLOAD_STATUS
    obj["source_contamination_status"] = SOURCE_STATUS
    obj["next_action"] = "GENERATE_CH049_CONTRACT_WITH_SIGNED_TITLE_WATCHLIST"


project_dir = ROOT / PROJECT_REL
if not project_dir.is_dir():
    raise SystemExit(f"missing project directory: {PROJECT_REL}")
if not (project_dir / "audits/SOURCE_CONTAMINATION_SIGNED_TITLE_RESIDUAL_REVALIDATION_20260715_R1.json").is_file():
    raise SystemExit("missing residual revalidation audit")
chapters = sorted((project_dir / "正文").glob("CH*.md"))
if len(chapters) != 48:
    raise SystemExit(f"expected 48 rewritten chapters, found {len(chapters)}")

acceptance = {
    "schema_version": "1.0",
    "acceptance_id": "HUMAN_SIGNED_TITLE_RISK_ACCEPTANCE_20260715",
    "project_id": PROJECT_ID,
    "title": TITLE,
    "accepted_by": "user",
    "accepted_at": "2026-07-15",
    "accepted_risks": [
        "HIGH_SEMANTIC_TITLE_COLLISION_WITH_REGISTERED_WATCHLIST_WORKS",
        "HIGH_TITLE_BODY_PROMISE_MISALIGNMENT"
    ],
    "explicitly_not_waived": [
        "FORMAL_BLOB_PROMOTION",
        "PUBLICATION_PROFILE_BINDING",
        "HOLISTIC_READY",
        "SERVER_UPLOAD_REVALIDATION",
        "PLATFORM_REVIEW_OR_ENFORCEMENT"
    ],
    "body_source_safety": "CH001_CH048_PASS_RETAINED",
    "prose_production": "ALLOW_CH049_CONTRACT_AND_WRITING_WITH_WATCHLIST",
    "ready_promotion": "BLOCK_PENDING_OTHER_GATES",
    "draft_upload": "BLOCK_PENDING_OTHER_GATES",
    "source_audit_ref": f"{PROJECT_REL}/audits/SOURCE_CONTAMINATION_SIGNED_TITLE_RESIDUAL_REVALIDATION_20260715_R1.json",
    "result": "ACCEPTED"
}
save(ROOT / ACCEPTANCE_REL, acceptance)

current_path = ROOT / "CURRENT.json"
current = load(current_path)
apply(current["novels"][PROJECT_ID])
save(current_path, current)

registry_path = ROOT / "workflow/PROJECT_REGISTRY.json"
registry = load(registry_path)
entry = next(p for p in registry["projects"] if p["project_id"] == PROJECT_ID)
apply(entry)
save(registry_path, registry)

project_path = project_dir / "00_PROJECT.json"
project = load(project_path)
apply(project)
save(project_path, project)

profile_path = project_dir / "工程元数据/PUBLICATION_PROFILE.json"
profile = load(profile_path)
profile["human_signed_title_risk_accepted"] = True
profile["human_signed_title_risk_accepted_at"] = "2026-07-15"
profile["human_signed_title_risk_acceptance_ref"] = ACCEPTANCE_REL
profile["upload_status"] = UPLOAD_STATUS
profile["publication_upload_status"] = UPLOAD_STATUS
profile["next_action"] = "GENERATE_CH049_CONTRACT_WITH_SIGNED_TITLE_WATCHLIST"
save(profile_path, profile)

registry_audit_path = project_dir / "工程元数据/SOURCE_CONTAMINATION_AUDIT_REGISTRY.json"
audit_registry = load(registry_audit_path)
audit_registry["human_signed_title_risk_acceptance"] = {
    "status": "ACCEPTED",
    "accepted_at": "2026-07-15",
    "acceptance_ref": "audits/HUMAN_SIGNED_TITLE_RISK_ACCEPTANCE_20260715.json",
    "risk_level": "HIGH",
    "scope": "TITLE_RISK_ONLY_NO_OTHER_GATE_WAIVER"
}
audit_registry["registry_status"] = SOURCE_STATUS
audit_registry["publication_status"] = UPLOAD_STATUS
save(registry_audit_path, audit_registry)

router_path = project_dir / "00_作品总控.md"
router = router_path.read_text(encoding="utf-8")
block = "\n## 签约书名风险接受（2026-07-15）\n\n- 用户已明确接受签约书名的高残余碰撞风险和书名—正文承诺偏差风险。\n- 本接受仅解除人工风险确认项，不改变风险等级，不豁免正式正文晋级、发布资料绑定、Holistic READY、服务器复验或平台审核。\n- CH049合同与后续正文允许在签约书名观察清单下继续；上传仍受其余门禁阻断。\n- 回执：`audits/HUMAN_SIGNED_TITLE_RISK_ACCEPTANCE_20260715.json`\n"
if "## 签约书名风险接受（2026-07-15）" not in router:
    router += block
router = router.replace(
    "BLOCKED_PENDING_HUMAN_SIGNED_TITLE_RISK_ACCEPTANCE_PUBLICATION_PROFILE_FORMAL_PROMOTION_HOLISTIC_READY_AND_SERVER_REVALIDATION",
    UPLOAD_STATUS,
)
router_path.write_text(router, encoding="utf-8")

checkpoint = {
    "schema_version": "1.0",
    "checkpoint_id": "NIGHT_REGISTRAR_SIGNED_TITLE_RISK_ACCEPTANCE_20260715",
    "project_id": PROJECT_ID,
    "title": TITLE,
    "human_risk_acceptance": "RECORDED",
    "risk_level_after_acceptance": "HIGH_UNCHANGED",
    "body_source_safety": "PASS_RETAINED_CH001_CH048",
    "ch049_contract_and_writing": "ALLOW_WITH_SIGNED_TITLE_WATCHLIST",
    "ready_promotion": "BLOCK_PENDING_FORMAL_AND_HOLISTIC_GATES",
    "draft_upload": "BLOCK_PENDING_PUBLICATION_FORMAL_HOLISTIC_AND_SERVER_GATES",
    "acceptance_ref": ACCEPTANCE_REL,
    "publication_upload_status": UPLOAD_STATUS,
    "result": "PASS",
    "created_at": "2026-07-15"
}
save(ROOT / CHECKPOINT_REL, checkpoint)

for rel in [
    ".github/workflows/tmp_record_night_title_risk_acceptance.yml",
    "scripts/tmp_record_night_title_risk_acceptance.py",
    "workflow/TRIGGER_NIGHT_TITLE_RISK_ACCEPTANCE_20260715.json",
]:
    p = ROOT / rel
    if p.exists():
        p.unlink()
