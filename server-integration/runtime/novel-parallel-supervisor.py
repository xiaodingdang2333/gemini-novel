#!/usr/bin/env python3
from __future__ import annotations

import concurrent.futures
import fcntl
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

REPO = Path(os.environ.get('NOVEL_SOURCE_REPO', str(Path(__file__).resolve().parents[2]))).resolve()
STATE_ROOT = Path(os.environ.get('NOVEL_PARALLEL_STATE_ROOT', str(Path.home() / '.local/state/novel-production-parallel'))).expanduser().resolve()
SOURCE_ROOT = STATE_ROOT / 'sources'
RUNNER_ROOT = STATE_ROOT / 'runners'
LOG_ROOT = STATE_ROOT / 'logs'
SYNC_ROOT = STATE_ROOT / 'sync-worktrees'
ENV_FILE = REPO / 'server-integration/systemd/novel-production-dispatcher.env'
MAX_PARALLEL = int(os.environ.get('NOVEL_MAX_PARALLEL_PROJECTS', '3'))
SUP_LOCK = STATE_ROOT / 'supervisor.lock'
PROMO_LOCK = STATE_ROOT / 'promotion.lock'
CODEX_WRAPPER = '/usr/local/sbin/novel-codex-serialized'

for p in (STATE_ROOT, SOURCE_ROOT, RUNNER_ROOT, LOG_ROOT, SYNC_ROOT):
    p.mkdir(parents=True, exist_ok=True)


def log(msg: str) -> None:
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [parallel-dispatcher] {msg}", flush=True)


def run(args: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=str(cwd) if cwd else None, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)


def git(*args: str, cwd: Path = REPO) -> subprocess.CompletedProcess[str]:
    return run(['git', *args], cwd=cwd)


def slug(branch: str) -> str:
    return hashlib.sha256(branch.encode('utf-8')).hexdigest()[:16]


