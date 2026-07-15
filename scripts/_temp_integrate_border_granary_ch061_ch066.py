#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path.cwd()
SOURCE_ROOT = Path('/tmp/border-source')
PROJECT_REL = Path('novels/六零边疆：我把荒漠修成粮仓')
SOURCE_PROJECT = SOURCE_ROOT / PROJECT_REL
TARGET_PROJECT = ROOT / PROJECT_REL
SOURCE_BRANCH = 'novel/六零边疆-CH067及后续生产'
TARGET_BRANCH = 'integration/六零边疆-CH061-CH066并入main'
CANONICAL = re.compile(r'^CH(?P<num>\d{3})_(?P<title>.+)\.md$')


def git(*args: str, cwd: Path = ROOT) -> str:
    return subprocess.check_output(['git', *args], cwd=cwd, text=True).strip()


def blob(path: Path) -> str:
    return subprocess.check_output(['git', 'hash-object', str(path)], text=True).strip()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


copied: list[str] = []
mapped: list[dict[str, str]] = []


def copy_file(source: Path, target: Path, required: bool = True) -> bool:
    if not source.is_file():
        if required:
            raise FileNotFoundError(source)
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    copied.append(str(target.relative_to(ROOT)))
    return True


def copy_glob(source_dir: Path, pattern: str, target_dir: Path, minimum: int = 1) -> list[Path]:
    files = sorted(source_dir.glob(pattern)) if source_dir.is_dir() else []
    if len(files) < minimum:
        raise FileNotFoundError(f'{source_dir}/{pattern}: found {len(files)}, need {minimum}')
    for source in files:
        copy_file(source, target_dir / source.name)
    return files


def normalize_operational_text(path: Path) -> None:
    if not path.is_file():
        return
    text = path.read_text(encoding='utf-8-sig')
    text = text.replace('NOVEL_PROJECT_LAYOUT_STANDARD_20260714_V1', 'NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2')
    text = text.replace(f'{PROJECT_REL}/formal/', f'{PROJECT_REL}/正文/')
    for ref in [
        'chatgpt/full-creative-craft-reaudit-border-granary-20260713',
        'novel/六零边疆-CH067及后续生产',
    ]:
        text = text.replace(ref, 'main')
    path.write_text(text, encoding='utf-8')


