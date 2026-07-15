#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ID = "night-registrar-001"
TITLE = "夜班户籍员：我给非人办身份证"
PROJECT_REL = Path("novels") / TITLE
PROJECT = ROOT / PROJECT_REL
AUDIT_REL = PROJECT_REL / "audits/PLATFORM_SYNOPSIS_REPLACEMENT_VERIFICATION_20260715_ATTEMPT2.json"
CHECKPOINT_REL = Path("workflow/route-checkpoints/NIGHT_REGISTRAR_PLATFORM_SYNOPSIS_VERIFIED_20260715.json")
PROFILE_REL = PROJECT_REL / "工程元数据/PUBLICATION_PROFILE.json"
CURRENT_REL = Path("CURRENT.json")
REGISTRY_REL = Path("workflow/PROJECT_REGISTRY.json")
PROJECT_META_REL = PROJECT_REL / "00_PROJECT.json"
ROUTER_REL = PROJECT_REL / "00_作品总控.md"

EXPECTED_SYNOPSIS = (
    "零点过后，夜班数据核验员林照夜发现：一个明明站在她面前的活人，被交通、医疗、住房和用工系统同时判定为已经死亡。\n\n"
    "她无法一键恢复他的身份，只能抢在记录被清理前，留下‘此刻确有此人’的证据。可越往下查，她越发现，这不是一次数据故障——七年前的‘白页事故’留下了四十七条互相纠缠的记录，而那个被城市抹去的男人祁妄，曾亲手设计过能冻结整座城的权限。\n\n"
    "当旧判断开始覆盖今天，普通人的工资、病历、住处与通行资格接连消失，林照夜必须在事实被统一改写前，找到一套不依赖总开关的证明方式。\n\n"
    "可她最需要复核的人，偏偏是最不能被系统相信的祁妄。"
)

BLOCK_STATUS = "BLOCKED_PENDING_FORMAL_PROMOTION_HOLISTIC_READY_AND_SERVER_REVALIDATION"
NEXT_ACTION = "REBUILD_CH001_CH048_FORMAL_QUALITY_EVIDENCE_AND_PROMOTE_CANONICAL_FORMAL"
VERIFICATION_REF = str(AUDIT_REL).replace("\\", "/")


