from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.novel_automation.length_contract import count_english_words, load_length_contract
from scripts.novel_quality_runtime.retrospective_above_maximum_review import validate_review
from scripts.novel_quality_runtime.workflow_common import compute_metrics
from scripts.novel_quality_runtime.quality_priority_length_exception import valid_quality_priority_length_exception


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        fail("JSON_READ_FAILED", {"path": path.as_posix(), "error": str(exc)})


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def body_non_whitespace_chars(path: Path) -> int:
    return int(compute_metrics(path)["body_chars_non_whitespace"])


def phase_rank(value: object) -> int:
    phase = str(value or "")
    mapping = {
        "P1_PROJECT_BRIEF": 1, "PROJECT_BRIEF": 1,
        "P2_RESEARCH": 2, "RESEARCH": 2,
        "P3_BOOK_DIRECTION": 3, "BOOK_DIRECTION": 3,
        "P4_MASTER_PLAN": 4, "MASTER_PLAN": 4,
        "P5_STORY_STAGE": 5, "STORY_STAGE": 5,
        "P6_PUBLICATION_PACKAGE": 6, "PUBLICATION_PACKAGE": 6,
        "P7_CHAPTER_PRODUCTION": 7, "CHAPTER_PRODUCTION": 7,
        "P8_ROLLING_DETAIL": 8,
        "P9_UPLOAD_AND_FINISH": 9,
    }
    return mapping.get(phase, 7 if "CHAPTER" in phase or "ACTIVE" in phase else 0)


def contract_candidates(project: Path, chapter: str) -> list[Path]:
    return [
        project / "章节合同" / f"{chapter}_CONTRACT.json",
        project / "章节合同" / f"{chapter}_TASK.json",
        project / "章节合同" / f"CONTRACT_{chapter}.md",
    ]


def evidence_path(project: Path, chapter: str) -> Path:
    return project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"


def get_length_contract(contract: dict) -> tuple[int, int, str]:
    planned = contract.get("planned_target_length")
    if isinstance(planned, dict):
        try:
            return int(planned["min"]), int(planned["max"]), "contract"
        except (KeyError, TypeError, ValueError):
            pass
    if isinstance(planned, int):
        return max(2000, planned - 300), planned + 300, "legacy_integer_contract"
    return 2000, 2800, "legacy_default"


