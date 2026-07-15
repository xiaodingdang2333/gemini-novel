from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEW_REL = "novels/零点之后，城市不承认他活着"
OLD_REL = "novels/夜班户籍员：我给非人办身份证"
RECEIPT = ROOT / "workflow/route-checkpoints/NIGHT_REGISTRAR_SIGNED_TITLE_RESTORE_20260715.json"


def rewrite(value):
    if isinstance(value, str):
        return value.replace(NEW_REL, OLD_REL)
    if isinstance(value, list):
        return [rewrite(v) for v in value]
    if isinstance(value, dict):
        return {k: rewrite(v) for k, v in value.items()}
    return value


def dump(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

current_path = ROOT / "CURRENT.json"
current = json.loads(current_path.read_text(encoding="utf-8"))
current["novels"]["night-registrar-001"] = rewrite(current["novels"]["night-registrar-001"])
dump(current_path, current)

registry_path = ROOT / "workflow/PROJECT_REGISTRY.json"
registry = json.loads(registry_path.read_text(encoding="utf-8"))
for index, project in enumerate(registry["projects"]):
    if project.get("project_id") == "night-registrar-001":
        registry["projects"][index] = rewrite(project)
        break
else:
    raise SystemExit("night project missing from registry")
dump(registry_path, registry)

night = current["novels"]["night-registrar-001"]
required_keys = [
    "project_path", "latest_checkpoint_ref", "latest_handoff_ref",
    "session_rotation_checkpoint", "source_contamination_baseline_ref",
    "source_contamination_registry_ref", "latest_source_contamination_range_review_ref",
    "full_book_source_contamination_audit_ref", "latest_p0_ref",
    "latest_creative_craft_ref", "latest_strong_qa_ref", "latest_local_window_ref",
    "source_rewrite_map_ref", "source_rewrite_task_ref", "completion_gate_ref",
    "project_layout_ref", "source_contamination_title_overlay_ref"
]
missing = []
for key in required_keys:
    ref = night.get(key)
    if not ref or not (ROOT / ref).exists():
        missing.append({"key": key, "ref": ref})
if missing:
    raise SystemExit(f"missing rebound refs: {missing}")
if (ROOT / NEW_REL).exists():
    raise SystemExit("candidate title directory still exists")

receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
receipt["active_pointer_rebind_verified"] = True
receipt["active_pointer_rebind_scope"] = ["CURRENT.json", "workflow/PROJECT_REGISTRY.json"]
receipt["active_pointer_missing_count"] = 0
receipt["candidate_directory_absent"] = True
receipt["result"] = "PASS"
dump(RECEIPT, receipt)

for rel in [
    ".github/workflows/tmp_rebind_night_active_paths.yml",
    "scripts/tmp_rebind_night_active_paths.py",
    "workflow/NIGHT_ACTIVE_PATH_REBIND_TRIGGER.txt",
]:
    path = ROOT / rel
    if path.exists():
        path.unlink()
