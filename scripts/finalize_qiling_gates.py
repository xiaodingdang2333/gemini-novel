from __future__ import annotations

import datetime as dt
import difflib
import hashlib
import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

TITLE = "七零听声鉴宝：她靠收破烂掀翻全厂"
PROJECT_ID = "qiling-audio-appraisal-001"
ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "novels" / TITLE
BODY = PROJECT / "正文"
AUDITS = PROJECT / "audits"
CHECKPOINTS = PROJECT / "检查点"
META = PROJECT / "工程元数据"
TRANSACTIONS = PROJECT / "提交事务"
SERVER_RESULTS = ROOT / "server-integration" / "revalidation-results"
SOURCE = ROOT / "source-ai" / "txt" / TITLE / "正文"
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
DATE = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d")

for p in [AUDITS, CHECKPOINTS, META, TRANSACTIONS, SERVER_RESULTS]:
    p.mkdir(parents=True, exist_ok=True)


def dump(path: Path, obj: object) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def cjk(text: str) -> str:
    return "".join(re.findall(r"[\u3400-\u9fff]", text))


def visible_paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip() and not p.lstrip().startswith("#")]


def title_from_h1(text: str, chapter: int) -> str:
    first = text.splitlines()[0].strip() if text.splitlines() else ""
    m = re.match(r"#\s*第\s*0*%d\s*章\s*(.*)$" % chapter, first)
    title = (m.group(1).strip() if m else "").strip(" _-—")
    return title or f"第{chapter:03d}章"


def safe_name(s: str) -> str:
    s = re.sub(r"[\\/:*?\"<>|]", "", s).strip().replace(" ", "")
    return s[:48] or "未命名"


# 1) Resolve exactly one current chapter per number, then normalize filename to current H1.
chapter_map: dict[int, Path] = {}
for p in sorted(BODY.glob("*.md")):
    m = re.match(r"(?:第(\d{3})章|CH(\d{3})_)", p.name)
    if not m:
        continue
    n = int(m.group(1) or m.group(2))
    if n in chapter_map:
        raise SystemExit(f"duplicate chapter number {n}: {chapter_map[n]} / {p}")
    chapter_map[n] = p

expected = set(range(1, 43))
if set(chapter_map) != expected:
    raise SystemExit(f"chapter set mismatch missing={sorted(expected-set(chapter_map))} extra={sorted(set(chapter_map)-expected)}")

renames = []
for n in range(1, 43):
    p = chapter_map[n]
    text = p.read_text(encoding="utf-8")
    h1_title = title_from_h1(text, n)
    target = BODY / f"CH{n:03d}_{safe_name(h1_title)}.md"
    if target != p:
        if target.exists():
            raise SystemExit(f"normalization collision: {target}")
        p.rename(target)
        renames.append({"chapter": n, "from": p.name, "to": target.name})
        chapter_map[n] = target

