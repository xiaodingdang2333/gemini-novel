from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.novel_automation.length_contract import count_english_words, load_length_contract

HEX40 = re.compile(r"^[0-9a-f]{40}$")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_commit(repo_root: Path) -> str:
    return subprocess.check_output(
        ["git", "-C", str(repo_root), "rev-parse", "HEAD"], text=True
    ).strip()


def validate_review(review: dict, *, project: Path, repo_root: Path, prose: Path,
                    contract_path: Path, expected_chapter: str) -> dict:
    if review.get("review_type") != "RETROSPECTIVE_EXISTING_FORMAL_CHAPTER":
        raise ValueError("ABOVE_MAXIMUM_REVIEW_TYPE_INVALID")
    if review.get("chapter") != expected_chapter or review.get("chapter_status") != "FORMAL":
        raise ValueError("ABOVE_MAXIMUM_REVIEW_NOT_FORMAL")
    if review.get("prewrite_exception_claimed") is not False:
        raise ValueError("ABOVE_MAXIMUM_REVIEW_PREWRITE_CLAIM_FORBIDDEN")
    if review.get("prose_modified") is not False:
        raise ValueError("ABOVE_MAXIMUM_REVIEW_PROSE_MODIFICATION_FORBIDDEN")
    if review.get("production_recovery_rewrites_prior_formal_prose") is not False:
        raise ValueError("ABOVE_MAXIMUM_REVIEW_REWRITE_CLAIM_INVALID")
    measured = count_english_words(prose.read_text(encoding="utf-8-sig"))
    contract = load_length_contract(contract_path, provenance={"declared_before_draft": True})
    variance = measured - contract.maximum
    if measured != review.get("actual_words") or contract.maximum != review.get("original_maximum"):
        raise ValueError("ABOVE_MAXIMUM_REVIEW_NUMERIC_FACT_MISMATCH")
    if variance != review.get("variance_words"):
        raise ValueError("ABOVE_MAXIMUM_REVIEW_VARIANCE_MISMATCH")
    expected_percent = round(variance / contract.maximum * 100, 6)
    if review.get("variance_percent") != expected_percent:
        raise ValueError("ABOVE_MAXIMUM_REVIEW_VARIANCE_PERCENT_MISMATCH")
    if review.get("prose_sha256") != sha256_file(prose):
        raise ValueError("ABOVE_MAXIMUM_REVIEW_PROSE_PROVENANCE_MISMATCH")
    if review.get("contract_ref") != contract_path.relative_to(project).as_posix():
        raise ValueError("ABOVE_MAXIMUM_REVIEW_CONTRACT_REF_INVALID")
    provenance = review.get("git_provenance") or {}
    commit = provenance.get("commit")
    if not isinstance(commit, str) or not HEX40.fullmatch(commit):
        raise ValueError("ABOVE_MAXIMUM_REVIEW_GIT_PROVENANCE_MISSING")
    blob = provenance.get("prose_blob_sha256")
    if blob != sha256_file(prose):
        raise ValueError("ABOVE_MAXIMUM_REVIEW_BLOB_PROVENANCE_MISMATCH")
    result = review.get("review_result")
    if result not in {"OWNER_APPROVAL_REQUIRED", "OWNER_APPROVED_TO_RETAIN"}:
        raise ValueError("ABOVE_MAXIMUM_REVIEW_RESULT_INVALID")
    if result == "OWNER_APPROVED_TO_RETAIN" and review.get("owner_approval") is not True:
        raise ValueError("ABOVE_MAXIMUM_REVIEW_OWNER_APPROVAL_MISSING")
    return {"review": "PASS", "owner_approval_required": result == "OWNER_APPROVAL_REQUIRED"}


def build_review(*, repo_root: Path, project: Path, chapter: str, prose: Path,
                 contract_path: Path) -> dict:
    actual = count_english_words(prose.read_text(encoding="utf-8-sig"))
    contract = load_length_contract(contract_path, provenance={"declared_before_draft": True})
    variance = actual - contract.maximum
    return {
        "schema_version": "1.0",
        "project_id": json.loads((project / "工程元数据/PROJECT_STATE.json").read_text(encoding="utf-8"))["project_id"],
        "chapter": chapter,
        "chapter_status": "FORMAL",
        "review_type": "RETROSPECTIVE_EXISTING_FORMAL_CHAPTER",
        "actual_words": actual,
        "original_minimum": contract.minimum,
        "original_maximum": contract.maximum,
        "variance_words": variance,
        "variance_percent": round(variance / contract.maximum * 100, 6),
        "contract_ref": contract_path.relative_to(project).as_posix(),
        "prose_ref": prose.relative_to(project).as_posix(),
        "prose_sha256": sha256_file(prose),
        "prewrite_exception_claimed": False,
        "prose_modified": False,
        "production_recovery_rewrites_prior_formal_prose": False,
        "review_result": "OWNER_APPROVAL_REQUIRED",
        "owner_approval": False,
        "statement": "既存正式章节已执行超上限复核；本复核不主张事前授权，也不改写既有正文。",
        "git_provenance": {
            "commit": git_commit(repo_root),
            "prose_blob_sha256": sha256_file(prose),
        },
        "generator": "scripts/novel_quality_runtime/retrospective_above_maximum_review.py",
        "generated_at": "2026-07-29",
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("repo_root", type=Path)
    parser.add_argument("project_path")
    parser.add_argument("chapter")
    args = parser.parse_args()
    repo = args.repo_root.resolve()
    project = (repo / args.project_path).resolve()
    prose = next(project.joinpath("正文").glob(f"{args.chapter}_*.md"))
    contract = project / "章节合同" / f"CONTRACT_{args.chapter}.md"
    payload = build_review(repo_root=repo, project=project, chapter=args.chapter, prose=prose, contract_path=contract)
    out = project / "audits" / f"{args.chapter}_RETROSPECTIVE_ABOVE_MAXIMUM_REVIEW.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
