import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/novel_quality_runtime'))
from validate_workflow_structure import validate_current_policy


class ServerCurrentAuthorizationTests(unittest.TestCase):
    def test_explicit_project_handoff_required(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            def write(ref, value):
                path = root / ref
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value), encoding='utf-8')
            policy = json.loads((ROOT / 'workflow/current/CURRENT_CANONICAL_POLICY.json').read_text())
            write('workflow/current/CURRENT_CANONICAL_POLICY.json', policy)
            write('VERSION.json', {'canonical_workflow_version': policy['workflow_version']})
            current = copy.deepcopy(policy['canonical_current_fields'])
            current['current_task'].update(project_path='novels/test', project_id='test')
            validate_current_policy(root, current)
            current['current_task'].update(execution_origin='server_codex', execution_owner='server_codex')
            write('novels/test/工程元数据/PROJECT_STATE.json', {'execution_origin':'server_codex','execution_owner':'server_codex','execution_authorization_ref':'audits/auth.json'})
            write('novels/test/工程元数据/AUTOMATION_MANIFEST.json', {'semantic_review_executor':'SERVER_CODEX'})
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
                validate_current_policy(root, current)
            auth = {'project_id':'test','authorized_executor':'server_codex','status':'USER_AUTHORIZED','user_instruction':'本书前三章全部由服务器完成'}
            write('novels/test/audits/auth.json', auth)
            validate_current_policy(root, current)
            auth['project_id'] = 'another-book'
            write('novels/test/audits/auth.json', auth)
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
                validate_current_policy(root, current)


if __name__ == '__main__':
    unittest.main()
