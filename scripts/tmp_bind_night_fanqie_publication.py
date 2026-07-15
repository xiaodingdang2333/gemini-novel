from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ID = "night-registrar-001"
TITLE = "夜班户籍员：我给非人办身份证"
PROJECT_REL = f"novels/{TITLE}"
BOOK_ID = "7660929090555235353"
ACCOUNT = "account-b"
AUTHOR = "桃枝醒醒"
RECEIPT_REL = "workflow/route-checkpoints/NIGHT_REGISTRAR_FANQIE_PUBLICATION_BINDING_20260715.json"
SNAPSHOT_REL = f"{PROJECT_REL}/audits/PLATFORM_PUBLICATION_METADATA_SNAPSHOT_20260715.json"
UPLOAD_STATUS = "BLOCKED_PENDING_PLATFORM_SYNOPSIS_REPLACEMENT_FORMAL_PROMOTION_HOLISTIC_READY_AND_SERVER_REVALIDATION"
NEXT_ACTION = "REPLACE_PLATFORM_SYNOPSIS_WITH_SOURCE_SAFE_AUDITED_SYNOPSIS_THEN_REBUILD_FORMAL_QUALITY_EVIDENCE"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def bind(obj: dict) -> None:
    obj["fanqie_account"] = ACCOUNT
    obj["expected_author_name"] = AUTHOR
    obj["fanqie_book_id"] = BOOK_ID
    obj["publication_identity_binding_status"] = "PASS"
    obj["publication_identity_binding_ref"] = RECEIPT_REL
    obj["cover_policy"] = "REUSE_EXISTING_USER_CONFIRMED"
    obj["cover_change_required"] = False
    obj["platform_synopsis_status"] = "LEGACY_HIGH_RISK_COPY_PRESENT_REPLACEMENT_REQUIRED"
    obj["publication_upload_status"] = UPLOAD_STATUS
    obj["next_action"] = NEXT_ACTION


current_path = ROOT / "CURRENT.json"
current = load(current_path)
night = current["novels"][PROJECT_ID]
bind(night)
dump(current_path, current)

registry_path = ROOT / "workflow/PROJECT_REGISTRY.json"
registry = load(registry_path)
entry = next(item for item in registry["projects"] if item["project_id"] == PROJECT_ID)
bind(entry)
dump(registry_path, registry)

project_path = ROOT / PROJECT_REL / "00_PROJECT.json"
project = load(project_path)
project["fanqie_account"] = ACCOUNT
project["expected_author_name"] = AUTHOR
project["fanqie_book_id"] = BOOK_ID
project["publication_identity_binding_status"] = "PASS"
project["publication_identity_binding_ref"] = RECEIPT_REL
project["cover_policy"] = "REUSE_EXISTING_USER_CONFIRMED"
project["cover_change_required"] = False
project["platform_synopsis_status"] = "LEGACY_HIGH_RISK_COPY_PRESENT_REPLACEMENT_REQUIRED"
project["upload_status"] = UPLOAD_STATUS
project["publication_upload_status"] = UPLOAD_STATUS
project["next_action"] = NEXT_ACTION
dump(project_path, project)

profile_path = ROOT / PROJECT_REL / "工程元数据/PUBLICATION_PROFILE.json"
profile = load(profile_path)
profile["fanqie_account"] = ACCOUNT
profile["fanqie_book_id"] = BOOK_ID
profile["author"] = AUTHOR
profile["expected_author_name"] = AUTHOR
profile["status"] = "IDENTITY_BOUND_COVER_CONFIRMED_PLATFORM_SYNOPSIS_REPLACEMENT_REQUIRED"
profile["publication_identity_binding_status"] = "PASS"
profile["publication_identity_binding_ref"] = RECEIPT_REL
profile["cover_policy"] = "REUSE_EXISTING_USER_CONFIRMED"
profile["cover_change_required"] = False
profile["cover_evidence"] = {
    "source": "USER_SUPPLIED_FANQIE_BACKEND_SCREENSHOT",
    "screenshot_sha256": "6960c4adce2eb8e9cf75dca857842c8bc5049ddfe9a3259bdb0f403e17e91f46",
    "user_decision": "CONTINUE_USING_EXISTING_COVER"
}
profile["platform_metadata_snapshot_ref"] = SNAPSHOT_REL
profile["platform_synopsis_status"] = "LEGACY_HIGH_RISK_COPY_PRESENT_REPLACEMENT_REQUIRED"
profile["platform_synopsis_replacement_ref"] = f"{PROJECT_REL}/发布资料/SYNOPSIS.md"
profile["upload_allowed"] = False
profile["upload_status"] = UPLOAD_STATUS
profile["publication_upload_status"] = UPLOAD_STATUS
profile["next_action"] = NEXT_ACTION
profile["updated_at"] = "2026-07-15"
dump(profile_path, profile)

