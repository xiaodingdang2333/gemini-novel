from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

GATE_REF = "workflow/current/CHARACTER_NAME_GATE.json"
REGISTRY_REF = "workflow/CHARACTER_NAME_REGISTRY.json"
DECISION_REF = "工程元数据/CHARACTER_NAME_DECISION.json"

COMPOUND_SURNAMES = {
    "欧阳", "司马", "上官", "诸葛", "东方", "皇甫", "尉迟", "公孙",
    "慕容", "司徒", "司空", "夏侯", "令狐", "宇文", "长孙", "独孤",
}


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_time(value: object) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        result = datetime.fromisoformat(text)
    except ValueError:
        return None
    return result if result.tzinfo is not None else None


def _given_name(full_name: str) -> str:
    raw = str(full_name).strip()
    name = "".join(raw.split())
    if not name:
        return ""
    if all(ord(ch) < 128 for ch in name) and " " in raw:
        return raw.split()[-1]
    for surname in COMPOUND_SURNAMES:
        if name.startswith(surname) and len(name) > len(surname):
            return name[len(surname):]
    return name[1:] if len(name) > 1 else name


def _registry_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _repo_term_hits(root: Path, project: Path, term: str, gate: dict) -> list[str]:
    if not term:
        return []
    novels_root = root / str(gate["rules"]["repository_scan_root"])
    excluded = set(gate["rules"].get("repository_scan_excluded_directory_names", []))
    extensions = set(gate["rules"].get("repository_scan_extensions", []))
    hits: list[str] = []
    if not novels_root.is_dir():
        return hits
    project_resolved = project.resolve()
    for path in novels_root.rglob("*"):
        if not path.is_file() or path.suffix not in extensions:
            continue
        try:
            path.resolve().relative_to(project_resolved)
            continue
        except ValueError:
            pass
        rel = path.relative_to(root)
        if any(part in excluded for part in rel.parts):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if term in text:
            hits.append(rel.as_posix())
    return sorted(set(hits))


def _fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    raise ValueError(json.dumps(payload, ensure_ascii=False))


def _inherited_ip_handling(project: Path, static: dict) -> dict | None:
    """Separate canonical fanfic character reuse from original-name uniqueness checks.

    This path is intentionally narrow: only anime-derivative projects with an explicit
    user-confirmed state record can use it, and that record must state that original
    character names remain subject to the normal uniqueness gate.
    """
    if str(static.get("primary_genre") or "") != "动漫衍生":
        return None
    state_path = project / "工程元数据/PROJECT_STATE.json"
    if not state_path.is_file():
        return None
    state = _read_json(state_path)
    handling = state.get("character_name_handling")
    if not isinstance(handling, dict):
        return None
    names = handling.get("applies_to")
    if (
        handling.get("same_ip_inherited_characters") != "ACCEPTED_BY_USER"
        or handling.get("original_character_uniqueness_check_remains") is not True
        or not str(handling.get("source_ip") or "").strip()
        or not isinstance(names, list)
        or not names
        or any(not str(name).strip() for name in names)
    ):
        return None
    return {
        "required": True,
        "result": "PASS_INHERITED_IP_CANONICAL_NAMES",
        "source_ip": handling.get("source_ip"),
        "inherited_character_names": [str(name).strip() for name in names],
        "original_character_uniqueness_check_remains": True,
        "user_confirmed_at": handling.get("confirmed_at"),
    }