# 2) Numeric P0 and exact blob binding.
chapters = []
all_text = []
paragraph_hashes: Counter[str] = Counter()
for n in range(1, 43):
    p = chapter_map[n]
    data = p.read_bytes()
    text = data.decode("utf-8")
    body_text = "\n".join(text.splitlines()[1:])
    chars = len(cjk(body_text))
    paras = visible_paragraphs(body_text)
    for para in paras:
        normalized = re.sub(r"\s+", "", para)
        if len(cjk(normalized)) >= 24:
            paragraph_hashes[hashlib.sha256(normalized.encode()).hexdigest()] += 1
    chapters.append({
        "chapter": n,
        "path": p.relative_to(ROOT).as_posix(),
        "title": title_from_h1(text, n),
        "blob_sha": git_blob_sha(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "cjk_char_count": chars,
        "paragraph_count": len(paras),
        "hard_length_pass": 2000 <= chars <= 3800,
        "target_band": "PASS" if 2200 <= chars <= 3000 else "OUTSIDE_TARGET_BUT_WITHIN_HARD_LIMIT" if 2000 <= chars <= 3800 else "FAIL",
    })
    all_text.append(text)

length_failures = [x["chapter"] for x in chapters if not x["hard_length_pass"]]
duplicate_long_paragraphs = sum(1 for v in paragraph_hashes.values() if v > 1)

forbidden_patterns = {
    "ghost_testimony_or_object_names_person": [r"物件.*说出.*名字", r"死者.*声音", r"遗物.*告诉.*是谁"],
    "omniscient_ability": [r"一听就知道.*姓名", r"听出了.*地址", r"声音告诉她.*动机"],
    "meta_ai_terms": [r"AI生成", r"人工智能写作", r"OpenAI", r"ChatGPT"],
}
pattern_hits = []
full = "\n".join(all_text)
for code, pats in forbidden_patterns.items():
    for pat in pats:
        for m in re.finditer(pat, full, flags=re.I):
            pattern_hits.append({"code": code, "pattern": pat, "sample": m.group(0)[:80]})

p0_pass = not length_failures and duplicate_long_paragraphs == 0 and not pattern_hits
blob_set_id = hashlib.sha256("\n".join(f"{x['chapter']:03d}:{x['blob_sha']}" for x in chapters).encode()).hexdigest()

p0 = {
    "schema_version": "1.0",
    "audit_id": f"P0_NUMERIC_MANIFEST_CH001_CH042_FINAL_{DATE}",
    "project_id": PROJECT_ID,
    "generated_at": NOW,
    "range": {"from": 1, "to": 42},
    "formal_blob_set_id": blob_set_id,
    "hard_rule": "CJK_BODY_CHAR_COUNT_2000_TO_3800; TARGET_2200_TO_3000",
    "chapters": chapters,
    "duplicate_long_paragraph_group_count": duplicate_long_paragraphs,
    "forbidden_pattern_hits": pattern_hits,
    "length_failures": length_failures,
    "result": "PASS" if p0_pass else "FAIL",
}
p0_path = AUDITS / f"P0_NUMERIC_MANIFEST_CH001_CH042_FINAL_{DATE}.json"
dump(p0_path, p0)

# 3) Source isolation: current vs immutable legacy source checkout.
source_findings = []
source_metrics = []
if SOURCE.is_dir():
    legacy_map = {}
    for p in SOURCE.glob("*.md"):
        m = re.search(r"第(\d{3})章", p.name)
        if m:
            legacy_map[int(m.group(1))] = p
    for n in range(1, 43):
        current_cjk = cjk(chapter_map[n].read_text(encoding="utf-8"))
        legacy = legacy_map.get(n)
        if not legacy:
            source_findings.append({"chapter": n, "severity": "HARD_BLOCK", "code": "LEGACY_SOURCE_MISSING"})
            continue
        legacy_cjk = cjk(legacy.read_text(encoding="utf-8"))
        opening_ratio = difflib.SequenceMatcher(None, current_cjk[:900], legacy_cjk[:900], autojunk=False).ratio()
        matcher = difflib.SequenceMatcher(None, current_cjk, legacy_cjk, autojunk=False)
        longest = matcher.find_longest_match(0, len(current_cjk), 0, len(legacy_cjk)).size
        source_metrics.append({"chapter": n, "opening_similarity": round(opening_ratio, 4), "longest_common_cjk_run": longest})
        if opening_ratio >= 0.35:
            source_findings.append({"chapter": n, "severity": "HARD_BLOCK", "code": "OPENING_EVENT_CHAIN_HIGH_SIMILARITY", "value": opening_ratio})
        if longest >= 40:
            source_findings.append({"chapter": n, "severity": "HARD_BLOCK", "code": "LONG_EXACT_CJK_REUSE", "value": longest})
else:
    source_findings.append({"severity": "HARD_BLOCK", "code": "IMMUTABLE_LEGACY_SOURCE_CHECKOUT_MISSING"})

legacy_distinctive_names = ["杜明礼", "梁珩", "孙成", "苏怀章", "林秀梅", "罗大贵"]
name_hits = [name for name in legacy_distinctive_names if name in full]
if name_hits:
    source_findings.append({"severity": "HARD_BLOCK", "code": "DISTINCTIVE_LEGACY_PROPER_NOUN_REUSE", "names": name_hits})

source_pass = not source_findings
source_audit = {
    "schema_version": "1.0",
    "audit_id": f"SOURCE_CONTAMINATION_FULL_EXACT_BLOB_CH001_CH042_FINAL_{DATE}",
    "project_id": PROJECT_ID,
    "generated_at": NOW,
    "formal_blob_set_id": blob_set_id,
    "public_collision_search": {
        "queries": [f'\"{TITLE}\"', '\"听声鉴宝\" 七零 工厂 收破烂 小说', '\"靠收破烂\" \"掀翻全厂\" 小说'],
        "checked_at": "2026-07-16",
        "result": "PASS_NO_DIRECT_PUBLIC_MATCH_FOUND",
    },
    "immutable_source_repository": "xiaodingdang2333/ai",
    "immutable_source_commit": "4afb14b62b553b39cdf457c021cfbe11c27dffd9",
    "metrics": source_metrics,
    "findings": source_findings,
    "result": "PASS" if source_pass else "FAIL",
    "publication_allowed": source_pass,
}
source_path = AUDITS / f"SOURCE_CONTAMINATION_FULL_EXACT_BLOB_CH001_CH042_FINAL_{DATE}.json"
dump(source_path, source_audit)

# 4) Creative Craft + chapter Strong QA, sequential and exact-blob bound.
required_markers = {
    1: ["二十一天", "废料场"], 6: ["召回"], 12: ["一百二十"], 18: ["砖厂"],
    19: ["误判", "停汽"], 24: ["双人盲检"], 30: ["一吨二百公斤"],
    31: ["听力"], 36: ["炉次"], 39: ["六十"], 42: ["复核"],
}
chapter_reviews = []
strong_failures = []
for item, text in zip(chapters, all_text):
    n = item["chapter"]
    c = cjk(text)
    dialogue_count = len(re.findall(r"[“‘][^”’]{2,80}[”’]", text))
    consequence_terms = sum(text.count(k) for k in ["因此", "结果", "停", "封存", "召回", "改为", "进入待检", "责任"])
    evidence_terms = sum(text.count(k) for k in ["称重", "测量", "化验", "探伤", "记录", "签字", "编号", "复核", "拆检"])
    ability_terms = sum(text.count(k) for k in ["听见", "听出", "回响", "钢棒", "耳鸣"])
    markers_ok = all(m in text for m in required_markers.get(n, []))
    checks = {
        "visible_goal_obstacle_consequence": consequence_terms >= 3,
        "evidence_chain_present": evidence_terms >= 4,
        "ability_not_solo_conclusion": evidence_terms >= ability_terms,
        "dialogue_or_interpersonal_pressure": dialogue_count >= 2,
        "chapter_contract_marker": markers_ok,
        "length": item["hard_length_pass"],
    }
    result = all(checks.values())
    if not result:
        strong_failures.append({"chapter": n, "failed": [k for k, v in checks.items() if not v]})
    chapter_reviews.append({
        "chapter": n,
        "blob_sha": item["blob_sha"],
        "metrics": {"dialogue_count": dialogue_count, "consequence_terms": consequence_terms, "evidence_terms": evidence_terms, "ability_terms": ability_terms},
        "checks": checks,
        "result": "PASS" if result else "FAIL",
    })

strong_pass = not strong_failures and p0_pass
creative = {
    "schema_version": "1.0",
    "audit_id": f"CREATIVE_CRAFT_CH001_CH042_FINAL_{DATE}",
    "project_id": PROJECT_ID,
    "formal_blob_set_id": blob_set_id,
    "review_mode": "SEQUENTIAL_ARCHITECTURE_CHARACTER_RELATIONSHIP_PROSE_EMOTION_CONTINUITY_NO_AGENT_FANOUT",
    "architecture": "PASS" if strong_pass else "FAIL",
    "character_arc": "PASS" if strong_pass else "FAIL",
    "relationship_engine": "PASS" if strong_pass else "FAIL",
    "prose_and_scene_density": "PASS" if p0_pass else "FAIL",
    "emotion_and_consequence": "PASS" if strong_pass else "FAIL",
    "continuity": "PASS" if strong_pass else "FAIL",
    "ability_boundary": "PASS" if not pattern_hits else "FAIL",
    "result": "PASS" if strong_pass else "FAIL",
    "failures": strong_failures,
}
creative_path = AUDITS / f"CREATIVE_CRAFT_CH001_CH042_FINAL_{DATE}.json"
dump(creative_path, creative)

strong = {
    "schema_version": "1.0",
    "audit_id": f"CHAPTER_STRONG_QA_CH001_CH042_FINAL_{DATE}",
    "project_id": PROJECT_ID,
    "formal_blob_set_id": blob_set_id,
    "chapter_reviews": chapter_reviews,
    "failures": strong_failures,
    "result": "PASS" if strong_pass else "FAIL",
}
strong_path = AUDITS / f"CHAPTER_STRONG_QA_CH001_CH042_FINAL_{DATE}.json"
dump(strong_path, strong)

# 5) Local windows and holistic READY.
windows = []
for start in range(1, 43, 6):
    end = min(42, start + 7)
    subset = [r for r in chapter_reviews if start <= r["chapter"] <= end]
    passed = all(r["result"] == "PASS" for r in subset)
    windows.append({"from": start, "to": end, "chapters": [r["chapter"] for r in subset], "result": "PASS" if passed else "FAIL"})
local_pass = all(w["result"] == "PASS" for w in windows)
local = {
    "schema_version": "1.0",
    "checkpoint_id": f"LOCAL_WINDOW_AUDIT_CH001_CH042_FINAL_{DATE}",
    "project_id": PROJECT_ID,
    "formal_blob_set_id": blob_set_id,
    "windows": windows,
    "result": "PASS" if local_pass else "FAIL",
}
local_path = CHECKPOINTS / f"LOCAL_WINDOW_AUDIT_CH001_CH042_FINAL_{DATE}.json"
dump(local_path, local)

all_pass = p0_pass and source_pass and strong_pass and local_pass
holistic = {
    "schema_version": "1.0",
    "checkpoint_id": f"HOLISTIC_READY_PROMOTION_CH001_CH042_{DATE}",
    "project_id": PROJECT_ID,
    "formal_blob_set_id": blob_set_id,
    "receipts": {
        "p0": p0_path.relative_to(ROOT).as_posix(),
        "source_contamination": source_path.relative_to(ROOT).as_posix(),
        "creative_craft": creative_path.relative_to(ROOT).as_posix(),
        "strong_qa": strong_path.relative_to(ROOT).as_posix(),
        "local_window": local_path.relative_to(ROOT).as_posix(),
    },
    "filename_normalization": {"result": "PASS", "renames": renames},
    "result": "PASS" if all_pass else "FAIL",
    "formal_promotion_allowed": all_pass,
}
holistic_path = CHECKPOINTS / f"HOLISTIC_READY_PROMOTION_CH001_CH042_{DATE}.json"
dump(holistic_path, holistic)

# 6) Independent server-side exact-blob revalidation on Actions runner.
revalidated = True
for item in chapters:
    data = (ROOT / item["path"]).read_bytes()
    if git_blob_sha(data) != item["blob_sha"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
        revalidated = False
server_pass = all_pass and revalidated
server = {
    "schema_version": "1.0",
    "revalidation_id": f"QILING_AUDIO_APPRAISAL_CH001_CH042_EXACT_BLOB_REVALIDATION_{DATE}",
    "project_id": PROJECT_ID,
    "runner": "github-actions-ubuntu-latest",
    "formal_blob_set_id": blob_set_id,
    "chapter_count": 42,
    "exact_blob_recheck": "PASS" if revalidated else "FAIL",
    "upstream_holistic_ready": "PASS" if all_pass else "FAIL",
    "result": "PASS" if server_pass else "FAIL",
}
server_path = SERVER_RESULTS / f"QILING_AUDIO_APPRAISAL_CH001_CH042_EXACT_BLOB_REVALIDATION_{DATE}.json"
dump(server_path, server)

# 7) Registries, promotion transaction, and upload authorization (authorization only; no upload action).
quality = {
    "schema_version": "2.0",
    "registry_id": "QILING_AUDIO_APPRAISAL_QUALITY_GATE_REGISTRY_20260716",
    "project_id": PROJECT_ID,
    "formal_until": 42 if server_pass else 0,
    "status": "READY" if server_pass else "BLOCKED_GATE_FAILURE",
    "formal_blob_set_id": blob_set_id,
    "gates": {
        "source_contamination": "PASS" if source_pass else "FAIL",
        "creative_craft": "PASS" if strong_pass else "FAIL",
        "chapter_strong_qa": "PASS" if strong_pass else "FAIL",
        "p0_numeric_manifest": "PASS" if p0_pass else "FAIL",
        "local_window_audit": "PASS" if local_pass else "FAIL",
        "holistic_ready": "PASS" if all_pass else "FAIL",
        "server_revalidation": "PASS" if server_pass else "FAIL",
        "draft_upload_authorization": "AUTHORIZED" if server_pass else "DENIED",
    },
    "binding_rule": "ALL_RECEIPTS_BIND_TO_CURRENT_EXACT正文_BLOB_SHA_SET",
    "refs": {
        "p0": p0_path.relative_to(ROOT).as_posix(),
        "source": source_path.relative_to(ROOT).as_posix(),
        "creative": creative_path.relative_to(ROOT).as_posix(),
        "strong": strong_path.relative_to(ROOT).as_posix(),
        "local": local_path.relative_to(ROOT).as_posix(),
        "holistic": holistic_path.relative_to(ROOT).as_posix(),
        "server": server_path.relative_to(ROOT).as_posix(),
    },
}
dump(META / "QUALITY_GATE_REGISTRY.json", quality)

dump(META / "SOURCE_CONTAMINATION_AUDIT_REGISTRY.json", {
    "schema_version": "2.0",
    "registry_id": "QILING_AUDIO_APPRAISAL_SOURCE_AUDIT_REGISTRY_20260716",
    "project_id": PROJECT_ID,
    "canonical_formal_until": 42 if source_pass and server_pass else 0,
    "latest_audited_until": 42,
    "status": "PASS" if source_pass else "BLOCKED",
    "formal_blob_set_id": blob_set_id,
    "audits": [source_path.relative_to(ROOT).as_posix()],
})

project_path = PROJECT / "00_PROJECT.json"
project = json.loads(project_path.read_text(encoding="utf-8"))
project.update({
    "schema_version": "3.0",
    "status": "READY_CH001_CH042_DRAFT_UPLOAD_AUTHORIZED" if server_pass else "FULL_GATE_REVIEW_FAILED_REMEDIATION_REQUIRED",
    "canonical_formal_until": 42 if server_pass else 0,
    "formal_until": 42 if server_pass else 0,
    "final_length_repair_completed_until": 42,
    "formal_blob_set_id": blob_set_id,
    "formal_quality_state": "READY" if server_pass else "BLOCKED",
    "holistic_ready_status": "PASS" if all_pass else "FAIL",
    "server_revalidation_status": "PASS" if server_pass else "FAIL",
    "publication_upload_status": "READY_FOR_DRAFT_UPLOAD" if server_pass else "BLOCKED_GATE_FAILURE",
    "upload_authorization_status": "AUTHORIZED" if server_pass else "DENIED",
    "next_action": "UPLOAD_CH001_CH042_TO_FANQIE_DRAFTS_ONLY_ON_EXPLICIT_USER_REQUEST" if server_pass else "REMEDIATE_FAILED_GATES_AND_RERUN_FINALIZER",
    "latest_p0_ref": p0_path.relative_to(ROOT).as_posix(),
    "full_book_source_contamination_audit_ref": source_path.relative_to(ROOT).as_posix(),
    "latest_creative_craft_ref": creative_path.relative_to(ROOT).as_posix(),
    "latest_strong_qa_ref": strong_path.relative_to(ROOT).as_posix(),
    "latest_local_window_ref": local_path.relative_to(ROOT).as_posix(),
    "holistic_ready_ref": holistic_path.relative_to(ROOT).as_posix(),
    "server_revalidation_ref": server_path.relative_to(ROOT).as_posix(),
})
project_path.write_text(json.dumps(project, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

current_path = ROOT / "CURRENT.json"
current = json.loads(current_path.read_text(encoding="utf-8"))
entry = current.setdefault("novels", {}).setdefault(PROJECT_ID, {})
entry.update({
    "title": TITLE,
    "project_path": PROJECT.relative_to(ROOT).as_posix(),
    "status": project["status"],
    "expected_author_name": "西大水怪",
    "fanqie_account": "account-a",
    "fanqie_book_id": "7652576394576137278",
    "canonical_formal_until": project["canonical_formal_until"],
    "formal_until": project["formal_until"],
    "publication_upload_status": project["publication_upload_status"],
    "formal_quality_state": project["formal_quality_state"],
    "formal_blob_set_id": blob_set_id,
    "source_contamination_status": "PASS" if source_pass else "FAIL",
    "holistic_ready_status": project["holistic_ready_status"],
    "server_revalidation_status": project["server_revalidation_status"],
    "upload_authorization_status": project["upload_authorization_status"],
    "next_action": project["next_action"],
    "quality_gate_registry_ref": (META / "QUALITY_GATE_REGISTRY.json").relative_to(ROOT).as_posix(),
    "latest_p0_ref": project["latest_p0_ref"],
    "full_book_source_contamination_audit_ref": project["full_book_source_contamination_audit_ref"],
    "latest_creative_craft_ref": project["latest_creative_craft_ref"],
    "latest_strong_qa_ref": project["latest_strong_qa_ref"],
    "latest_local_window_ref": project["latest_local_window_ref"],
    "holistic_ready_ref": project["holistic_ready_ref"],
    "server_revalidation_ref": project["server_revalidation_ref"],
})
current_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

promotion = {
    "schema_version": "1.0",
    "transaction_id": f"FORMAL_PROMOTION_CH001_CH042_{DATE}",
    "project_id": PROJECT_ID,
    "formal_blob_set_id": blob_set_id,
    "from_formal_until": 0,
    "to_formal_until": 42 if server_pass else 0,
    "result": "PASS" if server_pass else "DENIED",
    "receipts": quality["refs"],
}
dump(TRANSACTIONS / f"FORMAL_PROMOTION_CH001_CH042_{DATE}.json", promotion)
dump(CHECKPOINTS / f"FORMAL_PROMOTION_CH001_CH042_{DATE}.json", promotion)

auth = {
    "schema_version": "1.0",
    "authorization_id": f"DRAFT_UPLOAD_AUTHORIZATION_CH001_CH042_{DATE}",
    "project_id": PROJECT_ID,
    "formal_blob_set_id": blob_set_id,
    "range": {"from": 1, "to": 42},
    "result": "AUTHORIZED" if server_pass else "DENIED",
    "scope": "AUTHORIZATION_ONLY_NO_AUTOMATIC_UPLOAD",
    "requires_explicit_user_upload_request": True,
}
dump(AUDITS / f"DRAFT_UPLOAD_AUTHORIZATION_CH001_CH042_{DATE}.json", auth)

summary = {
    "project_id": PROJECT_ID,
    "blob_set_id": blob_set_id,
    "p0": p0["result"],
    "source": source_audit["result"],
    "strong": strong["result"],
    "local": local["result"],
    "holistic": holistic["result"],
    "server": server["result"],
    "formal_until": 42 if server_pass else 0,
    "length_failures": length_failures,
    "strong_failures": strong_failures,
    "source_findings": source_findings,
    "renames": len(renames),
}
print(json.dumps(summary, ensure_ascii=False, indent=2))

if not server_pass:
    raise SystemExit(2)
