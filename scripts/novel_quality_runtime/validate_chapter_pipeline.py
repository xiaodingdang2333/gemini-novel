from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.novel_quality_runtime.quality_priority_length_exception import valid_quality_priority_length_exception
from scripts.novel_automation.git_review_receipt import REQUIRED_DIMENSIONS, load_and_validate_receipt
from scripts.novel_automation.quality_extensions import validate_quality_extension_evidence
from scripts.novel_automation.workflow_400_cycle import effective_workflow_version, is_four_zero
from scripts.novel_automation.semantic_evidence import validate_fact_delta
from scripts.novel_quality_runtime.reader_experience import validate_chapter_reader_experience_binding
from scripts.novel_quality_runtime.review_evidence import (
    ReviewEvidenceError,
    parse_range,
    validate_due_review_binding,
    validate_range_review,
)
from scripts.novel_quality_runtime.workflow_common import (
    active_project_record,
    canonical_sha256,
    compute_metrics,
    load_version,
    read_json,
    sha256_file,
)
from scripts.novel_automation.historical_contract_hash import accepts_historical_contract_hash
from scripts.novel_automation.status import title_only_formal_sha_compatible

OLD_PATTERNS = [
    "P0_DIALOGUE_VISUAL_CH*.json", "P0_SEMANTIC_SURFACE_CH*.json",
    "CREATIVE_CRAFT_DEGRADATION_CH*.json", "CREATIVE_CRAFT_REVIEW_CH*.json",
    "STRONG_QA_CH*.json", "SOURCE_CONTAMINATION_RANGE_CH001_CH*.json",
    "HOLISTIC_READY_CH001_CH*.json", "CONTRACT_PREWRITE_VALIDATION_CH*.json",
    "PREWRITE_CH*_MACHINE_VALIDATION*.json",
]


def fail(code: str, detail: object = None) -> None:
    payload = {"result": "BLOCKED", "code": code}
    if detail is not None:
        payload["detail"] = detail
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(1)


def normalized(value: object) -> str:
    return re.sub(r"\s+", "", str(value or "")).strip("。；;，, ")


def parse_plan_chapters(path: Path) -> dict[int, dict[str, object]]:
    rows: dict[int, dict[str, object]] = {}
    pattern = re.compile(r"CH(\d{3})(?:｜(\d+)[—-](\d+)(?:字|个中文字符))?[^：:]*[：:]\s*(.+)$")
    fallback = re.compile(r"CH(\d{3})[^：:]*[：:]\s*(.+)$")
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = pattern.search(line)
        if match:
            rows[int(match.group(1))] = {
                "summary": match.group(4).strip(),
                "min": int(match.group(2)) if match.group(2) else None,
                "max": int(match.group(3)) if match.group(3) else None,
            }
            continue
        match = fallback.search(line)
        if match:
            rows[int(match.group(1))] = {"summary": match.group(2).strip(), "min": None, "max": None}
    return rows


def require_fields(payload: dict[str, Any], fields: list[str], code: str, chapter: str) -> None:
    missing = [field for field in fields if field not in payload]
    if missing:
        fail(code, {"chapter": chapter, "missing": missing})


def validate_planned_summary_context(contract: dict[str, Any], chapter: str) -> None:
    # planned_chapter_summary is writer-facing semantic context.
    # CHAPTER_PIPELINE binds the immutable volume plan, chapter id,
    # story stage, exact length range and prewrite authorization.
    # It does not require a text-identity copy of Markdown plan prose.
    if not str(contract.get("planned_chapter_summary") or "").strip():
        fail("CURRENT_TASK_SUMMARY_MISSING", chapter)


def valid_length(metrics: dict[str, Any], length: dict[str, Any], bundle: dict[str, Any], prose_sha: str) -> bool:
    try:
        minimum = int(length["min"])
        maximum = int(length["max"])
    except (KeyError, TypeError, ValueError):
        fail("LENGTH_CONTRACT_INVALID", length)
    body_chars = int(metrics["body_chars_non_whitespace"])
    if minimum <= body_chars <= maximum:
        return True
    return valid_quality_priority_length_exception(bundle, prose_sha)


def current_start_chapter(state: dict[str, Any]) -> int:
    boundary = state.get("migration_boundary") or {}
    match = re.fullmatch(r"CH(\d{3})", str(boundary.get("first_current_workflow_chapter") or ""))
    return int(match.group(1)) if match else 1


def stage_volume_end(project: Path, stage: dict[str, Any]) -> int:
    volume_id = str(stage.get("volume_id") or "")
    endings: list[int] = []
    for path in (project / "L2_故事阶段").glob(f"{volume_id}_STAGE*.json"):
        item = read_json(path)
        endings.append(int((item.get("chapter_range") or {}).get("to", 0) or 0))
    return max(endings) if endings else 0


def expected_due_reviews(project: Path, number: int, stage: dict[str, Any]) -> list[str]:
    expected: list[str] = []
    if number % 5 == 0:
        expected.append("SMALL_REVIEW")
    if number == stage_volume_end(project, stage):
        expected.append("VOLUME_DEEP_REVIEW")
    if number % 100 == 0:
        expected.append("GLOBAL_REVIEW")
    return expected


