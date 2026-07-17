from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
base_path = ROOT / "scripts" / "run_qiling_final_gates_policy_aware.py"
source = base_path.read_text(encoding="utf-8")
old = '''marker_groups = {30: [("一吨二百公斤", "1200公斤", "一千二百公斤", "一吨两百公斤")]}
    if n in marker_groups:
        markers_ok = all(any(v in text for v in group) for group in marker_groups[n])
    else:
        markers_ok = all(m in text for m in required_markers.get(n, []))'''
new = '''marker_groups = {
        29: [("一吨二百公斤", "1200公斤", "一千二百公斤", "一吨两百公斤")],
        30: [("调包通道",), ("修复毛坯",)],
    }
    if n in marker_groups:
        markers_ok = all(any(v in text for v in group) for group in marker_groups[n])
    else:
        markers_ok = all(m in text for m in required_markers.get(n, []))'''
if old not in source:
    raise SystemExit("policy-aware marker patch anchor missing")
source = source.replace(old, new, 1)
exec(compile(source, str(base_path), "exec"), {"__name__": "__main__", "__file__": str(base_path)})
