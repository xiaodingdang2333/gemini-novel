#!/usr/bin/env python3
import json
import re
from pathlib import Path

NEW = Path('novels/零点之后，城市不承认他活着')
OLD = Path('novels/夜班户籍员：我给非人办身份证')
RECEIPT = Path('workflow/route-checkpoints/NIGHT_REGISTRAR_LEGACY_PROJECT_REMOVAL_20260715.json')


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def save(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if not NEW.is_dir() or not OLD.is_dir():
    raise SystemExit('replacement/legacy project directory precondition failed')
nums = sorted(int(m.group(1)) for p in (NEW / '正文').glob('CH*.md') if (m := re.match(r'CH(\d{3})_', p.name)))
if nums != list(range(1, 49)):
    raise SystemExit('replacement project is not exact CH001-CH048')
for required in (
    NEW / '检查点/FULL_SOURCE_SAFE_REWRITE_COMPLETION_AND_GATE_DECISION_20260714.json',
    NEW / 'audits/SOURCE_CONTAMINATION_FULL_EXACT_BLOB_CH001_CH048_SOURCE_SAFE_R1_20260714.json',
    NEW / '工程元数据/PUBLICATION_PROFILE.json',
):
    if not required.is_file():
        raise SystemExit(f'missing replacement evidence: {required}')

current = load('CURRENT.json')
item = current['novels']['night-registrar-001']
if item.get('project_path') != str(NEW) or item.get('candidate_rewrite_until') != 48 or item.get('rewritten_quality_pass_until') != 48:
    raise SystemExit('CURRENT replacement state invalid')
for key in ('legacy_title', 'legacy_project_path', 'legacy_formal_until'):
    item.pop(key, None)
item.update(
    retired_legacy_project_removed=True,
    retired_legacy_project_removed_at='2026-07-15',
    retired_legacy_project_removal_receipt_ref=str(RECEIPT),
)
save('CURRENT.json', current)

registry = load('workflow/PROJECT_REGISTRY.json')
project = next(x for x in registry['projects'] if x['project_id'] == 'night-registrar-001')
if project.get('project_path') != str(NEW):
    raise SystemExit('PROJECT_REGISTRY replacement state invalid')
for key in ('legacy_title', 'legacy_project_path', 'legacy_formal_until'):
    project.pop(key, None)
project.update(
    retired_legacy_project_removed=True,
    retired_legacy_project_removed_at='2026-07-15',
    retired_legacy_project_removal_receipt_ref=str(RECEIPT),
)
save('workflow/PROJECT_REGISTRY.json', registry)

save(RECEIPT, {
    'schema_version': '1.0',
    'checkpoint_id': 'NIGHT_REGISTRAR_LEGACY_PROJECT_REMOVAL_20260715',
    'authoritative_branch': 'main',
    'active_project_id': 'night-registrar-001',
    'active_title': '零点之后，城市不承认他活着',
    'active_project_path': str(NEW),
    'deleted_paths': [str(OLD), 'publication-setup/夜班户籍员：我给非人办身份证'],
    'replacement_chapter_range_verified': 'CH001-CH048',
    'replacement_source_safe_evidence_verified': True,
    'active_control_legacy_route_removed': True,
    'historical_git_commits_and_audit_mentions_retained': True,
    'result': 'PASS',
    'created_at': '2026-07-15',
})
print('legacy removal metadata preparation: PASS')