def validate_character_name_gate(
    *, root: Path, project: Path, project_id: str, project_version: str,
    brief: dict, static: dict,
) -> dict:
    gate = _read_json(root / GATE_REF)
    effective_at = _parse_time(gate.get("gate_effective_at"))
    confirmed_at = _parse_time(brief.get("confirmed_at"))
    required = static.get("character_name_gate_required") is True or (
        confirmed_at is not None and effective_at is not None and confirmed_at >= effective_at
    )
    if not required:
        return {"required": False, "result": "NOT_APPLICABLE"}

    inherited = _inherited_ip_handling(project, static)
    if inherited is not None:
        return inherited

    decision_path = project / DECISION_REF
    if not decision_path.is_file():
        _fail("CHARACTER_NAME_DECISION_MISSING", DECISION_REF)
    decision = _read_json(decision_path)
    registry_path = root / REGISTRY_REF
    registry = _read_json(registry_path)
    expected_registry_sha = _registry_sha256(registry_path)
    decision_registry_sha = str(decision.get("registry_snapshot_sha256") or "")

    if (
        decision.get("schema_version") != "1.0"
        or decision.get("project_id") != project_id
        or decision.get("workflow_version") != project_version
        or decision.get("status") != "PASS"
        or decision.get("gate_ref") != GATE_REF
        or decision.get("registry_ref") != REGISTRY_REF
        or len(decision_registry_sha) != 64
        or any(ch not in "0123456789abcdef" for ch in decision_registry_sha)
        or decision.get("repository_scan_completed") is not True
    ):
        _fail("CHARACTER_NAME_DECISION_INVALID")

    roles = decision.get("core_roles")
    if not isinstance(roles, list) or not roles:
        _fail("CHARACTER_NAME_DECISION_INVALID", "core_roles")
    min_pool = int(gate.get("candidate_pool_min_per_core_role", 20))
    selected_names: set[str] = set()
    selected_given_names: set[str] = set()
    registry_entries = registry.get("entries") or []
    project_rel = project.relative_to(root).as_posix()
    blocked_given = set(gate.get("temporary_blocked_given_names") or [])
    validated_roles: list[dict] = []

    for role in roles:
        selected = str((role or {}).get("selected_name") or "").strip()
        role_id = str((role or {}).get("role_id") or "").strip()
        pool = [str(x).strip() for x in ((role or {}).get("candidate_pool") or []) if str(x).strip()]
        if not role_id or not selected:
            _fail("CHARACTER_NAME_DECISION_INVALID", role_id or "missing role_id")
        if len(pool) < min_pool or len(pool) != len(set(pool)):
            _fail("CHARACTER_NAME_CANDIDATE_POOL_INSUFFICIENT", {"role_id": role_id, "count": len(pool), "required": min_pool})
        if selected not in pool:
            _fail("CHARACTER_NAME_NOT_IN_CANDIDATE_POOL", {"role_id": role_id, "selected_name": selected})
        if selected in selected_names:
            _fail("CHARACTER_NAME_FULL_COLLISION", {"role_id": role_id, "selected_name": selected, "scope": "same_project_core_roles"})
        selected_names.add(selected)

        given = _given_name(selected)
        if role.get("given_name") != given:
            _fail("CHARACTER_NAME_DECISION_INVALID", {"role_id": role_id, "expected_given_name": given, "actual": role.get("given_name")})
        if given in selected_given_names:
            _fail("CHARACTER_NAME_GIVEN_COLLISION", {"role_id": role_id, "given_name": given, "scope": "same_project_core_roles"})
        selected_given_names.add(given)
        if given in blocked_given:
            _fail("CHARACTER_NAME_STYLE_PATTERN_BLOCKED", {"role_id": role_id, "selected_name": selected, "given_name": given})

        other_entries = [
            row for row in registry_entries
            if str(row.get("project_id") or "") != project_id and str(row.get("project_path") or "") != project_rel
        ]
        exact_hits = [row for row in other_entries if str(row.get("name") or "") == selected]
        if exact_hits:
            _fail("CHARACTER_NAME_FULL_COLLISION", {"role_id": role_id, "selected_name": selected, "registry_hits": exact_hits})
        given_hits = [
            row for row in other_entries
            if row.get("importance") in {"CORE", "MAJOR"} and str(row.get("given_name") or "") == given
        ]
        if given_hits:
            _fail("CHARACTER_NAME_GIVEN_COLLISION", {"role_id": role_id, "selected_name": selected, "given_name": given, "registry_hits": given_hits})

        repo_full_hits = _repo_term_hits(root, project, selected, gate)
        if repo_full_hits:
            _fail("CHARACTER_NAME_REPO_SCAN_COLLISION", {"role_id": role_id, "selected_name": selected, "term": selected, "hits": repo_full_hits[:20]})
        repo_given_hits: list[str] = []
        if len(given) >= 2:
            repo_given_hits = _repo_term_hits(root, project, given, gate)
            if repo_given_hits:
                _fail("CHARACTER_NAME_GIVEN_COLLISION", {"role_id": role_id, "selected_name": selected, "given_name": given, "repository_hits": repo_given_hits[:20]})

        recorded_entry = [
            row for row in registry_entries
            if str(row.get("project_id") or "") == project_id
            and str(row.get("project_path") or "") == project_rel
            and str(row.get("name") or "") == selected
            and str(row.get("given_name") or "") == given
            and row.get("importance") == "CORE"
        ]
        if not recorded_entry:
            _fail("CHARACTER_NAME_REGISTRY_ENTRY_MISSING", {"role_id": role_id, "selected_name": selected})

        for empty_field in ["exact_collision_hits", "given_name_collision_hits", "blocked_style_pattern_hits", "repository_scan_hits"]:
            if role.get(empty_field) != []:
                _fail("CHARACTER_NAME_DECISION_INVALID", {"role_id": role_id, "field": empty_field})
        validated_roles.append({
            "role_id": role_id,
            "selected_name": selected,
            "given_name": given,
            "candidate_pool_count": len(pool),
            "repository_full_name_hits": len(repo_full_hits),
            "repository_given_name_hits": len(repo_given_hits),
        })

    return {
        "required": True,
        "result": "PASS",
        "decision_registry_snapshot_sha256": decision_registry_sha,
        "current_registry_sha256": expected_registry_sha,
        "registry_snapshot_matches_current": decision_registry_sha == expected_registry_sha,
        "core_roles": validated_roles,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--project-path", required=True)
    args = parser.parse_args()
    root = Path(args.root).resolve()
    project = (root / args.project_path).resolve()
    static = _read_json(project / "00_PROJECT.json")
    brief = _read_json(project / "工程元数据/PROJECT_BRIEF.json")
    state = _read_json(project / "工程元数据/PROJECT_STATE.json")
    try:
        result = validate_character_name_gate(
            root=root,
            project=project,
            project_id=str(state.get("project_id") or static.get("project_id") or ""),
            project_version=str(state.get("workflow_version") or static.get("workflow_version") or ""),
            brief=brief,
            static=static,
        )
    except ValueError as exc:
        print(str(exc))
        raise SystemExit(1)
    print(json.dumps({"result": "PASS", "character_name_gate": result}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