def validate_due_reviews(
    project: Path,
    project_id: str,
    number: int,
    stage: dict[str, Any],
    transaction: dict[str, Any],
    chapter: str,
    project_workflow_version: str,
) -> None:
    recorded = transaction.get("due_cycle_reviews")
    if project_workflow_version in {"4.0.0", "4.1.0", "4.2.0"}:
        if recorded != {}:
            fail("FOUR_ZERO_LEGACY_DUE_CYCLE_REVIEW_FORBIDDEN", chapter)
        return
    expected = expected_due_reviews(project, number, stage)
    if not isinstance(recorded, dict):
        fail("DUE_CYCLE_REVIEWS_INVALID", chapter)
    unexpected = sorted(set(recorded) - set(expected))
    if unexpected:
        fail("UNEXPECTED_CYCLE_REVIEW_RECORDED", {"chapter": chapter, "unexpected": unexpected})
    for name in expected:
        binding = recorded.get(name)
        if not isinstance(binding, dict):
            fail("DUE_CYCLE_REVIEW_MISSING_OR_FAILED", {"chapter": chapter, "review": name})
        try:
            validate_due_review_binding(
                project=project,
                project_id=project_id,
                number=number,
                stage=stage,
                review_name=name,
                binding=binding,
            )
        except ReviewEvidenceError as exc:
            fail("DUE_CYCLE_REVIEW_INVALID", {"chapter": chapter, "review": name, "error": str(exc)})


def normalized_migration_snapshot_allowed(
    *,
    project: Path,
    transaction_path: Path,
    transaction: dict[str, Any],
    chapter: str,
    project_id: str,
    ref: str,
    snapshot_path: Path,
) -> bool:
    note = str(transaction.get("migration_note") or "")
    if not note.startswith("Compatibility transaction generated") or not ref.endswith("_AFTER_MIGRATION.json"):
        return False
    try:
        snapshot = read_json(snapshot_path)
    except Exception:
        return False
    if not all([
        snapshot.get("migration_normalized_after") is True,
        snapshot.get("project_id") == project_id,
        snapshot.get("chapter") == chapter,
    ]):
        return False
    expected = {
        "chapter": chapter,
        "transaction_ref": transaction_path.relative_to(project).as_posix(),
        "transaction_sha256": sha256_file(transaction_path),
        "historical_state_after_sha256": str(transaction.get("state_after_sha256") or ""),
        "normalized_state_after_ref": ref,
        "normalized_state_after_sha256": sha256_file(snapshot_path),
        "migration_normalized_after": True,
    }
    for receipt_path in sorted((project / "audits").glob("WORKFLOW_MIGRATION_*_TO_*.json")):
        try:
            receipt = read_json(receipt_path)
        except Exception:
            continue
        if receipt.get("result") == "PASS" and expected in (receipt.get("historical_normalized_snapshot_bindings") or []):
            return True
    return False


def validate_transaction_snapshots(
    *, project: Path, transaction_path: Path, transaction: dict[str, Any], chapter: str, project_id: str
) -> None:
    for side in ("before", "after"):
        ref = str(transaction.get(f"state_{side}_ref") or "")
        path = project / ref
        ref_valid = ref.startswith("状态快照/") and path.is_file()
        sha_valid = ref_valid and transaction.get(f"state_{side}_sha256") == sha256_file(path)
        if sha_valid:
            continue
        if side == "after" and ref_valid and normalized_migration_snapshot_allowed(
            project=project,
            transaction_path=transaction_path,
            transaction=transaction,
            chapter=chapter,
            project_id=project_id,
            ref=ref,
            snapshot_path=path,
        ):
            continue
        fail("CURRENT_TRANSACTION_STATE_SNAPSHOT_MISMATCH", {"chapter": chapter, "side": side})


def formal_path(project: Path, chapter: str) -> Path:
    matches = sorted((project / "正文").glob(f"{chapter}_*.md"))
    if len(matches) != 1:
        fail("FORMAL_PROSE_UNIQUE_FAIL", chapter)
    return matches[0]


