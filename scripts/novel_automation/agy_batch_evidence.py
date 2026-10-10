"""Validate the actual 4.2 evidence model without reviving dual-endpoint artifacts."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .agy_batch_intake import configure_reviewer
from .isolated_review import _METADATA_BINDING_KEYS, _calibration_receipt, _validate_isolated_payload
from .quality_extension_common import _canonical_sha256, _load_chapters
from .server_batch_intake import _validate_human_review_briefing, _validate_confirmation_actor


def validate_formal_batches(project: Path, formal_until: int, *, committed_evidence_only: bool = False) -> list[str]:
    errors: list[str] = []
    if formal_until % 5:
        return ["FORMAL_RANGE_NOT_FIVE_CHAPTER_BOUNDARY"]
    root = Path(__file__).resolve().parents[2]
    if committed_evidence_only:
        if not formal_until:
            return []
        from .agy_calibration_archive import verify_formal_calibration_archive
        reasons, calibration = verify_formal_calibration_archive(project, root)
    else:
        configure_reviewer()
        import os
        reasons, calibration = _calibration_receipt(os.environ["NOVEL_ISOLATED_REVIEW_COMMAND"])
    if reasons:
        return reasons

    def read(ref: str) -> dict:
        if not ref or Path(ref).is_absolute() or ".." in Path(ref).parts:
            raise ValueError(f"UNSAFE_EVIDENCE_REF:{ref}")
        path = project / ref
        if path.is_symlink() or not path.resolve().is_relative_to(project.resolve()):
            raise ValueError(f"UNSAFE_EVIDENCE_PATH:{ref}")
        value = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(value, dict):
            raise ValueError(f"EVIDENCE_OBJECT_REQUIRED:{ref}")
        return value

    def sha(ref: str) -> str:
        read(ref)  # also validate containment before reading raw bytes
        return hashlib.sha256((project / ref).read_bytes()).hexdigest()

    policy_sha = hashlib.sha256((root / "workflow/current/ISOLATED_AGY_REVIEW_POLICY.json").read_bytes()).hexdigest()
    runtime_sha = _canonical_sha256({
        ref: hashlib.sha256((root / ref).read_bytes()).hexdigest()
        for ref in (
            "scripts/novel_automation/isolated_review.py",
            "scripts/novel_quality_runtime/isolated_agy_cli.py",
            "scripts/novel_quality_runtime/agy_isolated_process.py",
        )
    })
    for first in range(1, formal_until + 1, 5):
        last = first + 4
        scope = f"CH{first:03d}_CH{last:03d}"
        try:
            paths = []
            for number in range(first, last + 1):
                matches = list((project / "正文").glob(f"CH{number:03d}_*.md"))
                if len(matches) != 1 or matches[0].is_symlink():
                    raise ValueError(f"FORMAL_CHAPTER_PATH_INVALID:CH{number:03d}")
                paths.append(matches[0])
            chapters = _load_chapters(paths)
            hashes = {chapter.chapter: chapter.raw_sha256 for chapter in chapters}
            review_refs = set()
            audit_refs = set()
            for chapter in chapters:
                bundle = read(f"evidence/{chapter.chapter}/CHAPTER_EVIDENCE_BUNDLE.json")
                if (bundle.get("schema_version") != "4.2" or bundle.get("result") != "PASS"
                        or bundle.get("chapter") != chapter.chapter
                        or bundle.get("formal_ref") != chapter.path.relative_to(project).as_posix()
                        or bundle.get("formal_utf8_sha256") != chapter.raw_sha256):
                    raise ValueError(f"BATCH_CHAPTER_BUNDLE_INVALID:{chapter.chapter}")
                for field in ("server_batch_review", "server_chapter_review"):
                    if sha(bundle.get(field + "_ref", "")) != bundle.get(field + "_sha256"):
                        raise ValueError(f"BATCH_EVIDENCE_HASH_MISMATCH:{chapter.chapter}:{field}")
                row = read(bundle["server_chapter_review_ref"])
                if (row.get("result") != "PASS" or row.get("formal_utf8_sha256") != chapter.raw_sha256
                        or row.get("chapter") != chapter.chapter or row.get("author_self_check", {}).get("result") != "PASS"
                        or row.get("machine_check") != "PASS" or row.get("isolated_review") != "PASS"):
                    raise ValueError(f"SERVER_CHAPTER_PASS_INVALID:{chapter.chapter}")
                review_refs.add(bundle["server_batch_review_ref"])
                audit_ref = bundle.get("batch_audit_ref", "")
                if sha(audit_ref) != bundle.get("batch_audit_sha256"):
                    raise ValueError(f"BATCH_AUDIT_HASH_MISMATCH:{chapter.chapter}")
                audit_refs.add(audit_ref)
            if len(review_refs) != 1:
                raise ValueError("FIVE_CHAPTER_REVIEW_REF_MISMATCH")
            review_ref = review_refs.pop()
            payload = read(review_ref)
            if payload.get("chapter_sha256") != hashes or payload.get("range") != scope:
                raise ValueError("INDEPENDENT_REVIEW_FORMAL_HASH_MISMATCH")
            errors.extend(_validate_isolated_payload(
                payload=payload, metadata={key: payload.get(key) for key in _METADATA_BINDING_KEYS},
                calibration=calibration, four_zero_project=True,
            ))
            if payload.get("result") != "PASS":
                raise ValueError("INDEPENDENT_REVIEW_NOT_PASS")
            # 4.2.1 preserves immutable historical formal evidence without retroactive rebaseline.
            if not committed_evidence_only and (
                payload.get("review_policy_sha256") != policy_sha or payload.get("review_runtime_sha256") != runtime_sha
            ):
                raise ValueError("FORMAL_REVIEW_POLICY_OR_RUNTIME_STALE_REBASELINE_REQUIRED")
            if len(audit_refs) != 1:
                raise ValueError("FIVE_CHAPTER_BATCH_AUDIT_REF_MISMATCH")
            audit = read(audit_refs.pop())
            if (audit.get("result") != "PASS" or audit.get("machine_check") != "PASS"
                    or audit.get("range") != scope or audit.get("chapter_sha256") != hashes
                    or (audit.get("isolated_review") or {}).get("ref") != review_ref
                    or (audit.get("isolated_review") or {}).get("sha256") != sha(review_ref)):
                raise ValueError("BATCH_AUDIT_INVALID")
            stage_ref = audit.get("pre_review_story_stage_ref", "")
            stage = read(stage_ref)
            if sha(stage_ref) != audit.get("pre_review_story_stage_sha256"):
                raise ValueError("BATCH_PRE_REVIEW_STORY_STAGE_CHANGED")
            triggers = []
            if last % 20 == 0:
                triggers.append("TWENTY_CHAPTER_BOUNDARY")
            if last >= 10 and int((stage.get("chapter_range") or {}).get("to", 0)) == last:
                triggers.append("STORY_STAGE_END")
            cross = audit.get("cross_window_review") or {}
            if cross.get("triggers") != triggers:
                raise ValueError("CROSS_WINDOW_TRIGGER_MISMATCH")
            if not triggers:
                if cross.get("result") != "NOT_DUE":
                    raise ValueError("CROSS_WINDOW_NOT_DUE_RESULT_INVALID")
            else:
                expected_scope = f"CH{max(1, last - 19):03d}_CH{last:03d}"
                evidence = cross.get("evidence") or {}
                if (cross.get("result") != "PASS" or cross.get("reasons")
                        or cross.get("range") != expected_scope or evidence.get("result") != "PASS"
                        or sha(evidence.get("ref", "")) != evidence.get("sha256")):
                    raise ValueError("DUE_CROSS_WINDOW_REVIEW_MISSING_OR_INVALID")
                cross_payload = read(evidence["ref"])
                cross_hashes = {}
                for number in range(max(1, last - 19), last + 1):
                    matches = list((project / "正文").glob(f"CH{number:03d}_*.md"))
                    if len(matches) != 1 or matches[0].is_symlink():
                        raise ValueError("CROSS_WINDOW_FORMAL_CHAPTER_INVALID")
                    cross_hashes[f"CH{number:03d}"] = hashlib.sha256(matches[0].read_bytes()).hexdigest()
                if (cross_payload.get("result") != "PASS" or cross_payload.get("range") != expected_scope
                        or cross_payload.get("chapter_sha256") != cross_hashes
                        or cross_payload.get("review_reason") != f"CROSS_WINDOW_{expected_scope}_EDITABLE_{scope}_{'_'.join(triggers)}"):
                    raise ValueError("CROSS_WINDOW_REVIEW_BINDING_INVALID")
                if not committed_evidence_only and (
                    cross_payload.get("review_policy_sha256") != policy_sha
                    or cross_payload.get("review_runtime_sha256") != runtime_sha
                ):
                    raise ValueError("CROSS_WINDOW_REVIEW_BINDING_INVALID")
                errors.extend(_validate_isolated_payload(
                    payload=cross_payload, metadata={key: cross_payload.get(key) for key in _METADATA_BINDING_KEYS},
                    calibration=calibration, four_zero_project=True))
            approval = read(f"audits/HUMAN_BATCH_APPROVAL_{scope}.json")
            confirmation = approval.get("user_confirmation") or {}
            if (approval.get("result") != "APPROVED" or approval.get("batch_range") != scope
                    or approval.get("chapter_sha256") != hashes
                    or confirmation.get("result") != "APPROVED" or confirmation.get("explicit") is not True
                    or confirmation.get("review_package_displayed_before_confirmation") is not True
                    or not str(confirmation.get("confirmation_text") or "").strip()):
                raise ValueError("FORMAL_BATCH_HUMAN_APPROVAL_INVALID")
            _validate_confirmation_actor(confirmation, project)
            _validate_human_review_briefing(briefing=approval.get("briefing") or {}, project_root=project, batch_range=scope)
        except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
            errors.append(f"FORMAL_BATCH_EVIDENCE_INVALID:{scope}:{exc}")
    return list(dict.fromkeys(errors))
