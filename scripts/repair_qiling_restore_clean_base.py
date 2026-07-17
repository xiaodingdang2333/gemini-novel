from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

TITLE = "七零听声鉴宝：她靠收破烂掀翻全厂"
BASE = "8238982c35ee6b6dc540a89e530f87dfad9b4c75"
ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels" / TITLE
BODY = PROJECT / "正文"
META = PROJECT / "工程元数据"
AUDITS = PROJECT / "audits"


def git_show(path: str) -> str:
    return subprocess.check_output(["git", "show", f"{BASE}:{path}"], text=True)


def cjk_count(text: str) -> int:
    return len(re.findall(r"[\u3400-\u9fff]", "\n".join(text.splitlines()[1:])))


def blob_sha(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


# List the whole tree with quotePath disabled so Chinese paths stay literal.
all_paths = subprocess.check_output(
    ["git", "-c", "core.quotepath=false", "ls-tree", "-r", "--name-only", BASE],
    text=True,
).splitlines()
body_prefix = f"novels/{TITLE}/正文/"
source_tree_paths = [p for p in all_paths if p.startswith(body_prefix) and p.endswith(".md")]

# Restore the coherent source-isolated rewrite before template padding was applied.
restored = []
for n in range(1, 43):
    prefix = f"{body_prefix}第{n:03d}章_"
    source_paths = [p for p in source_tree_paths if p.startswith(prefix)]
    if len(source_paths) != 1:
        raise SystemExit(f"chapter {n}: expected one source path, got {source_paths}")
    source_path = source_paths[0]
    text = git_show(source_path).replace("苏怀章", "苏敬川")
    title = re.sub(r"^#\s*第\s*0*\d+\s*章\s*", "", text.splitlines()[0]).strip()
    target = BODY / f"CH{n:03d}_{title}.md"
    for stale in BODY.glob(f"CH{n:03d}_*.md"):
        if stale != target:
            stale.unlink()
    target.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
    data = target.read_bytes()
    restored.append({
        "chapter": n,
        "path": target.relative_to(ROOT).as_posix(),
        "cjk_char_count": cjk_count(text),
        "blob_sha": blob_sha(data),
        "needs_original_expansion": cjk_count(text) < 2000,
    })

# Invalidate all prior READY/upload claims until original prose repair and full revalidation finish.
registry_path = META / "QUALITY_GATE_REGISTRY.json"
registry = json.loads(registry_path.read_text(encoding="utf-8"))
registry.update({
    "formal_until": 0,
    "status": "BLOCKED_QILING_CH001_CH042_TEMPLATE_POLLUTION_REPAIR",
    "formal_blob_set_id": None,
    "gates": {
        "source_contamination": "PENDING_REPAIR_REVALIDATION",
        "creative_craft": "FAIL_TEMPLATE_POLLUTION_CONFIRMED",
        "chapter_strong_qa": "FAIL_TEMPLATE_POLLUTION_CONFIRMED",
        "p0_numeric_manifest": "PENDING_ORIGINAL_EXPANSION",
        "local_window_audit": "PENDING_REPAIR_REVALIDATION",
        "holistic_ready": "REVOKED",
        "server_revalidation": "REVOKED",
        "draft_upload_authorization": "REVOKED",
    },
    "binding_rule": "PRIOR_RECEIPTS_INVALIDATED_BY_TEMPLATE_POLLUTION_REPAIR",
})
registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

project_path = PROJECT / "00_PROJECT.json"
project = json.loads(project_path.read_text(encoding="utf-8"))
project.update({
    "status": "CH001_CH042_CLEAN_BASE_RESTORED_ORIGINAL_EXPANSION_REQUIRED",
    "canonical_formal_until": 0,
    "formal_until": 0,
    "publication_upload_status": "BLOCKED_TEMPLATE_POLLUTION_REPAIR",
    "next_action": "ORIGINAL_SCENE_EXPANSION_FOR_UNDERLENGTH_CHAPTERS_THEN_FULL_REVALIDATION",
    "formal_quality_state": "NOT_READY",
    "holistic_ready_status": "REVOKED",
    "server_revalidation_status": "REVOKED",
    "upload_authorization_status": "REVOKED",
})
project_path.write_text(json.dumps(project, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

report = {
    "schema_version": "1.0",
    "repair_id": "QILING_RESTORE_CLEAN_BASE_BEFORE_TEMPLATE_PADDING_20260717",
    "project_id": "qiling-audio-appraisal-001",
    "source_commit": BASE,
    "chapter_count": 42,
    "restored": restored,
    "underlength_chapters": [x["chapter"] for x in restored if x["needs_original_expansion"]],
    "result": "CLEAN_BASE_RESTORED_UPLOAD_AUTHORIZATION_REVOKED",
}
(AUDITS / "TEMPLATE_POLLUTION_CLEAN_BASE_RESTORE_CH001_CH042_20260717.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps({"restored": 42, "underlength": report["underlength_chapters"]}, ensure_ascii=False))