def validate_contract_and_authorization(
    *,
    project: Path,
    state: dict[str, Any],
    pipeline: dict[str, Any],
    chapter: str,
    number: int,
    contract: dict[str, Any],
    authorization: dict[str, Any],
    actual_contract_sha: str,
    project_workflow_version: str,
    project_ruleset_id: str,
) -> dict[str, Any]:
    require_fields(contract, pipeline["current_chapter_task_required_fields"], "CURRENT_TASK_FIELDS_MISSING", chapter)
    require_fields(authorization, pipeline["current_write_authorization_required_fields"], "CURRENT_AUTHORIZATION_FIELDS_MISSING", chapter)
    if project_workflow_version in {"4.0.0", "4.1.0", "4.2.0"}:
        require_fields(
            authorization,
            pipeline["four_zero_write_authorization_required_fields"],
            "FOUR_ZERO_AUTHORIZATION_MEMORY_FIELDS_MISSING",
            chapter,
        )
    if contract.get("workflow_version") != project_workflow_version or contract.get("effective_ruleset_id") != project_ruleset_id:
        fail("CURRENT_TASK_WORKFLOW_OR_RULESET_MISMATCH", chapter)
    if contract.get("project_id") != state.get("project_id") or contract.get("chapter_id") != chapter or contract.get("planned_chapter_id") != chapter:
        fail("CURRENT_TASK_ID_MISMATCH", chapter)
    if contract.get("master_plan_lock_ref") != "工程元数据/MASTER_PLAN_LOCK.json" or contract.get("plan_alignment_status") != "PASS":
        fail("CURRENT_TASK_PLAN_BINDING_INVALID", chapter)
    volume_ref = str(contract.get("volume_plan_ref") or "")
    stage_ref = str(contract.get("story_stage_ref") or "")
    volume_path = project / volume_ref
    stage_path = project / stage_ref
    if not volume_path.is_file() or not stage_path.is_file():
        fail("CURRENT_TASK_VOLUME_OR_STAGE_REF_MISSING", {"chapter": chapter, "volume": volume_ref, "stage": stage_ref})
    stage = read_json(stage_path)
    rng = stage.get("chapter_range") or {}
    if not int(rng.get("from", 0)) <= number <= int(rng.get("to", 0)):
        fail("CURRENT_TASK_OUTSIDE_STORY_STAGE", {"chapter": chapter, "range": rng})
    experience_errors = validate_chapter_reader_experience_binding(
        contract, stage=stage, project=project, project_id=str(state.get("project_id") or "")
    )
    if experience_errors:
        fail("CURRENT_TASK_READER_EXPERIENCE_INVALID", {"chapter": chapter, "errors": experience_errors})
    plan_row = parse_plan_chapters(volume_path).get(number)
    if not plan_row:
        fail("CURRENT_TASK_CHAPTER_NOT_IN_VOLUME_PLAN", chapter)
    validate_planned_summary_context(contract, chapter)
    target = contract.get("planned_target_length") if isinstance(contract.get("planned_target_length"), dict) else {}
    if target.get("min") != plan_row["min"] or target.get("max") != plan_row["max"]:
        fail("CURRENT_TASK_LENGTH_PLAN_MISMATCH", {"chapter": chapter, "task": target, "plan": plan_row})
    if authorization.get("workflow_version") != project_workflow_version or authorization.get("effective_ruleset_id") != project_ruleset_id:
        fail("CURRENT_AUTHORIZATION_WORKFLOW_OR_RULESET_MISMATCH", chapter)
    if authorization.get("project_id") != state.get("project_id") or authorization.get("chapter") != chapter:
        fail("CURRENT_AUTHORIZATION_ID_MISMATCH", chapter)
    if authorization.get("immutable_contract_ref") != f"章节合同/{chapter}_CONTRACT.json" or authorization.get("volume_plan_ref") != volume_ref or authorization.get("story_stage_ref") != stage_ref:
        fail("CURRENT_AUTHORIZATION_TASK_BINDING_MISMATCH", chapter)
    authorized_state_ref = str(authorization.get("authorized_state_ref") or "")
    authorized_state_path = project / authorized_state_ref
    if not authorized_state_ref.startswith("状态快照/") or not authorized_state_path.is_file() or authorization.get("authorized_state_fingerprint") != sha256_file(authorized_state_path):
        fail("CURRENT_AUTHORIZATION_STATE_SNAPSHOT_MISMATCH", chapter)
    if authorization.get("authorized_contract_sha256") != actual_contract_sha or authorization.get("write_authorized") is not True or authorization.get("result") != "AUTHORIZED":
        fail("CURRENT_AUTHORIZATION_CONTRACT_OR_RESULT_INVALID", chapter)
    return stage