def main() -> None:
    source_tip = git('rev-parse', f'origin/{SOURCE_BRANCH}')
    main_base = git('rev-parse', 'origin/main')

    chapter_map: list[dict[str, object]] = []
    for number in range(61, 67):
        files = sorted((SOURCE_PROJECT / '正文').glob(f'CH{number:03d}_*.md'))
        if len(files) != 1 or not CANONICAL.fullmatch(files[0].name):
            raise SystemExit(f'Invalid source CH{number:03d}: {files}')
        source = files[0]
        target = TARGET_PROJECT / '正文' / source.name
        before_blob, before_sha = blob(source), sha256(source)
        copy_file(source, target)
        after_blob, after_sha = blob(target), sha256(target)
        if before_blob != after_blob or before_sha != after_sha:
            raise SystemExit(f'Content changed: CH{number:03d}')
        chapter_map.append({
            'chapter': f'CH{number:03d}',
            'path': str(target.relative_to(ROOT)),
            'source_blob': before_blob,
            'target_blob': after_blob,
            'source_sha256': before_sha,
            'target_sha256': after_sha,
            'content_unchanged': True,
        })

    for number in range(61, 67):
        copy_file(
            SOURCE_PROJECT / '章节事实账本' / f'CH{number:03d}.json',
            TARGET_PROJECT / '章节事实账本' / f'CH{number:03d}.json',
        )
        copy_file(
            SOURCE_PROJECT / '提交事务' / f'COMMIT_CH{number:03d}_R1.json',
            TARGET_PROJECT / '提交事务' / f'COMMIT_CH{number:03d}_R1.json',
        )
        copy_glob(
            SOURCE_PROJECT / '检查点',
            f'CHECKPOINT_CH{number:03d}_R1_*.json',
            TARGET_PROJECT / '检查点',
        )
        for pattern in [
            f'CHAPTER_STRONG_QA_CH{number:03d}_R1_*.json',
            f'CREATIVE_CRAFT_CH{number:03d}_R1_*.json',
            f'CRITIC_CH{number:03d}_R1_*.json',
            f'P0_DIALOGUE_VISUAL_CH{number:03d}_CANONICAL_CURRENT_BLOB_*.json',
            f'P0_DIALOGUE_VISUAL_CH{number:03d}_LOCAL_MACHINE_PRECHECK_*.json',
        ]:
            copy_glob(SOURCE_PROJECT / 'audits', pattern, TARGET_PROJECT / 'audits')

    copy_glob(
        SOURCE_PROJECT / '检查点',
        'CH061_PREWRITE_CONTEXT_REVIEW_*.json',
        TARGET_PROJECT / '检查点',
    )

    for name in [
        'SOURCE_CONTAMINATION_CH001_CH065.json',
        'SOURCE_CONTAMINATION_CH066.json',
        'SOURCE_CONTAMINATION_REMEDIATION_PLAN_20260714.md',
    ]:
        copy_file(SOURCE_PROJECT / 'audits' / name, TARGET_PROJECT / 'audits' / name)

    for name in [
        'PLOT_NOVELTY_REVIEW_ARC061_PREWRITE_20260713.md',
        'PLOT_NOVELTY_REVIEW_ARC061_CH066_SYNOPSIS_REBIND_20260714.md',
    ]:
        copy_file(SOURCE_PROJECT / 'ARC审计' / name, TARGET_PROJECT / 'audits' / 'arc' / name)
        mapped.append({
            'from': f'{PROJECT_REL}/ARC审计/{name}',
            'to': f'{PROJECT_REL}/audits/arc/{name}',
        })

    for source_rel, target_rel in [
        ('L0_永久圣经/LOCKED_CANON.md', 'L0_永久圣经/LOCKED_CANON.md'),
        ('L1_全书主状态.md', '状态快照/L1_全书主状态.md'),
        ('L2_分卷状态/VOL_LEGACY_CONTINUATION_01.md', 'L1_卷层/VOL_LEGACY_CONTINUATION_01.md'),
        ('L3_ARC状态/ARC061_五点九里不是二百米放大.md', 'L2_线路层/ARC061_五点九里不是二百米放大.md'),
        ('L4_热状态/HOT_CH051_CH060.md', 'L4_热状态/HOT_CH051_CH060.md'),
        ('尺度账本/SCALE_WATERWORKS.md', 'L0_永久圣经/尺度账本/SCALE_WATERWORKS.md'),
        ('成长锁/ACTOR001_沈砚秋.md', 'L0_永久圣经/成长锁/ACTOR001_沈砚秋.md'),
        ('市场引用/PROJECT_MARKET_SLICE.json', '工程元数据/市场引用/PROJECT_MARKET_SLICE.json'),
    ]:
        copy_file(SOURCE_PROJECT / source_rel, TARGET_PROJECT / target_rel)
        if source_rel != target_rel:
            mapped.append({
                'from': f'{PROJECT_REL}/{source_rel}',
                'to': f'{PROJECT_REL}/{target_rel}',
            })

    # Preserve main's V2 00_PROJECT.json and PROJECT_LAYOUT.json.
    for name in [
        '00_作品总控.md',
        '01_世界观索引.md',
        '02_人物状态库.md',
        '03_时间线.md',
        '04_伏笔与谜题库.md',
        '05_物品流转表.md',
        '06_人物认知权限.md',
        '07_章节功能与合同协议.md',
        '09_QA问题与修复记录.md',
    ]:
        copy_file(SOURCE_PROJECT / name, TARGET_PROJECT / name)

    for name in [
        'CHAPTER_LENGTH_CONTRACT.json',
        'CREATIVE_CRAFT_PROFILE.json',
        'CREATIVE_CRAFT_AUDIT_REGISTRY.json',
        'FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH060_20260713.json',
        'PUBLICATION_PROFILE.json',
        'SOURCE_CONTAMINATION_BASELINE.json',
        'SOURCE_CONTAMINATION_AUDIT_REGISTRY.json',
        'PROJECT_LAYOUT_MANIFEST.json',
    ]:
        copy_file(
            SOURCE_PROJECT / '工程元数据' / name,
            TARGET_PROJECT / '工程元数据' / name,
        )

    copy_file(
        SOURCE_PROJECT / 'handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH060_PASS_20260713.json',
        TARGET_PROJECT / 'handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH060_PASS_20260713.json',
    )

    operational = [
        TARGET_PROJECT / name
        for name in [
            '00_作品总控.md',
            '01_世界观索引.md',
            '02_人物状态库.md',
            '03_时间线.md',
            '04_伏笔与谜题库.md',
            '05_物品流转表.md',
            '06_人物认知权限.md',
            '07_章节功能与合同协议.md',
            '09_QA问题与修复记录.md',
        ]
    ] + list((TARGET_PROJECT / '工程元数据').glob('*.json'))
    for path in operational:
        normalize_operational_text(path)

    current_path = ROOT / 'CURRENT.json'
    current = json.loads(current_path.read_text(encoding='utf-8-sig'))
    item = current['novels']['border-granary-001']
    item.update({
        'status': 'CH066_COMMITTED_SOURCE_SAFE_CH067_CONTRACT_REQUIRED',
        'canonical_formal_until': 66,
        'formal_until': 66,
        'historical_ready_until': 66,
        'active_branch_or_ref': 'main',
        'working_branch': 'main',
        'next_action': 'GENERATE_CH067_CONTRACT_FROM_COMMITTED_CH066',
        'prose_production_status': 'READY_FOR_CH067_CONTRACT_AND_ARC_PREWRITE',
        'publication_upload_status': 'BLOCKED_PENDING_SYNOPSIS_REBIND_HOLISTIC_READY_AND_SERVER_REVALIDATION',
        'reaudit_scope': 'CH001-CH060',
        'reaudited_until': 60,
        'active_reaudit_batch': None,
        'latest_handoff_ref': f'{PROJECT_REL}/handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH060_PASS_20260713.json',
        'session_rotation_required': False,
        'source_contamination_status': 'PASS_CH001_CH066_WITH_SIGNED_TITLE_RESIDUAL_COLLISION_WATCH',
        'source_contamination_range_review_ref': f'{PROJECT_REL}/audits/SOURCE_CONTAMINATION_CH066.json',
        'source_contamination_checkpoint_ref': f'{PROJECT_REL}/检查点/SOURCE_CONTAMINATION_CH001_CH065_PASS_20260714.json',
        'source_reaudited_until': 66,
        'current_contract_id': 'CONTRACT_CH067_PENDING',
        'next_chapter': 'CH067',
        'safe_checkpoint': f'{PROJECT_REL}/检查点/CHECKPOINT_CH066_R1_20260714.json',
        'latest_chapter_ledger_ref': f'{PROJECT_REL}/章节事实账本/CH066.json',
        'latest_commit_id': 'COMMIT_CH066_R1',
        'latest_commit_status': 'COMMITTED',
        'latest_machine_p0_ref': f'{PROJECT_REL}/audits/P0_DIALOGUE_VISUAL_CH066_CANONICAL_CURRENT_BLOB_20260714.json',
        'canonical_machine_p0_ref': f'{PROJECT_REL}/audits/P0_DIALOGUE_VISUAL_CH066_CANONICAL_CURRENT_BLOB_20260714.json',
        'project_layout_ref': f'{PROJECT_REL}/工程元数据/PROJECT_LAYOUT.json',
        'layout_standard_id': 'NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2',
        'main_route_sync_ref': 'workflow/route-checkpoints/BORDER_GRANARY_CH061_CH066_MAIN_INTEGRATION_20260715.json',
    })
    current_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    registry_path = ROOT / 'workflow/PROJECT_REGISTRY.json'
    registry = json.loads(registry_path.read_text(encoding='utf-8-sig'))
    reg = next(x for x in registry['projects'] if x['project_id'] == 'border-granary-001')
    reg.update({
        'status': 'CH066_COMMITTED_SOURCE_SAFE_CH067_CONTRACT_REQUIRED',
        'active_branch_or_ref': 'main',
        'working_branch': 'main',
        'canonical_formal_until': 66,
        'formal_until': 66,
        'historical_ready_until': 66,
        'reaudited_until': 60,
        'active_reaudit_batch': None,
        'latest_handoff_ref': f'{PROJECT_REL}/handoff/FULL_CREATIVE_CRAFT_REAUDIT_CH001_CH060_PASS_20260713.json',
        'next_action': 'GENERATE_CH067_CONTRACT_FROM_COMMITTED_CH066',
        'publication_upload_status': 'BLOCKED_PENDING_SYNOPSIS_REBIND_HOLISTIC_READY_AND_SERVER_REVALIDATION',
        'prose_production_status': 'READY_FOR_CH067_CONTRACT_AND_ARC_PREWRITE',
        'source_contamination_status': 'PASS_CH001_CH066_WITH_SIGNED_TITLE_RESIDUAL_COLLISION_WATCH',
        'source_contamination_range_review_ref': f'{PROJECT_REL}/audits/SOURCE_CONTAMINATION_CH066.json',
        'source_reaudited_until': 66,
        'current_contract_id': 'CONTRACT_CH067_PENDING',
        'next_chapter': 'CH067',
        'safe_checkpoint': f'{PROJECT_REL}/检查点/CHECKPOINT_CH066_R1_20260714.json',
        'latest_chapter_ledger_ref': f'{PROJECT_REL}/章节事实账本/CH066.json',
        'latest_commit_id': 'COMMIT_CH066_R1',
        'latest_commit_status': 'COMMITTED',
        'latest_machine_p0_ref': f'{PROJECT_REL}/audits/P0_DIALOGUE_VISUAL_CH066_CANONICAL_CURRENT_BLOB_20260714.json',
        'canonical_machine_p0_ref': f'{PROJECT_REL}/audits/P0_DIALOGUE_VISUAL_CH066_CANONICAL_CURRENT_BLOB_20260714.json',
        'layout_standard_id': 'NOVEL_PROJECT_LAYOUT_STANDARD_20260715_V2',
        'project_layout_ref': f'{PROJECT_REL}/工程元数据/PROJECT_LAYOUT.json',
        'layout_status': 'NORMALIZED',
        'main_route_sync_ref': 'workflow/route-checkpoints/BORDER_GRANARY_CH061_CH066_MAIN_INTEGRATION_20260715.json',
    })
    registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    for rel in [
        Path('workflow/route-checkpoints/BORDER_GRANARY_CH066_ROUTE_20260714.json'),
        Path('web-workflow-triggers/route-border-granary-ch066.json'),
    ]:
        path = ROOT / rel
        if path.is_file():
            normalize_operational_text(path)

    groups = {
        'strong_qa': sorted((TARGET_PROJECT / 'audits').glob('CHAPTER_STRONG_QA_CH06[1-6]_R1_*.json')),
        'creative_craft': sorted((TARGET_PROJECT / 'audits').glob('CREATIVE_CRAFT_CH06[1-6]_R1_*.json')),
        'p0': sorted((TARGET_PROJECT / 'audits').glob('P0_DIALOGUE_VISUAL_CH06[1-6]_CANONICAL_CURRENT_BLOB_*.json')),
        'source': [TARGET_PROJECT / 'audits/SOURCE_CONTAMINATION_CH066.json'],
    }
    evidence: dict[str, list[str]] = {}
    for group, paths in groups.items():
        if not paths:
            raise SystemExit(f'No {group} evidence')
        evidence[group] = []
        for path in paths:
            data = json.loads(path.read_text(encoding='utf-8-sig'))
            if 'PASS' not in json.dumps(data, ensure_ascii=False).upper():
                raise SystemExit(f'No PASS in {path}')
            evidence[group].append(str(path.relative_to(ROOT)))

    for entry in chapter_map:
        number = int(str(entry['chapter'])[2:])
        p0_files = sorted((TARGET_PROJECT / 'audits').glob(
            f'P0_DIALOGUE_VISUAL_CH{number:03d}_CANONICAL_CURRENT_BLOB_*.json'
        ))
        if not any(str(entry['target_blob']) in path.read_text(encoding='utf-8-sig') for path in p0_files):
            raise SystemExit(f'P0 does not bind {entry["chapter"]} blob')

    formal = sorted((TARGET_PROJECT / '正文').glob('CH*.md'))
    numbers = []
    for path in formal:
        match = CANONICAL.fullmatch(path.name)
        if not match:
            raise SystemExit(f'Invalid formal filename: {path.name}')
        numbers.append(int(match.group('num')))
    if len(formal) != 66 or sorted(numbers) != list(range(1, 67)):
        raise SystemExit(f'Formal range invalid: count={len(formal)}, numbers={numbers}')

    receipt = {
        'schema_version': '1.0',
        'checkpoint_id': 'BORDER_GRANARY_CH061_CH066_MAIN_INTEGRATION_20260715',
        'repository': 'xiaodingdang2333/chatgpt-novel-production-system',
        'main_base_commit': main_base,
        'source_branch': SOURCE_BRANCH,
        'source_branch_tip': source_tip,
        'integration_branch': TARGET_BRANCH,
        'scope': 'CLEAN_EXTRACTION_CH061_CH066_AND_AUTHORITATIVE_EVIDENCE_ONLY',
        'excluded': [
            'SOURCE_BRANCH_GITHUB_WORKFLOWS',
            'SOURCE_BRANCH_GLOBAL_CURRENT_CONTROL_PLANE',
            'LEGACY_TOP_LEVEL_DIRECTORIES',
            'CANDIDATES_AND_DRAFTS',
            'OTHER_PROJECT_CHANGES',
        ],
        'formal_range_after': 'CH001-CH066',
        'formal_chapter_count_after': 66,
        'integrated_chapters': chapter_map,
        'chapter_blob_mismatches': 0,
        'chapter_sha256_mismatches': 0,
        'copied_file_count': len(set(copied)),
        'mapped_legacy_paths': mapped,
        'evidence_summary': evidence,
        'publication_upload_status': 'BLOCKED_PENDING_SYNOPSIS_REBIND_HOLISTIC_READY_AND_SERVER_REVALIDATION',
        'next_action': 'GENERATE_CH067_CONTRACT_FROM_COMMITTED_CH066',
        'result': 'PASS_PENDING_LAYOUT_AND_PR_VALIDATION',
    }
    receipt_path = ROOT / 'workflow/route-checkpoints/BORDER_GRANARY_CH061_CH066_MAIN_INTEGRATION_20260715.json'
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
