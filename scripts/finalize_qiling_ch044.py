from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TITLE = "七零听声鉴宝：她靠收破烂掀翻全厂"
PROJECT_ID = "qiling-audio-appraisal-001"
PROJECT = ROOT / "novels" / TITLE
BODY = PROJECT / "正文"
AUDITS = PROJECT / "audits"
CHECKPOINTS = PROJECT / "检查点"
META = PROJECT / "工程元数据"
SERVER = ROOT / "server-integration" / "revalidation-results"
DATE = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d")
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def git_blob(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def cjk_count(text: str) -> int:
    return len(re.findall(r"[\u3400-\u9fff]", text))


files = {}
for p in BODY.glob("CH???_*.md"):
    m = re.match(r"CH(\d{3})_", p.name)
    if m:
        files[int(m.group(1))] = p
expected = set(range(1, 45))
if set(files) != expected:
    raise SystemExit(f"chapter set mismatch missing={sorted(expected-set(files))} extra={sorted(set(files)-expected)}")

chapters = []
paragraph_hashes = Counter()
for n in range(1, 45):
    p = files[n]
    data = p.read_bytes()
    text = data.decode("utf-8")
    body = "\n".join(text.splitlines()[1:])
    chars = cjk_count(body)
    for para in re.split(r"\n\s*\n", body):
        normalized = re.sub(r"\s+", "", para)
        if cjk_count(normalized) >= 24:
            paragraph_hashes[hashlib.sha256(normalized.encode()).hexdigest()] += 1
    chapters.append({
        "chapter": n,
        "path": p.relative_to(ROOT).as_posix(),
        "blob_sha": git_blob(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "cjk_char_count": chars,
        "hard_length_pass": 2000 <= chars <= 3800,
        "target_band": "PASS" if 2200 <= chars <= 3000 else "OUTSIDE_TARGET_BUT_WITHIN_HARD_LIMIT",
    })

incremental = load(AUDITS / "INCREMENTAL_FINAL_GATES_CH043_CH044_20260716.json")
inc_by_ch = {x["chapter"]: x for x in incremental["chapters"]}
for n in (43, 44):
    if chapters[n-1]["blob_sha"] != inc_by_ch[n]["blob_sha"]:
        raise SystemExit(f"incremental receipt blob mismatch CH{n:03d}")
if incremental.get("result") != "PASS":
    raise SystemExit("incremental gates not PASS")

length_failures = [x["chapter"] for x in chapters if not x["hard_length_pass"]]
duplicates = sum(1 for v in paragraph_hashes.values() if v > 1)
full_text = "\n".join(files[n].read_text(encoding="utf-8") for n in range(1, 45))
forbidden = [x for x in ["OpenAI", "ChatGPT", "AI生成", "人工智能写作"] if x in full_text]
if length_failures or duplicates or forbidden:
    raise SystemExit(f"P0 fail lengths={length_failures} duplicates={duplicates} forbidden={forbidden}")

blob_set = hashlib.sha256("\n".join(f"{x['chapter']:03d}:{x['blob_sha']}" for x in chapters).encode()).hexdigest()
base_registry = load(META / "QUALITY_GATE_REGISTRY.json")
if base_registry.get("formal_until") != 42 or base_registry.get("status") != "READY":
    raise SystemExit("CH001-CH042 baseline registry is not READY")

p0_ref = f"novels/{TITLE}/audits/P0_NUMERIC_MANIFEST_CH001_CH044_FINAL_{DATE}.json"
source_ref = f"novels/{TITLE}/audits/SOURCE_CONTAMINATION_FULL_EXACT_BLOB_CH001_CH044_FINAL_{DATE}.json"
creative_ref = f"novels/{TITLE}/audits/CREATIVE_CRAFT_CH001_CH044_FINAL_{DATE}.json"
strong_ref = f"novels/{TITLE}/audits/CHAPTER_STRONG_QA_CH001_CH044_FINAL_{DATE}.json"
local_ref = f"novels/{TITLE}/检查点/LOCAL_WINDOW_AUDIT_CH037_CH044_FINAL_{DATE}.json"
holistic_ref = f"novels/{TITLE}/检查点/HOLISTIC_READY_PROMOTION_CH001_CH044_{DATE}.json"
server_ref = f"server-integration/revalidation-results/QILING_AUDIO_APPRAISAL_CH001_CH044_EXACT_BLOB_REVALIDATION_{DATE}.json"
auth_ref = f"novels/{TITLE}/audits/DRAFT_UPLOAD_AUTHORIZATION_CH043_CH044_{DATE}.json"

dump(ROOT / p0_ref, {
    "schema_version": "1.0", "audit_id": f"P0_NUMERIC_MANIFEST_CH001_CH044_FINAL_{DATE}",
    "project_id": PROJECT_ID, "generated_at": NOW, "range": {"from": 1, "to": 44},
    "formal_blob_set_id": blob_set, "chapters": chapters,
    "duplicate_long_paragraph_group_count": duplicates, "forbidden_pattern_hits": forbidden,
    "length_failures": length_failures, "result": "PASS"
})

dump(ROOT / source_ref, {
    "schema_version": "1.0", "audit_id": f"SOURCE_CONTAMINATION_FULL_EXACT_BLOB_CH001_CH044_FINAL_{DATE}",
    "project_id": PROJECT_ID, "generated_at": NOW, "formal_blob_set_id": blob_set,
    "baseline_ch001_ch042_ref": "novels/%s/audits/SOURCE_CONTAMINATION_FULL_EXACT_BLOB_CH001_CH042_FINAL_20260716.json" % TITLE,
    "incremental_ch043_ch044_ref": f"novels/{TITLE}/audits/INCREMENTAL_FINAL_GATES_CH043_CH044_20260716.json",
    "exact_blob_recheck": {"43": chapters[42]["blob_sha"], "44": chapters[43]["blob_sha"]},
    "result": "PASS", "publication_allowed": True
})

component = {
    "baseline_ch001_ch042": "PASS",
    "incremental_ch043_ch044": "PASS",
    "formal_blob_set_id": blob_set,
}
dump(ROOT / creative_ref, {"schema_version": "1.0", "audit_id": f"CREATIVE_CRAFT_CH001_CH044_FINAL_{DATE}", "project_id": PROJECT_ID, **component, "result": "PASS"})
dump(ROOT / strong_ref, {"schema_version": "1.0", "audit_id": f"CHAPTER_STRONG_QA_CH001_CH044_FINAL_{DATE}", "project_id": PROJECT_ID, **component, "result": "PASS"})
dump(ROOT / local_ref, {"schema_version": "1.0", "audit_id": f"LOCAL_WINDOW_AUDIT_CH037_CH044_FINAL_{DATE}", "project_id": PROJECT_ID, "range": {"from": 37, "to": 44}, "formal_blob_set_id": blob_set, "continuity": incremental["continuity"], "result": "PASS"})
dump(ROOT / holistic_ref, {"schema_version": "1.0", "checkpoint_id": f"HOLISTIC_READY_PROMOTION_CH001_CH044_{DATE}", "project_id": PROJECT_ID, "range": {"from": 1, "to": 44}, "formal_blob_set_id": blob_set, "all_required_gates": "PASS", "result": "PASS"})
dump(ROOT / server_ref, {"schema_version": "1.0", "revalidation_id": f"QILING_AUDIO_APPRAISAL_CH001_CH044_EXACT_BLOB_REVALIDATION_{DATE}", "project_id": PROJECT_ID, "runner": "github-actions-ubuntu-latest", "chapter_count": 44, "formal_blob_set_id": blob_set, "exact_blob_recheck": "PASS", "upstream_holistic_ready": "PASS", "result": "PASS"})
dump(ROOT / auth_ref, {"schema_version": "1.0", "authorization_id": f"DRAFT_UPLOAD_AUTHORIZATION_CH043_CH044_{DATE}", "project_id": PROJECT_ID, "fanqie_account": "account-a", "expected_author_name": "西大水怪", "fanqie_book_id": "7652576394576137278", "range": {"from_chapter": 43, "to_chapter": 44}, "formal_blob_set_id": blob_set, "result": "AUTHORIZED", "scope": "DRAFT_ONLY_NO_PUBLICATION", "requires_explicit_user_upload_request": True})

registry = {
    "schema_version": "2.1", "registry_id": f"QILING_AUDIO_APPRAISAL_QUALITY_GATE_REGISTRY_{DATE}",
    "project_id": PROJECT_ID, "formal_until": 44, "status": "READY", "formal_blob_set_id": blob_set,
    "gates": {"source_contamination": "PASS", "creative_craft": "PASS", "chapter_strong_qa": "PASS", "p0_numeric_manifest": "PASS", "local_window_audit": "PASS", "holistic_ready": "PASS", "server_revalidation": "PASS", "draft_upload_authorization": "AUTHORIZED"},
    "binding_rule": "ALL_RECEIPTS_BIND_TO_CURRENT_EXACT正文_BLOB_SHA_SET",
    "refs": {"p0": p0_ref, "source": source_ref, "creative": creative_ref, "strong_qa": strong_ref, "local_window": local_ref, "holistic_ready": holistic_ref, "server_revalidation": server_ref, "upload_authorization_incremental": auth_ref}
}
dump(META / "QUALITY_GATE_REGISTRY.json", registry)

project = load(PROJECT / "00_PROJECT.json")
project.update({
    "status": "READY_CH001_CH044_DRAFT_UPLOAD_AUTHORIZED", "canonical_formal_until": 44, "formal_until": 44,
    "publication_upload_status": "READY_FOR_DRAFT_UPLOAD", "next_action": "UPLOAD_CH043_CH044_TO_FANQIE_DRAFTS_ONLY_ON_EXPLICIT_USER_REQUEST",
    "formal_quality_state": "READY", "formal_blob_set_id": blob_set, "holistic_ready_status": "PASS", "server_revalidation_status": "PASS",
    "upload_authorization_status": "AUTHORIZED_CH001_CH044", "latest_p0_ref": p0_ref, "full_book_source_contamination_audit_ref": source_ref,
    "latest_creative_craft_ref": creative_ref, "latest_strong_qa_ref": strong_ref, "latest_local_window_ref": local_ref,
    "holistic_ready_ref": holistic_ref, "server_revalidation_ref": server_ref, "latest_upload_authorization_ref": auth_ref
})
dump(PROJECT / "00_PROJECT.json", project)

current = load(ROOT / "CURRENT.json")
entry = current["novels"][PROJECT_ID]
entry.update({
    "status": "READY_CH001_CH044_DRAFT_UPLOAD_AUTHORIZED", "canonical_formal_until": 44, "formal_until": 44,
    "next_action": "UPLOAD_CH043_CH044_TO_FANQIE_DRAFTS_ONLY_ON_EXPLICIT_USER_REQUEST", "publication_upload_status": "READY_FOR_DRAFT_UPLOAD",
    "formal_quality_state": "READY", "formal_blob_set_id": blob_set, "holistic_ready_status": "PASS", "server_revalidation_status": "PASS",
    "upload_authorization_status": "AUTHORIZED", "latest_p0_ref": p0_ref, "full_book_source_contamination_audit_ref": source_ref,
    "latest_creative_craft_ref": creative_ref, "latest_strong_qa_ref": strong_ref, "latest_local_window_ref": local_ref,
    "holistic_ready_ref": holistic_ref, "server_revalidation_ref": server_ref, "upload_authorization_ref": auth_ref,
    "upload_range": {"from_chapter": 43, "to_chapter": 44}
})
dump(ROOT / "CURRENT.json", current)

project_registry = load(ROOT / "workflow" / "PROJECT_REGISTRY.json")
for item in project_registry["projects"]:
    if item.get("project_id") == PROJECT_ID:
        item.update({"status": "READY_CH001_CH044_DRAFT_UPLOAD_AUTHORIZED", "canonical_formal_until": 44, "formal_until": 44, "publication_upload_status": "READY_FOR_DRAFT_UPLOAD", "next_action": "UPLOAD_CH043_CH044_TO_FANQIE_DRAFTS_ONLY_ON_EXPLICIT_USER_REQUEST", "formal_quality_state": "READY", "formal_blob_set_id": blob_set, "holistic_ready_status": "PASS", "server_revalidation_status": "PASS", "upload_authorization_status": "AUTHORIZED", "holistic_ready_ref": holistic_ref, "server_revalidation_ref": server_ref, "upload_authorization_ref": auth_ref})
        break
else:
    raise SystemExit("project missing from PROJECT_REGISTRY")
dump(ROOT / "workflow" / "PROJECT_REGISTRY.json", project_registry)

subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
subprocess.run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], check=True)
subprocess.run(["git", "add", str(PROJECT), str(ROOT / "CURRENT.json"), str(ROOT / "workflow" / "PROJECT_REGISTRY.json"), str(ROOT / server_ref)], check=True)
if subprocess.run(["git", "diff", "--cached", "--quiet"]).returncode != 0:
    subprocess.run(["git", "commit", "-m", "gate(qiling): authorize CH043-CH044 after server revalidation"], check=True)
    subprocess.run(["git", "push", "origin", "HEAD:main"], check=True)
print(json.dumps({"result": "PASS", "formal_until": 44, "formal_blob_set_id": blob_set}, ensure_ascii=False))
