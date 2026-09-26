from __future__ import annotations

import fcntl
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WRAPPER = ROOT / "scripts/novel_quality_runtime/isolated_codex_cli.py"
POLICY = ROOT / "workflow/current/ISOLATED_CODEX_REVIEW_POLICY.json"
RECEIPT_SCHEMA = ROOT / "workflow/current/ISOLATED_CODEX_REVIEW_RECEIPT.schema.json"


class IsolatedCodexCliTests(unittest.TestCase):
    def make_fake_codex(self, root: Path, *, expected_model: str = "gpt-6-luna", expected_effort: str = "max") -> Path:
        path = root / "fake-codex"
        template = textwrap.dedent("""\
            #!/usr/bin/env python3
            import json, os, sys
            if '--version' in sys.argv:
                print('codex-cli 0.146.0-test')
                raise SystemExit(0)
            if os.environ.get('NOVEL_SECRET_SENTINEL'):
                print('secret leaked', file=sys.stderr)
                raise SystemExit(17)
            try:
                out = sys.argv[sys.argv.index('-o') + 1]
                schema = sys.argv[sys.argv.index('--output-schema') + 1]
                model = sys.argv[sys.argv.index('-m') + 1]
                config = sys.argv[sys.argv.index('-c') + 1]
            except (ValueError, IndexError):
                raise SystemExit(18)
            if model != __EXPECTED_MODEL__ or config != 'model_reasoning_effort="' + __EXPECTED_EFFORT__ + '"':
                print(f'unexpected review profile: model={model} config={config}', file=sys.stderr)
                raise SystemExit(20)
            prompt = sys.stdin.read()
            contract = json.load(open(schema, encoding='utf-8'))
            props = contract.get('properties', {})
            if 'choice' in props:
                payload = {'choice': 'A', 'reason': 'A段更具体，动作和因果关系更清楚。'}
            else:
                if 'ANONYMIZED_TEXT.md' not in prompt or '正文。' not in prompt:
                    raise SystemExit(19)
                dims = {
                    key: {'result': 'PASS', 'findings': ['已按完整正文核对，该维度有明确证据且未发现阻断问题。']}
                    for key in props['dimensions']['properties']
                }
                row_schema = props['structural_audit']['properties']['chapter_ledger']['items']['properties']
                chapter_enum = row_schema['chapter'].get('enum') or ['CH001']
                ledger = []
                for ch in chapter_enum:
                    ledger.append({
                        'chapter': ch,
                        'dominant_mode': 'EVENT_CONFLICT',
                        'structural_signature': 'CONFLICT_CHOICE_CONSEQUENCE',
                        'material_event': '外部事件迫使人物立即行动。',
                        'story_state_change': '人物目标或风险状态发生实质变化。',
                        'external_pressure': '外部人物主动制造压力。',
                        'irreversible_or_relationship_consequence': '选择造成不可逆代价或关系变化。',
                        'reader_payoff': '本章兑现了前序期待并建立新问题。',
                        'deletion_test': 'MATERIAL_CHANGE',
                        'production_metadata_leakage': False,
                    })
                payload = {
                    'result': 'PASS',
                    'dimensions': dims,
                    'structural_audit': {
                        'chapter_ledger': ledger,
                        'macro_repetition': {
                            'result': 'PASS',
                            'repeated_pattern_chapters': [],
                            'reason': '逐章主导事件与因果后果不同，未由同一验证循环主导。',
                        },
                    },
                    'findings': [],
                }
            with open(out, 'w', encoding='utf-8') as handle:
                json.dump(payload, handle, ensure_ascii=False)
            print('event stream ignored')
        """)
        template = template.replace('__EXPECTED_MODEL__', repr(expected_model)).replace('__EXPECTED_EFFORT__', repr(expected_effort))
        path.write_text(template, encoding="utf-8")
        path.chmod(0o755)
        return path

    def run_wrapper(self, packet: Path, request: dict, fake: Path) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env.pop('NOVEL_ISOLATED_REVIEW_MODEL', None)
        env.pop('NOVEL_ISOLATED_REVIEW_MODEL_OVERRIDE', None)
        env.pop('NOVEL_ISOLATED_REVIEW_REASONING_EFFORT_OVERRIDE', None)
        env['NOVEL_CODEX_BIN'] = str(fake)
        env['NOVEL_ISOLATED_PACKET_DIR'] = str(packet)
        env['NOVEL_SECRET_SENTINEL'] = 'must-not-reach-codex'
        return subprocess.run(
            [sys.executable, str(WRAPPER)], cwd=packet, input=json.dumps(request, ensure_ascii=False),
            text=True, capture_output=True, env=env, check=False,
        )

    def test_wrapper_global_execution_lock_blocks_second_codex(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake = self.make_fake_codex(root)
            packet = root / "packet"; packet.mkdir()
            (packet / "CALIBRATION_CASE.json").write_text(json.dumps({
                "schema_version": "1.0", "case_id": "x", "text_a": "具体动作版本",
                "text_b": "泛化解释版本", "instruction": "choose",
            }, ensure_ascii=False), encoding="utf-8")
            lock_path = root / "execution.lock"
            fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o666)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                env = os.environ.copy()
                env["NOVEL_CODEX_BIN"] = str(fake)
                env["NOVEL_ISOLATED_PACKET_DIR"] = str(packet)
                env["NOVEL_ISOLATED_REVIEW_EXECUTION_LOCK_PATH"] = str(lock_path)
                completed = subprocess.run(
                    [sys.executable, str(WRAPPER)], cwd=packet,
                    input=json.dumps({"mode": "CALIBRATION", "case_file": "CALIBRATION_CASE.json"}, ensure_ascii=False),
                    text=True, capture_output=True, env=env, check=False,
                )
                self.assertEqual(completed.returncode, 75)
                self.assertEqual(json.loads(completed.stderr)["error"], "REVIEW_GLOBAL_BUSY")
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
                os.close(fd)

    def test_calibration_mode_injects_executor_and_filters_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake = self.make_fake_codex(root)
            packet = root / 'packet'; packet.mkdir()
            (packet / 'CALIBRATION_CASE.json').write_text(json.dumps({
                'schema_version': '1.0', 'case_id': 'x', 'text_a': '具体动作版本',
                'text_b': '泛化解释版本', 'instruction': 'choose',
            }, ensure_ascii=False), encoding='utf-8')
            completed = self.run_wrapper(packet, {'mode': 'CALIBRATION', 'case_file': 'CALIBRATION_CASE.json'}, fake)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            payload = json.loads(completed.stdout)
            self.assertEqual(payload['choice'], 'A')
            self.assertEqual(payload['executor'], 'codex-cli-0.146.0-test:gpt-6-luna:reasoning-max')
            self.assertGreaterEqual(len(payload['reason']), 8)

    def test_review_profile_defaults_to_luna_max_and_ignores_legacy_model_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake = self.make_fake_codex(root)
            packet = root / 'packet'; packet.mkdir()
            (packet / 'CALIBRATION_CASE.json').write_text(json.dumps({
                'schema_version': '1.0', 'case_id': 'x', 'text_a': '具体动作版本',
                'text_b': '泛化解释版本', 'instruction': 'choose',
            }, ensure_ascii=False), encoding='utf-8')
            env = os.environ.copy()
            env['NOVEL_CODEX_BIN'] = str(fake)
            env['NOVEL_ISOLATED_PACKET_DIR'] = str(packet)
            env['NOVEL_ISOLATED_REVIEW_MODEL'] = 'gpt-6-astra'
            completed = subprocess.run(
                [sys.executable, str(WRAPPER)], cwd=packet,
                input=json.dumps({'mode': 'CALIBRATION', 'case_file': 'CALIBRATION_CASE.json'}, ensure_ascii=False),
                text=True, capture_output=True, env=env, check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            payload = json.loads(completed.stdout)
            self.assertEqual(payload['executor'], 'codex-cli-0.146.0-test:gpt-6-luna:reasoning-max')

    def test_explicit_owner_override_environment_changes_model_and_effort(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake = self.make_fake_codex(root, expected_model='gpt-5.6-sol', expected_effort='high')
            packet = root / 'packet'; packet.mkdir()
            (packet / 'CALIBRATION_CASE.json').write_text(json.dumps({
                'schema_version': '1.0', 'case_id': 'x', 'text_a': '具体动作版本',
                'text_b': '泛化解释版本', 'instruction': 'choose',
            }, ensure_ascii=False), encoding='utf-8')
            env = os.environ.copy()
            env['NOVEL_CODEX_BIN'] = str(fake)
            env['NOVEL_ISOLATED_PACKET_DIR'] = str(packet)
            env['NOVEL_ISOLATED_REVIEW_MODEL_OVERRIDE'] = 'gpt-5.6-sol'
            env['NOVEL_ISOLATED_REVIEW_REASONING_EFFORT_OVERRIDE'] = 'high'
            completed = subprocess.run(
                [sys.executable, str(WRAPPER)], cwd=packet,
                input=json.dumps({'mode': 'CALIBRATION', 'case_file': 'CALIBRATION_CASE.json'}, ensure_ascii=False),
                text=True, capture_output=True, env=env, check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            payload = json.loads(completed.stdout)
            self.assertEqual(payload['executor'], 'codex-cli-0.146.0-test:gpt-5.6-sol:reasoning-high')

    def test_production_mode_injects_attestation_from_packet(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake = self.make_fake_codex(root)
            packet = root / 'packet'; packet.mkdir()
            metadata = {
                'schema_version': '1.0', 'review_reason': 'BOUNDARY_CH010', 'range': 'CH006_CH010',
                'batch_sha256': 'a' * 64, 'chapter_sha256': {'CH006': 'b' * 64},
                'requirements_sha256': 'c' * 64,
                'review_policy_sha256': '1' * 64,
                'review_runtime_sha256': '2' * 64,
                'review_instruction_contract_sha256': '3' * 64,
                'review_context_sha256': '4' * 64,
                'review_contract_sha256': '5' * 64,
                'review_instruction_sha256': '6' * 64,
                'review_mode': 'FULL_REVIEW',
            }
            (packet / 'PACKET_METADATA.json').write_text(json.dumps(metadata), encoding='utf-8')
            (packet / 'REVIEW_INSTRUCTION.md').write_text('只审正文。', encoding='utf-8')
            (packet / 'ANONYMIZED_TEXT.md').write_text('正文。', encoding='utf-8')
            (packet / 'PROJECT_REQUIREMENTS.md').write_text('', encoding='utf-8')
            request = {
                'schema_version': '1.0',
                'packet_files': sorted(path.name for path in packet.iterdir() if path.is_file()),
                'output_contract': 'STRICT_JSON_STDOUT',
            }
            completed = self.run_wrapper(packet, request, fake)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            payload = json.loads(completed.stdout)
            self.assertEqual(payload['result'], 'PASS')
            self.assertEqual(payload['review_reason'], metadata['review_reason'])
            self.assertEqual(payload['batch_sha256'], metadata['batch_sha256'])
            self.assertTrue(payload['context_isolation'])
            self.assertFalse(payload['repository_access'])
            self.assertEqual(set(payload['dimensions']), {
                'promise_delivery', 'causality_progression', 'character_agency',
                'subtext_and_reality', 'ai_texture', 'non_replaceability',
            })

    def test_four_zero_profile_requires_expanded_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake = self.make_fake_codex(root)
            packet = root / 'packet'; packet.mkdir()
            metadata = {
                'schema_version': '1.0', 'review_reason': 'BOUNDARY_CH010', 'range': 'CH001_CH010',
                'batch_sha256': 'a' * 64, 'chapter_sha256': {'CH001': 'b' * 64},
                'requirements_sha256': 'c' * 64, 'review_profile': 'FOUR_ZERO_TEN_CHAPTER',
            }
            (packet / 'PACKET_METADATA.json').write_text(json.dumps(metadata), encoding='utf-8')
            (packet / 'REVIEW_INSTRUCTION.md').write_text('执行四点零零十章强审。', encoding='utf-8')
            (packet / 'ANONYMIZED_TEXT.md').write_text('正文。', encoding='utf-8')
            (packet / 'PROJECT_REQUIREMENTS.md').write_text('', encoding='utf-8')
            request = {
                'schema_version': '1.0',
                'packet_files': sorted(path.name for path in packet.iterdir() if path.is_file()),
                'output_contract': 'STRICT_JSON_STDOUT',
            }
            completed = self.run_wrapper(packet, request, fake)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            payload = json.loads(completed.stdout)
            self.assertEqual(set(payload['dimensions']), {
                'promise_delivery', 'causality_progression', 'character_agency',
                'subtext_and_reality', 'ai_texture', 'non_replaceability',
                'long_range_continuity', 'foreshadowing_and_open_tasks',
                'character_relationship_and_knowledge_consistency',
                'pacing_and_repetition', 'originality_and_source_contamination',
                'fandom_character_fidelity', 'chapter_title_quality',
            })

    def test_cross_window_profile_requires_expanded_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake = self.make_fake_codex(root)
            packet = root / 'packet'; packet.mkdir()
            metadata = {
                'schema_version': '1.0', 'review_reason': 'CROSS_WINDOW_CH001_CH020',
                'range': 'CH001_CH020', 'batch_sha256': 'a' * 64,
                'chapter_sha256': {'CH001': 'b' * 64},
                'requirements_sha256': 'c' * 64, 'review_profile': 'FOUR_X_CROSS_WINDOW',
            }
            (packet / 'PACKET_METADATA.json').write_text(json.dumps(metadata), encoding='utf-8')
            (packet / 'REVIEW_INSTRUCTION.md').write_text('执行跨窗口结构强审。', encoding='utf-8')
            (packet / 'ANONYMIZED_TEXT.md').write_text('正文。', encoding='utf-8')
            (packet / 'PROJECT_REQUIREMENTS.md').write_text('', encoding='utf-8')
            request = {
                'schema_version': '1.0',
                'packet_files': sorted(path.name for path in packet.iterdir() if path.is_file()),
                'output_contract': 'STRICT_JSON_STDOUT',
            }
            completed = self.run_wrapper(packet, request, fake)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            payload = json.loads(completed.stdout)
            self.assertEqual(len(payload['dimensions']), 13)
            self.assertIn('long_range_continuity', payload['dimensions'])
            self.assertIn('chapter_title_quality', payload['dimensions'])

    def test_isolation_attestation_does_not_claim_os_read_confinement(self) -> None:
        policy = json.loads(POLICY.read_text(encoding='utf-8'))
        boundary = policy['isolation_boundary']
        self.assertEqual(boundary['type'], 'WRAPPER_CONTROLLED_INPUT_CONTEXT')
        self.assertIn('operating-system filesystem read confinement', boundary['does_not_guarantee'])
        self.assertIn('codex-cli 0.146.0', boundary['verified_limitation'])

        schema = json.loads(RECEIPT_SCHEMA.read_text(encoding='utf-8'))
        self.assertIn('not an OS-level filesystem-read guarantee', schema['properties']['context_isolation']['description'])
        self.assertIn('does not assert', schema['properties']['repository_access']['description'])

    def test_packet_symlink_is_rejected(self) -> None:
        if not hasattr(os, 'symlink'):
            self.skipTest('symlink unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake = self.make_fake_codex(root)
            packet = root / 'packet'; packet.mkdir()
            outside = root / 'outside.txt'; outside.write_text('secret', encoding='utf-8')
            (packet / 'leak.txt').symlink_to(outside)
            completed = self.run_wrapper(packet, {'mode': 'CALIBRATION', 'case_file': 'CALIBRATION_CASE.json'}, fake)
            self.assertNotEqual(completed.returncode, 0)
            self.assertIn('PACKET_SYMLINK_FORBIDDEN', completed.stderr)


if __name__ == '__main__':
    unittest.main()
