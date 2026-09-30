from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from .quality_extension_common import (
    QUALITY_EXTENSION_VERSION, ChapterInput, QualityExtensionResult, _atomic_write_json, _canonical_sha256,
    _chapter_range_name, _load_chapters, _load_json, _safe_relative, _sha256_bytes, _sha256_text,
    _stable_json_write, _utc_now,
)
from .ai_texture import scan_ai_texture
from .chapter_title_gate import run_chapter_title_gate
from .project_requirements import collect_project_requirements, _validate_requirements_compliance
from .isolated_review import _combined_batch_sha, _review_trigger, isolated_review_due
from .isolated_review_resilience import run_resilient_isolated_review
from .workflow_400_cycle import effective_workflow_version, is_four_zero, validate_four_zero_project_memory


def _quality_config(manifest: dict[str, Any], project_state: dict[str, Any]) -> dict[str, Any]:
    cycle_interval = 5 if effective_workflow_version(manifest, project_state) == "4.2.0" else 10
    raw = manifest.get("quality_extension")
    if isinstance(raw, dict):
        config = dict(raw)
        config.setdefault("enabled", True)
        if is_four_zero(manifest, project_state):
            config["enabled"] = True
            config["opening_review_required"] = False
            config["initial_boundaries"] = [cycle_interval]
            config["stable_interval"] = cycle_interval
            config.setdefault("recent_formal_window", 20)
            config.setdefault("hard_warning_codes", [])
            config["web_session_handoff_interval"] = 0
            config["legacy_default"] = False
            return config
        config.setdefault("opening_review_required", True)
        config.setdefault("initial_boundaries", [10, 20, 30])
        config.setdefault("stable_interval", 20)
        config.setdefault("recent_formal_window", 20)
        config.setdefault("hard_warning_codes", [])
        config.setdefault("web_session_handoff_interval", 10)
        config["legacy_default"] = False
        return config
    if is_four_zero(manifest, project_state):
        return {
            "enabled": True, "opening_review_required": False, "initial_boundaries": [cycle_interval],
            "stable_interval": cycle_interval, "recent_formal_window": 20, "hard_warning_codes": [],
            "web_session_handoff_interval": 0, "legacy_default": False,
        }
    return {
        "enabled": True, "opening_review_required": False, "initial_boundaries": [10, 20, 30],
        "stable_interval": 20, "recent_formal_window": 20, "hard_warning_codes": [],
        "web_session_handoff_interval": 0, "legacy_default": True,
        "applies_after_chapter": int(project_state.get("formal_until", 0)),
    }


def _load_project_json_artifact(path: Path, *, missing_code: str, invalid_code: str) -> tuple[dict[str, Any] | None, list[str]]:
    if not path.is_file():
        return None, [missing_code]
    try:
        payload = _load_json(path)
    except (OSError, ValueError, json.JSONDecodeError):
        return None, [invalid_code]
    return payload, []