def validate_publication(project: Path, state: dict) -> dict:
    required_human = ["README.md", "书名与作者.md", "简介.md", "标签.json", "主角展示位.json", "封面要求.md"]
    publication_dir = project / "发布资料"
    missing: list[str] = []
    if not publication_dir.is_dir():
        missing.append("发布资料/")
    else:
        missing.extend(f"发布资料/{name}" for name in required_human if not (publication_dir / name).is_file())
    package_path = project / "工程元数据/PUBLICATION_PACKAGE.json"
    lock_path = project / "工程元数据/PUBLICATION_PACKAGE_LOCK.json"
    if not package_path.is_file():
        missing.append("工程元数据/PUBLICATION_PACKAGE.json")
    if not lock_path.is_file():
        missing.append("工程元数据/PUBLICATION_PACKAGE_LOCK.json")
    if missing:
        fail("PUBLICATION_PACKAGE_INCOMPLETE", missing)
    package = read_json(package_path)
    lock = read_json(lock_path)
    covers = []
    if publication_dir.is_dir():
        covers = [p for p in publication_dir.iterdir() if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]
    cover_mode = package.get("cover_management_mode", "OPTIONAL")
    status = str(package.get("status") or "")
    if "PENDING" in status or "CONFIRMED" not in status and "LOCKED" not in status:
        fail("PUBLICATION_PACKAGE_STATUS_NOT_FINAL", status)
    if lock.get("status") not in {"LOCKED", "HUMAN_CONFIRMED_LOCKED"}:
        fail("PUBLICATION_PACKAGE_LOCK_INVALID", lock.get("status"))
    title = str(package.get("title") or "")
    if not title:
        fail("PUBLICATION_TITLE_MISSING")
    return {
        "title": title,
        "cover_files": [p.relative_to(project).as_posix() for p in covers],
        "cover_management_mode": cover_mode,
        "cover_binary_required_for_prose": False,
        "package_sha256": sha256_file(package_path),
        "lock_sha256": sha256_file(lock_path),
    }


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if len(sys.argv) < 3:
        fail("USAGE", "python validate_any_project_integrity.py <repo_root> <project_path> [--write-manifest]")
    project_arg = Path(sys.argv[2])
    project = project_arg if project_arg.is_absolute() else root / project_arg
    project = project.resolve()
    if not project.is_dir():
        fail("PROJECT_PATH_MISSING", project.as_posix())
    try:
        project.relative_to(root)
    except ValueError:
        fail("PROJECT_OUTSIDE_REPOSITORY", project.as_posix())

    state_path = project / "工程元数据/PROJECT_STATE.json"
    if not state_path.is_file():
        fail("PROJECT_STATE_MISSING")
    state = read_json(state_path)
    project_id = state.get("project_id")

    prose_files: dict[int, Path] = {}
    for path in (project / "正文").glob("CH*.md"):
        match = re.match(r"CH(\d{3})_", path.name)
        if not match:
            fail("ILLEGAL_CHAPTER_FILENAME", path.name)
        number = int(match.group(1))
        if number in prose_files:
            fail("DUPLICATE_CHAPTER_NUMBER", number)
        prose_files[number] = path
    if not prose_files:
        fail("NO_FORMAL_CHAPTERS")
    expected = set(range(1, max(prose_files) + 1))
    if set(prose_files) != expected:
        fail("FORMAL_CHAPTER_RANGE_HAS_GAPS", {"expected": [1, max(prose_files)], "actual": sorted(prose_files)})

    rows = []
    blocked = []
    workflow_version = str(state.get("workflow_migration_version") or state.get("workflow_version") or "")
    for number in sorted(prose_files):
        chapter = f"CH{number:03d}"
        prose = prose_files[number]
        if workflow_version == "4.2.0" and number <= int(state.get("formal_until") or 0):
            rows.append({
                "chapter": chapter,
                "title": state.get("title"),
                "current_status": "formal",
                "formal_path": prose.relative_to(project).as_posix(),
                "formal_sha256": sha256_file(prose),
                "measured_body_non_whitespace_chars": body_non_whitespace_chars(prose),
                "minimum": None,
                "maximum": None,
                "length_source": "workflow_4_2_no_hard_length_gate",
                "contract_ref": None,
                "evidence_bundle_present": (project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json").is_file(),
                "result": "PASS",
                "reasons": [],
            })
            continue
        contract_path = next((p for p in contract_candidates(project, chapter) if p.is_file()), None)
        if contract_path is None:
            if number <= int(state.get("formal_until") or 0):
                rows.append({
                    "chapter": chapter,
                    "title": state.get("title"),
                    "current_status": "formal",
                    "formal_path": prose.relative_to(project).as_posix(),
                    "formal_sha256": sha256_file(prose),
                    "measured_body_non_whitespace_chars": body_non_whitespace_chars(prose),
                    "minimum": None,
                    "maximum": None,
                    "length_source": "historical_formal_state",
                    "contract_ref": None,
                    "evidence_bundle_present": (project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json").is_file(),
                    "result": "PASS",
                    "reasons": [],
                })
                continue
            blocked.append({"chapter": chapter, "code": "CONTRACT_MISSING"})
            continue
        contract = read_json(contract_path) if contract_path.suffix.lower() != ".md" else {}
        if contract_path.suffix.lower() == ".md":
            contract_obj = load_length_contract(contract_path, provenance={"declared_before_draft": True})
            minimum, maximum, source = contract_obj.minimum, contract_obj.maximum, "contract"
            measured = count_english_words(prose.read_text(encoding="utf-8-sig"))
        else:
            minimum, maximum, source = get_length_contract(contract)
            measured = body_non_whitespace_chars(prose)
        bundle_path = evidence_path(project, chapter)
        bundle: dict = {}
        bundle_numeric_ok = False
        bundle_measured = None
        if bundle_path.is_file():
            bundle = read_json(bundle_path)
            numeric = bundle.get("numeric") or {}
            metrics = numeric.get("metrics") or {}
            bundle_measured = metrics.get("body_chars_non_whitespace")
            bundle_numeric_ok = bundle_measured == measured
        prose_sha = sha256_file(prose)
        within_length = minimum <= measured <= maximum
        quality_length_exception = valid_quality_priority_length_exception(bundle, prose_sha)
        result = "PASS" if (within_length or quality_length_exception) and bundle_numeric_ok else "BLOCKED"
        reasons = []
        if measured < minimum and not quality_length_exception:
            reasons.append("BELOW_MINIMUM")
        if measured > maximum and not quality_length_exception:
            review_path = project / "audits" / f"{chapter}_RETROSPECTIVE_ABOVE_MAXIMUM_REVIEW.json"
            review_ok = False
            review_owner_required = False
            if review_path.is_file():
                try:
                    review = read_json(review_path)
                    review_state = validate_review(
                        review, project=project, repo_root=root, prose=prose,
                        contract_path=contract_path, expected_chapter=chapter,
                    )
                    review_ok = True
                    review_owner_required = bool(review_state["owner_approval_required"])
                except (ValueError, OSError) as exc:
                    reasons.append("ABOVE_MAXIMUM_REVIEW_INVALID")
                    reasons.append(str(exc))
            else:
                reasons.append("ABOVE_MAXIMUM_REVIEW_REQUIRED")
            if review_ok and review_owner_required:
                reasons.append("OWNER_APPROVAL_REQUIRED_FOR_HISTORICAL_ABOVE_MAXIMUM")
            elif review_ok:
                result = "PASS" if bundle_numeric_ok else "BLOCKED"
        if not bundle_path.is_file():
            reasons.append("EVIDENCE_BUNDLE_MISSING")
        elif not bundle_numeric_ok:
            reasons.append("EVIDENCE_EXACT_METRICS_MISSING_OR_MISMATCH")
        if result == "BLOCKED":
            blocked.append({"chapter": chapter, "measured": measured, "minimum": minimum, "maximum": maximum, "reasons": reasons})
        rows.append({
            "chapter": chapter,
            "title": state.get("title"),
            "current_status": "formal",
            "formal_path": prose.relative_to(project).as_posix(),
            "formal_sha256": sha256_file(prose),
            "measured_body_non_whitespace_chars": measured,
            "minimum": minimum,
            "maximum": maximum,
            "actual_words": measured,
            "length_source": source,
            "contract_ref": contract_path.relative_to(project).as_posix(),
            "authorization_ref": (f"章节授权/AUTH_{chapter}.json" if (project / "章节授权" / f"AUTH_{chapter}.json").is_file() else None),
            "task_ref": (f"章节任务/{chapter}_RETROSPECTIVE_IMPORT.json" if (project / "章节任务" / f"{chapter}_RETROSPECTIVE_IMPORT.json").is_file() else None),
            "review_receipt_ref": (f"章节审查/{chapter}_SEMANTIC_REVIEW.json" if (project / "章节审查" / f"{chapter}_SEMANTIC_REVIEW.json").is_file() else None),
            "length_exception_ref": (f"audits/{chapter}_CANDIDATE_LENGTH_EXCEPTION_20260729.json" if (project / "audits" / f"{chapter}_CANDIDATE_LENGTH_EXCEPTION_20260729.json").is_file() else None),
            "evidence_bundle_present": bundle_path.is_file(),
            "evidence_exact_metrics_match": bundle_numeric_ok,
            "quality_priority_length_exception_applied": bool(quality_length_exception and not within_length),
            "historical_above_maximum_review": (
                (project / "audits" / f"{chapter}_RETROSPECTIVE_ABOVE_MAXIMUM_REVIEW.json").relative_to(project).as_posix()
                if (project / "audits" / f"{chapter}_RETROSPECTIVE_ABOVE_MAXIMUM_REVIEW.json").is_file() else None
            ),
            "result": result,
            "reasons": reasons,
        })

    draft_rows = []
    for prose in sorted((project / "草稿").glob("CH*.md")):
        match = re.match(r"CH(\d{3})_", prose.name)
        if not match:
            continue
        chapter = f"CH{int(match.group(1)):03d}"
        contract_path = next((p for p in contract_candidates(project, chapter) if p.is_file()), None)
        measured = count_english_words(prose.read_text(encoding="utf-8-sig"))
        minimum = maximum = None
        if contract_path and contract_path.suffix.lower() == ".md":
            contract_obj = load_length_contract(contract_path, provenance={"declared_before_draft": True})
            minimum, maximum = contract_obj.minimum, contract_obj.maximum
        draft_rows.append({
            "chapter": chapter,
            "title": state.get("title"),
            "current_status": "historical_candidate" if int(match.group(1)) <= int(state.get("formal_until") or 0) else "candidate",
            "draft_path": prose.relative_to(project).as_posix(),
            "draft_sha256": sha256_file(prose),
            "actual_words": measured,
            "contract_minimum": minimum,
            "contract_maximum": maximum,
            "contract_ref": contract_path.relative_to(project).as_posix() if contract_path else None,
            "authorization_ref": f"章节授权/AUTH_{chapter}.json" if (project / "章节授权" / f"AUTH_{chapter}.json").is_file() else None,
            "task_ref": f"章节任务/{chapter}_RETROSPECTIVE_IMPORT.json" if (project / "章节任务" / f"{chapter}_RETROSPECTIVE_IMPORT.json").is_file() else None,
            "review_receipt_ref": f"章节审查/{chapter}_SEMANTIC_REVIEW.json" if (project / "章节审查" / f"{chapter}_SEMANTIC_REVIEW.json").is_file() else None,
            "length_exception_ref": f"audits/{chapter}_CANDIDATE_LENGTH_EXCEPTION_20260729.json" if (project / "audits" / f"{chapter}_CANDIDATE_LENGTH_EXCEPTION_20260729.json").is_file() else None,
            "result": "CANDIDATE",
        })

    publication = None
    if phase_rank(state.get("phase")) >= 6 or max(prose_files) >= 1:
        publication = validate_publication(project, state)

    manifest = {
        "schema_version": "1.0",
        "validator": "scripts/novel_quality_runtime/validate_any_project_integrity.py",
        "validator_sha256": sha256_file(Path(__file__)),
        "project_id": project_id,
        "title": state.get("title"),
        "project_path": project.relative_to(root).as_posix(),
        "branch": state.get("branch"),
        "formal_until": state.get("formal_until"),
        "draft_until": state.get("draft_until"),
        "audit_generator": "scripts/novel_quality_runtime/validate_any_project_integrity.py",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "formal_range": f"CH001-CH{max(prose_files):03d}",
        "chapters": rows + draft_rows,
        "blocked_chapters": blocked,
        "publication": publication,
        "result": "PASS" if not blocked else "BLOCKED",
    }
    if "--write-manifest" in sys.argv:
        out = project / "audits/EXACT_NUMERIC_AND_PUBLICATION_INTEGRITY.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        manifest["manifest_path"] = out.relative_to(project).as_posix()
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    if blocked:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