def load_env(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        raise RuntimeError(f'ENV_FILE_MISSING:{path}')
    for raw in path.read_text(encoding='utf-8').splitlines():
        s = raw.strip()
        if not s or s.startswith('#') or '=' not in s:
            continue
        k, v = s.split('=', 1)
        k = k.strip(); v = v.strip()
        try:
            parsed = shlex.split(v)
            if len(parsed) == 1:
                v = parsed[0]
        except ValueError:
            pass
        out[k] = v
    return out


def origin_url() -> str:
    cp = git('remote', 'get-url', 'origin')
    if cp.returncode:
        raise RuntimeError(f'ORIGIN_URL_FAILED:{cp.stderr.strip()}')
    value = cp.stdout.strip()
    if not value:
        raise RuntimeError('ORIGIN_URL_EMPTY')
    return value


ORIGIN = origin_url()


def refresh_control() -> None:
    dirty = git('status', '--porcelain').stdout.strip()
    if dirty:
        raise RuntimeError('CANONICAL_SOURCE_REPO_DIRTY:' + dirty.replace('\n', '|'))
    cp = git('fetch', '--prune', 'origin')
    if cp.returncode:
        raise RuntimeError('CANONICAL_FETCH_FAILED:' + cp.stderr.strip())
    head = git('rev-parse', 'HEAD').stdout.strip()
    remote = git('rev-parse', 'origin/main').stdout.strip()
    if head != remote:
        cp = git('merge', '--ff-only', 'origin/main')
        if cp.returncode:
            raise RuntimeError('CANONICAL_MAIN_FF_FAILED:' + cp.stderr.strip())


def active_projects() -> dict[str, str]:
    cp = git('show', 'origin/main:workflow/PROJECT_REGISTRY.json')
    if cp.returncode:
        raise RuntimeError('REGISTRY_READ_FAILED:' + cp.stderr.strip())
    data = json.loads(cp.stdout)
    out: dict[str, str] = {}
    for row in data.get('projects', []):
        if not isinstance(row, dict) or row.get('project_status') != 'ACTIVE_PRODUCTION':
            continue
        branch = row.get('production_branch'); project_path = row.get('project_path')
        if isinstance(branch, str) and branch.startswith('novel/') and isinstance(project_path, str):
            out[branch] = project_path
    return dict(sorted(out.items()))


def worker_source(branch: str) -> Path:
    return SOURCE_ROOT / slug(branch)


def worker_runner(branch: str) -> Path:
    return RUNNER_ROOT / slug(branch)


def refresh_worker(branch: str) -> Path:
    src = worker_source(branch)
    if not (src / '.git').exists():
        if src.exists():
            shutil.rmtree(src)
        cp = run(['git', 'clone', '--reference-if-able', str(REPO), ORIGIN, str(src)])
        if cp.returncode:
            raise RuntimeError(f'WORKER_CLONE_FAILED:{branch}:{cp.stderr.strip()}')
    cp = git('remote', 'set-url', 'origin', ORIGIN, cwd=src)
    if cp.returncode:
        raise RuntimeError(f'WORKER_REMOTE_SET_FAILED:{branch}:{cp.stderr.strip()}')
    cp = git('fetch', '--prune', 'origin', cwd=src)
    if cp.returncode:
        raise RuntimeError(f'WORKER_FETCH_FAILED:{branch}:{cp.stderr.strip()}')
    cp = git('checkout', '-B', 'main', 'origin/main', cwd=src)
    if cp.returncode:
        raise RuntimeError(f'WORKER_MAIN_CHECKOUT_FAILED:{branch}:{cp.stderr.strip()}')
    git('reset', '--hard', 'origin/main', cwd=src); git('clean', '-fd', cwd=src)
    git('config', 'user.name', 'novel-production-dispatcher', cwd=src); git('config', 'user.email', 'novel-dispatcher@localhost', cwd=src)
    return src


def env_for(branch: str, mode: str, src: Path) -> dict[str, str]:
    e = os.environ.copy(); e.update(load_env(ENV_FILE))
    e.update({'HOME':'/home/admin','CODEX_HOME':'/home/admin/.codex','GIT_TERMINAL_PROMPT':'0','PYTHONUNBUFFERED':'1','NOVEL_DISPATCHER_UNIT_CONTRACT':'novel-dispatcher-unit-v1','NOVEL_DISPATCH_MODE':mode,'NOVEL_SOURCE_REPO':str(src),'NOVEL_ALLOWED_BRANCHES':branch,'NOVEL_CODEX_BIN':CODEX_WRAPPER})
    runner = worker_runner(branch); runner.mkdir(parents=True, exist_ok=True)
    e['NOVEL_RUNNER_ROOT'] = str(runner); e['NOVEL_ISOLATED_REVIEW_BREAKER_STATE'] = str(runner / 'isolated-review-breaker.json')
    return e


def write_log(branch: str, phase: str, cp: subprocess.CompletedProcess[str]) -> str:
    path = LOG_ROOT / f"{time.strftime('%Y%m%d-%H%M%S')}-{slug(branch)}-{phase}.log"
    path.write_text(f"branch={branch}\nphase={phase}\nreturncode={cp.returncode}\n\nSTDOUT\n{cp.stdout}\n\nSTDERR\n{cp.stderr}\n", encoding='utf-8')
    return str(path)


def parse_stdout(stdout: str) -> dict[str, Any]:
    payloads: list[Any] = []
    try:
        payloads = [json.loads(stdout)]
    except Exception as whole_exc:
        decoder = json.JSONDecoder()
        pos = 0
        try:
            while pos < len(stdout):
                while pos < len(stdout) and stdout[pos].isspace():
                    pos += 1
                if pos >= len(stdout):
                    break
                payload, end = decoder.raw_decode(stdout, pos)
                payloads.append(payload)
                pos = end
        except Exception as stream_exc:
            tail = stdout[-2000:].replace('\n', ' | ')
            return {'status':'INTERNAL_ERROR','blocking_reasons':['DISPATCHER_OUTPUT_INVALID_JSON'],'_protocol_error':f'{type(stream_exc).__name__}:{stream_exc};whole={type(whole_exc).__name__}:{whole_exc}','_stdout_tail':tail}
    for payload in reversed(payloads):
        if not isinstance(payload, dict):
            continue
        rows = payload.get('results')
        if isinstance(rows, list) and rows and isinstance(rows[0], dict):
            return rows[0]
    return {'status':'IDLE','blocking_reasons':[]}


def run_entry(branch: str, mode: str) -> dict[str, Any]:
    src = refresh_worker(branch)
    cp = run(['/usr/bin/python3', '-m', 'scripts.novel_automation.server_entrypoint'], cwd=src, env=env_for(branch, mode, src))
    result = parse_stdout(cp.stdout); result['_returncode'] = cp.returncode; result['_log'] = write_log(branch, 'validate' if mode == 'BLOCKED_ONLY' else 'promote', cp)
    return result


def remote_status(branch: str, project_path: str) -> dict[str, Any]:
    src = worker_source(branch); cp = git('fetch', '--prune', 'origin', cwd=src)
    if cp.returncode:
        raise RuntimeError(f'REMOTE_STATUS_FETCH_FAILED:{branch}:{cp.stderr.strip()}')
    cp = git('show', f'origin/{branch}:{project_path}/audits/AUTOMATION_STATUS.json', cwd=src)
    if cp.returncode:
        raise RuntimeError(f'REMOTE_STATUS_MISSING:{branch}:{cp.stderr.strip()}')
    try:
        value = json.loads(cp.stdout)
    except Exception as exc:
        raise RuntimeError(f'REMOTE_STATUS_INVALID_JSON:{branch}:{exc}') from exc
    if not isinstance(value, dict):
        raise RuntimeError(f'REMOTE_STATUS_INVALID_SCHEMA:{branch}')
    return value


def reconcile_full_protocol_error(branch: str, project_path: str, expected_source_commit: str | None, result: dict[str, Any]) -> dict[str, Any] | None:
    if result.get('status') != 'INTERNAL_ERROR':
        return None
    reasons = {str(x) for x in (result.get('blocking_reasons') or [])}
    if reasons != {'DISPATCHER_OUTPUT_INVALID_JSON'}:
        return None
    try:
        status = remote_status(branch, project_path)
    except Exception:
        return None
    remote_source = str(status.get('source_commit') or '')
    if expected_source_commit and remote_source != expected_source_commit:
        return None
    if status.get('status') != 'PASS' or status.get('blocking_reasons'):
        return None
    try:
        before = int(status.get('formal_until_before', 0) or 0); after = int(status.get('formal_until_after', 0) or 0)
    except (TypeError, ValueError):
        return None
    if after <= before:
        return None
    reconciled = dict(result)
    reconciled.update({'status':'PASS','blocking_reasons':[],'_returncode':0,'_reconciled_after_protocol_error':True,'_remote_formal_until_before':before,'_remote_formal_until_after':after,'_remote_source_commit':remote_source})
    return reconciled


def validation_ready(branch: str, project_path: str, result: dict[str, Any]) -> bool:
    if result.get('_returncode') != 0:
        raise RuntimeError(f'VALIDATION_PROCESS_FAILED:{branch}:rc={result.get("_returncode")}')
    status = remote_status(branch, project_path); reasons = {str(x) for x in (status.get('blocking_reasons') or [])}
    return status.get('status') == 'BLOCKED' and bool(reasons) and reasons <= {'PROMOTION_DISABLED_BY_MODE'}


def promotion_clone() -> Path:
    p = SOURCE_ROOT / '_promotion'
    if not (p / '.git').exists():
        if p.exists(): shutil.rmtree(p)
        cp = run(['git','clone','--reference-if-able',str(REPO),ORIGIN,str(p)])
        if cp.returncode: raise RuntimeError('PROMOTION_SOURCE_CLONE_FAILED:' + cp.stderr.strip())
    git('remote','set-url','origin',ORIGIN,cwd=p); return p


def sync_main(branch: str) -> tuple[bool, str]:
    p = promotion_clone(); cp = git('fetch','--prune','origin',cwd=p)
    if cp.returncode: return False, 'PROMOTION_FETCH_FAILED:' + cp.stderr.strip()
    if git('merge-base','--is-ancestor','origin/main',f'origin/{branch}',cwd=p).returncode == 0: return True, 'ALREADY_CONTAINS_LATEST_MAIN'
    wd = SYNC_ROOT / f'{slug(branch)}-{os.getpid()}'
    if wd.exists(): shutil.rmtree(wd)
    git('worktree','prune',cwd=p); cp=git('worktree','add','--detach',str(wd),f'origin/{branch}',cwd=p)
    if cp.returncode: return False, 'SYNC_WORKTREE_CREATE_FAILED:' + cp.stderr.strip()
    try:
        git('config','user.name','novel-production-dispatcher',cwd=wd); git('config','user.email','novel-dispatcher@localhost',cwd=wd)
        merge=git('merge','--no-edit','--no-commit','origin/main',cwd=wd)
        if merge.returncode:
            conflicts=[x.strip() for x in git('diff','--name-only','--diff-filter=U',cwd=wd).stdout.splitlines() if x.strip()]
            if set(conflicts) != {'CURRENT.json'}:
                git('merge','--abort',cwd=wd); return False, 'MAIN_SYNC_CONFLICT:' + ','.join(conflicts)
            checkout=git('checkout','--ours','--','CURRENT.json',cwd=wd)
            if checkout.returncode:
                git('merge','--abort',cwd=wd); return False, 'CURRENT_PRESERVE_FAILED:' + checkout.stderr.strip()
            git('add','--','CURRENT.json',cwd=wd)
            if git('diff','--name-only','--diff-filter=U',cwd=wd).stdout.strip():
                git('merge','--abort',cwd=wd); return False, 'MAIN_SYNC_UNRESOLVED'
        if git('rev-parse','-q','--verify','MERGE_HEAD',cwd=wd).returncode == 0:
            commit=git('commit','-m',f'automation(sync-main): merge latest main into {branch}',cwd=wd)
            if commit.returncode:
                git('merge','--abort',cwd=wd); return False, 'MAIN_SYNC_COMMIT_FAILED:' + commit.stderr.strip()
        push=git('push','origin',f'HEAD:refs/heads/{branch}',cwd=wd)
        if push.returncode: return False, 'MAIN_SYNC_PUSH_REJECTED:' + push.stderr.strip()
        return True, 'SYNCED_WITH_LATEST_MAIN'
    finally:
        git('worktree','remove','--force',str(wd),cwd=p); git('worktree','prune',cwd=p)


def promote_branch(branch: str, project_path: str, validation_result: dict[str, Any], summary: dict[str, Any]) -> tuple[bool, bool]:
    promotion_fd = PROMO_LOCK.open('a+'); fcntl.flock(promotion_fd.fileno(), fcntl.LOCK_EX)
    try:
        log(f'promotion start: {branch}'); ok, detail = sync_main(branch); slot = summary['promotion'].setdefault(branch, {}); slot['main_sync'] = detail
        if not ok:
            slot['retry_needed'] = True; log(f'promotion deferred {branch}: {detail}'); return False, True
        result = run_entry(branch, 'FULL'); expected_source = str(validation_result.get('source_commit') or '') or None
        reconciled = reconcile_full_protocol_error(branch, project_path, expected_source, result)
        if reconciled is not None:
            result = reconciled; log(f"promotion protocol reconciled from exact remote PASS: {branch} {result.get('_remote_formal_until_before')}->{result.get('_remote_formal_until_after')}")
        slot['dispatcher'] = result; log(f"promote {branch}: {result.get('status')} {result.get('blocking_reasons', [])}")
        if result.get('_returncode') != 0 or result.get('status') == 'INTERNAL_ERROR':
            slot['retry_needed'] = True; return False, True
        reasons = {str(x) for x in (result.get('blocking_reasons') or [])}
        if 'PROMOTION_DISABLED_BY_MODE' in reasons:
            slot['retry_needed'] = True; return False, True
        slot['retry_needed'] = False; return True, False
    finally:
        fcntl.flock(promotion_fd.fileno(), fcntl.LOCK_UN); promotion_fd.close()


def main() -> int:
    fd = SUP_LOCK.open('a+')
    try:
        fcntl.flock(fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log('another supervisor is already running'); return 0
    summary: dict[str, Any] = {'supervisor_version':'parallel-supervisor-v7-canonical-protocol-guard','started_at':time.time(),'max_parallel_projects':MAX_PARALLEL,'max_parallel_isolated_reviews':1,'promotion_concurrency':1,'validation':{},'promotion':{}}
    retry_needed=False; infra=False
    try:
        refresh_control(); projects=active_projects(); branches=list(projects); log('active production branches: ' + (', '.join(branches) if branches else '(none)'))
        if not branches: return 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_PARALLEL) as pool:
            future_map={pool.submit(run_entry,branch,'BLOCKED_ONLY'):branch for branch in branches}
            for future in concurrent.futures.as_completed(future_map):
                branch=future_map[future]
                try: result=future.result()
                except Exception as exc: result={'status':'INTERNAL_ERROR','blocking_reasons':[f'SUPERVISOR_WORKER_EXCEPTION:{exc}'],'_returncode':1}
                summary['validation'][branch]=result; log(f"validate {branch}: {result.get('status')} {result.get('blocking_reasons', [])}")
                try: ready=validation_ready(branch,projects[branch],result)
                except Exception as exc:
                    summary['validation'][branch]['promotion_readiness_error']=str(exc); log(f'promotion readiness failed {branch}: {exc}'); retry_needed=True; infra=True; continue
                if not ready: continue
                completed,branch_retry=promote_branch(branch,projects[branch],result,summary)
                if branch_retry: retry_needed=True; infra=True
                elif completed: log(f'promotion completed without infrastructure error: {branch}')
        try: refresh_control()
        except Exception as exc:
            summary['canonical_refresh_warning']=str(exc); log('warning: ' + str(exc)); retry_needed=True; infra=True
    except Exception as exc:
        summary['fatal_error']=str(exc); log('fatal: ' + str(exc)); retry_needed=True; infra=True
    finally:
        summary['retry_needed']=retry_needed; summary['completed_at']=time.time(); (STATE_ROOT/'last-supervisor.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    return 1 if (infra or retry_needed) else 0


if __name__ == '__main__':
    raise SystemExit(main())