def _validate_new_project_creative_artifacts(
    *, project_root: Path, manifest: dict[str, Any], project_state: dict[str, Any],
    chapters: list[ChapterInput], requirements: dict[str, Any], config: dict[str, Any],
) -> list[str]:
    if config.get("legacy_default"):
        return []
    reasons: list[str] = []
    project_id = manifest.get("project_id")
    creative, errors = _load_project_json_artifact(
        project_root / "工程元数据/CREATIVE_CORE.json",
        missing_code="CREATIVE_CORE_MISSING", invalid_code="CREATIVE_CORE_INVALID",
    )
    reasons.extend(errors)
    if creative is not None:
        required = ("reader_promise", "story_engine", "unique_relationship_pressure", "irreversible_cost", "distinct_win_condition", "replaceability_test")
        if (
            creative.get("schema_version") != "1.0" or creative.get("project_id") != project_id
            or creative.get("status") != "HUMAN_CONFIRMED_LOCKED"
            or any(not str(creative.get(key) or "").strip() for key in required[:-1])
            or not isinstance(creative.get("replaceability_test"), dict)
            or creative["replaceability_test"].get("result") != "PASS"
        ):
            reasons.append("CREATIVE_CORE_INVALID")

    formal_until = int(project_state.get("formal_until", 0))
    start = chapters[0].number
    end = chapters[-1].number
    if formal_until >= 3 or start >= 4:
        voice, errors = _load_project_json_artifact(
            project_root / "工程元数据/BOOK_VOICE_CARD.json",
            missing_code="BOOK_VOICE_CARD_MISSING_BEFORE_CH004", invalid_code="BOOK_VOICE_CARD_INVALID",
        )
        reasons.extend(errors)
        if voice is not None:
            required_voice = ("narrative_distance", "explanation_boundary", "character_observation_differences", "dialogue_boundaries", "forbidden_generic_patterns")
            if (
                voice.get("schema_version") != "1.0" or voice.get("project_id") != project_id
                or voice.get("status") != "LOCKED" or voice.get("source_range") != "CH001_CH003"
                or any(not voice.get(key) for key in required_voice)
            ):
                reasons.append("BOOK_VOICE_CARD_INVALID")

    interval = int(config.get("web_session_handoff_interval", 10) or 0)
    if interval > 0:
        crossed = [boundary for boundary in range(interval, end + 1, interval) if formal_until < boundary <= end]
        for boundary in crossed:
            handoff, errors = _load_project_json_artifact(
                project_root / "检查点" / f"WEB_SESSION_HANDOFF_CH{boundary:03d}.json",
                missing_code=f"WEB_SESSION_HANDOFF_MISSING:CH{boundary:03d}",
                invalid_code=f"WEB_SESSION_HANDOFF_INVALID:CH{boundary:03d}",
            )
            reasons.extend(errors)
            if handoff is not None and (
                handoff.get("schema_version") != "1.0" or handoff.get("project_id") != project_id
                or handoff.get("through_chapter") != f"CH{boundary:03d}"
                or handoff.get("candidate_batch_sha256") != _combined_batch_sha(chapters)
                or handoff.get("requirements_sha256") != requirements.get("requirements_sha256")
                or handoff.get("status") != "READY_FOR_NEW_WEB_SESSION"
            ):
                reasons.append(f"WEB_SESSION_HANDOFF_INVALID:CH{boundary:03d}")
    return list(dict.fromkeys(reasons))