def _legacy_format_only_receipt_compatible(
    *, project: Path, receipt_path: Path, expected_raw_sha256: str
) -> bool:
    """
    Historical schema-3.0 compatibility only.

    The old evidence model bound the raw JSON bytes. Some already-promoted
    receipts were later pretty-printed without semantic changes. Accept that
    historical case only when:
      1. the exact raw blob named by the old bundle exists in Git history; and
      2. that historical JSON and the current JSON are canonically identical.

    This must never authorize a semantic change and is not used by schema 3.1.
    """
    import hashlib
    import subprocess

    try:
        repo_root = Path(
            subprocess.check_output(
                ["git", "-C", str(project), "rev-parse", "--show-toplevel"],
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
        ).resolve()

        rel = receipt_path.resolve().relative_to(repo_root).as_posix()

        commits = subprocess.check_output(
            ["git", "-C", str(repo_root), "rev-list", "--all", "--", rel],
            text=True,
            stderr=subprocess.DEVNULL,
        ).splitlines()

        historical = None

        for commit in commits:
            proc = subprocess.run(
                ["git", "-C", str(repo_root), "show", f"{commit}:{rel}"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            if proc.returncode != 0:
                continue

            if hashlib.sha256(proc.stdout).hexdigest() == expected_raw_sha256:
                historical = proc.stdout
                break

        if historical is None:
            return False

        historical_json = json.loads(historical.decode("utf-8-sig"))
        current_json = json.loads(receipt_path.read_text(encoding="utf-8-sig"))

        historical_canonical = json.dumps(
            historical_json,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        current_canonical = json.dumps(
            current_json,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

        return historical_canonical == current_canonical

    except Exception:
        return False


def _semantic_review_executor_for_chapter(
    *, manifest: dict[str, Any], state: dict[str, Any], chapter: str,
) -> str:
    boundary = state.get("migration_boundary") or {}
    if effective_workflow_version(manifest, state) in {"4.0.0", "4.1.0", "4.2.0"}:
        first = str(boundary.get("first_current_workflow_chapter") or "")
        try:
            first_number = int(first[2:]) if first.startswith("CH") else 0
            chapter_number = int(chapter[2:]) if chapter.startswith("CH") else 0
        except ValueError:
            first_number = chapter_number = 0
        if first_number > 0 and chapter_number >= first_number:
            return "WEB_CHATGPT"
    return str(manifest.get("semantic_review_executor") or "")


def validate_semantic_source(
    *, project: Path, manifest: dict[str, Any], state: dict[str, Any], chapter: str, prose: Path, bundle: dict[str, Any]
):
    schema_version = str(bundle.get("schema_version") or "")
    if schema_version == "3.1":
        binding = bundle.get("semantic_review") or {}
        ref = str(binding.get("ref") or "")
        expected_sha = binding.get("sha256")
    else:
        ref = str(bundle.get("review_receipt_ref") or "")
        expected_sha = bundle.get("review_receipt_sha256")

    path = project / ref

    if not ref or not path.is_file():
        fail("SEMANTIC_SOURCE_RECEIPT_SHA_MISMATCH", chapter)

    actual_sha = sha256_file(path)
    accepted_receipt_sha = expected_sha

    if actual_sha != expected_sha:
        legacy_format_only = (
            schema_version == "3.0"
            and isinstance(expected_sha, str)
            and len(expected_sha) == 64
            and _legacy_format_only_receipt_compatible(
                project=project,
                receipt_path=path,
                expected_raw_sha256=expected_sha,
            )
        )

        if not legacy_format_only:
            fail("SEMANTIC_SOURCE_RECEIPT_SHA_MISMATCH", chapter)

        # The historical bundle still identifies its original immutable blob.
        # The current working-tree receipt is accepted only because Git proves
        # that its parsed JSON is semantically identical to that exact blob.
        accepted_receipt_sha = actual_sha

    accepted_prior_draft_sha256 = None
    try:
        receipt_payload = read_json(path)
    except Exception:
        receipt_payload = {}
    declared_draft_sha = str(receipt_payload.get("draft_sha256") or "")
    if (
        declared_draft_sha
        and declared_draft_sha != sha256_file(prose)
        and title_only_formal_sha_compatible(
            project_root=project,
            chapter=chapter,
            prose=prose,
            prior_full_sha256=declared_draft_sha,
        )
    ):
        accepted_prior_draft_sha256 = declared_draft_sha

    result = load_and_validate_receipt(
        project_root=project,
        manifest=manifest,
        chapter=chapter,
        draft_path=prose,
        required_dimensions=REQUIRED_DIMENSIONS,
        receipt_path=path,
        semantic_review_executor=_semantic_review_executor_for_chapter(
            manifest=manifest, state=state, chapter=chapter,
        ),
        accepted_prior_draft_sha256=accepted_prior_draft_sha256,
    )
    if result.status != "PASS":
        fail("SEMANTIC_SOURCE_RECEIPT_BLOCKED", {"chapter": chapter, "reasons": list(result.required_revisions)})
    if (
        result.draft_sha256 != sha256_file(prose)
        or result.receipt_sha256 != accepted_receipt_sha
    ):
        fail("SEMANTIC_SOURCE_BINDING_MISMATCH", chapter)
    return result


def quality_candidate_paths(project: Path, payload: dict[str, Any]) -> list[Path]:
    sha_map = payload.get("chapter_sha256")
    if not isinstance(sha_map, dict) or not sha_map:
        fail("QUALITY_RECEIPT_CHAPTER_SHA_MAP_INVALID")
    rows: list[Path] = []
    actual: dict[str, str] = {}
    for chapter in sorted(sha_map):
        path = formal_path(project, chapter)
        rows.append(path)
        actual[chapter] = sha256_file(path)
        expected = str(sha_map.get(chapter) or "")
        if actual[chapter] != expected and not title_only_formal_sha_compatible(
            project_root=project,
            chapter=chapter,
            prose=path,
            prior_full_sha256=expected,
        ):
            fail(
                "QUALITY_RECEIPT_FORMAL_SHA_MISMATCH",
                {"chapter": chapter, "expected": expected, "actual": actual[chapter]},
            )
    return rows


def validate_quality_source(
    *, project: Path, bundle: dict[str, Any], cache: set[str]
) -> None:
    binding = bundle.get("quality_extension")
    if not isinstance(binding, dict) or binding.get("result") != "PASS":
        fail("QUALITY_SOURCE_BINDING_MISSING", bundle.get("chapter"))
    ref = str(binding.get("ref") or "")
    if ref in cache:
        return
    path = project / ref
    if not ref or not path.is_file() or sha256_file(path) != binding.get("sha256"):
        fail("QUALITY_SOURCE_RECEIPT_SHA_MISMATCH", ref)
    payload = read_json(path)
    if payload.get("status") != "PASS" or payload.get("range") != binding.get("range"):
        fail("QUALITY_SOURCE_RECEIPT_NOT_PASS", ref)
    candidate_paths = quality_candidate_paths(project, payload)
    validation_payload = dict(payload)
    validation_payload["chapter_sha256"] = {
        chapter: sha256_file(candidate)
        for chapter, candidate in zip(sorted(payload.get("chapter_sha256") or {}), candidate_paths)
    }
    reasons = validate_quality_extension_evidence(
        project_root=project,
        candidate_paths=candidate_paths,
        payload=validation_payload,
    )
    if reasons:
        fail("QUALITY_SOURCE_RECEIPT_INVALID", {"ref": ref, "reasons": reasons})
    cache.add(ref)


def validate_modern_artifacts(
    *,
    project: Path,
    manifest: dict[str, Any],
    state: dict[str, Any],
    pipeline: dict[str, Any],
    chapter: str,
    number: int,
    prose: Path,
    contract: dict[str, Any],
    authorization: dict[str, Any],
    bundle: dict[str, Any],
    ledger: dict[str, Any],
    transaction: dict[str, Any],
    transaction_path: Path,
    actual_contract_sha: str,
    stage: dict[str, Any],
    compatible_versions: set[str],
    compatible_rulesets: set[str],
    project_workflow_version: str,
    quality_cache: set[str],
) -> None:
    require_fields(bundle, pipeline["evidence_bundle_models"]["3.1"]["required_fields"], "CURRENT_EVIDENCE_FIELDS_MISSING", chapter)
    require_fields(transaction, pipeline["transaction_models"]["3.2"]["required_fields"], "CURRENT_TRANSACTION_FIELDS_MISSING", chapter)
    require_fields(ledger, pipeline["ledger_models"]["1.2"]["required_fields"], "CURRENT_LEDGER_FIELDS_MISSING", chapter)
    forbidden = set(pipeline["evidence_bundle_models"]["3.1"].get("forbidden_alias_fields") or [])
    aliases = sorted(forbidden.intersection(bundle))
    if aliases:
        fail("CURRENT_EVIDENCE_REDUNDANT_ALIASES", {"chapter": chapter, "fields": aliases})
    prose_sha = sha256_file(prose)
    if bundle.get("workflow_version") != project_workflow_version or bundle.get("ruleset_id") not in compatible_rulesets:
        fail("CURRENT_EVIDENCE_WORKFLOW_OR_RULESET_MISMATCH", chapter)
    if bundle.get("project_id") != state.get("project_id") or bundle.get("chapter") != chapter:
        fail("CURRENT_EVIDENCE_ID_MISMATCH", chapter)
    current_formal_ref = prose.relative_to(project).as_posix()
    if (
        bundle.get("formal_ref") != current_formal_ref
        or bundle.get("formal_utf8_sha256") != prose_sha
    ) and not title_only_formal_sha_compatible(
        project_root=project,
        chapter=chapter,
        prose=prose,
        prior_full_sha256=str(bundle.get("formal_utf8_sha256") or ""),
        prior_formal_ref=str(bundle.get("formal_ref") or ""),
    ):
        fail("CURRENT_EVIDENCE_FORMAL_BINDING_MISMATCH", chapter)
    if bundle.get("contract_ref") != f"章节合同/{chapter}_CONTRACT.json" or bundle.get("contract_content_sha256") != actual_contract_sha or bundle.get("authorization_ref") != f"章节授权/{chapter}_PREWRITE_AUTHORIZATION.json":
        fail("CURRENT_EVIDENCE_TASK_OR_AUTH_BINDING_MISMATCH", chapter)
    semantic = validate_semantic_source(project=project, manifest=manifest, state=state, chapter=chapter, prose=prose, bundle=bundle)
    if validate_fact_delta(semantic.fact_delta):
        fail("CURRENT_SEMANTIC_FACT_DELTA_INVALID", chapter)
    validate_quality_source(project=project, bundle=bundle, cache=quality_cache)

    if transaction.get("schema_version") != "3.2" or transaction.get("workflow_version") not in compatible_versions or transaction.get("ruleset_id") not in compatible_rulesets or transaction.get("chapter") != chapter:
        fail("CURRENT_TRANSACTION_WORKFLOW_RULESET_OR_ID_MISMATCH", chapter)
    validate_transaction_snapshots(
        project=project,
        transaction_path=transaction_path,
        transaction=transaction,
        chapter=chapter,
        project_id=str(state.get("project_id") or ""),
    )
    validate_due_reviews(project, str(state.get("project_id") or ""), number, stage, transaction, chapter, project_workflow_version)

    bundle_path = project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
    authorization_path = project / "章节授权" / f"{chapter}_PREWRITE_AUTHORIZATION.json"
    ledger_path = project / "章节事实账本" / f"{chapter}.json"
    if transaction.get("authorization_ref") != authorization_path.relative_to(project).as_posix() or transaction.get("authorization_sha256") != sha256_file(authorization_path):
        fail("CURRENT_TRANSACTION_AUTH_BINDING_MISMATCH", chapter)
    if transaction.get("evidence_bundle_ref") != bundle_path.relative_to(project).as_posix() or transaction.get("evidence_bundle_sha256") != sha256_file(bundle_path):
        fail("CURRENT_TRANSACTION_BUNDLE_BINDING_MISMATCH", chapter)
    if transaction.get("ledger_ref") != ledger_path.relative_to(project).as_posix() or transaction.get("ledger_sha256") != sha256_file(ledger_path):
        fail("CURRENT_TRANSACTION_LEDGER_BINDING_MISMATCH", chapter)
    if ledger.get("schema_version") != "1.2" or ledger.get("status") != "COMMITTED":
        fail("CURRENT_LEDGER_SCHEMA_OR_STATUS_INVALID", chapter)
    semantic_binding = bundle["semantic_review"]
    if ledger.get("semantic_review_ref") != semantic_binding.get("ref") or ledger.get("semantic_review_sha256") != semantic_binding.get("sha256"):
        fail("CURRENT_LEDGER_SEMANTIC_BINDING_MISMATCH", chapter)
    if ledger.get("fact_delta") != semantic.fact_delta:
        fail("CURRENT_LEDGER_FACT_DELTA_MISMATCH", chapter)


def validate_legacy_artifacts(
    *,
    project: Path,
    manifest: dict[str, Any],
    state: dict[str, Any],
    chapter: str,
    number: int,
    prose: Path,
    bundle: dict[str, Any],
    transaction: dict[str, Any],
    transaction_path: Path,
    stage: dict[str, Any],
    compatible_versions: set[str],
    compatible_rulesets: set[str],
    project_workflow_version: str,
    actual_contract_sha: str,
) -> None:
    prose_sha = sha256_file(prose)
    # Historical 3.0 bundles are immutable. Workflow/ruleset compatibility is
    # checked here; exact story-stage authority is rederived from the contract above.
    if bundle.get("workflow_version") != project_workflow_version or bundle.get("ruleset_id") not in compatible_rulesets:
        fail("LEGACY_EVIDENCE_WORKFLOW_OR_RULESET_MISMATCH", chapter)
    formal_ref = str(bundle.get("formal_path") or bundle.get("formal_ref") or "")
    current_formal_ref = prose.relative_to(project).as_posix()
    if (
        formal_ref != current_formal_ref
        or bundle.get("formal_utf8_sha256") != prose_sha
    ) and not title_only_formal_sha_compatible(
        project_root=project,
        chapter=chapter,
        prose=prose,
        prior_full_sha256=str(bundle.get("formal_utf8_sha256") or ""),
        prior_formal_ref=formal_ref,
    ):
        fail("LEGACY_EVIDENCE_FORMAL_BINDING_MISMATCH", chapter)
    if bundle.get("contract_ref") and bundle.get("contract_ref") != f"章节合同/{chapter}_CONTRACT.json":
        fail("LEGACY_EVIDENCE_CONTRACT_REF_MISMATCH", chapter)
    if bundle.get("contract_content_sha256") and bundle.get("contract_content_sha256") != actual_contract_sha:
        fail("LEGACY_EVIDENCE_CONTRACT_SHA_MISMATCH", chapter)
    validate_semantic_source(project=project, manifest=manifest, state=state, chapter=chapter, prose=prose, bundle=bundle)
    if transaction.get("workflow_version") not in compatible_versions or transaction.get("ruleset_id") not in compatible_rulesets or transaction.get("chapter") != chapter:
        fail("LEGACY_TRANSACTION_WORKFLOW_RULESET_OR_ID_MISMATCH", chapter)
    validate_transaction_snapshots(
        project=project,
        transaction_path=transaction_path,
        transaction=transaction,
        chapter=chapter,
        project_id=str(state.get("project_id") or ""),
    )
    validate_due_reviews(project, str(state.get("project_id") or ""), number, stage, transaction, chapter, project_workflow_version)


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    version = load_version(root)
    workflow_version = str(version["canonical_workflow_version"])
    ruleset = read_json(root / version["effective_ruleset_manifest"])
    ruleset_id = str(ruleset["ruleset_id"])
    compatible_versions = set(version.get("compatible_project_workflow_versions") or [])
    compatible_rulesets = set(version.get("compatible_project_ruleset_ids") or [])
    pipeline = read_json(root / "workflow/current/CHAPTER_PIPELINE.json")
    _, _, active = active_project_record(root)
    state = read_json(root / active["project_state_ref"])
    project = root / active["project_path"]
    manifest = read_json(project / "工程元数据/AUTOMATION_MANIFEST.json")
    project_workflow_version = effective_workflow_version(manifest, state) or str(active.get("workflow_version") or "")
    project_ruleset_id = str(state.get("ruleset_id") or "")
    if project_workflow_version not in compatible_versions:
        fail("PROJECT_ARTIFACT_WORKFLOW_VERSION_INCOMPATIBLE", project_workflow_version)
    if project_ruleset_id not in compatible_rulesets:
        fail("PROJECT_ARTIFACT_RULESET_INCOMPATIBLE", project_ruleset_id)

    if project_workflow_version == "4.2.0" and state.get("execution_owner") == "antigravity":
        from scripts.novel_automation.agy_batch_evidence import validate_formal_batches
        formal_until = int(state.get("formal_until", 0) or 0)
        # This command verifies committed formal evidence on any checkout.
        # Actual review and promotion still require live native calibration.
        reasons = validate_formal_batches(project, formal_until, committed_evidence_only=True)
        if reasons:
            fail("AGY_FIVE_CHAPTER_EVIDENCE_INVALID", reasons)
        print(json.dumps({"result": "PASS", "workflow_version": "4.2.0",
                          "evidence_model": "4.2", "checked_chapters": formal_until}, ensure_ascii=False))
        return

    index_path = project / "工程元数据/EVIDENCE_INDEX.json"
    continuity_path = project / "工程元数据/CONTINUITY_STATE.json"
    if not index_path.is_file() or not continuity_path.is_file():
        fail("EVIDENCE_INDEX_OR_CONTINUITY_STATE_MISSING")
    index = read_json(index_path)
    index_entries = {entry["chapter"]: entry for entry in index.get("chapters", [])}
    formal_until = int(state.get("formal_until", 0) or 0)
    four_zero = project_workflow_version in {"4.0.0", "4.1.0", "4.2.0"}
    if int(index.get("formal_until", -1)) != formal_until or len(index_entries) != formal_until:
        fail("EVIDENCE_INDEX_FORMAL_RANGE_MISMATCH", {"state": formal_until, "index": index.get("formal_until"), "entries": len(index_entries)})

    leftovers: list[str] = []
    for pattern in OLD_PATTERNS:
        leftovers.extend(path.relative_to(root).as_posix() for path in (project / "audits").glob(pattern))
    if leftovers:
        fail("REDUNDANT_LEGACY_AUDITS_REMAIN", sorted(leftovers))

    first_current = current_start_chapter(state)
    checked = 0
    current_checked = 0
    modern_checked = 0
    exceptions: list[str] = []
    quality_cache: set[str] = set()

    for number in range(1, formal_until + 1):
        chapter = f"CH{number:03d}"
        prose = formal_path(project, chapter)
        contract_path = project / "章节合同" / f"{chapter}_CONTRACT.json"
        authorization_path = project / "章节授权" / f"{chapter}_PREWRITE_AUTHORIZATION.json"
        ledger_path = project / "章节事实账本" / f"{chapter}.json"
        transaction_path = project / "提交事务" / f"COMMIT_{chapter}_R1.json"
        bundle_path = project / "evidence" / chapter / "CHAPTER_EVIDENCE_BUNDLE.json"
        required = [contract_path, authorization_path, ledger_path, transaction_path, bundle_path]
        missing = [path.relative_to(project).as_posix() for path in required if not path.is_file()]
        if missing:
            fail("CHAPTER_ARTIFACT_MISSING", {"chapter": chapter, "missing": missing})
        contract = read_json(contract_path)
        authorization = read_json(authorization_path)
        ledger = read_json(ledger_path)
        transaction = read_json(transaction_path)
        bundle = read_json(bundle_path)

        contract_copy = dict(contract)
        claimed_contract_sha = contract_copy.pop("contract_content_sha256", None)
        actual_contract_sha = canonical_sha256(contract_copy)
        historical_compat = accepts_historical_contract_hash(
            project_root=project, chapter=chapter, contract=contract, authorization=authorization
        )
        if claimed_contract_sha != actual_contract_sha and not historical_compat:
            fail("IMMUTABLE_CONTRACT_HASH_MISMATCH", chapter)
        if historical_compat:
            actual_contract_sha = claimed_contract_sha
        if contract.get("contract_state") != "IMMUTABLE":
            fail("CONTRACT_NOT_IMMUTABLE", chapter)
        if authorization.get("authorized_contract_sha256") != actual_contract_sha or authorization.get("write_authorized") is not True:
            fail("AUTHORIZATION_CONTRACT_MISMATCH", chapter)

        current_format = number >= first_current
        stage: dict[str, Any] | None = None
        if current_format:
            stage = validate_contract_and_authorization(
                project=project,
                state=state,
                pipeline=pipeline,
                chapter=chapter,
                number=number,
                contract=contract,
                authorization=authorization,
                actual_contract_sha=actual_contract_sha,
                project_workflow_version=project_workflow_version,
                project_ruleset_id=project_ruleset_id,
            )
            if bundle.get("schema_version") == "3.1":
                validate_modern_artifacts(
                    project=project,
                    manifest=manifest,
                    state=state,
                    pipeline=pipeline,
                    chapter=chapter,
                    number=number,
                    prose=prose,
                    contract=contract,
                    authorization=authorization,
                    bundle=bundle,
                    ledger=ledger,
                    transaction=transaction,
                    transaction_path=transaction_path,
                    actual_contract_sha=actual_contract_sha,
                    stage=stage,
                    compatible_versions=compatible_versions,
                    compatible_rulesets=compatible_rulesets,
                    project_workflow_version=project_workflow_version,
                    quality_cache=quality_cache,
                )
                modern_checked += 1
            else:
                validate_legacy_artifacts(
                    project=project,
                    manifest=manifest,
                    state=state,
                    chapter=chapter,
                    number=number,
                    prose=prose,
                    bundle=bundle,
                    transaction=transaction,
                    transaction_path=transaction_path,
                    stage=stage,
                    compatible_versions=compatible_versions,
                    compatible_rulesets=compatible_rulesets,
                    project_workflow_version=project_workflow_version,
                    actual_contract_sha=actual_contract_sha,
                )
            current_checked += 1

        metrics = compute_metrics(prose)
        numeric = bundle.get("numeric") or {}
        if numeric.get("metrics") != metrics:
            fail("BUNDLE_METRICS_MISMATCH", chapter)
        prose_sha = sha256_file(prose)
        length = numeric.get("length_contract") or {}
        if not valid_length(metrics, length, bundle, prose_sha):
            fail("CHAPTER_LENGTH_BLOCKED", {"chapter": chapter, "metrics": metrics, "contract": length})
        if numeric.get("quality_priority_length_exception"):
            exceptions.append(chapter)
        if metrics["prompt_leak"] or metrics["duplicated_long_paragraphs"]:
            fail("P0_PROSE_BLOCKED", {"chapter": chapter, "metrics": metrics})
        if ledger.get("status") != "COMMITTED" or transaction.get("status") != "COMMITTED":
            fail("LEDGER_OR_TRANSACTION_NOT_COMMITTED", chapter)
        transaction_formal_ref = str(transaction.get("formal_path") or transaction.get("formal_ref") or "")
        current_formal_ref = prose.relative_to(project).as_posix()
        if (
            transaction.get("formal_utf8_sha256") != prose_sha
            or (transaction_formal_ref and transaction_formal_ref != current_formal_ref)
        ) and not title_only_formal_sha_compatible(
            project_root=project,
            chapter=chapter,
            prose=prose,
            prior_full_sha256=str(transaction.get("formal_utf8_sha256") or ""),
            prior_formal_ref=transaction_formal_ref or None,
        ):
            fail("TRANSACTION_PROSE_SHA_MISMATCH", chapter)
        entry = index_entries.get(chapter)
        if not entry or entry.get("formal_utf8_sha256") != prose_sha or entry.get("bundle_sha256") != sha256_file(bundle_path):
            fail("EVIDENCE_INDEX_MISMATCH", chapter)
        checked += 1

    continuity = read_json(continuity_path)
    inputs = continuity.get("continuity_inputs") or {}
    if inputs.get("evidence_index_sha256") != sha256_file(index_path):
        fail("CONTINUITY_EVIDENCE_INDEX_SHA_MISMATCH")
    blob_set = [
        {"chapter": e["chapter"], "formal_utf8_sha256": e["formal_utf8_sha256"], "bundle_sha256": e["bundle_sha256"]}
        for e in index.get("chapters", [])
    ]
    if inputs.get("formal_blob_set_sha256") != canonical_sha256(blob_set):
        fail("CONTINUITY_FORMAL_BLOB_SET_MISMATCH")

    content_ref = str(continuity.get("last_full_range_review_ref") or "")
    source_ref = str(index.get("latest_source_review_ref") or "")
    if four_zero:
        content_until = formal_until
        source_until = formal_until
        if content_ref or source_ref:
            fail("FOUR_ZERO_LEGACY_FULL_RANGE_REVIEW_REF_FORBIDDEN")
        if continuity.get("content_review_model") != "LONG_TERM_MEMORY_PLUS_TEN_CHAPTER_CODEX_REVIEW":
            fail("FOUR_ZERO_CONTENT_REVIEW_MODEL_INVALID")
        if index.get("source_review_model") != "TEN_CHAPTER_CODEX_REVIEW":
            fail("FOUR_ZERO_SOURCE_REVIEW_MODEL_INVALID")
        if inputs.get("content_review_sha256") is not None or inputs.get("source_review_sha256") is not None:
            fail("FOUR_ZERO_LEGACY_FULL_RANGE_REVIEW_SHA_FORBIDDEN")
        if inputs.get("content_review_until") != formal_until or inputs.get("source_review_until") != formal_until:
            fail("FOUR_ZERO_REVIEW_COVERAGE_INPUT_MISMATCH")
        if continuity.get("last_full_range_review_until") != formal_until:
            fail("FOUR_ZERO_CONTENT_COVERAGE_MISMATCH")
        if index.get("latest_source_review_until") != formal_until:
            fail("FOUR_ZERO_SOURCE_COVERAGE_MISMATCH")
    else:
        try:
            content_payload = validate_range_review(
                project=project,
                path=project / content_ref,
                project_id=str(state.get("project_id") or ""),
                expected_type="FULL_RANGE_CONTENT_CONTINUITY_REVIEW",
                expected_start=1,
                formal_until=formal_until,
            )
            source_payload = validate_range_review(
                project=project,
                path=project / source_ref,
                project_id=str(state.get("project_id") or ""),
                expected_type="FULL_RANGE_SOURCE_CONTAMINATION_REVIEW",
                expected_start=1,
                formal_until=formal_until,
            )
        except ReviewEvidenceError as exc:
            fail("FULL_RANGE_REVIEW_INVALID", str(exc))
        _, content_until = parse_range(content_payload["chapter_range"])
        _, source_until = parse_range(source_payload["chapter_range"])
        if inputs.get("content_review_sha256") != sha256_file(project / content_ref):
            fail("CONTINUITY_CONTENT_REVIEW_SHA_MISMATCH")
        if inputs.get("source_review_sha256") != sha256_file(project / source_ref):
            fail("CONTINUITY_SOURCE_REVIEW_SHA_MISMATCH")
        if continuity.get("last_full_range_review_until") is not None and continuity.get("last_full_range_review_until") != content_until:
            fail("CONTINUITY_CONTENT_REVIEW_COVERAGE_MISMATCH")
        if index.get("latest_source_review_until") is not None and index.get("latest_source_review_until") != source_until:
            fail("CONTINUITY_SOURCE_REVIEW_COVERAGE_MISMATCH")

    pending_refs = continuity.get("pending_fact_delta_refs")
    if pending_refs is not None:
        expected_pending = [f"章节事实账本/CH{number:03d}.json" for number in range(content_until + 1, formal_until + 1)]
        if pending_refs != expected_pending:
            fail("CONTINUITY_PENDING_FACT_DELTA_RANGE_MISMATCH")
        pending_set = [{"ref": ref, "sha256": sha256_file(project / ref)} for ref in pending_refs]
        if inputs.get("pending_fact_delta_set_sha256") != canonical_sha256(pending_set):
            fail("CONTINUITY_PENDING_FACT_DELTA_SHA_MISMATCH")
        if inputs.get("content_review_until") != content_until or inputs.get("source_review_until") != source_until:
            fail("CONTINUITY_REVIEW_COVERAGE_INPUT_MISMATCH")

    if continuity.get("ready_root") != canonical_sha256(inputs):
        fail("CONTINUITY_READY_ROOT_MISMATCH")

    print(json.dumps({
        "result": "PASS",
        "workflow_version": workflow_version,
        "project_workflow_version": project_workflow_version,
        "project_ruleset_id": project_ruleset_id,
        "runtime_ruleset_id": ruleset_id,
        "checked_chapters": checked,
        "historical_chapters_checked": checked - current_checked,
        "current_workflow_chapters_checked": current_checked,
        "modern_source_bound_chapters_checked": modern_checked,
        "immutable_quality_receipts_revalidated": len(quality_cache),
        "content_review_until": content_until,
        "source_review_until": source_until,
        "quality_priority_length_exceptions": exceptions,
        "evidence_model": "SOURCE_RECEIPTS_PLUS_COMPACT_BUNDLE",
        "contract_model": "IMMUTABLE_TASK_PLUS_SEPARATE_AUTHORIZATION",
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
