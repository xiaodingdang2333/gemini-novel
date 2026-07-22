#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = ROOT / "scripts" / "novel_quality_runtime" / "validate_new_book_teardown_gate.py"


def write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def candidate(rank: int) -> dict:
    return {
        "rank": rank,
        "title": f"书{rank}",
        "author": f"作者{rank}",
        "channel": "测试",
        "identity_confidence": "exact",
        "legal_access_basis": "user_authorized_material",
        "automation_allowed": True,
    }


def task(n: int = 1) -> dict:
    return {
        "schema_version": "2.1",
        "task_type": "novel_teardown_5n",
        "task_id": "TEST-TEARDOWN-5N",
        "status": "pending",
        "created_at": "2026-07-22T00:00:00+08:00",
        "requested_by": "web_chatgpt",
        "execution_origin": "web_chatgpt",
        "session_owner": "web_chatgpt",
        "target_platform": "测试",
        "genre": "测试",
        "research_purpose": "测试",
        "priority": "normal",
        "five_n_policy": {
            "candidate_multiplier": 5,
            "all_directions_must_pass": True,
            "cross_direction_substitution_allowed": False,
            "stop_after_direction_quota_met": True,
        },
        "material_defaults": {
            "material_scope": "key_chapter_packet",
            "analysis_engine": "server_scripts",
            "codex_scope": "none",
            "packet_plan": {"front_chapters": 3, "middle_chapters": 1, "tail_chapters": 1, "chapter_concurrency": 1},
        },
        "legal_policy": {
            "legal_access_basis": "user_authorized_material",
            "automation_allowed": True,
            "forbidden_bypasses": ["paywall", "login", "captcha", "drm", "anti_crawl"],
            "on_unavailable": "manual_material_required",
        },
        "directions": [{
            "direction_id": "D01",
            "name": "方向一",
            "functional_duty": "测试方向",
            "research_questions": ["问题"],
            "required_effective_books": n,
            "material_scope": "key_chapter_packet",
            "material_scope_reason": "测试",
            "full_text_required": False,
            "required_teardown_fields": ["开篇"],
            "candidates": [candidate(i) for i in range(1, 5 * n + 1)],
        }],
    }


def run_case(repo: Path, task_value: dict, result_value: dict, expected: int) -> None:
    task_path = repo / "task.json"
    result_path = repo / "result.json"
    collision_path = repo / "collision.json"
    write(task_path, task_value)
    write(result_path, result_value)
    write(collision_path, {"status": "PASS", "task_id": "TEST-TEARDOWN-5N", "decision": "KEEP", "directions": [{"direction_id": "D01"}]})
    proc = subprocess.run([
        sys.executable, str(VALIDATOR), "--repo", str(repo), "--task", str(task_path), "--result", str(result_path), "--collision-matrix", str(collision_path)
    ], check=False)
    assert proc.returncode == expected, proc.returncode


def main() -> None:
    with tempfile.TemporaryDirectory() as temp:
        repo = Path(temp)
        write(repo / "packet.md", "packet")
        write(repo / "teardown.json", {"status": "PASS"})
        book = {
            "title": "书1", "author": "作者1", "quality_status": "effective",
            "teardown_validation_status": "passed", "kb_merge_eligible": True,
            "packet_path": "packet.md", "teardown_path": "teardown.json", "web_readable": True,
        }
        run_case(repo, task(1), {
            "task_id": "TEST-TEARDOWN-5N", "status": "completed",
            "directions": [{"direction_id": "D01", "status": "completed", "effective_book_count": 1, "effective_books": [book]}],
        }, 0)

        broken = task(2)
        broken["directions"][0]["candidates"] = broken["directions"][0]["candidates"][:-1]
        run_case(repo, broken, {
            "task_id": "TEST-TEARDOWN-5N", "status": "completed",
            "directions": [{"direction_id": "D01", "status": "completed", "effective_book_count": 2, "effective_books": [book, dict(book, title="书2", author="作者2")]}],
        }, 2)

        run_case(repo, task(2), {
            "task_id": "TEST-TEARDOWN-5N", "status": "completed",
            "directions": [{"direction_id": "D01", "status": "completed", "effective_book_count": 1, "effective_books": [book]}],
        }, 2)

    print("NEW_BOOK_TEARDOWN_GATE_TESTS_PASS")


if __name__ == "__main__":
    main()