def run_quality_extensions(
    *, project_root: Path, manifest: dict[str, Any], project_state: dict[str, Any],
    candidate_paths: Iterable[Path], execute_isolated_review: bool = True,
) -> QualityExtensionResult:
    chapters = _load_chapters(candidate_paths)
    if not chapters:
        return QualityExtensionResult("PASS", (), (), {
            "schema_version": "1.0", "quality_extension_version": QUALITY_EXTENSION_VERSION,
            "status": "NOT_APPLICABLE", "range": None,
        })
    four_zero_project = is_four_zero(manifest, project_state)
    config = _quality_config(manifest, project_state)
    if not config.get("enabled", True):
        return QualityExtensionResult("PASS", (), (), {
            "schema_version": "1.0", "quality_extension_version": QUALITY_EXTENSION_VERSION,
            "status": "DISABLED", "range": _chapter_range_name(chapters),
        })

    blockers: list[str] = []
    warnings: list[str] = []
    requirements = collect_project_requirements(project_root=project_root, manifest=manifest)
    blockers.extend(requirements.get("blocking_reasons", []))
    effective_path = project_root / "工程元数据/PROJECT_REQUIREMENTS_EFFECTIVE.json"
    if requirements.get("enabled"):
        _atomic_write_json(effective_path, requirements)

    overrides = requirements.get("structured_overrides") or {}
    if isinstance(overrides.get("quality_extension"), dict):
        merged = dict(config); merged.update(overrides["quality_extension"]); config = merged
    if four_zero_project:
        # The 4.0 model-call budget and promotion cadence are non-degradable.
        # Project creative requirements may strengthen content checks, but may
        # not disable quality extension or create extra/missing Codex boundaries.
        config["enabled"] = True
        config["opening_review_required"] = False
        cycle_interval = 5 if effective_workflow_version(manifest, project_state) == "4.2.0" else 10
        config["initial_boundaries"] = [cycle_interval]
        config["stable_interval"] = cycle_interval
        config["web_session_handoff_interval"] = 0
    hard_warning_codes = list(config.get("hard_warning_codes", []))
    if isinstance(overrides.get("hard_warning_codes"), list):
        hard_warning_codes.extend(str(item) for item in overrides["hard_warning_codes"])

    blockers.extend(_validate_new_project_creative_artifacts(
        project_root=project_root, manifest=manifest, project_state=project_state,
        chapters=chapters, requirements=requirements, config=config,
    ))

    if four_zero_project:
        blockers.extend(validate_four_zero_project_memory(
            project_root=project_root,
            project_id=str(manifest.get("project_id") or ""),
            formal_until=int(project_state.get("formal_until", 0) or 0),
            candidate_numbers=[chapter.number for chapter in chapters],
            formal_directory=str(manifest["formal_directory"]),
            draft_directory=str(manifest["draft_directory"]),
            project_state=project_state,
        ))

    formal_root = project_root / str(manifest["formal_directory"])
    formal_until = int(project_state.get("formal_until", 0))
    range_name = _chapter_range_name(chapters)

    title_gate_path: Path | None = None
    if four_zero_project:
        title_gate = run_chapter_title_gate(
            project_root=project_root,
            project_id=str(manifest.get("project_id") or ""),
            candidate_paths=[chapter.path for chapter in chapters],
            formal_directory=str(manifest["formal_directory"]),
            formal_until=formal_until,
        )
        title_gate_path = project_root / str(manifest["receipt_directory"]) / f"CHAPTER_TITLE_GATE_{range_name}.json"
        title_gate = _stable_json_write(title_gate_path, title_gate)
        if title_gate.get("status") != "PASS":
            blockers.extend(str(reason) for reason in title_gate.get("blocking_reasons", []))
        warnings.extend(str(reason) for reason in title_gate.get("warnings", []))
    else:
        title_gate = {
            "schema_version": "1.0",
            "policy_id": "CHAPTER_TITLE_GATE_V1",
            "status": "NOT_APPLICABLE",
            "blocking_reasons": [],
            "warnings": [],
        }

    recent_window = max(0, int(config.get("recent_formal_window", 20)))
    recent_paths: list[Path] = []
    for number in range(max(1, formal_until - recent_window + 1), formal_until + 1):
        matches = sorted(formal_root.glob(f"CH{number:03d}_*.md"))
        if len(matches) == 1:
            recent_paths.append(matches[0])
    scan = scan_ai_texture(
        project_root=project_root, candidate_chapters=chapters,
        recent_formal_paths=recent_paths, hard_warning_codes=hard_warning_codes,
    )
    scan_path = project_root / str(manifest["receipt_directory"]) / f"AI_TEXTURE_SCAN_{range_name}.json"
    scan = _stable_json_write(scan_path, scan)
    if scan["result"] != "PASS":
        blockers.extend(f"AI_TEXTURE:{row['code']}:{row['chapter']}" for row in scan["hard_findings"])
    warnings.extend(f"AI_TEXTURE_WARNING:{row['code']}:{row['chapter']}" for row in scan["warnings"])

    compliance_reasons, compliance_evidence = _validate_requirements_compliance(
        project_root=project_root, requirements=requirements, chapters=chapters,
        receipt_directory=str(manifest["receipt_directory"]),
        semantic_review_executor=(
            "WEB_CHATGPT" if four_zero_project
            else str(manifest.get("semantic_review_executor") or "")
        ),
    )
    blockers.extend(compliance_reasons)

    if four_zero_project:
        forced, forced_reason, trigger_reasons = False, None, []
    else:
        forced, forced_reason, trigger_reasons = _review_trigger(project_root, chapters)
    blockers.extend(trigger_reasons)
    due, review_reason, due_reasons = isolated_review_due(
        formal_until=formal_until, candidate_chapters=chapters, config=config,
        forced_trigger=forced, forced_reason=forced_reason,
    )
    blockers.extend(due_reasons)
    isolated_evidence: dict[str, Any] | None = None
    isolated_deferred = False
    if due and not blockers:
        if execute_isolated_review:
            isolated_reasons, isolated_evidence = run_resilient_isolated_review(
                project_root=project_root, chapters=chapters, requirements=requirements,
                receipt_directory=str(manifest["receipt_directory"]), review_reason=str(review_reason),
                four_zero_project=four_zero_project,
                formal_directory=str(manifest["formal_directory"]),
            )
            blockers.extend(isolated_reasons)
        else:
            isolated_deferred = True
            warnings.append("ISOLATED_REVIEW_DEFERRED_UNTIL_BASE_GATES_PASS")

    payload = {
        "schema_version": "1.0", "quality_extension_version": QUALITY_EXTENSION_VERSION,
        "status": "BLOCKED" if blockers else "PASS", "range": range_name,
        "generated_at": _utc_now(), "legacy_default": bool(config.get("legacy_default")),
        "chapter_title_gate_required": bool(four_zero_project),
        "config": {
            "opening_review_required": bool(config.get("opening_review_required")),
            "initial_boundaries": config.get("initial_boundaries"), "stable_interval": config.get("stable_interval"),
            "recent_formal_window": config.get("recent_formal_window"),
            "hard_warning_codes": sorted(set(hard_warning_codes)),
            "web_session_handoff_interval": int(config.get("web_session_handoff_interval", 0) or 0),
        },
        "project_requirements": requirements,
        "project_requirements_effective_ref": _safe_relative(project_root, effective_path) if effective_path.is_file() else None,
        "project_requirements_effective_sha256": _sha256_bytes(effective_path.read_bytes()) if effective_path.is_file() else None,
        "project_requirements_compliance": compliance_evidence,
        "chapter_title_gate": {
            "ref": _safe_relative(project_root, title_gate_path) if title_gate_path is not None else None,
            "sha256": _sha256_bytes(title_gate_path.read_bytes()) if title_gate_path is not None else None,
            "result": title_gate.get("status"),
            "warning_count": len(title_gate.get("warnings", [])),
        },
        "ai_texture_scan": {
            "ref": _safe_relative(project_root, scan_path), "sha256": _sha256_bytes(scan_path.read_bytes()),
            "result": scan["result"], "warning_count": len(scan["warnings"]),
        },
        "isolated_review": {"required": due, "reason": review_reason, "deferred": isolated_deferred, "evidence": isolated_evidence},
        "blocking_reasons": list(dict.fromkeys(blockers)), "warnings": list(dict.fromkeys(warnings)),
        "chapter_sha256": {chapter.chapter: chapter.raw_sha256 for chapter in chapters},
    }
    # Immutable per-candidate receipt: objective evidence is never represented only by
    # the mutable latest-state pointer. generated_at is excluded from the identity so
    # rerunning an unchanged batch reuses the exact same receipt bytes/path.
    immutable_payload = dict(payload)
    immutable_payload.pop("generated_at", None)
    receipt_key = _canonical_sha256(immutable_payload)[:16]
    receipt_path = project_root / str(manifest["receipt_directory"]) / f"QUALITY_EXTENSION_{range_name}_{receipt_key}.json"
    if receipt_path.is_file():
        existing = _load_json(receipt_path)
        if existing != immutable_payload:
            raise RuntimeError(f"QUALITY_EXTENSION_IMMUTABLE_RECEIPT_COLLISION:{receipt_path.name}")
    else:
        _stable_json_write(receipt_path, immutable_payload)
    bound_payload = dict(immutable_payload)
    bound_payload["receipt_ref"] = _safe_relative(project_root, receipt_path)
    bound_payload["receipt_sha256"] = _sha256_bytes(receipt_path.read_bytes())
    state_payload = dict(bound_payload)
    state_payload["generated_at"] = _utc_now()
    state_path = project_root / "工程元数据/QUALITY_REVIEW_STATE.json"
    _stable_json_write(state_path, state_payload)
    return QualityExtensionResult("BLOCKED" if blockers else "PASS", tuple(dict.fromkeys(blockers)), tuple(dict.fromkeys(warnings)), bound_payload)