snapshot = {
    "schema_version": "1.0",
    "snapshot_id": "NIGHT_REGISTRAR_PLATFORM_PUBLICATION_METADATA_20260715",
    "project_id": PROJECT_ID,
    "source": "USER_SUPPLIED_FANQIE_BACKEND_SCREENSHOT_AND_EXPLICIT_CONFIRMATION",
    "screenshot_sha256": "6960c4adce2eb8e9cf75dca857842c8bc5049ddfe9a3259bdb0f403e17e91f46",
    "book_title": TITLE,
    "fanqie_book_id": BOOK_ID,
    "fanqie_account": ACCOUNT,
    "author": AUTHOR,
    "target_reader": "女频",
    "tags": ["现言脑洞", "悬疑", "幻想言情", "女强", "腹黑", "相互救赎", "1v1"],
    "protagonists": ["林照夜", "祁妄"],
    "contest": "盛夏寻真｜悬疑征文",
    "platform_contract_status_snapshot": "未签约",
    "platform_update_status_snapshot": "连载中",
    "platform_safety_status_snapshot": "正常",
    "platform_created_at_snapshot": "2026-07-10 23:57",
    "cover_present": True,
    "cover_reuse_user_confirmed": True,
    "platform_synopsis_assessment": {
        "status": "REPLACEMENT_REQUIRED",
        "risk": "HIGH",
        "reason": "CURRENT_PLATFORM_SYNOPSIS_STILL_PROMISES_NONHUMAN_IDENTITY_PROCESSING_GUARANTEE_COHABITATION_AND_CITY_PERMISSION_SERVICE;THIS_CONFLICTS_WITH_THE_SOURCE_SAFE_REWRITE_AND_REACTIVATES_REGISTERED_COLLISION_ANCHORS",
        "replacement_source": f"{PROJECT_REL}/发布资料/SYNOPSIS.md"
    },
    "result": "PASS_IDENTITY_AND_COVER;BLOCK_PLATFORM_SYNOPSIS",
    "created_at": "2026-07-15"
}
dump(ROOT / SNAPSHOT_REL, snapshot)

receipt = {
    "schema_version": "1.0",
    "checkpoint_id": "NIGHT_REGISTRAR_FANQIE_PUBLICATION_BINDING_20260715",
    "project_id": PROJECT_ID,
    "title": TITLE,
    "fanqie_book_id": BOOK_ID,
    "fanqie_account": ACCOUNT,
    "author": AUTHOR,
    "identity_binding": "PASS",
    "existing_cover_reuse": "USER_CONFIRMED",
    "platform_metadata_snapshot_ref": SNAPSHOT_REL,
    "platform_synopsis": "REPLACEMENT_REQUIRED_HIGH_RISK_LEGACY_COPY",
    "publication_profile_status": "BOUND_WITH_PLATFORM_SYNOPSIS_BLOCKER",
    "remaining_publication_blockers": [
        "REPLACE_PLATFORM_SYNOPSIS_WITH_SOURCE_SAFE_AUDITED_SYNOPSIS",
        "FORMAL_PROMOTION_CH001_CH048",
        "HOLISTIC_READY",
        "SERVER_EXACT_BLOB_REVALIDATION"
    ],
    "publication_upload_status": UPLOAD_STATUS,
    "result": "PASS_WITH_NEXT_GATE",
    "created_at": "2026-07-15"
}
dump(ROOT / RECEIPT_REL, receipt)

router_path = ROOT / PROJECT_REL / "00_作品总控.md"
router = router_path.read_text(encoding="utf-8")
marker = "## 番茄后台身份绑定（2026-07-15）"
section = f'''\n\n{marker}\n\n- 番茄作品ID：`{BOOK_ID}`\n- 账号：`{ACCOUNT}`\n- 作者：{AUTHOR}\n- 现有封面：用户确认继续使用。\n- 后台当前简介：仍为旧版高风险设定，必须替换为 `发布资料/SYNOPSIS.md` 的来源安全简介。\n- 当前上传状态：`{UPLOAD_STATUS}`\n- 回执：`{RECEIPT_REL}`\n'''
if marker not in router:
    router += section
router = router.replace("fanqie_book_id：null", f"fanqie_book_id：{BOOK_ID}")
router = router.replace("publication_profile_ref：MISSING", "publication_profile_ref：工程元数据/PUBLICATION_PROFILE.json")
router_path.write_text(router, encoding="utf-8")

for rel in [
    ".github/workflows/tmp-bind-night-fanqie-publication.yml",
    "scripts/tmp_bind_night_fanqie_publication.py",
    "workflow/TRIGGER_NIGHT_FANQIE_PUBLICATION_BINDING_20260715.json",
]:
    p = ROOT / rel
    if p.exists():
        p.unlink()
