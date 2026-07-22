#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, sys
from pathlib import Path


def read_json(path: Path):
    with path.open('r', encoding='utf-8') as f:
        return json.load(f)


def fail(code: str, message: str) -> int:
    print(json.dumps({'status':'FAIL','error_code':code,'message':message}, ensure_ascii=False))
    return 2


def main() -> int:
    p=argparse.ArgumentParser()
    p.add_argument('--task', type=Path)
    p.add_argument('--result', type=Path)
    p.add_argument('--reuse-receipt', type=Path)
    p.add_argument('--collision-matrix', type=Path)
    a=p.parse_args()

    if a.reuse_receipt:
        if not a.reuse_receipt.exists():
            return fail('TEARDOWN_REUSE_VALIDATION_MISSING_OR_FAILED','reuse receipt missing')
        r=read_json(a.reuse_receipt)
        if r.get('status')!='PASS':
            return fail('TEARDOWN_REUSE_VALIDATION_MISSING_OR_FAILED','reuse receipt not PASS')
    else:
        if not a.task or not a.task.exists():
            return fail('TEARDOWN_TASK_MISSING','canonical 5N task missing')
        if not a.result or not a.result.exists():
            return fail('TEARDOWN_DIRECTION_QUOTA_INCOMPLETE','parent result missing')
        task=read_json(a.task)
        result=read_json(a.result)
        if task.get('schema_version')!='2.1' or task.get('task_type')!='novel_teardown_5n':
            return fail('TEARDOWN_TASK_SCHEMA_INVALID','task must be schema 2.1 novel_teardown_5n')
        directions=task.get('directions') or []
        states={d.get('direction_id'):d for d in (result.get('directions') or [])}
        for d in directions:
            n=d.get('required_effective_books')
            c=d.get('candidates') or []
            if not isinstance(n,int) or n<1 or len(c)!=5*n:
                return fail('TEARDOWN_5N_CANDIDATE_COUNT_INVALID',f"{d.get('direction_id')} must contain 5N candidates")
            s=states.get(d.get('direction_id')) or {}
            if s.get('status')!='completed' or s.get('effective_book_count',0)<n:
                return fail('TEARDOWN_DIRECTION_QUOTA_INCOMPLETE',f"{d.get('direction_id')} quota incomplete")
        if result.get('status')!='completed':
            return fail('TEARDOWN_DIRECTION_QUOTA_INCOMPLETE','parent result not completed')

    if not a.collision_matrix or not a.collision_matrix.exists():
        return fail('STRUCTURAL_COLLISION_MATRIX_MISSING','structural collision matrix missing')
    print(json.dumps({'status':'PASS','gate':'NEW_BOOK_TEARDOWN_5N_GATE_20260722'}, ensure_ascii=False))
    return 0

if __name__=='__main__':
    sys.exit(main())
