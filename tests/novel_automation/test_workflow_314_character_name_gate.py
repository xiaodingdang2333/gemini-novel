from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/novel_quality_runtime"))

from validate_character_name_gate import validate_character_name_gate  # noqa: E402


class CharacterNameGateTest(unittest.TestCase):
    def _write(self, root: Path, rel: str, payload: object) -> Path:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(payload, str):
            path.write_text(payload, encoding="utf-8")
        else:
            path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return path

    def _fixture(self, *, selected="赵砚", given="砚", existing_name="沈知微", existing_given="知微", blocked=None, pool_size=20, registry_has_existing=True):
        temporary = tempfile.TemporaryDirectory()
        root = Path(temporary.name)
        project_id = "TEST-PROJECT"
        project_rel = "novels/TEST-PROJECT"
        project = root / project_rel
        project.mkdir(parents=True)
        gate = {
            "schema_version": "1.1",
            "workflow_version": "3.1.4",
            "gate_effective_at": "2026-08-13T11:37:00+08:00",
            "candidate_pool_min_per_core_role": 20,
            "rules": {
                "repository_scan_root": "novels",
                "repository_scan_excluded_directory_names": ["研究", "evidence", "audits"],
                "repository_scan_extensions": [".md", ".json", ".txt"]
            },
            "temporary_blocked_given_names": blocked if blocked is not None else ["知微", "裴渡"]
        }
        self._write(root, "workflow/current/CHARACTER_NAME_GATE.json", gate)
        entries = []
        if registry_has_existing:
            entries.append({"project_id": "OLD", "project_path": "novels/OLD", "name": existing_name, "given_name": existing_given, "role": "女主", "importance": "CORE", "source_ref": "novels/OLD/人物.md"})
        entries.append({"project_id": project_id, "project_path": project_rel, "name": selected, "given_name": given, "role": "女主", "importance": "CORE", "source_ref": f"{project_rel}/工程元数据/CHARACTER_NAME_DECISION.json"})
        registry = {"schema_version": "1.0", "entries": entries}
        registry_path = self._write(root, "workflow/CHARACTER_NAME_REGISTRY.json", registry)
        pool = [selected] + [f"赵{chr(0x4e00+i)}" for i in range(max(pool_size - 1, 0))]
        decision = {
            "schema_version": "1.0", "project_id": project_id, "workflow_version": "3.1.4", "status": "PASS",
            "gate_ref": "workflow/current/CHARACTER_NAME_GATE.json", "registry_ref": "workflow/CHARACTER_NAME_REGISTRY.json",
            "registry_snapshot_sha256": hashlib.sha256(registry_path.read_bytes()).hexdigest(), "repository_scan_completed": True,
            "core_roles": [{
                "role_id": "FEMALE_LEAD", "role_label": "女主", "selected_name": selected, "given_name": given,
                "candidate_pool": pool, "exact_collision_hits": [], "given_name_collision_hits": [],
                "blocked_style_pattern_hits": [], "repository_scan_hits": []
            }],
            "generated_at": "2026-08-13T11:40:00+08:00"
        }
        self._write(root, f"{project_rel}/工程元数据/CHARACTER_NAME_DECISION.json", decision)
        self._write(root, "novels/OLD/人物.md", f"旧角色：{existing_name}\n")
        brief = {"confirmed_at": "2026-08-13T11:38:00+08:00"}
        static = {"character_name_gate_required": True}
        return temporary, root, project, project_id, brief, static

    def test_passes_unique_registered_name_with_twenty_candidates(self):
        tmp, root, project, project_id, brief, static = self._fixture()
        self.addCleanup(tmp.cleanup)
        result = validate_character_name_gate(root=root, project=project, project_id=project_id, project_version="3.1.4", brief=brief, static=static)
        self.assertEqual(result["result"], "PASS")
        self.assertEqual(result["core_roles"][0]["candidate_pool_count"], 20)

    def test_blocks_exact_full_name_collision(self):
        tmp, root, project, project_id, brief, static = self._fixture(selected="沈知微", given="知微", blocked=[])
        self.addCleanup(tmp.cleanup)
        with self.assertRaisesRegex(ValueError, "CHARACTER_NAME_FULL_COLLISION"):
            validate_character_name_gate(root=root, project=project, project_id=project_id, project_version="3.1.4", brief=brief, static=static)

    def test_blocks_given_name_collision_even_when_surname_differs(self):
        tmp, root, project, project_id, brief, static = self._fixture(selected="许知微", given="知微", blocked=[])
        self.addCleanup(tmp.cleanup)
        with self.assertRaisesRegex(ValueError, "CHARACTER_NAME_GIVEN_COLLISION"):
            validate_character_name_gate(root=root, project=project, project_id=project_id, project_version="3.1.4", brief=brief, static=static)

    def test_blocks_unregistered_legacy_given_name_from_repository_scan(self):
        tmp, root, project, project_id, brief, static = self._fixture(selected="许知微", given="知微", blocked=[], registry_has_existing=False)
        self.addCleanup(tmp.cleanup)
        with self.assertRaisesRegex(ValueError, "CHARACTER_NAME_GIVEN_COLLISION"):
            validate_character_name_gate(root=root, project=project, project_id=project_id, project_version="3.1.4", brief=brief, static=static)

    def test_blocks_temporary_style_reset_pattern(self):
        tmp, root, project, project_id, brief, static = self._fixture(selected="顾裴渡", given="裴渡", existing_name="沈知微", existing_given="知微")
        self.addCleanup(tmp.cleanup)
        with self.assertRaisesRegex(ValueError, "CHARACTER_NAME_STYLE_PATTERN_BLOCKED"):
            validate_character_name_gate(root=root, project=project, project_id=project_id, project_version="3.1.4", brief=brief, static=static)

    def test_blocks_candidate_pool_below_twenty(self):
        tmp, root, project, project_id, brief, static = self._fixture(pool_size=19)
        self.addCleanup(tmp.cleanup)
        with self.assertRaisesRegex(ValueError, "CHARACTER_NAME_CANDIDATE_POOL_INSUFFICIENT"):
            validate_character_name_gate(root=root, project=project, project_id=project_id, project_version="3.1.4", brief=brief, static=static)

    def test_registry_growth_does_not_invalidate_prior_decision_hash(self):
        tmp, root, project, project_id, brief, static = self._fixture()
        self.addCleanup(tmp.cleanup)
        registry_path = root / "workflow/CHARACTER_NAME_REGISTRY.json"
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        registry["entries"].append({
            "project_id": "LATER", "project_path": "novels/LATER",
            "name": "钱海峰", "given_name": "海峰", "role": "男主",
            "importance": "CORE", "source_ref": "novels/LATER/人物.md"
        })
        registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result = validate_character_name_gate(
            root=root, project=project, project_id=project_id, project_version="3.1.4",
            brief=brief, static=static
        )
        self.assertEqual(result["result"], "PASS")
        self.assertFalse(result["registry_snapshot_matches_current"])


if __name__ == "__main__":
    unittest.main()