def validate_quality_extension_evidence(*, project_root: Path, candidate_paths: Iterable[Path], payload: dict[str, Any] | None) -> list[str]:
    chapters = _load_chapters(candidate_paths)
    if not chapters: return []
    if not isinstance(payload, dict): return ["QUALITY_EXTENSION_RESULT_MISSING"]
    reasons: list[str] = []
    if payload.get("status") != "PASS": reasons.append("QUALITY_EXTENSION_NOT_PASS")
    if payload.get("range") != _chapter_range_name(chapters): reasons.append("QUALITY_EXTENSION_RANGE_MISMATCH")
    if payload.get("chapter_sha256") != {chapter.chapter: chapter.raw_sha256 for chapter in chapters}: reasons.append("QUALITY_EXTENSION_CHAPTER_SHA_MISMATCH")
    title_evidence = payload.get("chapter_title_gate")
    title_gate_required = payload.get("chapter_title_gate_required") is True
    if not isinstance(title_evidence, dict):
        if title_gate_required:
            reasons.append("QUALITY_EXTENSION_EVIDENCE_MISSING:chapter_title_gate")
    elif title_evidence.get("result") == "NOT_APPLICABLE":
        if title_evidence.get("ref") is not None or title_evidence.get("sha256") is not None:
            reasons.append("QUALITY_EXTENSION_EVIDENCE_INVALID:chapter_title_gate_not_applicable")
    else:
        ref = title_evidence.get("ref")
        if not isinstance(ref, str) or ref.startswith("/") or ".." in Path(ref).parts:
            reasons.append("QUALITY_EXTENSION_EVIDENCE_REF_INVALID:chapter_title_gate")
        else:
            path = project_root / ref
            if not path.is_file() or _sha256_bytes(path.read_bytes()) != title_evidence.get("sha256"):
                reasons.append("QUALITY_EXTENSION_EVIDENCE_SHA_MISMATCH:chapter_title_gate")
            elif title_evidence.get("result") != "PASS":
                reasons.append("CHAPTER_TITLE_GATE_NOT_PASS")
    evidence = payload.get("ai_texture_scan")
    if not isinstance(evidence, dict):
        reasons.append("QUALITY_EXTENSION_EVIDENCE_MISSING:ai_texture_scan")
    else:
        ref = evidence.get("ref")
        if not isinstance(ref, str) or ref.startswith("/") or ".." in Path(ref).parts:
            reasons.append("QUALITY_EXTENSION_EVIDENCE_REF_INVALID:ai_texture_scan")
        else:
            path = project_root / ref
            if not path.is_file() or _sha256_bytes(path.read_bytes()) != evidence.get("sha256"):
                reasons.append("QUALITY_EXTENSION_EVIDENCE_SHA_MISMATCH:ai_texture_scan")
    isolated = payload.get("isolated_review")
    if isinstance(isolated, dict) and isolated.get("required"):
        evidence = isolated.get("evidence")
        if not isinstance(evidence, dict) or evidence.get("result") != "PASS":
            reasons.append("ISOLATED_REVIEW_PASS_EVIDENCE_MISSING")
        else:
            ref = evidence.get("ref")
            if not isinstance(ref, str) or ref.startswith("/") or ".." in Path(ref).parts:
                reasons.append("ISOLATED_REVIEW_EVIDENCE_REF_INVALID")
            else:
                path = project_root / ref
                if not path.is_file() or _sha256_bytes(path.read_bytes()) != evidence.get("sha256"):
                    reasons.append("ISOLATED_REVIEW_EVIDENCE_SHA_MISMATCH")
            if evidence.get("fallback") is True:
                authorization_ref = evidence.get("owner_authorization_ref")
                authorization_sha = evidence.get("owner_authorization_sha256")
                if not isinstance(authorization_ref, str) or authorization_ref.startswith("/") or ".." in Path(authorization_ref).parts:
                    reasons.append("WEB_ISOLATED_REVIEW_AUTHORIZATION_REF_INVALID")
                else:
                    authorization_path = project_root / authorization_ref
                    if (
                        not authorization_path.is_file()
                        or not isinstance(authorization_sha, str)
                        or _sha256_bytes(authorization_path.read_bytes()) != authorization_sha
                    ):
                        reasons.append("WEB_ISOLATED_REVIEW_AUTHORIZATION_SHA_MISMATCH")
    compliance = payload.get("project_requirements_compliance")
    requirements = payload.get("project_requirements") or {}
    if requirements.get("enabled") and not requirements.get("is_empty"):
        if not isinstance(compliance, dict):
            reasons.append("PROJECT_REQUIREMENTS_COMPLIANCE_EVIDENCE_MISSING")
        else:
            ref = compliance.get("ref")
            if not isinstance(ref, str) or ref.startswith("/") or ".." in Path(ref).parts:
                reasons.append("PROJECT_REQUIREMENTS_COMPLIANCE_EVIDENCE_REF_INVALID")
            else:
                path = project_root / ref
                if not path.is_file() or _sha256_bytes(path.read_bytes()) != compliance.get("sha256"):
                    reasons.append("PROJECT_REQUIREMENTS_COMPLIANCE_EVIDENCE_SHA_MISMATCH")
    return list(dict.fromkeys(reasons))


def attach_quality_extension_to_status(status: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    bound = dict(status)
    bound["quality_extension_results"] = payload
    bound["fingerprint"] = _canonical_sha256({"base_fingerprint": status.get("fingerprint"), "quality_extension_results": payload})
    return bound
