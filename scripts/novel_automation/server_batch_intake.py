from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .ai_texture import scan_ai_texture
from .isolated_review_resilience import run_resilient_isolated_review
from .project_requirements import collect_project_requirements
from .quality_extension_common import ChapterInput, _load_chapters
from .workflow_400_cycle import merge_working_memory
from .promotion_finalize import _state_after_chapter

WORKFLOW_VERSION = "4.2.0"
BATCH_SIZE = 5
PACKAGE_REL = Path("工程元数据/WEB_BATCH_PACKAGE.json")
LONG_TERM_REL = Path("工程元数据/长期记忆.json")
WORKING_MEMORY_REL = Path("工程元数据/批次工作记忆.json")
STATE_REL = Path("工程元数据/PROJECT_STATE.json")
DEFAULT_SOURCE_REPO = Path("/home/admin/chatgpt-novel-production-system")
DEFAULT_RUNNER_ROOT = Path("/home/admin/.local/state/novel-web-batch")


class BatchIntakeError(RuntimeError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        raise BatchIntakeError(f"JSON_INVALID:{path}") from exc
    if not isinstance(payload, dict):
        raise BatchIntakeError(f"JSON_OBJECT_REQUIRED:{path}")
    return payload


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _git(repo: Path, *args: str, check: bool = True, text: bool = True) -> str:
    cp = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=text, check=False)
    if check and cp.returncode != 0:
        stderr = cp.stderr.strip() if text else cp.stderr.decode(errors="replace").strip()
        raise BatchIntakeError(f"GIT_FAILED:{args[0] if args else git}:{stderr}")
    return cp.stdout.strip() if text else cp.stdout


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _safe_name(project_id: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", project_id).strip("_")
    if not value:
        raise BatchIntakeError("PROJECT_ID_UNSAFE")
    return value


def _project_row(repo: Path, project_id: str) -> dict[str, Any]:
    registry = _json(repo / "workflow/PROJECT_REGISTRY.json")
    rows = [row for row in registry.get("projects", []) if isinstance(row, dict) and row.get("project_id") == project_id]
    if len(rows) != 1:
        raise BatchIntakeError(f"PROJECT_REGISTRY_MATCH_REQUIRED:{project_id}:{len(rows)}")
    row = rows[0]
    project_path = str(row.get("project_path") or "")
    if not project_path or Path(project_path).is_absolute() or ".." in Path(project_path).parts:
        raise BatchIntakeError("PROJECT_PATH_INVALID")
    return row


def _approved_until(state: dict[str, Any]) -> int:
    value = state.get("server_approved_until", state.get("formal_until", 0))
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise BatchIntakeError("APPROVED_UNTIL_INVALID") from exc


def _expected_chapters(approved_until: int) -> list[str]:
    return [f"CH{n:03d}" for n in range(approved_until + 1, approved_until + BATCH_SIZE + 1)]


def _workspace_paths(runner_root: Path, project_id: str) -> tuple[Path, Path, Path]:
    safe = _safe_name(project_id)
    return (
        runner_root / "worktrees" / safe,
        runner_root / "state" / f"{safe}.json",
        runner_root / "results" / f"{safe}.json",
    )


def prepare_workspace(*, source_repo: Path, runner_root: Path, project_id: str) -> dict[str, Any]:
    source_repo = source_repo.resolve()
    runner_root.mkdir(parents=True, exist_ok=True)
    _git(source_repo, "fetch", "--prune", "origin")
    current_branch = _git(source_repo, "branch", "--show-current")
    if current_branch != "main":
        raise BatchIntakeError(f"SOURCE_REPO_MAIN_REQUIRED:{current_branch}")
    if _git(source_repo, "-c", "core.quotePath=false", "status", "--porcelain"):
        raise BatchIntakeError("SOURCE_REPO_DIRTY")
    _git(source_repo, "merge", "--ff-only", "origin/main")
    base = _git(source_repo, "rev-parse", "origin/main")
    row = _project_row(source_repo, project_id)
    project_path = str(row["project_path"])
    state = _json(source_repo / project_path / STATE_REL)
    approved = _approved_until(state)
    if approved % BATCH_SIZE != 0:
        raise BatchIntakeError(f"APPROVED_BOUNDARY_NOT_MULTIPLE_OF_FIVE:{approved}")
    workspace, marker_path, result_path = _workspace_paths(runner_root, project_id)
    workspace.parent.mkdir(parents=True, exist_ok=True)
    marker_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.parent.mkdir(parents=True, exist_ok=True)

    if workspace.exists():
        if not (workspace / ".git").exists():
            raise BatchIntakeError(f"WORKSPACE_NOT_GIT_WORKTREE:{workspace}")
        dirty = _git(workspace, "-c", "core.quotePath=false", "status", "--porcelain")
        if dirty:
            raise BatchIntakeError("PENDING_SERVER_BATCH_EXISTS")
        _git(workspace, "reset", "--hard", "origin/main")
        _git(workspace, "clean", "-fd")
    else:
        _git(source_repo, "worktree", "add", "--detach", str(workspace), "origin/main")

    marker = {
        "schema_version": "1.0", "workflow_version": WORKFLOW_VERSION,
        "project_id": project_id, "project_path": project_path,
        "base_main_commit": base, "base_approved_until": approved,
        "expected_chapters": _expected_chapters(approved),
        "workspace": str(workspace), "prepared_at": _now(),
    }
    _write_json(marker_path, marker)
    if result_path.exists():
        result_path.unlink()
    return marker


def _validate_fact_delta(delta: Any, chapter: str) -> list[str]:
    keys = (
        "facts_added", "debts_opened", "debts_resolved", "character_state_changes",
        "relationship_state_changes", "knowledge_changes", "tasks_opened", "tasks_resolved",
        "foreshadowing_opened", "foreshadowing_resolved", "promises_opened",
        "promises_resolved", "causal_links_added",
    )
    if not isinstance(delta, dict):
        return [f"FACT_DELTA_INVALID:{chapter}"]
    reasons: list[str] = []
    for key in keys:
        value = delta.get(key)
        if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
            reasons.append(f"FACT_DELTA_FIELD_INVALID:{chapter}:{key}")
    return reasons


def validate_package(*, workspace: Path, marker: dict[str, Any]) -> tuple[dict[str, Any], Path, list[Path], list[str]]:
    project_root = workspace / str(marker["project_path"])
    package_path = project_root / PACKAGE_REL
    if not package_path.is_file():
        raise BatchIntakeError("WEB_BATCH_PACKAGE_MISSING")
    package = _json(package_path)
    reasons: list[str] = []
    if package.get("schema_version") != "1.0" or package.get("workflow_version") != WORKFLOW_VERSION:
        reasons.append("WEB_BATCH_PACKAGE_VERSION_INVALID")
    if package.get("project_id") != marker.get("project_id"):
        reasons.append("WEB_BATCH_PACKAGE_PROJECT_MISMATCH")
    if package.get("base_main_commit") != marker.get("base_main_commit"):
        reasons.append("WEB_BATCH_PACKAGE_BASE_COMMIT_MISMATCH")
    if package.get("base_approved_until") != marker.get("base_approved_until"):
        reasons.append("WEB_BATCH_PACKAGE_BASE_BOUNDARY_MISMATCH")
    rows = package.get("chapters")
    if not isinstance(rows, list) or len(rows) != BATCH_SIZE:
        reasons.append("WEB_BATCH_PACKAGE_MUST_HAVE_EXACTLY_FIVE_CHAPTERS")
        rows = []
    expected = list(marker.get("expected_chapters") or [])
    actual = [str(row.get("chapter") or "") for row in rows if isinstance(row, dict)]
    if actual != expected:
        reasons.append(f"WEB_BATCH_CHAPTER_RANGE_INVALID:{actual}:{expected}")

    draft_paths: list[Path] = []
    for row in rows:
        if not isinstance(row, dict):
            reasons.append("WEB_BATCH_CHAPTER_ROW_INVALID")
            continue
        chapter = str(row.get("chapter") or "")
        ref = str(row.get("draft_ref") or "")
        if not ref or Path(ref).is_absolute() or ".." in Path(ref).parts:
            reasons.append(f"DRAFT_REF_INVALID:{chapter}")
            continue
        path = project_root / ref
        try:
            relative = path.resolve().relative_to(project_root.resolve())
        except ValueError:
            reasons.append(f"DRAFT_REF_ESCAPES_PROJECT:{chapter}")
            continue
        if not relative.as_posix().startswith("草稿/") or not path.is_file():
            reasons.append(f"DRAFT_FILE_MISSING_OR_WRONG_DIRECTORY:{chapter}:{ref}")
            continue
        if not path.name.startswith(f"{chapter}_"):
            reasons.append(f"DRAFT_FILENAME_CHAPTER_MISMATCH:{chapter}:{path.name}")
        title = str(row.get("title") or "").strip()
        filename_title = path.stem.split("_", 1)[1] if "_" in path.stem else ""
        if title != filename_title:
            reasons.append(f"TITLE_FILENAME_MISMATCH:{chapter}")
        self_check = row.get("web_self_check")
        if (
            not isinstance(self_check, dict)
            or self_check.get("result") != "PASS"
            or self_check.get("completed_before_advance") is not True
        ):
            reasons.append(f"WEB_SELF_CHECK_PASS_REQUIRED:{chapter}")
        text = path.read_text(encoding="utf-8-sig")
        lines = text.splitlines()
        if not lines or not lines[0].lstrip().startswith("#") or title not in lines[0]:
            reasons.append(f"TITLE_H1_MISMATCH:{chapter}")
        if len(re.sub(r"\s+", "", "\n".join(lines[1:]))) < 200:
            reasons.append(f"DRAFT_BODY_TOO_SHORT_OR_EMPTY:{chapter}")
        reasons.extend(_validate_fact_delta(row.get("fact_delta"), chapter))
        draft_paths.append(path)

    status_lines = _git(workspace, "-c", "core.quotePath=false", "status", "--porcelain").splitlines()
    project_prefix = str(marker["project_path"]).rstrip("/") + "/"
    for line in status_lines:
        changed = line[3:].strip()
        if " -> " in changed:
            changed = changed.split(" -> ", 1)[1]
        if not changed.startswith(project_prefix):
            reasons.append(f"UNRELATED_WORKSPACE_CHANGE:{changed}")
            continue
        rel = changed[len(project_prefix):]
        if rel.startswith("正文/") or rel.startswith("evidence/"):
            reasons.append(f"WEB_MAY_NOT_PREWRITE_SERVER_AUTHORITY:{rel}")
        if rel.startswith("audits/"):
            name = Path(rel).name
            server_review_artifact = (
                name.startswith("AI_TEXTURE_SCAN_")
                or name.startswith("ISOLATED_CODEX_REVIEW_")
                or name.startswith("ISOLATED_REVIEW_CONVERGENCE_")
                or name.startswith("SERVER_BATCH_REVIEW_")
            )
            if not server_review_artifact:
                reasons.append(f"WEB_MAY_NOT_PREWRITE_SERVER_AUTHORITY:{rel}")
        if rel in {STATE_REL.as_posix(), LONG_TERM_REL.as_posix(), WORKING_MEMORY_REL.as_posix()}:
            reasons.append(f"WEB_MAY_NOT_MUTATE_APPROVED_STATE:{rel}")
    return package, project_root, draft_paths, list(dict.fromkeys(reasons))


def _recent_formal(project_root: Path, approved_until: int) -> list[Path]:
    root = project_root / "正文"
    rows: list[Path] = []
    for number in range(max(1, approved_until - 4), approved_until + 1):
        matches = sorted(root.glob(f"CH{number:03d}_*.md"))
        if len(matches) == 1:
            rows.append(matches[0])
    return rows


def _machine_check(*, project_root: Path, draft_paths: list[Path], approved_until: int) -> tuple[dict[str, Any], list[ChapterInput], list[str]]:
    chapters = _load_chapters(draft_paths)
    scan = scan_ai_texture(
        project_root=project_root,
        candidate_chapters=chapters,
        recent_formal_paths=_recent_formal(project_root, approved_until),
    )
    reasons: list[str] = []
    if scan.get("result") != "PASS":
        reasons.extend(str(row.get("code")) for row in scan.get("hard_findings", []) if isinstance(row, dict))
    audit_dir = project_root / "audits"
    audit_dir.mkdir(parents=True, exist_ok=True)
    range_name = f"{chapters[0].chapter}_{chapters[-1].chapter}"
    _write_json(audit_dir / f"AI_TEXTURE_SCAN_{range_name}.json", scan)
    return scan, chapters, list(dict.fromkeys(reasons))


def _result_path(runner_root: Path, project_id: str) -> Path:
    return _workspace_paths(runner_root, project_id)[2]


def _write_result(runner_root: Path, project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    _write_json(_result_path(runner_root, project_id), payload)
    return payload


def _formalize(
    *, project_root: Path, package: dict[str, Any], chapters: list[ChapterInput],
    isolated_evidence: dict[str, Any], base_commit: str,
) -> list[dict[str, Any]]:
    state_path = project_root / STATE_REL
    state = _json(state_path)
    before = _approved_until(state)
    after = before + BATCH_SIZE
    if [c.number for c in chapters] != list(range(before + 1, after + 1)):
        raise BatchIntakeError("FINALIZE_CHAPTER_RANGE_CHANGED")
    long_path = project_root / LONG_TERM_REL
    if not long_path.is_file():
        raise BatchIntakeError("LONG_TERM_MEMORY_MISSING")
    long_term = _json(long_path)
    working = {
        "schema_version": "1.0", "project_id": package["project_id"], "base_formal_until": before,
        "chapters": [{"chapter": row["chapter"], "fact_delta": row["fact_delta"]} for row in package["chapters"]],
    }
    merged = merge_working_memory(long_term, working, new_formal_until=after)

    formal_root = project_root / "正文"
    formal_root.mkdir(parents=True, exist_ok=True)
    evidence_root = project_root / "evidence"
    range_name = f"{chapters[0].chapter}_{chapters[-1].chapter}"
    review_ref = str(isolated_evidence.get("ref") or "")
    review_sha = str(isolated_evidence.get("sha256") or "")
    chapter_results: list[dict[str, Any]] = []
    for chapter, row in zip(chapters, package["chapters"]):
        draft = project_root / row["draft_ref"]
        destination = formal_root / draft.name
        if destination.exists():
            raise BatchIntakeError(f"FORMAL_TARGET_ALREADY_EXISTS:{chapter.chapter}")
        shutil.copyfile(draft, destination)
        if _sha(destination) != chapter.raw_sha256:
            raise BatchIntakeError(f"FORMAL_COPY_SHA_MISMATCH:{chapter.chapter}")
        chapter_evidence_root = evidence_root / chapter.chapter
        formal_ref = destination.relative_to(project_root).as_posix()
        chapter_review = {
            "schema_version": "1.0", "workflow_version": WORKFLOW_VERSION,
            "project_id": package["project_id"], "chapter": chapter.chapter,
            "formal_ref": formal_ref, "formal_utf8_sha256": chapter.raw_sha256,
            "web_self_check": row["web_self_check"],
            "machine_check": "PASS", "isolated_review": "PASS",
            "server_batch_review_ref": review_ref, "server_batch_review_sha256": review_sha,
            "base_main_commit": base_commit, "result": "PASS", "reviewed_at": _now(),
        }
        chapter_review_path = chapter_evidence_root / "SERVER_CHAPTER_REVIEW_RESULT.json"
        _write_json(chapter_review_path, chapter_review)
        chapter_review_ref = chapter_review_path.relative_to(project_root).as_posix()
        chapter_review_sha = _sha(chapter_review_path)
        bundle = {
            "schema_version": "4.2", "workflow_version": WORKFLOW_VERSION,
            "project_id": package["project_id"], "chapter": chapter.chapter,
            "formal_ref": formal_ref, "formal_utf8_sha256": chapter.raw_sha256,
            "server_batch_review_ref": review_ref, "server_batch_review_sha256": review_sha,
            "server_chapter_review_ref": chapter_review_ref,
            "server_chapter_review_sha256": chapter_review_sha,
            "base_main_commit": base_commit, "result": "PASS",
        }
        _write_json(chapter_evidence_root / "CHAPTER_EVIDENCE_BUNDLE.json", bundle)
        chapter_results.append({
            "chapter": chapter.chapter, "result": "PASS",
            "chapter_sha256": chapter.raw_sha256,
            "server_chapter_review_ref": chapter_review_ref,
            "server_chapter_review_sha256": chapter_review_sha,
        })
        draft.unlink()

    _write_json(long_path, merged)
    _write_json(project_root / WORKING_MEMORY_REL, {
        "schema_version": "1.0", "project_id": package["project_id"],
        "base_formal_until": after, "chapters": [], "status": "EMPTY_AFTER_SERVER_BATCH_PROMOTION",
    })
    new_state = _state_after_chapter(project_root, state, after)
    new_state.update({
        "workflow_migration_version": WORKFLOW_VERSION,
        "ruleset_id": "NOVEL_WORKFLOW_4_2_0_DRC_SERVER_REVIEW_FIVE_CHAPTER",
        "server_approved_until": after,
        "transport_mode": "DRC_DIRECT_SERVER_REVIEW_THEN_GIT_MAIN",
        "draft_until": after,
        "formal_until": after,
        "last_server_batch_range": range_name,
        "last_server_batch_review_ref": review_ref,
        "codex_review_status": f"PASSED_CH{before+1:03d}_CH{after:03d}_NEXT_DUE_CH{after+BATCH_SIZE:03d}",
        "status": f"SERVER_BATCH_APPROVED_THROUGH_CH{after:03d}",
        "status_中文": f"服务器五章批次已审核通过至 CH{after:03d}，等待/执行 Git 提交。",
        "next_action": f"WRITE_CH{after+1:03d}_CH{after+BATCH_SIZE:03d}_WEB_BATCH_AFTER_PUSH_CONFIRMED",
        "updated_at": _now(),
    })
    for key in ("current_candidate_chapter", "current_candidate_title", "current_candidate_ref", "promotion_allowed"):
        new_state.pop(key, None)
    _write_json(state_path, new_state)

    package_path = project_root / PACKAGE_REL
    immutable_package = project_root / "audits" / f"WEB_BATCH_PACKAGE_{range_name}.json"
    _write_json(immutable_package, package)
    if package_path.exists():
        package_path.unlink()
    return chapter_results


def _blob_sha256(repo: Path, commit: str, rel: str) -> str:
    cp = subprocess.run(["git", "-C", str(repo), "show", f"{commit}:{rel}"], capture_output=True, check=False)
    if cp.returncode != 0:
        raise BatchIntakeError(f"POST_PUSH_BLOB_MISSING:{rel}")
    return hashlib.sha256(cp.stdout).hexdigest()


def review_and_publish(*, source_repo: Path, runner_root: Path, project_id: str) -> dict[str, Any]:
    workspace, marker_path, _ = _workspace_paths(runner_root, project_id)
    if not marker_path.is_file() or not workspace.exists():
        raise BatchIntakeError("BATCH_WORKSPACE_NOT_PREPARED")
    marker = _json(marker_path)
    if marker.get("workflow_version") != WORKFLOW_VERSION or marker.get("project_id") != project_id:
        raise BatchIntakeError("BATCH_WORKSPACE_MARKER_INVALID")
    base = str(marker["base_main_commit"])
    _git(source_repo, "fetch", "--prune", "origin")
    current_main = _git(source_repo, "rev-parse", "origin/main")
    if current_main != base:
        payload = {
            "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":project_id,
            "range":"_".join(marker.get("expected_chapters") or []),"status":"BLOCKED",
            "base_main_commit":base,"chapter_sha256":{},
            "machine_check":{"result":"BLOCKED","reasons":["BASE_MAIN_MOVED_REPREPARE_BATCH"]},
            "isolated_review":{"result":"NOT_RUN"},"approved_commit":None,"origin_main_verified":False,"generated_at":_now(),
        }
        return _write_result(runner_root, project_id, payload)
    if _git(workspace, "rev-parse", "HEAD") != base:
        raise BatchIntakeError("BATCH_WORKSPACE_HEAD_MOVED_BEFORE_REVIEW")

    package, project_root, draft_paths, package_reasons = validate_package(workspace=workspace, marker=marker)
    range_label = "_".join(marker.get("expected_chapters") or [])
    if package_reasons:
        payload = {
            "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":project_id,
            "range":range_label,"status":"REVISION_REQUIRED","base_main_commit":base,"chapter_sha256":{},
            "machine_check":{"result":"BLOCKED","reasons":package_reasons},"isolated_review":{"result":"NOT_RUN"},
            "approved_commit":None,"origin_main_verified":False,"generated_at":_now(),
        }
        return _write_result(runner_root, project_id, payload)

    approved = int(marker["base_approved_until"])
    scan, chapters, machine_reasons = _machine_check(project_root=project_root, draft_paths=draft_paths, approved_until=approved)
    sha_map = {c.chapter: c.raw_sha256 for c in chapters}
    if machine_reasons:
        payload = {
            "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":project_id,
            "range":f"{chapters[0].chapter}_{chapters[-1].chapter}","status":"REVISION_REQUIRED","base_main_commit":base,
            "chapter_sha256":sha_map,"machine_check":{"result":"BLOCKED","reasons":machine_reasons,"scan":scan},
            "isolated_review":{"result":"NOT_RUN"},"approved_commit":None,"origin_main_verified":False,"generated_at":_now(),
        }
        return _write_result(runner_root, project_id, payload)

    requirements = collect_project_requirements(project_root=project_root, manifest=_json(project_root / "工程元数据/AUTOMATION_MANIFEST.json"))
    review_reason = f"SERVER_FIVE_CHAPTER_BATCH_{chapters[0].chapter}_{chapters[-1].chapter}"
    review_reasons, evidence = run_resilient_isolated_review(
        project_root=project_root, chapters=chapters, requirements=requirements,
        receipt_directory="audits", review_reason=review_reason, four_zero_project=True,
        formal_directory="正文",
    )
    if review_reasons or not isinstance(evidence, dict) or evidence.get("result") != "PASS":
        payload = {
            "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":project_id,
            "range":f"{chapters[0].chapter}_{chapters[-1].chapter}","status":"REVISION_REQUIRED","base_main_commit":base,
            "chapter_sha256":sha_map,"machine_check":{"result":"PASS","reasons":[],"scan_ref":f"audits/AI_TEXTURE_SCAN_{chapters[0].chapter}_{chapters[-1].chapter}.json"},
            "isolated_review":{"result":evidence.get("result") if isinstance(evidence,dict) else "BLOCKED","reasons":review_reasons,"evidence":evidence},
            "approved_commit":None,"origin_main_verified":False,"generated_at":_now(),
        }
        return _write_result(runner_root, project_id, payload)

    chapter_results = _formalize(
        project_root=project_root, package=package, chapters=chapters,
        isolated_evidence=evidence, base_commit=base,
    )
    if len(chapter_results) != BATCH_SIZE or any(row.get("result") != "PASS" for row in chapter_results):
        raise BatchIntakeError("FIVE_CHAPTER_PASS_RESULTS_REQUIRED")
    audit_payload = {
        "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":project_id,
        "range":f"{chapters[0].chapter}_{chapters[-1].chapter}","base_main_commit":base,
        "chapter_sha256":sha_map,"machine_check":"PASS","isolated_review":evidence,
        "result":"PASS","reviewed_at":_now(),
    }
    review_audit = project_root / "audits" / f"SERVER_BATCH_REVIEW_{chapters[0].chapter}_{chapters[-1].chapter}.json"
    _write_json(review_audit, audit_payload)

    # Recheck the remote base immediately before commit/push. No Git mutation is allowed on stale base.
    _git(source_repo, "fetch", "--prune", "origin")
    if _git(source_repo, "rev-parse", "origin/main") != base:
        _git(workspace, "reset", "--hard", base)
        _git(workspace, "clean", "-fd")
        raise BatchIntakeError("BASE_MAIN_MOVED_DURING_REVIEW_REPREPARE_REQUIRED")

    project_prefix = str(marker["project_path"])
    _git(workspace, "config", "user.name", "Server Novel Review")
    _git(workspace, "config", "user.email", "server-novel-review@localhost")
    _git(workspace, "add", "--", project_prefix)
    if not _git(workspace, "diff", "--cached", "--name-only", "--", project_prefix):
        raise BatchIntakeError("NO_BATCH_CHANGES_TO_COMMIT")
    _git(workspace, "diff", "--cached", "--check")
    message = f"novel({project_id}): approve {chapters[0].chapter}-{chapters[-1].chapter} server batch"
    _git(workspace, "commit", "-m", message)
    approved_commit = _git(workspace, "rev-parse", "HEAD")
    _git(workspace, "push", "origin", "HEAD:main")
    _git(source_repo, "fetch", "origin", "main")
    remote = _git(source_repo, "rev-parse", "origin/main")
    if remote != approved_commit:
        raise BatchIntakeError(f"POST_PUSH_MAIN_MISMATCH:{approved_commit}:{remote}")

    # Verify the exact reviewed chapter bytes are the exact formal blobs now in origin/main.
    for chapter, row in zip(chapters, package["chapters"]):
        formal_rel = f"{marker['project_path']}/正文/{Path(row['draft_ref']).name}"
        if _blob_sha256(source_repo, remote, formal_rel) != chapter.raw_sha256:
            raise BatchIntakeError(f"POST_PUSH_REVIEWED_BLOB_MISMATCH:{chapter.chapter}")

    # Keep the canonical checkout at the same approved main for the next web read.
    if _git(source_repo, "-c", "core.quotePath=false", "status", "--porcelain"):
        raise BatchIntakeError("SOURCE_REPO_DIRTY_AFTER_PUSH")
    _git(source_repo, "merge", "--ff-only", "origin/main")
    payload = {
        "schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":project_id,
        "range":f"{chapters[0].chapter}_{chapters[-1].chapter}","status":"PASS_AND_PUSHED","base_main_commit":base,
        "chapter_sha256":sha_map,"chapter_results":chapter_results,
        "machine_check":{"result":"PASS","reasons":[]},
        "isolated_review":{"result":"PASS","evidence":evidence},"approved_commit":approved_commit,
        "origin_main_verified":True,"generated_at":_now(),
    }
    return _write_result(runner_root, project_id, payload)


def status(*, runner_root: Path, project_id: str) -> dict[str, Any]:
    path = _result_path(runner_root, project_id)
    if not path.is_file():
        return {"project_id": project_id, "status": "NO_SERVER_BATCH_RESULT"}
    return _json(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Workflow 4.2 direct DRC five-chapter server batch intake")
    parser.add_argument("command", choices=["prepare", "review", "status"])
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--source-repo", default=str(DEFAULT_SOURCE_REPO))
    parser.add_argument("--runner-root", default=str(DEFAULT_RUNNER_ROOT))
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            payload = prepare_workspace(source_repo=Path(args.source_repo), runner_root=Path(args.runner_root), project_id=args.project_id)
        elif args.command == "review":
            payload = review_and_publish(source_repo=Path(args.source_repo), runner_root=Path(args.runner_root), project_id=args.project_id)
        else:
            payload = status(runner_root=Path(args.runner_root), project_id=args.project_id)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if payload.get("status") not in {"BLOCKED", "INTERNAL_ERROR"} else 2
    except BatchIntakeError as exc:
        payload = {"schema_version":"1.0","workflow_version":WORKFLOW_VERSION,"project_id":args.project_id,"status":"INTERNAL_ERROR","error":str(exc),"generated_at":_now()}
        try:
            _write_result(Path(args.runner_root), args.project_id, payload)
        except Exception:
            pass
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main())