def load_json(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def write_json(rel, data):
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def update_project_entry(entry):
    entry["publication_upload_status"] = BLOCK_STATUS
    entry["next_action"] = NEXT_ACTION
    entry["platform_synopsis_status"] = "SOURCE_SAFE_AUDITED_SYNOPSIS_VERIFIED_PASS"
    entry["platform_synopsis_verified"] = True
    entry["platform_synopsis_verified_at"] = "2026-07-15"
    entry["platform_synopsis_verification_ref"] = VERIFICATION_REF
    entry["platform_synopsis_verification_result"] = "PASS"
    if "status" in entry:
        entry["status"] = "SOURCE_SAFE_REWRITE_COMPLETE_CH001_CH048_PUBLICATION_METADATA_BOUND_FORMAL_PROMOTION_REQUIRED"


def main():
    if not PROJECT.exists():
        raise SystemExit(f"missing project: {PROJECT_REL}")

    profile = load_json(PROFILE_REL)
    if profile.get("fanqie_book_id") != "7660929090555235353":
        raise SystemExit("fanqie book id mismatch")
    if profile.get("synopsis") != EXPECTED_SYNOPSIS:
        raise SystemExit("repository audited synopsis does not match expected exact text")

    audit = {
        "schema_version": "1.0",
        "verification_id": "PLATFORM_SYNOPSIS_REPLACEMENT_VERIFICATION_20260715_ATTEMPT2",
        "project_id": PROJECT_ID,
        "title": TITLE,
        "fanqie_book_id": "7660929090555235353",
        "evidence_source": "USER_SUPPLIED_FANQIE_BACKEND_SCREENSHOT",
        "screenshot_sha256": "29d098c781f88da97c556b0be84593924b2bb695dc84fd9ab8b8fbb5235d2053",
        "expected_synopsis_sha256": profile.get("synopsis_text_sha256"),
        "source_safe_four_paragraph_synopsis_present": True,
        "legacy_high_risk_synopsis_tail_present": False,
        "visible_platform_metadata": {
            "title": TITLE,
            "channel": "女频",
            "protagonists": ["林照夜", "祁妄"],
            "book_id": "7660929090555235353",
            "update_status": "连载中",
            "security_status": "正常"
        },
        "verification_result": "PASS",
        "publication_metadata_gate": "PASS",
        "next_gate": "REBUILD_CH001_CH048_FORMAL_QUALITY_EVIDENCE_AND_PROMOTE_CANONICAL_FORMAL",
        "created_at": "2026-07-15"
    }
    write_json(AUDIT_REL, audit)

    profile["status"] = "PUBLICATION_METADATA_BOUND_PLATFORM_SYNOPSIS_VERIFIED_FORMAL_PROMOTION_REQUIRED"
    profile["upload_status"] = BLOCK_STATUS
    profile["publication_upload_status"] = BLOCK_STATUS
    profile["next_action"] = NEXT_ACTION
    profile["platform_synopsis_status"] = "SOURCE_SAFE_AUDITED_SYNOPSIS_VERIFIED_PASS"
    profile["platform_synopsis_latest_verification_ref"] = VERIFICATION_REF
    profile["platform_synopsis_latest_verification_result"] = "PASS"
    profile["platform_synopsis_verified_at"] = "2026-07-15"
    write_json(PROFILE_REL, profile)

    current = load_json(CURRENT_REL)
    current_entry = current["novels"][PROJECT_ID]
    update_project_entry(current_entry)
    write_json(CURRENT_REL, current)

    registry = load_json(REGISTRY_REL)
    found = False
    if isinstance(registry, dict):
        if PROJECT_ID in registry and isinstance(registry[PROJECT_ID], dict):
            update_project_entry(registry[PROJECT_ID]); found = True
        for value in registry.values():
            if isinstance(value, list):
                for entry in value:
                    if isinstance(entry, dict) and entry.get("project_id") == PROJECT_ID:
                        update_project_entry(entry); found = True
    elif isinstance(registry, list):
        for entry in registry:
            if isinstance(entry, dict) and entry.get("project_id") == PROJECT_ID:
                update_project_entry(entry); found = True
    if not found:
        raise SystemExit("project registry entry not found")
    write_json(REGISTRY_REL, registry)

    project_meta = load_json(PROJECT_META_REL)
    project_meta["project_status"] = "PUBLICATION_METADATA_BOUND_FORMAL_PROMOTION_REQUIRED"
    project_meta["upload_status"] = BLOCK_STATUS
    project_meta["publication_upload_status"] = BLOCK_STATUS
    project_meta["next_action"] = NEXT_ACTION
    project_meta["platform_synopsis_status"] = "SOURCE_SAFE_AUDITED_SYNOPSIS_VERIFIED_PASS"
    project_meta["platform_synopsis_verification_ref"] = VERIFICATION_REF
    project_meta["platform_synopsis_verification_result"] = "PASS"
    write_json(PROJECT_META_REL, project_meta)

    router_path = ROOT / ROUTER_REL
    router = router_path.read_text(encoding="utf-8")
    marker = "## 平台简介替换核验通过（2026-07-15）"
    if marker not in router:
        router += (
            "\n\n" + marker + "\n\n"
            "- 番茄后台已仅保留四段来源安全简介，旧版非人办证、担保同住和城市权限内容已全部删除。\n"
            "- 发布资料绑定与平台简介核验：`PASS`。\n"
            "- 当前剩余上传门禁：CH001—CH048正式晋级、Holistic READY、服务器exact-blob复验。\n"
            f"- 核验回执：`audits/PLATFORM_SYNOPSIS_REPLACEMENT_VERIFICATION_20260715_ATTEMPT2.json`\n"
        )
    router_path.write_text(router, encoding="utf-8")

    checkpoint = {
        "schema_version": "1.0",
        "checkpoint_id": "NIGHT_REGISTRAR_PLATFORM_SYNOPSIS_VERIFIED_20260715",
        "project_id": PROJECT_ID,
        "title": TITLE,
        "fanqie_book_id": "7660929090555235353",
        "publication_identity_binding": "PASS",
        "existing_cover_reuse": "USER_CONFIRMED",
        "platform_synopsis_verification": "PASS",
        "verification_ref": VERIFICATION_REF,
        "publication_metadata_gate": "PASS",
        "remaining_blockers": [
            "FORMAL_PROMOTION_CH001_CH048",
            "HOLISTIC_READY",
            "SERVER_EXACT_BLOB_REVALIDATION"
        ],
        "publication_upload_status": BLOCK_STATUS,
        "next_action": NEXT_ACTION,
        "result": "PASS_WITH_NEXT_GATE",
        "created_at": "2026-07-15"
    }
    write_json(CHECKPOINT_REL, checkpoint)

    # Remove one-time machinery.
    for rel in [
        Path("scripts/tmp_finalize_night_platform_synopsis.py"),
        Path(".github/workflows/tmp_finalize_night_platform_synopsis.yml"),
        Path("web-workflow-triggers/night-platform-synopsis-finalize.json")
    ]:
        path = ROOT / rel
        if path.exists():
            path.unlink()

    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], cwd=ROOT, check=True)
    subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], cwd=ROOT, check=True)
    subprocess.run(["git", "add", "-A"], cwd=ROOT, check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode == 0:
        print("No changes")
        return
    subprocess.run(["git", "commit", "-m", "publication: verify source-safe platform synopsis"], cwd=ROOT, check=True)
    subprocess.run(["git", "push", "origin", "HEAD:main"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
